"""Explainable topic retrieval and separate submission strategy. No cloud inference."""

import math
import re
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache

import semantic
from evidence import Evidence, sample
from catalog import HOME, ROOT, STAMP, merge, read
from manuscript import indicators, infer

STOP = set(
    """
    a about above abstract across acta additional advanced advances affect affected affects
    after against aim aims all also american among an analysed analyses analysis and annual
    application applications applied approach approaches are areas article as assess
    assessment associated association associations at available average background based basic
    be because been before better between both bulletin but by can case challenges change
    changes characterisation characterization chinese clinical common compared comparison
    comparisons concentration concentrations conclusion conclusions conditions contain content
    context control controls could current data decrease decreased demonstrate demonstrated
    design detection determine determined development developments diagnosed did differences
    different differentially discussion doi due during dynamic dynamics each effect effects
    efficacy efficiency emerging enhanced european evaluate evaluated evaluation evidence
    examined experiment experimental experiments external factors field fields findings first
    following for formation found four from frontiers full further future general global
    greater group groups had has have here high higher historical how however identified
    impact impacts important improve improved improvement improving included including
    increase increased increases independent indicate individual influence information
    insights international into introduction investigated investigation issues its journal key
    keywords knowledge known large larger letter letters levels low lower mainly major
    materials may mean measured mechanism mechanisms meta method methodology methods might
    model models modern more most national new not novel objective objectives observations
    observed obtained occur on one or original other our over overall paper parameters
    patients per performance performed perspectives possible potential present primary problem
    proceedings process processes progress properties proposed provide provides published
    purpose qualitative quantitative randomized range rapid rate rates ratio recent reduced
    reduction related relations relationship remained report reports research respectively
    response responses result results revealed review reviews role sample samples science
    sciences scientific secondary selection several show showed shows significant
    significantly similar small society some specific state strategy strong students studies
    study such suggested suggests support systematic technical test tested tests than that the
    their there these they this those three through time title together total traditional
    transactions trends trial two under university use used uses using validated validation
    value values various varying via was we well were when where whether which while why
    widely with without would year years
    """.split()
)
ALIASES = dict(
    microbial="microbe",
    microbiota="microbe",
    microbiome="microbe",
    microbes="microbe",
    bacterial="bacteria",
    bacterium="bacteria",
    fungal="fungi",
    fungus="fungi",
    fermented="ferment",
    fermentation="ferment",
    fermenting="ferment",
    fertilisation="fertilizer",
    fertilization="fertilizer",
    flavour="flavor",
    flavours="flavor",
    aroma="flavor",
    behaviour="behavior",
    tumour="tumor",
    modelling="model",
    optimisation="optimization",
    cancers="cancer",
    cancerous="cancer",
    carcinomas="carcinoma",
    metabolomic="metabolomics",
    genomic="genomics",
    proteomic="proteomics",
    agricultural="agriculture",
    soils="soil",
    biochars="biochar",
    yielding="yield",
    algorithms="algorithm",
    infections="infection",
    transcriptomic="transcriptomics",
)
# Additional vocabulary for underrepresented phrases in the open topic taxonomy.
EXTRA = {
    "T10052": "medical imaging lung tumor segmentation CT scans MRI convolutional neural network image segmentation deep learning radiology",
    "T12422": "lung cancer diagnosis medical imaging deep learning computed tomography CT scans tumor classification",
    "T10522": "CT scan MRI radiology radiographic lesion medical imaging",
    "T10111": "multispectral hyperspectral remote sensing crop vegetation rice yields satellite maize",
    "T10004": "biochar amendments sequestration paddy carbon storage organic carbon soil respiration SOC soil amendment",
    "T12294": "biochar amendment crop nutrition fertiliser fertilizer rice yield nutrient efficiency maize field fertilization",
    "T12792": "biochar soil amendment crop rotation tillage crop productivity grain yield farmland",
    "T12310": "agronomy fertilizer application crop production field yield soil health",
    "T10088": "biochar pyrolysis biomass carbonization carbonisation hydrochar",
    "T10016": "biochar sorption cadmium activated carbon adsorbent",
    "T10139": "cadmium lead arsenic immobilization remediation accumulation contaminated soils",
    "T13079": "cadmium rice grain uptake accumulation phytoremediation",
    "T10141": "fermented soybean fermented foods starter fermentation lactic acid bacteria fermented beverages",
    "T10750": "food fermentation flavor volatiles sensory taste aroma flavor profile volatile compounds yeast",
    "T12489": "solid state fermentation food microbial fermentation edible fungi biotransformation enzyme",
    "T10411": "soybean protein soy protein peptides digestibility",
    "T10035": "phenolic compounds antioxidants isoflavones polyphenols flavonoids",
    "T14127": "food ingredients nutritional quality sensory evaluation soybean food processing",
    "T10140": "food chemistry metabolomics food quality flavor volatile compounds food processing",
    "T12388": "food authentication chromatography flavour compounds aroma food analysis",
    "T11085": "ganoderma lucidum mushroom mycelium edible fungi basidiomycetes",
    "T11709": "herbal medicine medicinal herbs chinese medicine phytochemicals herbal fermentation",
    "T11791": "rhizosphere microbiome 16S microbial ecology soil microbes microbial communities",
    "T10836": "metabolomics untargeted metabolites metabolic profiling LC MS",
    "T12045": "rice paddy rice yield grain productivity",
    "T11247": "nitrogen uptake phosphorus uptake roots plant nutrition",
}


@lru_cache(maxsize=130000)
def stem(s):
    if s in ("ct", "mr"):
        return s + "scan"
    if s in STOP or len(s) < 3 or s.isnumeric():
        return ""
    if s in ALIASES:
        return ALIASES[s]
    if len(s) > 5 and s.endswith("ies"):
        return s[:-3] + "y"
    if len(s) > 5 and s.endswith(("ches", "xes", "sses")):
        return s[:-2]
    if len(s) > 4 and s.endswith("s") and not s.endswith(("us", "ss", "is", "ics", "ous", "sis")):
        return s[:-1]
    return s


def tokens(s):
    return [
        k
        for term in re.findall("[a-z0-9]+", unicodedata.normalize("NFKD", s.lower()))
        if (k := stem(term))
    ]


def han(s):
    return re.findall("[一-龥]", s)


def grams(s):
    common = {
        "研究",
        "分析",
        "方法",
        "发展",
        "结果",
        "影响",
        "数据",
        "关系",
        "技术",
        "科学",
        "中国",
        "杂志",
        "学报",
        "价值",
        "应用",
        "国际",
        "大学",
        "变化",
        "教育部",
        "探讨",
        "试验",
        "效应",
        "视角",
        "创新性",
        "机制",
        "相关",
        "进展",
        "过程",
        "策略",
        "比较",
        "基于",
        "不同",
        "理论",
        "实践",
        "学术",
        "论文",
        "中文",
        "一篇",
        "这是",
    }
    return {
        w[i : i + 2]
        for w in re.findall("[一-龥]{2,}", s)
        for i in range(len(w) - 1)
        if w[i : i + 2] not in common and not set(w[i : i + 2]) & set("与的对和及之中在")
    }


def features(s):
    t = tokens(s)
    return set(t) | {a + " " + b for a, b in zip(t, t[1:]) if a != b}


def topterms(words):
    return sorted(words, key=lambda k: (-words[k], k))


def cat_percent(cat):
    if cat and cat[2]:
        a, b = cat[2].split("/")
        return int(a) / int(b)
    return (cat[1] - 0.5) / 4 if cat and cat[1] else None


def choose(cats, weights, domain=""):
    if not cats:
        return ["", None, ""]
    return max(
        cats,
        key=lambda c: (
            bool(domain and c[0] == domain),
            sum(weights.get(w, 0) for w in features(c[0])),
            bool(c[1]),
        ),
    )


def stats(history, jid):
    rows = [
        a for a in history if a["id"] == jid and a["status"] in ("accepted", "desk", "rejected")
    ]
    n = len(rows)
    wins = sum(a["status"] == "accepted" for a in rows)
    result = {"n": n, "wins": wins}
    if n >= 10:
        p = wins / n
        z = 1.96
        mid = (p + z * z / (2 * n)) / (1 + z * z / n)
        half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
        result.update(
            rate=round(p * 100, 1),
            low=round(max(0, mid - half) * 100, 1),
            high=round(min(1, mid + half) * 100, 1),
        )
    return result


def evidence_terms(text):
    return set(tokens(text)) | grams(text)


def combine(topical, venue, articles, publication, volume):
    """Use title support conservatively. Never penalize an absent paper sample."""
    support = sum(row["strength"] * w for row, w in zip(articles, [1.0, 0.5, 0.25]))
    name = max(0.0, venue - 0.32)
    # Capped, diminishing support for established publishing activity. It
    # cannot create a candidate or compensate for a complete lack of topical fit.
    activity = min(1.0, math.log1p(volume) / 9) * min(1.0, topical / 0.65)
    return (
        topical
        + 1.5 * name
        + 0.75 * min(1.0, support)
        + min(1.0, publication) * 1.2
        + activity * 0.35
    )


class Engine:
    def __init__(self, ranks=None, local=None, updates=None):
        self.semantic = semantic.index()
        self.data = read(ROOT / "data/profiles.json.gz")
        self.papers = read(ROOT / "data/papers.json.gz")
        self.updates = updates if updates is not None else read(HOME / "updates.json.gz", {})
        self.local = local if local is not None else read(HOME / "custom.json.gz", [])
        self.ranks = ranks if ranks is not None else read(HOME / "ranks.json.gz", {})
        self.cat, self.aliases, skipped = merge(self.data, self.ranks, self.local, self.updates)
        self.evidence = Evidence(self.cat, self.updates, evidence_terms, bool(self.semantic))
        self.topics = self.data["topics"]
        self.subjects = read(ROOT / "data/subjects.json.gz")
        self.facets = defaultdict(set)
        self.glossary = dict(
            line.split(" ", 1)
            for line in (ROOT / "data/phrases.txt").read_text(encoding="utf8").splitlines()
            if line.strip()
        )
        self.glossary.update(
            {v[1]: v[0] for k, v in self.subjects.items() if k.startswith("S") and len(v[1]) >= 2}
        )
        self.index = defaultdict(list)
        self.names = defaultdict(list)
        self.members = defaultdict(list)
        self.publications = {}
        self.df = Counter()
        for tid, (name, sub, field, kws) in self.topics.items():
            profile = {}
            for text, weight in (
                [(sub, 0.42), (EXTRA.get(tid, ""), 0.92)] + [(v, 1) for v in kws] + [(name, 1.48)]
            ):
                for key in features(text):
                    profile[key] = max(profile.get(key, 0), weight)
            for term in grams(self.subjects[tid][1]):
                profile[term] = 0.84
            for key, w in profile.items():
                self.index[key].append((tid, w))
        for jid, r in self.cat.items():
            r.setdefault("langs", [0, 0])
            r.setdefault("aliases", [])
            r["topics"] = list(r["topics"]) + [
                pair
                for pair in r.get("otherTopics", [])
                if pair[0] not in {k for k, n in r["topics"]}
            ]
            r["subject"] = next((k for k, n in r["topics"] if k in self.subjects), None)
            for i, (tid, n) in enumerate(r["topics"]):
                if tid in self.topics:
                    self.facets[tid].add(jid)
                    self.publications[jid, tid] = n
                    share = min(1, math.sqrt(n / max(r.get("works", 1) * 0.27, 1)))
                    self.members[tid].append((jid, (0.4 + 0.6 * share) / (1 + 0.058 * i)))
            title = features(r["name"] + " " + r.get("keywords", ""))
            title.update(grams(" ".join([r["name"], r.get("keywords", "")] + r["aliases"])))
            aux = set()
            for cat in r["jcr"]:
                aux.update(features(cat[0]))
            for k in title | aux:
                self.names[k].append((jid, 1 if k in title else 0.24))
            self.df.update(title | aux)
            r["lookup"] = (
                " ".join(
                    [
                        r["name"],
                        *r["aliases"],
                        *r["ids"],
                        "".join(r["ids"]).replace("-", ""),
                        r["major"],
                        r["pub"],
                        r.get("keywords", ""),
                    ]
                    + [c[0] for c in r["jcr"] + r["small"]]
                )
            ).lower()
        # Two declared OpenAlex subfields have no child topics in this release.
        for sid, tids in {
            "S1502": ["T10059", "T12264"],
            "S3614": ["T10522", "T12422", "T14510"],
        }.items():
            for tid in tids:
                self.facets[sid].update(self.facets[tid])
        for prefix in "TSFD":
            for key, record in self.subjects.items():
                if key[0] == prefix:
                    record.append(len(self.facets[key]))
                    if record[2]:
                        self.facets[record[2]].update(self.facets[key])
        # Sparse subjects may link to neighboring topics without inventing publication counts.
        if self.semantic:
            import numpy as np

            empty = [i for i, key in enumerate(self.semantic.tids) if not self.facets[key]]
            for idx, similarities in zip(empty, self.semantic.vec[empty] @ self.semantic.vec.T):
                key = self.semantic.tids[idx]
                near = [
                    self.semantic.tids[j]
                    for j in np.argsort(-similarities)
                    if similarities[j] >= 0.35 and self.facets[self.semantic.tids[j]]
                ][:4]
                self.subjects[key].append(near)
        # Join the local category translations at run time, keeping licensed data private.
        category_labels = {}
        for record in self.ranks.get("cas", []):
            for heading, *_ in record["small"]:
                split = re.search("[一-龥]", heading)
                if split:
                    category_labels[heading[: split.start()].strip()] = heading[
                        split.start() :
                    ].strip()
        self.meta = dict(
            categoryLabels=category_labels,
            zhNames=sum(bool(han(r["name"] + "".join(r["aliases"]))) for r in self.cat.values()),
            zhCount=sum(r["langs"][1] >= 3 for r in self.cat.values()),
            enCount=sum(r["langs"][0] >= 3 for r in self.cat.values()),
            linked=sum(bool(self.facets[k]) for k in self.topics),
            fieldCount=sum(k.startswith("F") for k in self.subjects),
            subCount=sum(k.startswith("S") for k in self.subjects),
            semantic=bool(self.semantic),
            decisions=sum(r.get("decision", {}).get("rate") is not None for r in self.cat.values()),
            total=len(self.cat),
            scie=sum(int(r["scie"]) for r in self.cat.values()),
            profiled=sum(bool(r["topics"]) for r in self.cat.values()),
            topicCount=len(self.topics),
            titleRows=len(sample()),
            titleSources=len(self.evidence.by_source),
            titleVectors=self.evidence.titles is not None,
            venueVectors=self.evidence.names is not None,
            papers=sum(map(len, self.papers.values())),
            samples=len(self.papers),
            custom=len(self.local),
            updates=len(self.updates),
            skipped=skipped,
            stamp=STAMP,
            majors=sorted({r["major"] for r in self.cat.values() if r["major"]}),
            cats=sorted({c[0] for r in self.cat.values() for c in r["jcr"]}),
            years={k: self.ranks.get(k) for k in ["casYear", "jcrYear", "date", "revision"]},
            counts={k: len(self.ranks.get(k, [])) for k in ["cas", "jcr"]},
        )

    def expand(self, text):
        return " ".join(en for cn, en in self.glossary.items() if cn in text) if han(text) else ""

    def query(self, doc):
        title = doc.get("title", "")[:1500]
        abstract = doc.get("abstract", "")[:14000]
        keywords = doc.get("keywords", "")[:1600]
        text = title + "\n" + abstract + "\n" + keywords
        kind = infer(text, doc.get("kind"))
        checks = indicators(text, kind, doc.get("override", {}))
        weights = Counter()
        chinese = len(han(text))
        raw = Counter(tokens(text + " " + self.expand(text)))
        raw.update(grams(text))
        if (len(raw) < 2 and not (chinese >= 2 and self.expand(text))) or re.fullmatch(
            r"[这是一篇中文英的论文章研究方法摘要题名\s]+", text
        ):
            raise ValueError("请补充中文或英文题名、摘要或具体的研究关键词")
        for value, mul in [(title, 2.15), (abstract, 1), (keywords, 2.25)]:
            for bit in re.split(r"[,;.，；\n]", value):
                for k in features(bit) | features(self.expand(bit)) | grams(bit):
                    if k in self.index or k in self.names:
                        weights[k] = max(weights[k], mul)
        if not weights and not self.semantic:
            raise ValueError("题名中缺少可匹配的科研词项，请补充摘要与关键词")
        for k in weights:
            idf = math.log((len(self.topics) + 1) / (1 + len(self.index.get(k, ()))))
            weights[k] *= (0.58 + min(7.2, idf) / 7) * (
                0.88 + min(3, raw[k]) * 0.12 if " " not in k else 0.74
            )
        weights = {k: weights[k] for k in topterms(weights)[:60]}
        hits = Counter()
        evidence = defaultdict(set)
        for k, v in weights.items():
            for tid, m in self.index.get(k, ()):
                hits[tid] += v * m
                evidence[tid].update(k.split())
        # Composite contexts keep a shared method from overwhelming its application.
        descriptors = set(raw)
        groups = [
            (
                {
                    "mri",
                    "ctscan",
                    "radiology",
                    "medical",
                    "radiomics",
                    "tumor",
                    "cancer",
                    "xray",
                    "lesion",
                },
                {"segmentation", "classification", "convolutional", "neural", "learning", "unet"},
                ("T10052", "T12422", "T10522"),
            ),
            (
                {"rice", "crop", "maize", "yield", "wheat", "soybean", "agriculture", "plant"},
                {"multispectral", "satellite", "sensing", "hyperspectral", "uav", "landsat"},
                ("T10111", "T11312"),
            ),
            (
                {"soybean", "food", "flavor", "sensory", "ferment", "isoflavone", "protein"},
                {"ferment", "probiotic", "starter", "lactic", "lactobacillus"},
                ("T10141", "T10140", "T10750", "T12489"),
            ),
            (
                {
                    "soil",
                    "agriculture",
                    "grain",
                    "paddy",
                    "rice",
                    "maize",
                    "rhizosphere",
                    "microbe",
                },
                {"biochar", "fertilizer", "amendment", "tillage"},
                ("T10004", "T12294", "T12792", "T12310"),
            ),
        ]
        for a, b, related in groups:
            if descriptors & a and descriptors & b and len(descriptors & (a | b)) >= 3:
                peak = max(hits.values(), default=0)
                for i, tid in enumerate(related):
                    if tid in hits:
                        hits[tid] += peak * (0.55 if i == 0 else 0.28)
                        evidence[tid].update(descriptors & (a | b))
        rel = {}
        if hits:
            best = max(hits.values())
            for tid in topterms(hits)[:44]:
                strength = (
                    (hits[tid] / best) ** 1.12
                    * min(1, 0.41 + 0.20 * len(evidence[tid]))
                    * min(1, best / 6)
                )
                if strength >= 0.105:
                    rel[tid] = strength
        vector = None
        semantic_scores = {}
        if self.semantic and doc.get("semantic", True):
            vector = self.semantic.embed(title, abstract, keywords)
            semantic_scores = self.semantic.closest_topics(vector)
        if not weights and not semantic_scores:
            raise ValueError("没有识别到相关学科，请核对稿件内容并补全关键词")
        if semantic_scores:
            top = max(semantic_scores.values())
            share = min(0.54, max(0.12, 1.55 * (top - 0.25)))
            if chinese:
                share = max(0.62, share) if len(tokens(text)) < 10 else 0.56
            normal = {
                k: max(0, (v - 0.27) / max(0.16, top - 0.27)) ** 2
                for k, v in semantic_scores.items()
            }
            combined = {
                t: (1 - share) * rel.get(t, 0) + share * normal.get(t, 0)
                for t in rel.keys() | normal.keys()
            }
            rel = {k: combined[k] for k in topterms(combined)[:42] if combined[k] > 0.115}
        return dict(
            semantic=bool(semantic_scores),
            kind=kind,
            signals=checks,
            words=len(re.findall(r"\b[a-zA-Z]{2,}\b", abstract)),
            chars=len(han(abstract)),
            terms=[w for w in weights if " " not in w][:10],
            raw=len(raw),
            anchors=set(t for t in topterms(raw)[:90] if len(t) > 2 or han(t))
            | set(tokens(title + " " + keywords)),
            vector=vector,
            weights=weights,
            rel=rel,
            evidence=evidence,
            topics=[[k, self.topics[k][0], self.topics[k][1]] for k in list(rel)[:4]],
        )

    def rank(self, doc, personal):
        q = self.query(doc)
        rel, weights = q["rel"], q["weights"]
        venues, articles = self.evidence.search(q["vector"], doc, q["anchors"])
        matched = defaultdict(list)
        direct = Counter()
        words = defaultdict(set)
        for tid, relevance in rel.items():
            for jid, share in self.members[tid]:
                matched[jid].append((share * relevance, tid))
        for k, val in weights.items():
            for jid, w in self.names.get(k, ()):
                direct[jid] += val * w * (1 + min(1, 30 / max(1, self.df[k])) * 0.35)
                words[jid].update(k.split())
        reviews = q["kind"] in ("review", "meta")
        raw = {}
        for jid in sorted(set(matched) | set(direct) | set(articles)):
            r = self.cat[jid]
            if not reviews and (
                r["review"]
                or re.search(
                    r"(?i)\b(?:annual review|reviews in|reviews of|nature reviews)\b", r["name"]
                )
            ):
                continue
            entries = sorted(matched.get(jid, []), reverse=True)[:5]
            terms = words.get(jid, set()).copy()
            for _, tid in entries:
                terms.update(q["evidence"][tid])
            if (
                len(terms) < 2
                and direct[jid] < 2.6
                and jid not in articles
                and not (entries and venues.get(jid, 0) >= 0.42)
                and not (q["semantic"] and entries and entries[0][0] > 0.265)
            ):
                continue
            affinity = sum(pair[0] * w for pair, w in zip(entries, [1, 0.49, 0.32, 0.18, 0.12]))
            name = min(0.44, direct[jid] * 0.061)
            if (
                r["name"].lower().strip() in weights
                and self.df.get(r["name"].lower().strip(), 0) < 20
            ):
                name += 0.25
            support = (
                0.80 + 0.20 * min(1, math.log1p(r.get("works", 0)) / math.log(15001))
                if entries
                else 1
            )
            score = affinity * support + name * 0.82 + min(0.30, 0.033 * len(terms))
            # Reduce influence of supplemental sources with no recent publication evidence.
            if r.get("added") and not r["volume"] and sum(r["langs"]) < 3:
                score *= 0.59
            if reviews and r["review"]:
                score *= 1.07
            publication = max(
                (rel[tid] * math.log1p(self.publications[jid, tid]) / 8 for _, tid in entries),
                default=0,
            )
            # A single title can support a topic but cannot establish a journal's scope on its own.
            support_rows = articles.get(jid, [])
            if q["vector"] is not None:
                score = combine(
                    score, venues.get(jid, 0), support_rows, publication, sum(r["langs"])
                )
            elif support_rows:
                score += 0.34 * support_rows[0]["strength"]
            if score > 0.22 and (entries or name or len(support_rows) >= 2):
                raw[jid] = (score, entries, terms)
        peak = max([v[0] for v in raw.values()] + [1.14])
        info = {
            k: q[k] for k in ("kind", "signals", "words", "chars", "terms", "topics", "semantic")
        }
        info["weak"] = len(q["terms"]) < 4 or not q["topics"] or q["words"] + q["chars"] / 2 < 35
        candidates = {}
        citations = doc.get("references") or {}
        if not isinstance(citations, dict) or len(citations) > 500:
            raise ValueError("请检查输入格式")
        for jid, (v, entries, terms) in raw.items():
            precision = 90 * (v / peak) ** 0.75 + min(7, len(terms) * 0.72)
            score = min(98, round(precision))
            if score < 36:
                continue
            topics = [tid for _, tid in entries[:3]]
            delta = 0
            if doc.get("learn", True):
                topics_for_feedback = {t[0] for t in info["topics"][:3]} or {"other"}
                for tid in topics_for_feedback:
                    delta += personal.get("votes", {}).get(tid + "|" + jid, 0) * 4
                for record in personal.get("history", []):
                    if record["id"] == jid and record.get("topic") in topics_for_feedback:
                        delta += {"desk": -2, "accepted": 2, "revision": 1}.get(record["status"], 0)
                delta = min(6, max(-6, delta))
            times = citations.get(jid, 0)
            if type(times) is not int or not 0 <= times <= 500:
                times = 0
            candidates[jid] = dict(
                fit=score,
                precision=round(precision, 5),
                cited=times,
                citationBoost=min(5, times + 2) if times else 0,
                related=articles.get(jid, []),
                venueMatch=venues.get(jid, 0) >= 0.47,
                sampleCount=len(self.evidence.by_source.get(self.cat[jid].get("oid"), ())),
                boost=delta,
                evidence=topics,
                terms=sorted(terms, key=lambda w: (-weights.get(w, 0), w))[:9],
            )
        return info, candidates, weights

    def options(self, jid, item, info, weights, domain=""):
        r = self.cat[jid]
        cat = choose(r["jcr"], weights, domain)
        if not item:
            return dict(q=cat[1], category=cat[0], rank=cat[2])
        pct = cat_percent(cat)
        signals = sum(s["active"] for s in info["signals"])
        # This threshold is a planning heuristic, not a fitted acceptance model.
        cutoff = [0.32, 0.245, 0.16, 0.095, 0.055][signals]
        ambitious = (
            (pct is not None and pct <= cutoff)
            or (r["top"] and signals < 3)
            or (r["cas"] == 1 and signals < 2)
        )
        if item["fit"] < 48:
            tier = "check"
        elif not pct and not r["cas"]:
            tier = "unknown"
        elif ambitious:
            tier = "reach"
        elif (pct and pct >= cutoff + 0.31) or (r["cas"] in (3, 4) and (not pct or pct > 0.27)):
            tier = "backup"
        else:
            tier = "target"
        return dict(
            **item,
            q=cat[1],
            category=cat[0],
            rank=cat[2],
            tier=tier,
            priority=item["fit"] + item["boost"] + item.get("citationBoost", 0),
            threshold=round(100 * cutoff, 1),
        )

    def brief(self, jid, opt):
        r = self.cat[jid]
        obj = {
            k: r.get(k)
            for k in [
                "id",
                "name",
                "pub",
                "major",
                "wos",
                "scie",
                "oa",
                "apc",
                "review",
                "cas",
                "top",
                "jif",
                "jifYear",
                "jcrYear",
                "casYear",
                "userYear",
                "source",
                "decision",
                "aliases",
                "langs",
                "subject",
                "volume",
                "added",
            ]
        }
        return dict(
            **obj, **opt, qs=sorted(set(c[1] for c in r["jcr"] if c[1])), profile=bool(r["topics"])
        )

    def listing(self, mode, criteria, ranking, personal):
        info, candidates, weights = ranking
        pool = candidates if mode == "match" else personal["stars"] if mode == "stars" else self.cat
        items = []
        domain = criteria.get("domain", "")
        typ = criteria.get("index", "")
        term = criteria.get("search", "").strip().lower()
        minif = float(criteria.get("minif") or 0)
        budget = criteria.get("budget")
        if budget not in ("", None):
            budget = float(budget)
        if not 0 <= minif < float("inf") or (
            budget not in ("", None) and not 0 <= budget < float("inf")
        ):
            raise ValueError("筛选数值不能为负数或无穷大")
        subject = criteria.get("subject")
        language = criteria.get("language")
        related = set()
        if len(term) >= 2:
            for k, v in self.subjects.items():
                if term in (v[0].lower(), v[1]):
                    related.update(self.facets[k])
        for jid in pool:
            if jid not in self.cat:
                continue
            r = self.cat[jid]
            if (typ == "SCIE" and not r["scie"]) or (typ and typ != "SCIE" and typ not in r["wos"]):
                continue
            if subject and jid not in self.facets.get(subject, ()):
                continue
            if language and any(
                r["langs"][i] < 3
                for i, code in enumerate(("en", "zh"))
                if language in ("both", code)
            ):
                continue
            if term and jid not in related and term not in r["lookup"]:
                continue
            if criteria.get("major") and r["major"] != criteria["major"]:
                continue
            if domain and not any(cat[0] == domain for cat in r["jcr"]):
                continue
            if criteria.get("cas") and str(r["cas"]) != str(criteria["cas"]):
                continue
            if (
                criteria.get("oa")
                and ("yes" if r["oa"] else "no" if r["oa"] is False else "?") != criteria["oa"]
            ):
                continue
            if minif and (not r["jif"] or float(r["jif"].replace("<0.1", "0.05")) < minif):
                continue
            if budget not in ("", None) and (r["apc"] is None or r["apc"] > budget):
                continue
            if criteria.get("rateOnly") and r.get("decision", {}).get("rate") is None:
                continue
            if criteria.get("top") and not r["top"]:
                continue
            opt = self.options(jid, candidates.get(jid), info, weights, domain)
            if criteria.get("q") and str(opt["q"]) != str(criteria["q"]):
                continue
            items.append(self.brief(jid, opt))
        sort = criteria.get("sort") or ("fit" if mode == "match" else "name")

        def key(r):
            f = r.get("priority", 0)
            j = float((r["jif"] or "-1").replace("<0.1", "0.05"))
            if sort == "name":
                return (not bool(term and r["name"].lower() == term), r["name"].lower(), r["id"])
            if sort == "jif":
                return (-j, -f, r["name"], r["id"])
            if sort == "cas":
                return (r["cas"] or 5, -f, r["name"], r["id"])
            if sort == "cost":
                return (r["apc"] if r["apc"] is not None else 99999999, -f, r["name"], r["id"])
            if sort == "cited":
                return (-r.get("cited", 0), -f, r["id"])
            if sort == "evidence":
                proof = r.get("related", [])
                return (-bool(proof), -(proof[0]["strength"] if proof else 0), -f, r["id"])
            if sort == "target":
                return (r.get("tier") != "target", -f, r["name"], r["id"])
            return (-f, -r.get("fit", 0), -r.get("precision", 0), r["name"], r["id"])

        # Select by topical priority before alternative sorts. A high impact factor
        # or low price must not replace the shortlist with weak matches.
        if mode == "match":
            items.sort(
                key=lambda r: (-r["priority"], -r["fit"], -r["precision"], r["name"], r["id"])
            )
            items = items[:100]
            if criteria.get("relatedOnly"):
                items = [r for r in items if r.get("related")]
        counts = Counter(i.get("tier") for i in items if i.get("tier"))
        targets = [r for r in items if r.get("tier") == "target"][:8]
        focus = targets if targets else [r for r in items if r.get("fit", 0) >= 48][:8]

        def common(k, src):
            ctr = Counter(r[k] for r in src if r[k])
            return ctr.most_common(1)[0][0] if ctr else None

        summary = dict(
            cas=common("cas", focus),
            q=common("q", focus),
            target=bool(targets),
            major=common("major", items[:12]),
            category=common("category", items[:12]),
            n=len(focus),
            total=len(items),
            withEvidence=sum(bool(r.get("related")) for r in items),
        )
        if criteria.get("tier"):
            items = [i for i in items if i.get("tier") == criteria["tier"]]
        items.sort(key=key)
        page = max(0, int(criteria.get("page", 0)))
        size = min(100, max(1, int(criteria.get("size", 12))))
        return dict(
            info=info,
            summary=summary,
            counts=counts,
            total=len(items),
            rows=items[page * size : (page + 1) * size],
        )

    def detail(self, jid, ranking, personal, domain=""):
        info, candidates, weights = ranking
        r = self.cat[jid]
        opt = self.options(jid, candidates.get(jid), info, weights, domain)
        data = {k: v for k, v in r.items() if k not in ("lookup", "topics")}
        data.update(self.brief(jid, opt))
        data["profileTopics"] = [
            [
                self.topics[tid][0],
                n,
                tid in opt.get("evidence", []),
                tid,
                [tid, n] in r.get("otherTopics", []),
            ]
            for tid, n in r["topics"]
            if tid in self.topics
        ]
        data["profileTopics"].sort(key=lambda pair: not pair[2])
        oid = r.get("oid")
        fresh = self.updates.get(oid, {}).get("papers", [])
        cached = (sample()[i][1:] for i in self.evidence.by_source.get(oid, ()))
        articles = {}
        for paper in [*fresh, *cached, *self.papers.get(oid, [])]:
            articles.setdefault(paper[2].lower(), paper)
        papers = list(articles.values())

        def strength(p):
            return sum(weights.get(t, 0) for t in features(p[0]))

        excluded = {p["doi"].lower() for p in opt.get("related", [])}
        data["papers"] = [
            p
            for p in sorted(papers, key=lambda p: (-p[1], -strength(p), p[2]))
            if p[2].lower() not in excluded
        ][:4]
        data["sample"] = len(papers)
        data["personal"] = stats(personal["history"], jid)
        return data
