"""Generation 8's head in one skin: what the owner saw wrong (eyes too deep, seams round them, hollow cheeks) stays right. In a process of its own: a
cast module rewrites the tables of head.py."""
import json
import os
import subprocess
import sys
import unittest

import numpy as np

AI = os.path.join(os.path.dirname(__file__), "..", "ai")
CODE = """
import json, sys
import bpy, numpy as np
from morpho import boards, head, oval
from morpho.cast import gen8 as who
def front(x, z):                                     # first skin met from the front
    y = np.arange(-110, 80, 0.5)
    d = head.skin(np.c_[0 * y + x, y, 0 * y + z], ears=False)
    i = np.flatnonzero(d < 0)
    return float(y[i[0]]) if len(i) else None
def half(z):
    x = np.arange(30, 170, 0.5)
    X, Y = np.meshgrid(x, np.arange(-20, 125, 4.0))
    d = head.skin(np.c_[X.ravel(), Y.ravel(), 0 * X.ravel() + z], ears=False).reshape(X.shape)
    return float(x[(d < 0).any(0)][-1])
boards.use(who)
out = dict(H=boards.H, half={z: half(z) for z in (-60, -100, -120, -140)}, row=[front(x, 24) for x in range(0, 96, 3)],
           tip=front(0, -48), root=front(0, -5), eye=head.EYE["y"] - head.EYE["r"], under=front(0, -74), lip=front(0, -92), chin=front(0, -140),
           cheek=[front(x, -55) for x in (45, 60, 75)], side=[float(v) for v in head.scalp(np.array([[head_x, 60.0, 80.0] for head_x in (150.0, 160.0, 170.0)]))])
boards.use(type("Other", (), {}))
out["other"] = boards.H
print("OUT" + json.dumps(out))
"""


class Gen8Face(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([sys.executable, "-W", "ignore", "-c", CODE], cwd=AI, capture_output=True, text=True)
        line = [q for q in r.stdout.splitlines() if q.startswith("OUT")]
        if not line:
            if "No module named 'bpy'" in r.stderr:
                raise unittest.SkipTest("needs bpy")
            raise AssertionError(r.stderr[-800:])
        cls.q = json.loads(line[0][3:])

    def test_each_character_has_its_own_ruler(self):
        self.assertEqual(self.q["H"], 282.0)
        self.assertEqual(self.q["other"], 231.4)

    def test_cheeks_keep_the_width_of_the_drawing(self):
        for z, w in (("-60", 116), ("-100", 103), ("-120", 84), ("-140", 55)):
            self.assertLess(abs(self.q["half"][z] - w), 5, z)

    def test_the_front_is_not_a_flat_plate(self):
        """From beside the nose to the cheek the skin goes back slowly, then faster: a round cheek, no hollow."""
        a, b, c = self.q["cheek"]
        self.assertLess(b - a, 6)
        self.assertGreater(c - b, b - a)

    def test_no_seam_round_the_eyes(self):
        """The row over the lids, from the nose to the temple: no groove between the brow, the lid and the nose."""
        y = np.array(self.q["row"], float)
        self.assertLess(np.abs(np.diff(y, 2))[1:-1].max(), 1.6)

    def test_eyes_nose_and_lips_stand_in_the_profile_s_order(self):
        q = self.q
        self.assertLess(q["tip"], q["lip"])                      # y grows backwards: the nose leads, then the lips
        self.assertLess(q["lip"], q["under"] - 3)
        self.assertLess(q["lip"], q["chin"])
        self.assertLess(q["eye"] - q["root"], 14)                # the eyeball no deeper than that behind the root of the nose

    def test_the_side_of_the_head_measures_true_distances(self):
        """Hair grown on a side whose distances are short comes out as a bare cap through its curls."""
        self.assertGreater(np.diff(self.q["side"]).min(), 8.5)


if __name__ == "__main__":
    unittest.main()
