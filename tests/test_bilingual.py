"""Run with python -m unittest discover -s tests. No network or private ranks needed."""

import io
import re
import unittest
import zipfile
from unittest import TestCase
from unittest.mock import patch

import main
from catalog import ROOT, parse_import, read
from manuscript import indicators, infer, parse
from matcher import Engine


class BilingualInput(TestCase):
    document = "题名：稀疏图的着色与极值构造\n【摘 要】我们在限制顶点度数时证明了染色数的上界。\n关键词：图论；图着色\n1 引言\n不要导入"

    def test_chinese_and_bom(self):
        for enc in ["utf-8-sig", "gb18030", "utf-16"]:
            d = parse(self.document.encode(enc), "txt")
            self.assertEqual(d["title"], "稀疏图的着色与极值构造")
            self.assertEqual(d["keywords"], "图论；图着色")
            self.assertEqual(d["abstract"], "我们在限制顶点度数时证明了染色数的上界。")

    def test_chinese_docx(self):
        body = "".join(f"<w:p><w:r><w:t>{t}</w:t></w:r></w:p>" for t in self.document.splitlines())
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w") as z:
            z.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                + body
                + "</w:body></w:document>",
            )
        self.assertEqual(parse(raw.getvalue(), "docx")["keywords"], "图论；图着色")

    def test_humanities_and_theory(self):
        for kind, text in [
            ("theory", "在以下假设下，我们证明了定理，推广已有工作并给出反例。"),
            ("qualitative", "比较档案和访谈，分析并讨论例外。"),
            ("theory", "We prove an existing theorem under general assumptions, giving a sharp bound."),
            ("qualitative", "We compare archival sources and analyze counterexamples."),
        ]:
            self.assertEqual(infer(text, "auto"), kind)
            self.assertTrue(all(r["active"] for r in indicators(text, kind, {})))
        self.assertEqual(infer("系统综述和荟萃分析", "auto"), "meta")

    def test_english_and_dual_template(self):
        for cols in [
            "ISSN,Year,Journal,Index,Review,JCR quartile,JCR category",
            "ISSN,年份 / Year,期刊名 / Journal,收录 / Index,综述刊 / Review,JCR分区 / JCR quartile,JCR学科 / JCR category",
        ]:
            r = parse_import((cols + "\n0308-8146,2025,Demo,SSCI,no,Q1,LAW\n").encode(), "csv", {})[0]
            self.assertFalse(r["review"])
            self.assertEqual(r["jcr"], [["LAW", 1, ""]])


class SubjectDiscovery(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = Engine(ranks={}, local=[], updates={})
        cls.demos = read(ROOT / "ui/examples.json")
        cls.s = main.empty()

    def test_taxonomy(self):
        self.assertEqual(
            [sum(k.startswith(p) for k in self.e.subjects) for p in "DFST"], [4, 26, 252, 4516]
        )
        for k, (en, zh, parent, count, *extra) in self.e.subjects.items():
            self.assertTrue(re.search("[一-龥]", zh))
            self.assertNotIn("�", zh)
            self.assertTrue(en)
            self.assertEqual(count, len(self.e.facets[k]))
            if parent:
                self.assertIn(parent, self.e.subjects)
                self.assertTrue(self.e.facets[k].issubset(self.e.facets[parent]))
            if k[0] != "T":
                self.assertGreater(count, 0)
            elif not count and self.e.semantic:
                self.assertTrue(extra[0])
                self.assertTrue(all(self.e.facets[n] for n in extra[0]))

    def test_venues_by_subject_and_language(self):
        for text in ["Law", "法学", "教育学", "Orthodontics", "图论与算法"]:
            r = self.e.listing("library", {"search": text}, ({}, {}, {}), self.s)
            self.assertGreater(r["total"], 0, text)
        for lang in ["zh", "en", "both"]:
            r = self.e.listing("library", {"language": lang}, ({}, {}, {}), self.s)
            self.assertGreater(r["total"], 0)
            for t in r["rows"]:
                if lang != "en":
                    self.assertGreaterEqual(t["langs"][1], 3)
                if lang != "zh":
                    self.assertGreaterEqual(t["langs"][0], 3)

    def test_bilingual_demos(self):
        self.assertEqual(
            {d["field"] for d in self.demos}, {k for k in self.e.subjects if k.startswith("F")}
        )
        with patch("urllib.request.urlopen", side_effect=AssertionError("unexpected network request")):
            for d in self.demos:
                for language in ("zh", "en"):
                    doc = d[language]
                    ranked = self.e.rank(doc, self.s)
                    r = self.e.listing("match", {}, ranked, self.s)
                    self.assertTrue(r["rows"], doc["title"])
                    self.assertTrue(r["info"]["topics"], doc["title"])
                    self.assertTrue(all(0 < i["fit"] <= 100 for i in r["rows"]))

    def test_local_cross_language_and_lexical_modes(self):
        for idx, pattern in [
            (1, "liter|narrat|novel|fiction"),
            (2, "law|privacy"),
            (5, "graph|combinat"),
            (7, "seismic|earthquake|structur"),
        ]:
            for language in ("zh", "en"):
                query = self.demos[idx][language]
                ranked = self.e.rank(query, self.s)
                r = self.e.listing("match", {}, ranked, self.s)
                self.assertRegex(" ".join(row["name"].lower() for row in r["rows"][:10]), pattern)
        q = self.e.rank(dict(self.demos[3]["zh"], semantic=False), self.s)
        self.assertFalse(q[0]["semantic"])
        self.assertTrue(q[1])


if __name__ == "__main__":
    unittest.main()
