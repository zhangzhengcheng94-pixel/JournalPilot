"""Local retrieval, citation import and shortlist regressions. No network or rank tables."""

import json
from collections import Counter
from unittest import TestCase
from unittest.mock import patch

from catalog import ROOT, read
from evidence import canonical, query_match, sample
from main import empty
from matcher import Engine
from references import identify


class TitleEvidence(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = Engine(ranks={}, local=[], updates={})
        cls.state = empty()
        cls.doc = read(ROOT / "ui/examples.json")[0]["en"]
        cls.ranking = cls.e.rank(cls.doc, cls.state)

    def test_balanced_is_disjoint(self):
        panel = read(ROOT / "tests/balanced.json")
        self.assertEqual(
            Counter(r[0] for r in panel), {k: 20 for k in self.e.subjects if k.startswith("F")}
        )
        self.assertEqual(len(set(r[1] for r in panel)), 520)
        banned = {canonical(r[2]) for r in panel} | {r[4].lower() for r in panel}
        for rows in self.e.papers.values():
            for title, _, d in rows[:4]:
                banned.update((canonical(title), d.lower()))
        values = set()
        for oid, title, y, identifier in sample():
            self.assertIn(oid, self.e.evidence.sources)
            self.assertRegex(identifier, r"^https://doi\.org/10\.")
            self.assertTrue(2020 <= y <= 2026)
            keys = {canonical(title), identifier.lower()}
            self.assertTrue(keys.isdisjoint(banned))
            self.assertTrue(keys.isdisjoint(values))
            values.update(keys)

    def test_crossref_is_disjoint(self):
        held = read(ROOT / "tests/crossref.json")
        self.assertEqual(len(held), 550)
        excluded = read(ROOT / "tests/balanced.json")
        others = {canonical(r[2]) for r in excluded} | {r[4].lower() for r in excluded}
        for rows in self.e.papers.values():
            for title, _, d in rows:
                others.update((canonical(title), d.lower()))
        for _, title, _, d in sample():
            others.update((canonical(title), d.lower()))
        for _, _, title, _, d in held:
            keys = {canonical(title), d.lower()}
            self.assertTrue(keys.isdisjoint(others))
            others.update(keys)

    def test_suppress_self_and_unrelated(self):
        q = {
            "canonical": canonical("Signal recovery in imaging"),
            "anchors": {"recovery", "signal"},
        }
        self.assertIsNone(
            query_match("SIGNAL RECOVERY IN IMAGING!", q, {"signal", "recovery"}, 0.99)
        )
        self.assertIsNone(query_match("A study of educational attainment", q, {"study"}, 0.2))
        self.assertIsNotNone(
            query_match("Signal recovery in noisy data", q, {"signal", "recovery"})
        )

    def test_evidence_is_from_the_right_journal(self):
        matched = {k: r for k, r in self.ranking[1].items() if r["related"]}
        self.assertTrue(matched)
        owner = {d: oid for oid, _, _, d in sample()}
        for jid, candidate in matched.items():
            self.assertLessEqual(len(candidate["related"]), 4)
            for item in candidate["related"]:
                self.assertEqual(self.e.cat[jid]["oid"], owner[item["doi"]])
                self.assertTrue(item["shared"] or item["semantic"])

    def test_keyword_path_is_independent(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("must stay offline")):
            q = self.e.rank(dict(self.doc, semantic=False), self.state)
        self.assertFalse(q[0]["semantic"])
        self.assertTrue(q[1])
        self.assertTrue(all(not p["semantic"] for r in q[1].values() for p in r["related"]))

    def test_shortlist_stable(self):
        a = self.e.listing("match", {"size": 100}, self.ranking, self.state)
        for key in ["cost", "name", "jif", "evidence", "cas", "target"]:
            b = self.e.listing("match", {"size": 100, "sort": key}, self.ranking, self.state)
            self.assertEqual(a["summary"], b["summary"])
            self.assertEqual(set(r["id"] for r in a["rows"]), set(r["id"] for r in b["rows"]))
        proof = self.e.listing(
            "match", {"size": 100, "relatedOnly": True}, self.ranking, self.state
        )
        self.assertEqual(a["summary"]["withEvidence"], len(proof["rows"]))
        self.assertTrue(proof["rows"] and all(r["related"] for r in proof["rows"]))

    def test_no_network_ris(self):
        payload = "TY  - JOUR\nJO  - Food Chemistry\nSN  - 0308-8146\nTI  - Example title\nDO  - 10.0000/example\nER  -\n"
        with patch("urllib.request.urlopen", side_effect=AssertionError("no DOI network requests")):
            data = identify(self.e, payload * 2)
            self.assertEqual((data["total"], data["matched"], data["duplicates"]), (2, 1, 1))
            self.assertNotIn("Example title", json.dumps(data))
            self.assertEqual(data["rows"][0]["id"], "0308-8146")

    def test_ris_with_missing_doi_is_deduplicated(self):
        both = "TY  - JOUR\nTI  - Study of X\nJO  - Food Chemistry\nDO  - 10.1234/test\nER  -\n"
        result = identify(self.e, both + both.replace("DO  - 10.1234/test", ""))
        self.assertEqual((result["matched"], result["duplicates"]), (1, 1))

    def test_bibtex_conflicts(self):
        text = "@article{a, title={Study of {X}},journal = {Food Chemistry}, issn = {0308-8146}}\n"
        text += '@article{b, journal="The Lancet", issn="0308-8146"}'
        r = identify(self.e, text)
        self.assertEqual((r["matched"], r["conflicts"], r["skipped"]), (1, 1, 1))

    def test_identifier_lookup(self):
        oid, _, _, d = sample()[0]
        self.assertEqual(identify(self.e, d)["rows"][0]["id"], self.e.evidence.sources[oid])
        alias = d.removeprefix("https://doi.org/").upper()
        pair = identify(self.e, d + "\n" + alias)
        self.assertEqual((pair["matched"], pair["duplicates"]), (1, 1))
        parsed = identify(self.e, "0308-8146\nFood Chemistry\n10.0000/example")
        self.assertEqual((parsed["matched"], parsed["skipped"], parsed["duplicates"]), (1, 1, 1))
        with self.assertRaises(ValueError):
            identify(self.e, "Food Chemistry\n" * 501)

    def test_confirmed_citations_only_affect_priority(self):
        first = self.e.listing("match", {}, self.ranking, self.state)["rows"][0]
        jid = first["id"]
        doc = dict(self.doc, references={jid: 10, "unknown": 5})
        second = self.e.rank(doc, self.state)
        new = self.e.listing("match", {}, second, self.state)["rows"][0]
        self.assertEqual(first["id"], new["id"])
        self.assertEqual(first["fit"], new["fit"])
        self.assertEqual(first["tier"], new["tier"])
        self.assertEqual(first["priority"] + 5, new["priority"])
        self.assertEqual(set(self.ranking[1]), set(second[1]))
