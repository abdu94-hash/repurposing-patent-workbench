"""Tests. Several reproduce the book's own worked answers, so a change that
breaks them also breaks consistency with the text.

Run: python -m unittest discover -s tests
"""
import json
import re
import unittest
from pathlib import Path

from workbench import calendar_tool, dates, decision_tree, filing_calendar, rules

ROOT = Path(__file__).resolve().parents[1]
D = dates.parse


def load(name):
    return calendar_tool.load_csv((ROOT / "examples" / name).read_text(encoding="utf-8"))


class DateTests(unittest.TestCase):
    def test_add_months_clamps(self):
        self.assertEqual(dates.add_months(D("2024-01-31"), 1), D("2024-02-29"))
        self.assertEqual(dates.add_months(D("2023-01-31"), 1), D("2023-02-28"))
        self.assertEqual(dates.add_months(D("2030-07-01"), 36), D("2033-07-01"))
        self.assertEqual(dates.add_months(D("2024-02-29"), 12), D("2025-02-28"))

    def test_business_day(self):
        self.assertEqual(dates.next_business_day(D("2029-09-15")), D("2029-09-17"))


class AppendixFAnswerKey(unittest.TestCase):
    """Appendix F.2: a 2033 regulatory endpoint and a 2037 patent endpoint,
    running concurrently; if the patent falls, protection for B runs to 2033."""

    def setUp(self):
        self.rows = load("appendix_f.csv")
        self.computed = {r.id: r for r in calendar_tool.compute(self.rows)}

    def test_endpoints(self):
        self.assertEqual(self.computed["three_yr_B"].computed_end, D("2033-07-01"))
        self.assertEqual(self.computed["patent_B"].computed_end, D("2037-07-01"))

    def test_concurrent_not_cumulative(self):
        ends = [r.computed_end for r in self.computed.values()]
        self.assertNotIn(D("2040-07-01"), ends)
        bc = calendar_tool.binding_constraints(self.computed.values())
        self.assertEqual(bc["Follow-on approval for use B"].computed_end, D("2037-07-01"))

    def test_patent_falls(self):
        st = calendar_tool.stress_test(self.rows, ["patent_B"])
        (change,) = st["changes"]
        self.assertEqual(change["after"], ("three_yr_B", D("2033-07-01")))


class Chapter23Calendar(unittest.TestCase):
    """Table 23.2: approval 1 March 2031; 3-year to 2034, orphan to 2038."""

    def test_table_23_2(self):
        c = {r.id: r for r in calendar_tool.compute(load("chapter23.csv"))}
        self.assertEqual(c["three_yr"].computed_end, D("2034-03-01"))
        self.assertEqual(c["orphan"].computed_end, D("2038-03-01"))
        bc = calendar_tool.binding_constraints(c.values())
        self.assertEqual(bc["Generic inhaled product"].id, "form_patent")

    def test_paediatric_attaches_six_months(self):
        c = {r.id: r for r in calendar_tool.compute(load("chapter23.csv"), us_paediatric=True)}
        self.assertEqual(c["three_yr"].computed_end, D("2034-09-01"))
        self.assertEqual(c["orphan"].computed_end, D("2038-09-01"))
        self.assertEqual(c["use_patent"].computed_end, D("2043-09-01"))

    def test_in_force(self):
        c = calendar_tool.compute(load("chapter23.csv"))
        ids = {r.id for r in calendar_tool.in_force(c, D("2035-01-01"))}
        self.assertEqual(ids, {"orphan", "use_patent", "form_patent"})

    def test_report_renders(self):
        text = calendar_tool.render_report(load("chapter23.csv"), as_of=D("2032-01-01"), drop=["form_patent"])
        self.assertIn("Not legal advice", text)
        self.assertIn("Stress test", text)


class RuleTests(unittest.TestCase):
    def test_book_defaults(self):
        self.assertEqual(rules.get("us_3yr").months, 36)
        self.assertEqual(rules.get("us_orphan").months, 84)
        self.assertEqual(rules.get("us_nce").months, 60)
        self.assertIsNone(rules.get("us_pte").months)
        self.assertTrue(any("Santen" in w for w in rules.get("eu_spc").warnings))

    def test_unknown_type(self):
        with self.assertRaises(KeyError):
            rules.get("nonsense")

    def test_verify_flag_reaches_output(self):
        rows = [calendar_tool.Row(id="r", type="eu2026_repurposing_dp", start=D("2029-01-01"))]
        (r,) = calendar_tool.compute(rows)
        self.assertTrue(any(n.startswith("VERIFY") for n in r.notes))


class FilingCalendarTests(unittest.TestCase):
    def run_example(self):
        spec = json.loads((ROOT / "examples" / "chapter26.json").read_text())
        discl = [filing_calendar.Disclosure(d["label"], D(d["date"]), d.get("by_inventor", True),
                                            d.get("planned", False)) for d in spec["disclosures"]]
        return filing_calendar.build(D(spec["priority_date"]), discl, spec["features"])

    def test_deadlines(self):
        r = self.run_example()
        dl = r["deadlines"]
        self.assertEqual(dl["Non-provisional / PCT filing claiming priority (12 months)"], D("2028-02-15"))
        self.assertEqual(dl["PCT national phase, most offices (30 months)"], D("2029-08-15"))
        self.assertEqual(dl["Last US filing date under the grace period"], D("2027-09-20"))

    def test_feature_checks(self):
        feats = {f: n for f, _, n in self.run_example()["features"]}
        self.assertIn("Disclosed before", feats["Use of drug X for skin condition Y"])
        self.assertIn("No listed disclosure", feats["Topical formulation of drug X"])
        self.assertIn("filed before", feats["Patient subgroup from the pilot study"])

    def test_planned_disclosure_before_filing(self):
        r = filing_calendar.build(None, [filing_calendar.Disclosure("Talk", D("2027-03-01"), planned=True)])
        self.assertTrue(any("File first" in w for w in r["warnings"]))

    def test_late_filing_outside_grace(self):
        r = filing_calendar.build(D("2028-01-01"), [filing_calendar.Disclosure("Abstract", D("2026-09-20"))])
        self.assertTrue(any("does not cover" in w for w in r["warnings"]))


class DecisionTreeTests(unittest.TestCase):
    def test_seven_questions(self):
        self.assertEqual([q["n"] for q in decision_tree.questions()], list(range(1, 8)))

    def test_disclosed_use_redirects(self):
        res = decision_tree.evaluate({"disclosed": {"answer": "yes", "evidence": "abstract"}})
        self.assertTrue(any("other features" in a for a in res["actions"]))
        self.assertTrue(any("not answered" in g for g in res["gaps"]))

    def test_missing_evidence_flagged(self):
        res = decision_tree.evaluate({"distance": {"answer": "yes"}})
        self.assertTrue(any("no evidence" in g for g in res["gaps"]))

    def test_example_renders(self):
        spec = json.loads((ROOT / "examples" / "chapter22_answers.json").read_text())
        text = decision_tree.render(decision_tree.evaluate(spec["answers"]), spec["opportunity"], spec["meta"])
        self.assertIn("Not legal advice", text)


class WebAppConsistency(unittest.TestCase):
    """The browser version embeds the same data as the Python package."""

    def setUp(self):
        self.html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")

    def _embedded(self, name):
        m = re.search(rf'<script type="application/json" id="{name}">(.*?)</script>', self.html, re.S)
        self.assertIsNotNone(m, f"{name} block missing from docs/index.html")
        return json.loads(m.group(1))

    def test_tree_matches(self):
        self.assertEqual(self._embedded("tree-data")["questions"], decision_tree.questions())

    def test_rules_match(self):
        web = self._embedded("rules-data")
        for key, r in rules.RULES.items():
            self.assertIn(key, web)
            self.assertEqual(web[key]["months"], r.months, key)
            self.assertEqual(web[key]["paed"], r.us_paediatric_eligible, key)


if __name__ == "__main__":
    unittest.main()
