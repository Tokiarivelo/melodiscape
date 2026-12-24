"""Garments from sewing patterns (ai/parts/garment.py): the collar's pattern, its fold, closed cloth sheets."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ai"))
from parts import garment as G  # noqa: E402

NK = {"cx": 0.04, "nd": 0.12, "nw": 0.09, "z_c": 0.0}


def edge_counts(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return c


class PatternTest(unittest.TestCase):
    def test_girth_is_the_ellipse_perimeter(self):
        a, b = NK["nd"] + G.GAP, NK["nw"] + G.GAP
        th = np.linspace(0, 2 * np.pi, 20001)
        ref = np.sum(np.hypot(np.diff(a * np.cos(th)), np.diff(b * np.sin(th))))
        self.assertAlmostEqual(G.neck_girth(NK), ref, places=4)

    def test_pattern_proportions(self):
        p = G.pattern(NK)
        self.assertAlmostEqual(p["stand_h"], G.STAND_H * p["C"])
        self.assertGreater(p["fall_back"], p["stand_h"])             # the fall covers the stand at the back
        self.assertGreater(p["fall_point"], p["fall_back"])           # and widens to the points
        self.assertLess(p["u_end"], p["C"] / 2)                        # the stand stops short of the front centre

    def test_the_point_stands_out_of_the_outer_edge(self):
        p = G.pattern(NK)
        U = p["u_end"] + p["ext"]
        w = G.fall_width(p, np.array([0.0, 0.85 * U, 0.95 * U, U]))
        self.assertAlmostEqual(w[0], p["fall_back"])                    # the back keeps its width
        self.assertAlmostEqual(w[3], p["fall_point"])                   # the point keeps its width
        self.assertGreater(w[3] - w[2], w[2] - w[1])                    # a corner: the last 5 % gain the most
        self.assertGreater(w[3], w[0])                                 # the point reaches past the back

    def test_centre_back_is_pi_and_sides_are_signed(self):
        self.assertAlmostEqual(abs(float(G.theta_of_u(NK, np.array([0.0]))[0])), np.pi)
        th = G.theta_of_u(NK, np.array([-0.1, 0.1]))
        self.assertLess(th[0], 0)
        self.assertGreater(th[1], 0)


class FoldTest(unittest.TestCase):
    def test_profile_rolls_over_drops_and_lies_on_the_body(self):
        r_grid = np.arange(0, 0.4, 0.004)
        zs = -0.05 - 0.3 * r_grid                                      # a sloping shoulder
        pr, pz, s, _ = G.fall_profile(0.06, 0.013, 0.035, zs, r_grid, 0.15, z_seam=0.0)
        self.assertGreater(pz.max(), 0.06)                            # the roll goes over the stand's top
        self.assertTrue(np.all(np.diff(s) >= 0))
        self.assertGreaterEqual(s[-1], 0.15)
        on = pr > 0.035
        surf = np.interp(pr[on] - 0.035, r_grid, zs) + G.CLOTH / 2
        self.assertTrue(np.all(pz[on] >= surf - 1e-9))                 # never through the body

    def test_solidified_sheet_is_closed_and_outward(self):
        u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 0.5, 5), indexing="ij")
        P = np.stack([u, v, 0.1 * np.sin(3 * u)], axis=2)
        V, F = G.solidify(P, 0.02)
        self.assertTrue(np.all(edge_counts(F) == 2))
        self.assertGreater(G._signed_volume(V, F), 0)
        self.assertAlmostEqual(G._signed_volume(V, F), 0.02 * 0.5 * np.sum(np.hypot(np.diff(u[:, 0]),
                                                                                       np.diff(P[:, 0, 2]))),
                               delta=0.002)


    def test_button_is_a_closed_dome(self):
        V, F = G._dome(np.array([0.3, 0.0, -0.2]), 0.01, 0.006)
        self.assertTrue(np.all(edge_counts(F) == 2))
        self.assertGreater(G._signed_volume(V, F), 0)
        self.assertAlmostEqual(np.ptp(V[:, 0]), 0.006, places=6)


if __name__ == "__main__":
    unittest.main()
