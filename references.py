"""Conservative local decoding of RIS, BibTeX and one-identifier-per-line lists."""

from collections import Counter, defaultdict
from functools import lru_cache
import re
import unicodedata

from catalog import ids
from evidence import canonical, sample


def journal_key(s):
    # Keep word boundaries: "AB C" and "A BC" need not be the same journal.
    s = unicodedata.normalize("NFKC", s).casefold().replace(r"\&", "&").replace("&", " and ")
    return " ".join(re.findall(r"\w+", s))


def doi(s):
    m = re.search(r'(?i)\b10\.\d{4,9}/[^\s"<>{}]+', s)
    return m.group().lower().rstrip(".,;，。") if m else ""


@lru_cache(maxsize=1)
def local_dois():
    return {doi(r[3]): r[0] for r in sample()}


def records(text):
    if re.search(r"(?im)^TY *- ", text):
        for chunk in re.split(r"(?im)^TY *- ", text)[1:]:
            tags = defaultdict(list)
            for key, value in re.findall(r"(?m)^([A-Z0-9]{2}) *- *(.*)$", chunk):
                tags[key].append(value.strip())
            yield (
                tags["SN"],
                tags["JO"] + tags["JF"] + tags["T2"] + tags["JA"],
                doi(" ".join(tags["DO"] + tags["UR"])),
                " ".join(tags["TI"] or tags["T1"]),
            )
    elif re.search(r"(?im)^@\w+\s*[{(]", text):
        for chunk in re.split(r"(?im)^@\w+\s*[{(]", text)[1:]:
            tags = {
                k.lower(): (v1 or v2).replace("{", "").replace("}", "").strip()
                for k, v1, v2 in re.findall(
                    r'(?i)\b(issn|journal|journaltitle|doi|title)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|"([^"]*)")',
                    chunk,
                )
            }
            yield (
                [tags.get("issn", "")],
                [tags.get("journal", ""), tags.get("journaltitle", "")],
                doi(tags.get("doi", "")),
                tags.get("title", ""),
            )
    else:
        for line in text.splitlines():
            if line.strip():
                code = doi(line)
                yield ([] if code else [line], [line], code, "")


def identify(engine, text):
    if not isinstance(text, str) or len(text) > 160000:
        raise ValueError("参考文献限 16 万字符")
    sources = engine.evidence.sources
    if not hasattr(engine, "reference_names"):
        names = defaultdict(set)
        for jid, r in engine.cat.items():
            for n in [r["name"], *r.get("aliases", [])]:
                if journal_key(n):
                    names[journal_key(n)].add(jid)
        engine.reference_names = names
    supplemental = {}
    for oid, rows in list(engine.papers.items()) + list(engine.evidence.updates.items()):
        for _, _, d in rows:
            if oid in sources:
                supplemental[doi(d)] = oid
    seen = set()
    accepted = Counter()
    total = skipped = duplicates = conflicts = 0
    for serials, journals, identifier, title in records(
        text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    ):
        total += 1
        if total > 500:
            raise ValueError("一次最多核对 500 条参考文献")
        keys = {engine.aliases[v] for v in ids(*serials) if v in engine.aliases}
        if identifier:
            jid = sources.get(local_dois().get(identifier) or supplemental.get(identifier))
            if jid:
                keys.add(jid)
        candidates = set()
        for journal in journals:
            match = engine.reference_names.get(journal_key(journal), ())
            if len(match) == 1:
                candidates.update(match)
        keys.update(candidates)
        if len(keys) != 1:
            conflicts += int(len(keys) > 1)
            skipped += 1
            continue
        jid = next(iter(keys))
        identities = set()
        if identifier:
            identities.add(("doi", identifier))
        if normalized := canonical(title):
            identities.add(("title", jid, normalized))
        if not identities:
            identities.add(("journal", jid))
        duplicate = bool(identities & seen)
        seen.update(identities)
        if duplicate:
            duplicates += 1
            continue
        accepted[jid] += 1
    rows = [
        dict(id=k, name=engine.cat[k]["name"], count=n)
        for k, n in sorted(accepted.items(), key=lambda p: (-p[1], p[0]))
    ]
    return dict(
        rows=rows,
        total=total,
        matched=sum(accepted.values()),
        duplicates=duplicates,
        skipped=skipped,
        conflicts=conflicts,
    )
