"""Face landmarks on both axes (`ai/face_axes.py`), on synthetic classified panels."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ai"))
import face_axes as FA  # noqa: E402


def front_panel():
    """A 200 x 200 face: hair cap rows 10-60, round face to row 150 (the chin), dark eyes at row 90, a red mouth at
    row 130, a neck to row 170, then a collar."""
    H = W = 200
    k = np.zeros((H, W), np.uint8)
    L = np.full((H, W), 70.0)
    yy, xx = np.mgrid[:H, :W]
    face = ((xx - 100) / 60.0) ** 2 + ((yy - 95) / 55.0) ** 2 <= 1
    k[face] = FA.SKIN
    k[(yy >= 10) & (yy < 60) & (np.abs(xx - 100) < 65)] = FA.HAIR
    L[k == FA.HAIR] = 20
    k[(yy >= 150) & (yy < 170) & (np.abs(xx - 100) < 25)] = FA.SKIN
    k[(yy >= 170) & (np.abs(xx - 100) < 70)] = FA.CLOTH
    for cx in (75, 125):
        k[86:94, cx - 5:cx + 5] = FA.HAIR
        L[86:94, cx - 5:cx + 5] = 15
    k[127:133, 90:110] = FA.RED
    L[150:152, 75:125] = 40                          # the shadow under the chin
    return k, L


class FrontAxes(unittest.TestCase):
    def test_rows_and_collar(self):
        k, L = front_panel()
        m = FA.measure_face(k, L, 10, 150)
        self.assertAlmostEqual(m["eye"], 89.5, delta=1)
        self.assertAlmostEqual(m["mouth"], 129.5, delta=1)
        self.assertAlmostEqual(m["chin_row"], 149, delta=2)      # the jaw stops at the shadow, not at the collar
        i0 = int(np.argmin([abs(x - m["cx"]) for x in m["xs"]]))
        self.assertAlmostEqual(m["collar"][i0], 170, delta=1)

    def test_compare_reads_a_lower_chin_as_positive(self):
        k, L = front_panel()
        ref = FA.measure_face(k, L, 10, 150)
        k2, L2 = front_panel()
        k2[150:160, 60:140] = FA.SKIN                         # a jaw running 10 rows lower, into the neck
        L2[150:152] = 70
        L2[160:162, 60:140] = 40
        mod = FA.measure_face(k2, L2, 10, 150)
        dev = FA.compare(ref, mod, 140, 10)
        self.assertGreater(dev["rows"]["chin_row"][2], 0.03)


if __name__ == "__main__":
    unittest.main()
