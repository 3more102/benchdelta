import copy
import importlib.util
import json
import math
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("benchdelta",ROOT/"plugins/benchdelta/skills/benchdelta/scripts/compare.py")
bench=importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)
DEMO=json.loads((ROOT/"demo/paired-runs.json").read_text())


class BenchTests(unittest.TestCase):
    def test_fixture_exercises_all_verdicts(self):
        out=bench.analyze(DEMO)
        self.assertEqual([row["status"] for row in out["cases"]],list(bench.STATES))
        self.assertIsNone(out["cases"][-1]["interval"])

    def test_order_statistic_interval_coverage(self):
        for n in range(12,257):
            k=bench.rank(n)
            self.assertGreaterEqual(k,1)
            self.assertLessEqual(40*sum(math.comb(n,i) for i in range(k)),2**n)
            self.assertGreater(40*sum(math.comb(n,i) for i in range(k+1)),2**n)

    def test_lower_and_higher_reverse_directions(self):
        sample=copy.deepcopy(DEMO)
        sample["cases"][0]["direction"]="higher"
        before=bench.analyze(DEMO)["cases"][0]
        after=bench.analyze(sample)["cases"][0]
        self.assertEqual(after["status"],"Regression")
        self.assertAlmostEqual(before["factor"]*after["factor"],1)
        self.assertAlmostEqual(before["interval"][0]*after["interval"][1],1)

    def test_duplicate_ids_and_invalid_values(self):
        for field in ("repeat","zero","inf","bool"):
            with self.subTest(field=field):
                bad=copy.deepcopy(DEMO)
                pairs=bad["cases"][0]["pairs"]
                if field=="repeat":
                    pairs[1][0]=pairs[0][0]
                else:
                    pairs[1][1]={"zero":0,"inf":float("inf"),"bool":True}[field]
                with self.assertRaisesRegex(ValueError,"unique ID"):
                    bench.analyze(bad)

    def test_html_escapes_report_data(self):
        demo=copy.deepcopy(DEMO)
        demo["title"]="<script>bad()</script>"
        demo["cases"][0]["name"]="<script>example</script>"
        report=bench.html(bench.analyze(demo))
        self.assertNotIn("<script>",report)
        self.assertIn("&lt;script&gt;",report)
        self.assertIn("Shared log scale",report)

    def test_exact_practical_band_edges(self):
        for direction, baseline, candidate, expectation in (
            ("lower", 105, 100, "Within band"),
            ("higher", 105, 100, "Within band"),
            ("lower", 1.05, 1.0, "Within band"),
            ("higher", 100, 105, "Within band"),
            ("lower", 105.00000000000001, 100, "Improvement"),
            ("higher", 105.00000000000001, 100, "Regression"),
            ("lower", 104.99999999999999, 100, "Within band"),
            ("higher", 104.99999999999999, 100, "Within band"),
        ):
            with self.subTest(direction=direction, baseline=baseline, candidate=candidate):
                case = {"name": "test", "unit": "ms", "direction": direction,
                        "pairs": [[str(i), baseline, candidate] for i in range(12)]}
                result = bench.analyze({"title": "test", "practical_pct": 5,
                                        "cases": [case]})
                self.assertEqual(result["cases"][0]["status"], expectation)

    def test_interval_touching_one_edge_is_inconclusive(self):
        for direction in ("lower", "higher"):
            with self.subTest(direction=direction):
                pairs = [[str(i), 105 if i < 6 else 106, 100] for i in range(12)]
                case = {"name": "test", "unit": "ms", "direction": direction, "pairs": pairs}
                result = bench.analyze({"title": "test", "practical_pct": 5,
                                        "cases": [case]})
                self.assertEqual(result["cases"][0]["status"], "Inconclusive")

    def test_uncertainty_not_equivalence(self):
        self.assertEqual(bench.decision((.90,1.10),.95,1.05),"Inconclusive")
        self.assertEqual(bench.decision((.98,1.02),.95,1.05),"Within band")


if __name__=="__main__":
    unittest.main()
