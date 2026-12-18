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

    def test_report_retains_factors_near_minimum_practical_threshold(self):
        data = {
            "title": "Small measured effects",
            "practical_pct": 0.01,
            "cases": [
                {"name": name, "unit": "ms", "direction": "lower",
                 "pairs": [[str(i), ratio, 1] for i in range(12)]}
                for name, ratio in (("gain", 1.0002), ("loss", 0.9998))
            ],
        }
        result = bench.analyze(data)
        self.assertEqual([row["status"] for row in result["cases"]],
                         ["Improvement", "Regression"])
        report = bench.html(result)
        for factor in ("1.0002", "0.9998"):
            self.assertIn(f"<strong>{factor}×</strong>", report)
            self.assertIn(f"{factor}×–{factor}×", report)

    def test_uncertainty_not_equivalence(self):
        self.assertEqual(bench.decision((-.04,.04),.03),"Inconclusive")
        self.assertEqual(bench.decision((-.01,.01),.03),"Within band")


if __name__=="__main__":
    unittest.main()
