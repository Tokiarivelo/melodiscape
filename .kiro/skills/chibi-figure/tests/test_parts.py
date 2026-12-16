"""Part modellers (ai/parts/): margin primitives, finger chains, hair line and cranium, plinth, figure rows."""
import os
import sys
import unittest
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ai"))
from parts import sdf, fingers, hair, plinth, figure, volume, sheet, mouth  # noqa: E402
from parts.util import FA  # noqa: E402


def grid(n=41, r=1.0):
    v = np.linspace(-r, r, n)
    return np.meshgrid(v, v, indexing="ij")


class SdfTest(unittest.TestCase):
    def test_round_cone_inside_on_axis_and_outside_far(self):
        X, Y = grid()
        m = sdf.round_cone(X, Y, 0.0, (0, 0, -1), (0, 0, 1), 0.2, 0.2)
        self.assertGreater(m[20, 20], 0.19)
        self.assertLess(m[0, 0], 0)

    def test_round_cone_radius_tapers(self):
        X, Y = grid(201)
        top = (sdf.round_cone(X, Y, 0.9, (0, 0, -1), (0, 0, 1), 0.3, 0.1) > 0).sum()
        bot = (sdf.round_cone(X, Y, -0.9, (0, 0, -1), (0, 0, 1), 0.3, 0.1) > 0).sum()
        self.assertGreater(bot, 3 * top)

    def test_smooth_union_is_at_least_the_union(self):
        a, b = np.array([0.1, -0.2, 0.0]), np.array([-0.3, 0.05, 0.0])
        u = sdf.smooth_union(a, b, 0.05)
        self.assertTrue(np.all(u >= np.maximum(a, b) - 1e-12))

    def test_ellipsoid_extent(self):
        X, Y = grid(201)
        m = sdf.ellipsoid(X, Y, 0.0, (0, 0, 0), (0.5, 0.25, 0.4))
        xs, ys = np.nonzero(m > 0)
        self.assertAlmostEqual(np.abs(X[xs, ys]).max(), 0.5, delta=0.02)
        self.assertAlmostEqual(np.abs(Y[xs, ys]).max(), 0.25, delta=0.02)


class FingerTest(unittest.TestCase):
    def test_straight_finger_length(self):
        pts = fingers.finger_points((0, 0, 0), (0, 0, -1), (1, 0, 0), 0.3, curl=0)
        self.assertAlmostEqual(pts[-1][2], -0.3, places=6)

    def test_curled_finger_is_shorter_and_bends_about_its_axis(self):
        pts = fingers.finger_points((0, 0, 0), (0, 0, -1), (1, 0, 0), 0.3, curl=60)
        self.assertGreater(pts[-1][2], -0.3)
        self.assertAlmostEqual(pts[-1][0], 0.0, places=9)           # the bend stays in the plane across X
        self.assertNotAlmostEqual(pts[-1][1], 0.0, places=3)


def fake_head():
    g = SimpleNamespace()
    g.hair = {"line_front": 0.41, "line_side": 0.59, "line_back": 0.89, "brow": 0.57, "t_front": 0.05,
              "t_side": 0.07, "t_back": 0.07, "soft": 0.02,
              "cr": {"x0": 0.06, "rx": 0.38, "ry": 0.4, "z0": 0.43, "rz": 0.52}}
    return g


class HairTest(unittest.TestCase):
    def test_skin_line_goes_down_from_front_to_back(self):
        g = fake_head()
        az = np.radians([0, 45, 90, 135, 180])
        X, Y = np.cos(az), np.sin(az)
        ln = hair.line(g, X, Y)
        self.assertTrue(np.all(np.diff(ln[1:]) >= 0))
        self.assertAlmostEqual(ln[0], 0.57)
        self.assertAlmostEqual(hair.line(g, X, Y, front=0.41)[0], 0.41)

    def test_cover_and_cranium(self):
        g = fake_head()
        X, Y = np.array([0.0, -0.3]), np.array([0.0, 0.0])
        self.assertGreater(hair.cover(g, X - 1, Y, 0.1)[1], 0.99)       # the back of the crown: hair
        self.assertLess(hair.cover(g, np.array([1.0]), np.array([0.0]), 0.8)[0], 0.01)   # the cheek: none
        self.assertGreater(hair.cranium(g, np.array([0.06]), np.array([0.0]), 0.57)[0], 0.3)
        self.assertLess(hair.cranium(g, np.array([0.06]), np.array([0.0]), -0.1)[0], 0)

    def test_curls_are_round_domes_of_mean_zero(self):
        g = fake_head()
        rng = np.random.default_rng(1)
        th = rng.uniform(0, np.pi, 4000)
        X, Y, s = 0.45 * np.cos(th) - 0.1, 0.45 * np.sin(th), rng.uniform(0.0, 0.3, 4000)
        r = hair.curls(g, X, Y, s)
        self.assertLess(abs(float(r.mean())), 0.25 * hair.CURL_AMP)
        self.assertGreater(float(r.max() - r.min()), 0.8 * hair.CURL_AMP)   # proud domes, not a bumpy cap


class FillTest(unittest.TestCase):
    def test_harmonic_fill_is_smooth_and_keeps_background_out(self):
        img = np.zeros((40, 40, 3)) + 255.0                       # white background left of column 10
        img[:, 10:] = 120.0
        inside = np.zeros((40, 40), bool)
        inside[:, 10:] = True
        m = np.zeros((40, 40), bool)
        m[15:25, 10:20] = True                                    # a hole touching the background
        img[m] = 0.0
        out = volume._harmonic_fill(img, m, inside)
        self.assertLess(np.abs(out[m] - 120.0).max(), 2.0)       # no white bled in, no dark left


class PlinthTest(unittest.TestCase):
    def test_disc_between_sole_and_bottom(self):
        f = SimpleNamespace(sole=-1.5, plinth={"z_top": -1.5, "z_bot": -1.7, "r": 0.6, "y0": 0.0})
        X, Y = grid(121)
        mid = plinth.margin(f, X, Y, -1.6)
        self.assertGreater(mid[60, 60], 0)
        self.assertLess(mid[0, 60], 0)
        self.assertTrue(np.all(plinth.margin(f, X, Y, -1.4) < 0))


class FigureTest(unittest.TestCase):
    def test_landmarks_on_a_drawn_figure(self):
        """A flat-coloured chibi drawn on white: hair, face with eyes and lips, vest, arms, trousers, shoes, plinth."""
        import tempfile
        from PIL import Image, ImageDraw
        W, H = 300, 700
        im = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        d = ImageDraw.Draw(im)
        skin, hair_c, red, olive, dark = (196, 132, 92, 255), (30, 22, 20, 255), (200, 30, 35, 255), \
            (140, 140, 90, 255), (25, 25, 28, 255)
        d.ellipse([60, 10, 240, 200], fill=hair_c)                   # hair
        d.ellipse([75, 60, 225, 260], fill=skin)                     # face, chin at 260
        d.ellipse([110, 150, 125, 162], fill=hair_c)                 # eyes
        d.ellipse([175, 150, 190, 162], fill=hair_c)
        d.rectangle([138, 215, 162, 222], fill=red)                  # lips
        d.rectangle([95, 250, 205, 470], fill=red)                   # vest (joined to the chin: one figure)
        d.rectangle([60, 270, 95, 450], fill=olive)                  # sleeves (touching the vest), then hands
        d.rectangle([205, 270, 240, 450], fill=olive)
        d.rectangle([62, 450, 88, 500], fill=skin)
        d.rectangle([212, 450, 238, 500], fill=skin)
        d.rectangle([100, 470, 145, 610], fill=dark)                 # trouser legs
        d.rectangle([155, 470, 200, 610], fill=dark)
        d.rectangle([100, 470, 200, 520], fill=dark)                 # seat
        d.rectangle([90, 600, 148, 630], fill=dark)                  # shoes
        d.rectangle([152, 600, 210, 630], fill=dark)
        d.rectangle([20, 625, 280, 690], fill=dark)                  # plinth
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "fig.png")
            im.save(p)
            f = figure.measure(p)
        self.assertAlmostEqual(f.eye, 156, delta=6)
        self.assertAlmostEqual(f.mouth, 218.5, delta=4)
        self.assertGreater(f.chin, f.mouth)
        self.assertAlmostEqual(f.hem, 470, delta=3)
        self.assertAlmostEqual(f.crotch, 521, delta=4)
        self.assertGreater(f.plinth_top, f.ankle)
        self.assertTrue(np.isfinite(f.leg_c[560]).all())
        self.assertEqual(len(f.arms[0]["rows"]) > 100, True)
        self.assertAlmostEqual(f.arms[0]["cuff"], 450, delta=3)
        self.assertLess(f.leg_c[560, 0], f.cx)
        self.assertGreater(f.leg_c[560, 1], f.cx)


class VolumeTest(unittest.TestCase):
    def test_ball_meshes_closed_and_outward(self):
        G = volume.Grid(40, lo=(-0.5, -0.5), z0=-0.5, z1=0.5)
        occ = G.empty()
        for k, z in enumerate(G.zs):
            occ[:, :, k] = G.occ(0.3 - np.sqrt(G.X ** 2 + G.Y ** 2 + z * z))
        v, f, n = volume.to_mesh(G, occ, taubin=5)
        r = np.linalg.norm(v, axis=1)
        self.assertAlmostEqual(np.median(r), 0.3, delta=0.02)
        self.assertGreater(np.mean(np.sum(n * v, axis=1) > 0), 0.99)
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        _, counts = np.unique(e, axis=0, return_counts=True)
        self.assertTrue(np.all(counts == 2))

    def _ball(self):
        G = volume.Grid(30, lo=(-0.5, -0.5), z0=-0.5, z1=0.5)
        occ = G.empty()
        for k, z in enumerate(G.zs):
            occ[:, :, k] = G.occ(0.3 - np.sqrt(G.X ** 2 + G.Y ** 2 + z * z))
        v, f, _ = volume.to_mesh(G, occ, taubin=5)
        return v, f

    def test_refine_stays_closed_and_splits_the_region_only(self):
        v, f = self._ball()
        v2, f2 = volume.refine(v, f, lambda p: p[:, 0] > 0.2, levels=2)
        e = np.sort(np.concatenate([f2[:, [0, 1]], f2[:, [1, 2]], f2[:, [2, 0]]]), axis=1)
        _, counts = np.unique(e, axis=0, return_counts=True)
        self.assertTrue(np.all(counts == 2))                       # closed, no T-junction
        self.assertGreater(len(f2), len(f) * 1.1)
        far = lambda vv, ff: int((vv[ff].mean(1)[:, 0] < -0.1).sum())   # noqa: E731
        self.assertEqual(far(v2, f2), far(v, f))                   # untouched away from the region
        n0, n2 = volume.normals(v, f), volume.normals(v2, f2)
        self.assertGreater(np.mean(np.sum(n2 * v2, axis=1) > 0), 0.99)   # winding kept
        self.assertGreater(np.mean(np.sum(n0 * v, axis=1) > 0), 0.99)

    def test_front_warp_hits_the_knots_and_is_monotone(self):
        g = SimpleNamespace(knots_p=[0.0, 0.64, 0.87, 1.0], knots_f=[0.0, 0.66, 0.892, 1.0])
        w = volume.front_warp(g)
        np.testing.assert_allclose(w(g.knots_p), g.knots_f, atol=1e-9)
        s = np.linspace(-0.3, 1.3, 400)
        self.assertTrue(np.all(np.diff(w(s)) > 0))


class LowerFaceTest(unittest.TestCase):
    def test_round_chin_from_a_drawn_face(self):
        """A U-shaped face (ellipse) on white: measured rows follow it, the chin closes round to 0 at the chin."""
        H, Wd, cx, top, chin = 400, 400, 200.0, 20.0, 380.0
        fk = np.full((H, Wd), FA.BG)
        rr, cc = np.mgrid[0:H, 0:Wd]
        face = ((cc - cx) / 120.0) ** 2 + ((rr - 200.0) / 180.0) ** 2 <= 1
        fk[face] = FA.SKIN
        fm = face.copy()
        low, side_w = sheet.lower_face(fm, fk, cx, chin - top, top, chin, 0.6)
        r = int(top + 0.8 * (chin - top))
        true = 120.0 * np.sqrt(1 - ((r - 200.0) / 180.0) ** 2) / (chin - top)
        self.assertAlmostEqual(low[r], true, delta=0.01)
        rs = sorted(low)
        self.assertLess(low[rs[-1]], 0.02)                       # reaches the chin
        w = np.array([low[k] for k in rs])
        self.assertTrue(np.all(np.diff(w) <= 1e-6))              # narrows all the way down
        near = [low[k] for k in rs if (k - top) / (chin - top) > 0.95]
        self.assertGreater(max(near), 0.08)                      # a broad round chin, not a V
        self.assertGreater(side_w, low[r])


class MouthTest(unittest.TestCase):
    def test_profile_line_is_the_dent_between_the_lips(self):
        """Profile facing left: two lip bumps around rows 100 and 120, the dent at 110; the landmark sits low (118)."""
        H, Wd = 200, 200
        front = np.full(H, 60.0)
        rows = np.arange(H)
        front -= 8 * np.exp(-((rows - 100) / 5.0) ** 2) + 6 * np.exp(-((rows - 120) / 5.0) ** 2)
        pm = np.arange(Wd)[None, :] >= front[:, None]
        r = mouth.profile_line(pm, {"mouth": 118.0}, 200.0)
        self.assertAlmostEqual(r, 110, delta=2)


class SkinColourTest(unittest.TestCase):
    def test_soft_class_map_has_no_pixel_step(self):
        k = np.zeros((40, 40), int)
        k[:, 20:] = FA.SKIN
        cc = np.linspace(14, 26, 49)
        v = volume._wanted_at(k, FA.SKIN, np.full_like(cc, 20.0), cc)
        self.assertLess(float(np.abs(np.diff(v)).max()), 0.2)
        self.assertAlmostEqual(float(v[0]), 0.0, places=2)
        self.assertAlmostEqual(float(v[-1]), 1.0, places=2)

    def test_ear_back_takes_plain_skin(self):
        n = 200
        rng = np.random.default_rng(0)
        verts = np.c_[rng.normal(size=n) * 0.01, np.full(n, 0.3), rng.normal(size=n) * 0.01]
        nrm = np.zeros((n, 3))
        nrm[: n // 2, 1] = 1.0                       # facing out
        nrm[n // 2:, 1] = -1.0                       # facing the head
        col = np.full((n, 3), 180.0)
        col[n // 2:] = rng.uniform(0, 255, (n - n // 2, 3))
        faces = np.c_[np.arange(n - 2), np.arange(1, n - 1), np.arange(2, n)]
        out = volume.ear_backs(verts, faces, nrm, col)
        self.assertLess(float(out[n // 2 + 5:].std(0).max()), 5.0)


if __name__ == "__main__":
    unittest.main()


class HairlineCheckTest(unittest.TestCase):
    def test_bare_scalp_share(self):
        from parts import hairline
        rng = np.random.default_rng(0)
        d = rng.normal(size=(4000, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        skull = d * 0.4
        cover = lambda g, x, y, s, i: (s < 0.9).astype(float)          # noqa: E731  hair above z 0.1
        hair_all = d[1 - d[:, 2] * 0.4 < 0.9] * 0.42
        share, _ = hairline.exposed(None, skull, hair_all, cover)
        self.assertEqual(share, 0.0)
        hole = hair_all[hair_all[:, 0] < 0.2]                          # a bald patch where x > 0.2
        share, bare = hairline.exposed(None, skull, hole, cover)
        self.assertGreater(share, 0.05)
        self.assertTrue(np.all(skull[bare, 0] > 0.15))


class DelightTest(unittest.TestCase):
    def test_shading_is_flattened_and_hue_kept(self):
        h, w = 60, 60
        ramp = np.linspace(0.6, 1.4, w)[None, :, None]
        img = np.clip(np.array([200.0, 120.0, 80.0])[None, None, :] * ramp * np.ones((h, w, 1)), 0, 255).astype(np.uint8)
        k = np.full((h, w), FA.SKIN)
        m = np.ones((h, w), bool)
        out = volume.delight(img, k, m, (FA.SKIN,), 4.0).astype(float)
        lum = out.mean(2)
        self.assertLess(float(lum[:, 10:-10].std()), 0.25 * float(img.astype(float).mean(2)[:, 10:-10].std()))
        ratio = out[30, 30, 0] / max(out[30, 30, 1], 1)
        self.assertAlmostEqual(ratio, 200 / 120, delta=0.1)

