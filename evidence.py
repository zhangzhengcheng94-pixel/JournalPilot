"""Local title retrieval. A missing sample is never negative evidence for a journal."""

import hashlib
import json
import unicodedata
from zipfile import BadZipFile
from array import array
from collections import Counter, defaultdict
from functools import lru_cache

from catalog import ROOT, read
from semantic import MODEL


def canonical(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def matrix(name, expected, length):
    """Do not associate a valid vector with the wrong record after a partial update."""
    try:
        import numpy as np

        with np.load(MODEL / (name + ".npz"), allow_pickle=False) as db:
            if str(db["signature"]) != expected:
                return None
            v = db["vectors"]
            s = db["scales"]
            if v.shape != (length, 384) or s.shape != (length,) or not np.isfinite(s).all():
                return None
            return v, s
    except (OSError, ImportError, ValueError, KeyError, BadZipFile, EOFError):
        return None


def dot(block, vector):
    import numpy as np

    values, scales = block
    return np.einsum("ij,j->i", values, vector, dtype=np.float32) * scales


def best(scores, limit, threshold):
    import numpy as np

    found = np.flatnonzero(scores >= threshold)
    if len(found) > limit:
        found = found[np.argsort(-scores[found], kind="stable")[:limit]]
    return found


@lru_cache(maxsize=1)
def sample():
    return read(ROOT / "data/evidence.json.gz", [])


@lru_cache(maxsize=1)
def title_vectors():
    path = ROOT / "data/evidence.json.gz"
    if not path.is_file():
        return None
    return matrix("titles", hashlib.sha256(path.read_bytes()).hexdigest(), len(sample()))


@lru_cache(maxsize=1)
def venue_vectors():
    data = read(ROOT / "data/profiles.json.gz")
    pairs = sorted((r["oid"], r["name"]) for r in data["sources"] + data["supplement"])
    signature = hashlib.sha256(json.dumps(pairs, ensure_ascii=False).encode()).hexdigest()
    return [p[0] for p in pairs], matrix("venues", signature, len(pairs))


@lru_cache(maxsize=1)
def postings(tokenize):
    # Compact inverted lists keep keyword mode useful without NumPy.
    table = defaultdict(lambda: array("I"))
    for i, (_, title, *_rest) in enumerate(sample()):
        for t in tokenize(title):
            table[t].append(i)
    return table


def lexical_hits(table, terms):
    counts = Counter()
    for token in sorted(terms, key=lambda t: (len(table.get(t, ())), t)):
        listing = table.get(token, ())
        if len(listing) < 3500:
            counts.update(listing)
    return [i for i, n in counts.most_common(360) if n >= 2]


def query_match(title, query, terms, semantic=0.0):
    """Select specific overlaps. Exclude the input itself, even if case or punctuation differs."""
    if not terms or len(canonical(title)) < 12:
        return None
    original = query["canonical"]
    if original and canonical(title) == original:
        return None
    shared = terms & query["anchors"]
    fraction = len(shared) / max(4, len(terms))
    if semantic < 0.54 and not (len(shared) >= 2 and (semantic >= 0.40 or fraction >= 0.28)):
        return None
    strength = min(1.0, max(0, (semantic - 0.37) * 1.75) + min(0.42, fraction * 0.62))
    return round(strength, 4), sorted(shared, key=lambda t: (-len(t), t))[:5], semantic >= 0.40


class Evidence:
    def __init__(self, catalog, updates, tokenize, embedding):
        self.tokenize = tokenize
        self.sources = {r["oid"]: k for k, r in catalog.items() if r.get("oid")}
        self.titles = title_vectors() if embedding else None
        self.venues, self.names = venue_vectors() if embedding else ([], None)
        self.by_source = defaultdict(list)
        for i, (oid, *_rest) in enumerate(sample()):
            if oid in self.sources:
                self.by_source[oid].append(i)
        self.updates = {
            oid: u["papers"]
            for oid, u in updates.items()
            if oid in self.sources and u.get("papers")
        }

    def search(self, vector, doc, anchors):
        venues, hits = {}, defaultdict(list)
        q = dict(anchors=anchors, canonical=canonical(doc.get("title", "")[:1500]))
        if vector is not None and self.names is not None:
            scores = dot(self.names, vector)
            for i in best(scores, 400, 0.32):
                if jid := self.sources.get(self.venues[i]):
                    venues[jid] = float(scores[i])
        if vector is not None and self.titles is not None:
            scores = dot(self.titles, vector)
            indices = best(scores, 420, 0.40)
        else:
            scores = None
            indices = lexical_hits(postings(self.tokenize), anchors)

        def add(oid, paper, sim):
            jid = self.sources.get(oid)
            if not jid:
                return
            score = query_match(paper[0], q, self.tokenize(paper[0]), sim)
            if score:
                hits[jid].append((*score, paper))

        for i in indices:
            oid, *paper = sample()[i]
            add(oid, paper, float(scores[i]) if scores is not None else 0)
        for oid, rows in self.updates.items():
            for paper in rows:
                add(oid, paper, 0)
        evidence = {}
        for jid, rows in hits.items():
            shown, seen = [], set()
            for strength, shared, semantic, (title, year, doi) in sorted(
                rows, key=lambda x: (-x[0], -x[3][1], x[3][2])
            ):
                if doi.lower() in seen or canonical(title) in seen:
                    continue
                seen.update((doi.lower(), canonical(title)))
                shown.append(
                    dict(
                        title=title,
                        year=year,
                        doi=doi,
                        shared=shared,
                        semantic=semantic,
                        strength=strength,
                    )
                )
            evidence[jid] = shown[:4]
        return venues, evidence
