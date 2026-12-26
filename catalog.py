"""Offline journal data. Ranks and all personal records live outside the source tree."""

import csv
import datetime as dt
import gzip
import io
import json
import os
import re
import ssl
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = (
    Path.home() / "Library/Application Support"
    if sys.platform == "darwin"
    else Path(os.getenv("LOCALAPPDATA") or os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
)
HOME = Path(os.environ.get("JOURNALPILOT_HOME", BASE / "JournalPilot"))
MIRROR = "https://github.com/hitfyd/ShowJCR"
API = "https://api.github.com/repos/hitfyd/ShowJCR/git/trees/HEAD?recursive=1"
FOLDER = "中科院分区表及JCR原始数据文件"
ISSN = re.compile(r"(?<!\d)(\d{4})-?(\d{3}[\dX])(?!\d)", re.I)
STAMP = "2026-12-25"


def read(path, default=None):
    if not path.is_file():
        return default
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def save(path, obj, backup=False):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        data = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
        f.write(gzip.compress(data, compresslevel=4, mtime=0) if path.suffix == ".gz" else data)
    try:
        if backup and path.exists():
            old = path.with_suffix(".previous.gz")
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as b:
                b.write(path.read_bytes())
            os.replace(b.name, old)
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def ids(*values):
    return list(
        dict.fromkeys(a + "-" + b.upper() for v in values for a, b in ISSN.findall(str(v or "")))
    )


def valid_id(code):
    return (
        bool(re.fullmatch(r"\d{4}-\d{3}[0-9X]", code))
        and sum((10 if c == "X" else int(c)) * (8 - i) for i, c in enumerate(code.replace("-", ""))) % 11
        == 0
    )


def fetch(url, limit=16000000):
    try:
        import certifi

        context = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        context = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": "JournalPilot/2.0 (local journal finder)"})
    with urllib.request.urlopen(req, timeout=28, context=context) as response:
        result = response.read(limit + 1)
    if len(result) > limit:
        raise ValueError("下载超过大小限制")
    return result


def rank_pair(s):
    m = re.fullmatch(r"(\d+)\s*/\s*(\d+)", str(s).strip())
    return m.group(0) if m and 0 < int(m[1]) <= int(m[2]) else ""


def cas_pair(s):
    m = re.match(r"^([1-4])(?:区|\s|$)", (s or "").strip())
    if not m:
        return None, ""
    rank = re.search(r"\[(\d+/\d+)\]", s)
    return int(m[1]), rank_pair(rank[1]) if rank else ""


def parse_ranks(kind, raw, year):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    rows = []
    for r in reader:
        if not r.get("Journal"):
            continue
        rec = {"name": r["Journal"].strip(), "wos": (r.get("Web of Science") or "").strip()}
        if kind == "jcr":
            rec["ids"] = ids(r["ISSN"], r["EISSN"])
            key = f"IF({year})"
            if key not in r or "Category_1" not in r:
                raise ValueError("JCR 表头已变化，未替换本地数据")
            cats = []
            for k in range(1, 7):
                cat = r.get(f"Category_{k}")
                if not cat:
                    continue
                q = r.get(f"IF Quartile({year})_{k}", "")
                rank = rank_pair(r.get(f"IF Rank({year})_{k}"))
                cats.append([cat.strip(), int(q[1]) if q in ("Q1", "Q2", "Q3", "Q4") else None, rank])
            rec.update(jcr=cats, jif=r[key] if re.fullmatch(r"<?\d+(\.\d+)?", r[key] or "") else "")
        else:
            rec["ids"] = ids(r["ISSN/EISSN"])
            zone, rank = cas_pair(r["大类分区"])
            small = [
                [r[f"小类{i}"].strip(), *cas_pair(r[f"小类{i}分区"])]
                for i in range(1, 7)
                if r.get(f"小类{i}")
            ]
            rec.update(
                cas=zone,
                major=r["大类"].strip(),
                cr=rank,
                small=small,
                top=r["Top"] == "是",
                review=r["Review"] == "是",
                remark=r["标注"],
                casoa=r["Open Access"] == "是",
            )
        if rec["ids"]:
            rows.append(rec)
    if len(rows) < 15000 or sum(bool(r.get(kind)) for r in rows) < 13000:
        raise ValueError("分区文件不完整，已保留原数据")
    return rows


def download_ranks(previous=None):
    tree = json.loads(fetch(API, 3000000))
    paths = [e["path"] for e in tree["tree"] if e["path"].startswith(FOLDER + "/")]
    block = {"date": str(dt.date.today()), "revision": tree["sha"]}
    for kind, prefix in [("jcr", "JCR"), ("cas", "FQBJCR")]:
        versions = [
            (int(m[1]), path)
            for path in paths
            if (m := re.fullmatch(prefix + r"(20\d\d)-UTF8.csv", path.split("/")[-1]))
        ]
        year, path = max(versions)
        if year < max(2025, (previous or {}).get(kind + "Year", 0)):
            raise ValueError("数据版本低于本地版本，已取消更新")
        url = (
            "https://raw.githubusercontent.com/hitfyd/ShowJCR/"
            + tree["sha"]
            + "/"
            + urllib.parse.quote(path)
        )
        block[kind] = parse_ranks(kind, fetch(url), year)
        block[kind + "Year"] = year
        block[kind + "Url"] = url
    return block


def zip_check(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if len(archive.infolist()) > 4500 or sum(i.file_size for i in archive.infolist()) > 100_000_000:
            raise ValueError("文档解压后过大，请改用纯文本或 CSV")


def parse_import(raw, ext, existing):
    if ext == "xlsx":
        import openpyxl

        zip_check(raw)
        book = openpyxl.load_workbook(io.BytesIO(raw), data_only=True, read_only=True, keep_links=False)
        rows = book.worksheets[0].iter_rows(values_only=True, max_col=32)
    elif ext == "csv":
        try:
            txt = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            txt = raw.decode("gb18030")
        rows = csv.reader(io.StringIO(txt))
    else:
        raise ValueError("请使用 CSV 或 XLSX")
    cols = [str(c or "").strip() for c in next(rows, [])]
    labels = {
        "issn": "ISSN",
        "year": "年份",
        "journal": "期刊名",
        "journal title": "期刊名",
        "index": "收录",
        "cas field": "中科院大类",
        "cas tier": "中科院分区",
        "jcr category": "JCR学科",
        "jcr quartile": "JCR分区",
        "jif": "影响因子",
        "oa": "OA",
        "top": "Top",
        "apc_usd": "APC_USD",
        "review": "综述刊",
        "keywords": "主题词",
        "acceptance %": "期刊录用率%",
        "median decision days": "首决定中位天数",
        "source": "来源",
    }
    cols = [labels.get(c.split(" / ")[-1].casefold(), c) for c in cols]
    if "ISSN" not in cols or "年份" not in cols:
        raise ValueError("请用模板表头，至少需要 ISSN 和年份")
    changes, used = [], set()
    for line, values in enumerate(rows, 2):
        if line > 50001:
            raise ValueError("每次最多导入 50,000 行")
        r = {c: str(v).strip() for c, v in zip(cols, values) if c and v is not None and str(v).strip()}
        if not r:
            continue

        def check(test, msg):
            if not test:
                raise ValueError(f"第 {line} 行 · {msg}")

        iss = ids(r.get("ISSN"))
        check(len(iss) == 1 and valid_id(iss[0]), "ISSN 格式或校验位错误")
        code = iss[0]
        key = existing.get(code, code)
        check(key not in used, "同一期刊重复，请合并到一行")
        used.add(key)
        check(re.fullmatch("20[0-9]{2}", r.get("年份", "")), "年份须为四位数")
        if "收录" in r:
            r["收录"] = r["收录"].upper()
        check(code in existing or "期刊名" in r, "新刊需填写期刊名")
        check(all(len(s) <= 1300 for s in r.values()), "字段过长")
        row = {"ids": [code], "userYear": int(r["年份"]), "source": r.get("来源", "本地导入")}
        for col, field in [
            ("期刊名", "name"),
            ("收录", "wos"),
            ("中科院大类", "major"),
            ("主题词", "keywords"),
        ]:
            if col in r:
                row[field] = r[col]
        if "中科院分区" in r:
            val = r["中科院分区"].removesuffix("区")
            check(val in ["1", "2", "3", "4"], "中科院分区请填 1 到 4")
            row.update(cas=int(val), cr="")
        if "JCR分区" in r:
            qs = re.split("[;；]", r["JCR分区"].upper())
            cats = re.split("[;；]", r.get("JCR学科", "本地指定学科"))
            check(
                len(qs) == len(cats) and all(re.fullmatch("Q[1-4]", q.strip()) for q in qs),
                "JCR 分区与学科请逐项配对，多个用分号分隔",
            )
            row["jcr"] = [[c.strip(), int(q.strip()[1]), ""] for c, q in zip(cats, qs)]
        for col, field in [("影响因子", "jif"), ("APC_USD", "apc")]:
            if col in r:
                check(re.fullmatch(r"\d{1,7}(\.\d{1,4})?", r[col]), col + " 请填非负数")
                row[field] = r[col] if field == "jif" else float(r[col])
        for col, field in [("OA", "oa"), ("Top", "top"), ("综述刊", "review")]:
            if col in r:
                r[col] = {"yes": "是", "no": "否", "true": "是", "false": "否"}.get(
                    r[col].casefold(), r[col]
                )
                check(r[col] in ["是", "否"], col + " 请填是或否")
                row[field] = r[col] == "是"
        if "期刊录用率%" in r or "首决定中位天数" in r:
            check("来源" in r, "请填写录用率和决定时间的来源")
            rate = r.get("期刊录用率%", "").removesuffix("%")
            days = r.get("首决定中位天数", "")
            check(
                not rate or (re.fullmatch(r"\d{1,3}(\.\d+)?", rate) and 0 <= float(rate) <= 100),
                "录用率请填 0 至 100 的百分数",
            )
            check(
                not days or (re.fullmatch(r"\d{1,4}(\.\d+)?", days) and float(days) >= 0),
                "首次决定中位天数格式有误",
            )
            row["decision"] = {
                "rate": float(rate) if rate else None,
                "days": float(days) if days else None,
                "url": r["来源"],
                "seen": r["年份"],
                "custom": True,
            }
        check(len(row) > 3, "没有可导入的数据列")
        changes.append(row)
    if not changes:
        raise ValueError("没有可导入的期刊")
    return changes


def pack_source(r):
    code = r["id"].split("/")[-1]
    return dict(
        oid=code,
        ids=ids(r.get("issn_l"), *(r.get("issn") or [])),
        name=r["display_name"],
        pub=r.get("host_organization_name") or "",
        url=r.get("homepage_url") or "",
        oa=r.get("is_oa"),
        apc=r.get("apc_usd"),
        doaj=r.get("is_in_doaj"),
        volume=next((z["works_count"] for z in r.get("counts_by_year", []) if z["year"] == 2025), None),
        works=r.get("works_count", 0),
        topics=[[t["id"].split("/")[-1], t["count"]] for t in r.get("topics", [])],
    )


def paper_rows(rows):
    return [
        [re.sub("<[^>]*>", "", r["title"]), r["publication_year"], r["doi"]]
        for r in rows
        if r.get("title") and (r.get("doi") or "").startswith("https://doi.org/10.")
    ]


def refresh_profile(oid, prior):
    if not re.fullmatch(r"S\d+", oid):
        raise ValueError("此刊暂缺 OpenAlex 标识")
    src = pack_source(json.loads(fetch("https://api.openalex.org/sources/" + oid)))
    if not set(src["ids"]).intersection(prior["ids"]):
        raise ValueError("ISSN 发生变化，已取消更新")
    params = {
        "per_page": 100,
        "filter": f"primary_location.source.id:{oid},type:article|review,has_doi:true,is_retracted:false,language:en|zh,to_publication_date:{dt.date.today()}",
        "select": "title,doi,publication_year",
        "sort": "publication_date:desc",
    }
    papers = paper_rows(
        json.loads(fetch("https://api.openalex.org/works?" + urllib.parse.urlencode(params)))["results"]
    )
    return {"profile": src, "papers": papers, "date": str(dt.date.today())}


def merge(data, ranks, local, updates):
    catalog, by_id = {}, {}
    ambiguous = 0

    def add(row, mode):
        nonlocal ambiguous
        matches = {by_id[x] for x in row["ids"] if x in by_id}
        if len(matches) > 1:
            ambiguous += 1
            return
        key = next(iter(matches), row["ids"][0])
        rec = catalog.setdefault(
            key,
            dict(
                id=key,
                name=row["name"] if "name" in row else key,
                ids=[],
                topics=[],
                pub="",
                url="",
                jif="",
                wos="",
                major="",
                jcr=[],
                small=[],
                cas=None,
                apc=None,
                oa=None,
                review=False,
                top=False,
            ),
        )
        if mode in ("jcr", "cas") and rec.get(mode + "Year"):
            ambiguous += 1
            return
        rec["ids"] = list(dict.fromkeys(rec["ids"] + row["ids"]))
        for k in rec["ids"]:
            by_id[k] = key
        if mode == "profile":
            rec.update({k: v for k, v in row.items() if k != "ids"})
        if mode in ("jcr", "cas"):
            rec[mode + "Year"] = ranks[mode + "Year"]
            if mode == "cas" and re.search("hold|suppress", row["wos"], re.I):
                rec["watch"] = row["wos"]
            if mode == "jcr" or not rec["wos"]:
                rec["wos"] = row["wos"]
            if mode == "cas" and rec["oa"] is None:
                rec["oa"] = row.get("casoa")
            rec.update({k: v for k, v in row.items() if k not in ("ids", "wos", "name")})
        if mode == "user":
            rec.update({k: v for k, v in row.items() if k != "ids"})
            rec["edited"] = [k for k in row if k not in ("ids", "userYear", "source")]
            if "jcr" in row:
                rec["jcrYear"] = row["userYear"]
            if "cas" in row:
                rec["casYear"] = row["userYear"]

    def profile(row):
        update = updates.get(row["oid"])
        if update:
            row = {**row, **update["profile"], "refreshed": update["date"]}
        if row["ids"]:
            add(row, "profile")

    for row in data["sources"]:
        profile(row)
    for mode in ("jcr", "cas"):
        for row in ranks.get(mode, []):
            add(row, mode)
    for row in data.get("supplement", []):
        existing = [by_id[x] for x in row["ids"] if x in by_id]
        if existing and catalog[existing[0]].get("oid"):
            continue
        profile(row)
    for issn, decision in read(ROOT / "data/decisions.json", {}).items():
        if issn in by_id:
            catalog[by_id[issn]]["decision"] = decision
    for row in local:
        add(row, "user")
    for r in catalog.values():
        r["scie"] = bool(
            "SCIE" in r["wos"].upper()
            and not r.get("watch")
            and (r.get("jcrYear") or "wos" in r.get("edited", []) or not ranks)
            and not re.search("hold|suppress", r["wos"], re.I)
        )
        r["jifYear"] = (
            r["userYear"] if "jif" in r.get("edited", []) else ranks.get("jcrYear") if r["jif"] else None
        )
    return catalog, by_id, ambiguous
