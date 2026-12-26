"""Import only the beginning of a manuscript. Raw documents are not persisted."""

import io
import re
from zipfile import ZipFile

from catalog import zip_check


def parse(raw, ext):
    if ext == "docx":
        from defusedxml import ElementTree as ET

        zip_check(raw)
        with ZipFile(io.BytesIO(raw)) as f:
            root = ET.fromstring(f.read("word/document.xml"))
        w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        paras = ["".join(t.text or "" for t in p.iter(w + "t")) for p in root.iter(w + "p")]
        text = "\n".join(paras[:400])
    elif ext == "pdf":
        from pypdf import PdfReader

        pdf = PdfReader(io.BytesIO(raw))
        if pdf.is_encrypted and not pdf.decrypt(""):
            raise ValueError("PDF 已加密，请粘贴摘要")
        text = "\n".join((p.extract_text() or "")[:18000] for p in pdf.pages[:4])
    elif ext in ("md", "txt"):
        for fmt in ("utf-8-sig", "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "gb18030"):
            try:
                text = raw.decode(fmt)
                break
            except UnicodeError:
                text = ""
    else:
        raise ValueError("请使用 PDF、DOCX、TXT 或 Markdown 文件")
    return split(text)


def split(text):
    text = re.sub(r"([a-z])-\s*\n\s*([a-z])", r"\1\2", text[:65000].replace("\r", "\n"))
    lines = [
        re.sub(r"[\t ]+", " ", re.sub(r"^\s*(?:#{1,6}\s*)?", "", s).strip(" *"))
        for s in text.splitlines()
    ]
    lines = [
        s
        for s in lines
        if s
        and not re.match(
            r"(?i)^(?:original (?:research|article)|research (?:paper|article)|manuscript|review article|short communication|article|title page|running title|doi[:. ]|https?://|author[s ]*:|graphical abstract)\b",
            s,
        )
    ]
    text = "\n".join(lines)
    if len(re.findall(r"[a-zA-Z]{3,}", text)) < 5 and len(re.findall("[一-龥]", text)) < 8:
        raise ValueError("未提取到足够的文字，扫描件请先识别文字，或粘贴摘要")
    # Only marked labels may start in the middle of a sentence or paragraph.
    # Ordinary prose about keywords or an introduction stays in the abstract.
    text = re.sub(
        r"(?i)(?<=[。！？.!?；;])[ \t]*(?=(?:[【［\[]?(?:关 *键 *[词字]|關 *鍵 *[詞字]|摘 *要)"
        r"[】］\]]?|key[ ]*words?|abstract)[ \t]*[:：]|【(?:摘 *要|关 *键 *词|關鍵詞)】)",
        "\n", text,
    )
    text = re.sub(r"(?i)[ \t]+(?=(?:key[ ]*words?|关 *键 *[词字]|關 *鍵 *[詞字])[:：])", "\n", text)
    stop = re.search(
        r"(?im)^(?:[一1][.、 ]*)?(?:introduction|materials and methods|abbreviations|highlights|"
        r"graphical abstract|references|引言|绪论|緒論|前言|參考文獻|参考文献|材料与方法|材料與方法|研究方法)"
        r"(?:[ .:：]*$|[:：][ \t]*)", text,
    )
    if stop:
        text = text[:stop.start()]
    label = re.compile(
        r"(?im)^(?:[【［\[]?[ ]*)(?:(?P<abstract>a *b *s *t *r *a *c *t\b|summary\b|摘 *要)"
        r"|(?P<keywords>key *words?\b|关 *键 *[词字]|關 *鍵 *[詞字]))"
        r"(?:[】］\]][ ]*[:：]?|[ ]*[:：*–—.-]+|[ ]+|$)[ *]*"
    )
    headings = list(label.finditer(text))
    heading = next((h for h in headings if h["abstract"]), None)
    before = text[: heading.start()] if heading else text
    title = ""
    prefix = [
        s
        for s in before.splitlines()[:12]
        if (len(s) > 10 or len(re.findall("[一-龥]", s)) >= 4)
        and "@" not in s
        and not re.search(
            r"(?i)\b(?:university|corresponding author|affiliations?|received|publisher|department of|institute of)\b",
            s,
        )
    ]
    if prefix and len(prefix[0]) < 420:
        title = re.sub(r"(?i)^(?:title|题名|标题|題名|標題)\s*[:：.]\s*", "", prefix[0])
        for more in prefix[1:3]:
            if len(title) > 170 or len(title) + len(more) > 340 or re.search(r"[,0-9*†@]", more):
                break
            if more[0].islower() or title.endswith(
                (":", " of", " and", " in", " for", " by", " on", " the", " with", " from")
            ):
                title += " " + more
            else:
                break
    bodies, terms = [], []
    if not heading:
        first = text[:headings[0].start()] if headings else text
        bodies.append(first.replace(prefix[0], "", 1) if title else first)
    for i, h in enumerate(headings):
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        part = text[h.end():end].strip()
        if not part:
            continue
        if h["keywords"]:
            terms.append(part.splitlines()[0].strip(" *")[:500])
        elif len(bodies) < 2:
            part = re.split(r"(?im)^(?:title|题名|标题|題名|標題) *[:：]", part, maxsplit=1)[0]
            bodies.append(" ".join(part.split()))
    # Reserve space for both sides of a parallel abstract.
    chunks = list(dict.fromkeys(" ".join(b.split()) for b in bodies if b.strip()))
    if len(chunks) == 2 and sum(map(len, chunks)) > 4999:
        left = min(len(chunks[0]), 4999 - min(2500, len(chunks[1])))
        chunks[0] = chunks[0][:left]
    abstract = " ".join(chunks)[:5000]
    keywords = "; ".join(dict.fromkeys(terms))[:1600]
    return dict(
        title=title,
        abstract=abstract,
        keywords=keywords,
        notice="已提取题名、摘要等信息，请核对后匹配"
        if heading
        else "未定位到 Abstract 标记，已截取开头，请手动核对",
    )


def infer(text, chosen):
    if chosen in ["article", "review", "meta", "method", "case", "short", "qualitative", "theory"]:
        return chosen
    for label, regex in [
        ("meta", r"meta.analysis|systematic review|系统综述|荟萃分析|系统评价|Meta分析"),
        (
            "review",
            r"综述|研究进展|\b(?:we review|this review|a review|narrative review|scoping review)\b",
        ),
        ("case", r"\bcase report\b|病例报告"),
        (
            "qualitative",
            r"质性|扎根理论|访谈|民族志|文本细读|话语分析|史料|档案|判例|法学|小说|叙事|文学批评|\b(?:ethnograph\w*|qualitative|interviews?|close reading|discourse analysis|grounded theory|archives?|archival|case law|literary|novels?|doctrinal|judicial)\b",
        ),
        (
            "theory",
            r"定理|证明了|理论推导|哲学|theorem|we prove|mathematical proof|philosophical|axiomatic",
        ),
        ("method", r"新方法|新算法|\b(?:new method for|we developed a method|novel protocol)\b"),
    ]:
        if re.search(regex, text, re.I):
            return label
    return "article"


def indicators(text, kind, override):
    if kind in ("review", "meta"):
        pairs = [
            ("检索策略", r"databases?|web of science|pubmed|scopus|systematic search|embase"),
            (
                "纳入范围",
                r"\d+\s+(?:independent |eligible )?(?:trials|studies|articles|publications|papers|comparisons)|inclusion criteria",
            ),
            ("偏倚或异质性", r"bias|heterogeneity|i²|random.effects|risk of bias|sensitivity analys"),
            (
                "独立核验",
                r"independent(?:ly)? (?:screen|review|assess|extract)|two reviewers|preregistered|prospero|external validation",
            ),
        ]
    else:
        pairs = [
            (
                "对照或基准比较",
                r"\b(?:controls?|untreated|placebo|randomi[zs]ed|compar(?:ed|ison) (?:to|with)|benchmark|baseline|reference standard|versus)\b",
            ),
            (
                "定量结果及不确定性",
                r"\d\s*(?:%|±)|confidence interval|p\s*[<=>]\s*0|standard (?:error|deviation)|\d+\.\d+\s*(?:mg|kg|g|mmol|fold|t\b)|auc\s*[=:]?\s*0",
            ),
            (
                "多场景或跨期重复",
                r"multi[- ]?(?:site|cent(?:er|re)|year|cohort|location)|(?:\d+|two|three|four|five|six|eight|ten)\s*[- ]?(?:field )?(?:years?|sites?|seasons?|locations?|cohorts?)\b|across (?:multiple|several|different|\d+) (?:countries|datasets|sites|regions|locations)",
            ),
            (
                "外部或独立验证",
                r"(?:external|independent|prospective|held.out|hold.out)(?:ly)? (?:validat|test|cohort|replicat|dataset)|validated (?:in|on|using) (?:a |an )?(?:separate|independent|external)",
            ),
        ]
    if kind == "qualitative":
        pairs = [
            (
                "研究材料",
                r"访谈|田野|案例|语料|档案|文献|判决|判例|文本|小说|文书|史料|interviews?|cases?|archives?|archival|texts?|corpus|novels?|documents?|rulings?|judgments?|sources?",
            ),
            (
                "分析路径",
                r"编码|分析|考察|比较|诠释|解释|法理|细读|民族志|阐释|coding|analys\w+|compar\w+|close reading|hermeneutic|interpret\w+|ethnograph\w+",
            ),
            (
                "多视角或对照",
                r"比较|对比|差异|多元|跨国|跨时期|相较|区分|contrast|compar\w+|differ\w+|across|several|perspectives?|diverge|multiple",
            ),
            (
                "反思与边界",
                r"反例|局限|反思|三角互证|适用范围|例外|limitations?|counterexample|triangulat\w+|reflexiv\w+|exceptions?|alternative reading",
            ),
        ]
    elif kind == "theory":
        pairs = [
            (
                "前提与定义",
                r"假设|前提|条件|定义|命题|assum\w+|premis\w+|defin\w+|conditions?|axioms?|proposition",
            ),
            (
                "论证或证明",
                r"证明|论证|推导|构造|prove|proof|argument|derive|demonstrat\w+|construction",
            ),
            (
                "与既有工作对照",
                r"推广|改进|扩展|对比|比较|已有|generaliz\w+|improv\w+|extend|compar\w+|previous|existing",
            ),
            (
                "边界或反例",
                r"边界|反例|极限|特例|局限|最优|sharp|counterexample|special case|bounded|limitation|optimal",
            ),
        ]
    else:
        zh = (
            [
                "数据库|检索|文献库",
                "纳入|入选|入组",
                "异质性|偏倚|敏感性分析",
                "独立筛选|双人|独立提取|预注册",
            ]
            if kind in ("review", "meta")
            else [
                "对照|基准|基线|随机|比较|相比",
                "置信区间|标准误|标准差|不确定性|显著性",
                "多地区|多中心|多年|多地点|跨年度|跨地区|多队列|多个数据集|跨国",
                "外部验证|独立验证|独立测试|独立队列|留出集|外部测试",
            ]
        )
        pairs = [(label, pattern + "|" + extra) for (label, pattern), extra in zip(pairs, zh)]
    result = []
    for i, (label, pattern) in enumerate(pairs):
        m = re.search(pattern, text, re.I)
        val = override.get(str(i))
        result.append(
            dict(label=label, quote=m[0] if m else "", active=val if type(val) is bool else bool(m))
        )
    return result
