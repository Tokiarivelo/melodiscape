"""Spec 19 requirements 4.3-4.4: regression check between QA runs."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline"))
import regress  # noqa: E402


def run(iou, de, bands=(0.0, 1.0, -2.0)):
    return {"model": "m.glb", "views": {
        "front": {"kind": "standard", "az": 0},
        "ref_front": {"kind": "reference", "az": 2.0, "iou": iou, "mean_dE": de, "bands": list(bands)},
        "ref_rear": {"kind": "reference", "az": 178.0, "iou": 0.80, "mean_dE": 20.0, "bands": [0.0, 0.0, 0.0]}}}


class RegressTest(unittest.TestCase):
    def test_same_run_is_same(self):
        r = regress.compare(run(0.9, 15), run(0.9, 15))
        self.assertEqual(r["regressions"], [])
        self.assertEqual(r["views"]["ref_front"]["status"], "same")
        self.assertNotIn("front", r["views"])          # standard views carry no reference metric

    def test_iou_drop_and_colour_rise_regress(self):
        r = regress.compare(run(0.9, 15), run(0.88, 15))
        self.assertEqual(r["regressions"], ["ref_front"])
        r = regress.compare(run(0.9, 15), run(0.9, 18))
        self.assertIn("dE +3.0", r["views"]["ref_front"]["reasons"])

    def test_band_moving_away_regresses_but_toward_does_not(self):
        r = regress.compare(run(0.9, 15, (0.0, 1.0, -2.0)), run(0.9, 15, (0.0, 1.0, -6.0)))
        self.assertEqual(r["views"]["ref_front"]["bands_worse"], [{"band": 2, "before": -2.0, "after": -6.0}])
        r = regress.compare(run(0.9, 15, (0.0, 6.0, -2.0)), run(0.9, 15, (0.0, 0.5, -2.0)))
        self.assertEqual(r["regressions"], [])

    def test_improvement_on_one_view_does_not_hide_regression_on_another(self):
        b, c = run(0.85, 15), run(0.93, 12)
        c["views"]["ref_rear"]["iou"] = 0.75
        r = regress.compare(b, c)
        self.assertEqual(r["improved"], ["ref_front"])
        self.assertEqual(r["regressions"], ["ref_rear"])

    def test_history_keeps_human_verdict_apart(self):
        with tempfile.TemporaryDirectory() as d:
            h = os.path.join(d, "history.jsonl")
            regress.record(h, run(0.9, 15), regress.compare(run(0.9, 15), run(0.9, 15)), "v1", None)
            regress.record(h, run(0.92, 14), regress.compare(run(0.9, 15), run(0.92, 14)), "v2", "ears ok")
            lines = [json.loads(x) for x in open(h)]
        self.assertEqual([x["label"] for x in lines], ["v1", "v2"])
        self.assertIsNone(lines[0]["human_verdict"])
        self.assertEqual(lines[1]["human_verdict"], "ears ok")
        self.assertEqual(lines[1]["auto"]["improved"], ["ref_front"])


if __name__ == "__main__":
    unittest.main()
