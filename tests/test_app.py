"""Offline tests. Run with python -m unittest discover -s tests."""

import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import main
from catalog import ROOT, ids, merge, parse_import, read, save, valid_id
from manuscript import infer, parse, split
from matcher import Engine, choose, stats


class Documents(unittest.TestCase):
    title = "Carbon storage in soil after repeated crop residue amendments"
    abstract = "The field experiment examined carbon storage across six sites using untreated controls."

    def test_sections(self):
        draft = split(
            self.title
            + "\nJohn Smith\nABSTRACT\n"
            + self.abstract
            + "\nKey words: Soil; Carbon\n1. Introduction\nIgnore this"
        )
        self.assertEqual(draft["abstract"], self.abstract)
        self.assertEqual(draft["keywords"], "Soil; Carbon")
        self.assertEqual(draft["title"], self.title)

    def test_docx(self):
        raw = io.BytesIO()
        body = "".join(
            f"<w:p><w:r><w:t>{t}</w:t></w:r></w:p>"
            for t in [self.title, "Abstract", self.abstract, "Keywords: Soil", "Introduction"]
        )
        with ZipFile(raw, "w") as z:
            z.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                + body
                + "</w:body></w:document>",
            )
        self.assertEqual(parse(raw.getvalue(), "docx")["abstract"], self.abstract)

    def test_pdf(self):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

        writer = PdfWriter()
        page = writer.add_blank_page(width=640, height=720)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        text = DecodedStreamObject()
        text.set_data(
            (
                "BT /F1 10 Tf 10 690 Td 16 TL ("
                + self.title
                + ") Tj T* (Abstract) Tj T* ("
                + self.abstract
                + ") Tj T* (Introduction) Tj ET"
            ).encode()
        )
        page[NameObject("/Contents")] = writer._add_object(text)
        buf = io.BytesIO()
        writer.write(buf)
        self.assertEqual(parse(buf.getvalue(), "pdf")["abstract"], self.abstract)

    def test_reject_empty(self):
        with self.assertRaises(ValueError):
            parse(b"", "txt")

    def test_review(self):
        self.assertEqual(infer("A systematic review of crop residue treatments", "auto"), "meta")
        self.assertEqual(infer("A systematic review of crop residue treatments", "article"), "article")


class Records(unittest.TestCase):
    def test_alias_and_check_digit(self):
        self.assertEqual(ids("1234-567x / 03088146", "0308-8146"), ["1234-567X", "0308-8146"])
        self.assertTrue(valid_id("0308-8146"))
        self.assertFalse(valid_id("0308-8145"))

    def test_import_strict(self):
        raw = "ISSN,年份,期刊名,JCR分区,JCR学科,中科院分区,影响因子\n0308-8146,2025,Demo,Q1;Q3,Biology;Chemistry,2,4.2\n"
        rows = parse_import(raw.encode(), "csv", {})
        self.assertEqual(rows[0]["jcr"][1][1], 3)
        for bad in [
            raw.replace("Q3", "Q8"),
            raw.replace("8146", "8143"),
            raw.replace("4.2", "oops"),
            raw + raw.splitlines()[-1],
        ]:
            with self.assertRaises(ValueError):
                parse_import(bad.encode(), "csv", {})

    def test_import_xlsx(self):
        from openpyxl import Workbook

        book = Workbook()
        book.active.append(["ISSN", "年份", "收录", "OA", "影响因子"])
        book.active.append(["0308-8146", 2025, "SCIE", "否", 8.4])
        buf = io.BytesIO()
        book.save(buf)
        self.assertFalse(parse_import(buf.getvalue(), "xlsx", {"0308-8146": "A"})[0]["oa"])

    def test_ambiguous_join(self):
        records = dict(
            sources=[
                dict(oid="S1", name="A", ids=["0000-0001"]),
                dict(oid="S2", name="B", ids=["1111-1111"]),
            ]
        )
        ranks = {
            "jcrYear": 2025,
            "jcr": [dict(name="Conflict", ids=["0000-0001", "1111-1111"], wos="SCIE")],
        }
        cat, _, skipped = merge(records, ranks, [], {})
        self.assertEqual(len(cat), 2)
        self.assertEqual(skipped, 1)
        self.assertFalse(any(r["scie"] for r in cat.values()))

    def test_choose_relevant_quartile(self):
        cats = [["Biochemistry", 1, "1/20"], ["Food Science", 3, "12/20"]]
        self.assertEqual(choose(cats, {"food": 5})[1], 3)
        self.assertEqual(choose(cats, {"food": 5}, "Biochemistry")[1], 1)

    def test_personal_proportion(self):
        hist = [
            dict(id="A", status=status)
            for status in ["accepted"] * 3 + ["desk"] * 6 + ["revision", "review"]
        ]
        self.assertNotIn("rate", stats(hist, "A"))
        res = stats(hist + [dict(id="A", status="rejected")], "A")
        self.assertEqual(res["rate"], 30)
        self.assertTrue(res["low"] < 30 < res["high"])

    def test_rate_provenance(self):
        raw = "ISSN,年份,期刊名,期刊录用率%,首决定中位天数,来源\n0308-8146,2026,Test,25,14,Testing"
        self.assertEqual(parse_import(raw.encode(), "csv", {})[0]["decision"]["rate"], 25)
        for invalid in [raw.replace("25,14", "125,14"), raw.replace("Testing", "")]:
            with self.assertRaises(ValueError):
                parse_import(invalid.encode(), "csv", {})

    def test_previous_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ranks.json.gz"
            save(p, {"version": 1})
            save(p, {"version": 2}, backup=True)
            self.assertEqual(read(p.with_suffix(".previous.gz"))["version"], 1)
            self.assertEqual(read(p)["version"], 2)


class OfflineRanking(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demos = read(ROOT / "tests/legacy.json")
        cls.e = Engine(ranks={}, local=[], updates={})
        cls.s = main.empty()

    def test_offline_fields(self):
        with patch(
            "urllib.request.urlopen", side_effect=AssertionError("Offline match made network request")
        ):
            for d, pattern in zip(
                self.demos, ["soil|biochar", "food|ferment", "imag|medical", "batter|energy"]
            ):
                ranking = self.e.rank(d, self.s)
                results = self.e.listing("match", {}, ranking, self.s)
                self.assertRegex(" ".join(r["name"].lower() for r in results["rows"][:5]), pattern)
                self.assertTrue(all(not r["jcrYear"] for r in results["rows"]))
                self.assertTrue(all(r["tier"] in ("unknown", "check") for r in results["rows"]))

    def test_no_empty_or_unrecognized(self):
        for value in ["", "the study of data", "这是一篇中文论文"]:
            with self.assertRaises(ValueError):
                self.e.rank(dict(title=value), self.s)

    def test_offline_decisions(self):
        data = self.e.listing("library", dict(rateOnly=True, size=100), ({}, {}, {}), self.s)
        self.assertEqual(data["total"], 27)
        for item in data["rows"]:
            self.assertTrue(item["decision"]["url"].startswith("https://"))
            self.assertTrue(0 <= item["decision"]["rate"] <= 100)

    def test_feedback_bounded(self):
        doc = self.demos[0]
        info, items, _ = self.e.rank(doc, self.s)
        key = next(iter(items))
        t = info["topics"][0][0]
        actual = dict(votes={t + "|" + key: 1}, history=[dict(id=key, status="accepted", topic=t)] * 30)
        _, personalized, _ = self.e.rank(doc, actual)
        self.assertEqual(personalized[key]["boost"], 6)
        self.assertEqual(personalized[key]["fit"], items[key]["fit"])
        self.assertEqual(self.e.rank(dict(doc, learn=False), actual)[1][key]["boost"], 0)

    def test_filter_range_validation(self):
        for key in ("budget", "minif"):
            for bad in ("NaN", "inf", "-1"):
                with self.assertRaises(ValueError):
                    self.e.listing("library", {key: bad}, ({}, {}, {}), self.s)

    def test_zero_cost_excludes_missing_prices(self):
        result = self.e.listing("library", {"budget": "0"}, ({}, {}, {}), self.s)
        self.assertTrue(all(r["apc"] == 0 for r in result["rows"]))

    def test_named_fields_and_paging(self):
        o = self.e.listing("library", {"search": "03088146"}, ({}, {}, {}), self.s)
        self.assertEqual(o["rows"][0]["name"], "Food Chemistry")
        i = self.e.listing("library", {"size": 5, "page": 1}, ({}, {}, {}), self.s)
        self.assertEqual(len(i["rows"]), 5)


if __name__ == "__main__":
    unittest.main()
