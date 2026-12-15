"""Face and per-part shape helpers (`ai/face_shape.py`) used by correct_mesh.py (bpy venv or any numpy)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ai"))
import face_shape as F  # noqa: E402


def ring_adjacency(n):
    """Row-normalised adjacency of a closed polyline of n points."""
    a = np.zeros((n, n))
    for i in range(n):
        a[i, (i - 1) % n] = a[i, (i + 1) % n] = 0.5
    return a


class PanelWidths(unittest.TestCase):
    def test_half_width_of_a_disc_in_head_heights(self):
        yy, xx = np.mgrid[0:201, 0:201]
        disc = (xx - 100) ** 2 + (yy - 100) ** 2 <= 100 ** 2       # head from row 0 (top) to row 200 (chin)
        hw = F.panel_half_widths(disc, 0, 200, [0.5, 0.9], cx=100)
        self.assertAlmostEqual(hw[0], 0.5, delta=0.01)             # widest at the middle: radius / diameter
        self.assertAlmostEqual(hw[1], np.sqrt(100 ** 2 - 80 ** 2) / 200, delta=0.01)

    def test_rows_outside_or_off_the_figure_are_nan(self):
        m = np.zeros((50, 50), bool)
        m[10:40, 20:30] = True
        hw = F.panel_half_widths(m, 10, 40, [-1.0, 0.5, 2.0], cx=25)
        self.assertTrue(np.isnan(hw[0]) and np.isnan(hw[2]))
        self.assertAlmostEqual(hw[1], 4.5 / 30)


class Taper(unittest.TestCase):
    def test_widens_below_the_ears_only(self):
        target = np.array([1.3, 1.3, 1.3, 1.3])
        model = np.ones(4)
        r = F.taper_ratio(target, model, [False, False, True, True], hi=1.2, sigma=0)
        np.testing.assert_allclose(r, [1.0, 1.0, 1.2, 1.2])

    def test_missing_rows_do_not_move(self):
        r = F.taper_ratio([np.nan, 0.5], [1.0, 1.0], [True, True], sigma=0)
        np.testing.assert_allclose(r, [1.0, 0.7])

    def test_smoothing_leaves_no_step(self):
        r = F.taper_ratio(np.r_[np.ones(10), 0.8 * np.ones(10)], np.ones(20), np.ones(20, bool), sigma=1.5)
        self.assertLess(np.abs(np.diff(r)).max(), 0.06)


class FrontLine(unittest.TestCase):
    def test_band_mean_is_steadier_than_the_slice_max(self):
        rng = np.random.default_rng(0)
        z = rng.uniform(0, 1, 4000)
        u = 1.0 - 0.02 * rng.random(4000)                          # a flat front with 0.02 of mesh noise
        grid = np.linspace(0.05, 0.95, 200)
        thin = F.robust_front(u, z, grid, 0.001, top_n=1)
        band = F.robust_front(u, z, grid, 0.006, top_n=3)
        self.assertLess(np.nanstd(np.diff(band)), np.nanstd(np.diff(thin)))


class Smoothing(unittest.TestCase):
    def test_taubin_removes_stripes_and_keeps_the_size(self):
        n = 200
        t = np.linspace(0, 2 * np.pi, n, endpoint=False)
        stripes = 1 + 0.05 * np.cos(n / 2 * t)                     # alternate vertices in and out
        co = np.c_[stripes * np.cos(t), stripes * np.sin(t), np.zeros(n)]
        out = F.taubin(co, ring_adjacency(n), np.ones(n), 10)
        r = np.linalg.norm(out[:, :2], axis=1)
        self.assertLess(r.std(), 0.005)                           # stripes gone
        self.assertAlmostEqual(r.mean(), 1.0, delta=0.02)         # no shrinking

    def test_zero_weight_does_not_move(self):
        co = np.random.default_rng(1).random((10, 3))
        out = F.taubin(co, ring_adjacency(10), np.zeros(10), 5)
        np.testing.assert_allclose(out, co)

    def test_part_weights_take_the_strongest_part(self):
        masks = {"face": np.array([1.0, 0.5, 0.0]), "neck": np.array([0.0, 1.0, 1.0])}
        passes, top = F.part_weights(masks, {"face": 12, "neck": 4}, 3)
        np.testing.assert_allclose(passes, [12, 6, 4])
        self.assertEqual(top, 12)


class LowerHeadCarve(unittest.TestCase):
    def test_hold_last_keeps_the_neck_size_under_a_collar(self):
        np.testing.assert_allclose(F.hold_last([np.nan, 3.0, np.nan, 2.0, np.nan]), [np.nan, 3, 3, 2, 2])

    def test_half_widths_skip_rows_where_a_collar_hides_the_neck(self):
        comp = np.zeros((4, 20), bool)
        comp[0, 5:15] = True                      # face row, ends on background
        comp[1, 8:12] = True                      # visible neck between two collar points
        hidden = np.zeros_like(comp)
        hidden[1, 6:8] = hidden[1, 12:14] = True
        w = F.skin_half_widths(comp, [0, 1, 2], 10, hidden=hidden)
        self.assertAlmostEqual(w[0], 5.0)
        self.assertTrue(np.isnan(w[1]) and np.isnan(w[2]))

    def test_fronts_are_the_first_skin_column(self):
        comp = np.zeros((3, 10), bool)
        comp[1, 4:] = True
        f = F.skin_fronts(comp, [0, 1])
        self.assertTrue(np.isnan(f[0]))
        self.assertEqual(f[1], 4)

    def test_carve_factor_brings_points_inside_and_leaves_inside_ones(self):
        f = F.carve_factor([0.5, 2.0, 0.0], [0.5, 0.0, 3.0], 1.0, 1.0, 2.0)
        self.assertEqual(f[0], 1.0)
        self.assertAlmostEqual(f[1], 0.5)
        self.assertAlmostEqual(f[2], 1 / 3)
        # behind the axis only the width counts
        self.assertEqual(F.carve_factor([0.5], [-5.0], 1.0, 1.0)[0], 1.0)

    def test_skin_component_joins_shadowed_skin_and_fills_the_eyes(self):
        k = np.zeros((40, 40), np.uint8)
        k[5:20, 8:32] = 2                         # face
        k[10:13, 14:17] = 1                       # an eye: dark hole
        shade = np.zeros((40, 40), bool)
        shade[20:30, 15:25] = True                # neck in shadow
        c = F.skin_component(k, (15, 20), shade=shade)
        self.assertTrue(c[11, 15] and c[27, 20])
        self.assertFalse(F.skin_component(k, (15, 20))[27, 20])

if __name__ == "__main__":
    unittest.main()
