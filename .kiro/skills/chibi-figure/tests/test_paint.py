"""Spec 19 colouring (`pipeline/modules/paint_views.py`): registration, prior alignment, palette (bpy venv)."""
import math
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline", "modules"))
import paint_views as P  # noqa: E402


class Registration(unittest.TestCase):
    def test_best_shift_finds_the_offset(self):
        photo = np.zeros((80, 60), bool)
        photo[20:50, 10:30] = True
        model = np.zeros_like(photo)
        model[25:55, 22:42] = True                      # same box, moved by (+12, +5)
        iou, dx, dy = P.best_shift(model, photo)
        self.assertEqual((dx, dy), (-12, -5))
        self.assertAlmostEqual(iou, 1.0, places=5)

    def test_camera_frame_looks_at_the_target(self):
        loc, fwd, right, up = P.cam_frame(0, 0)
        self.assertTrue(np.allclose(loc, [0, -P.DIST, P.TARGET_Z]))
        xy, z = P.project(np.array([[0, 0, P.TARGET_Z], [1, 0, P.TARGET_Z], [0, 0, P.TARGET_Z + 1]]), (loc, fwd, right, up))
        self.assertTrue(np.allclose(xy[0], 0))
        self.assertGreater(xy[1, 0], 0)                 # +X is image right from the front
        self.assertLess(xy[2, 1], 0)                    # up is image up (rows grow downward)
        self.assertAlmostEqual(z[0], P.DIST)

    def test_parse_view(self):
        self.assertEqual(P.parse_view("rear=a@b.png@-170@18"), ("rear", "a@b.png", -170.0, 18.0, 0.0))
        self.assertEqual(P.parse_view("face=f.png@0@0@0.55"), ("face", "f.png", 0.0, 0.0, 0.55))


class Winner(unittest.TestCase):
    def test_sharper_close_view_wins_ties(self):
        w = np.array([[0.9, 0.9], [0.9, 0.0], [0.2, 0.9]])
        out = P.winner_weights(w, [1.0, 3.0], 0.75)          # view 1 is a close-up (3× the pixels)
        self.assertEqual(out[0, 0], 0.0)                       # tie on the face: the close-up alone
        self.assertAlmostEqual(out[0, 1], 0.9)
        self.assertAlmostEqual(out[1, 0], 0.9)                 # only view 0 sees it: kept
        self.assertEqual(out[2, 0], 0.0)

    def test_band_blends_near_ties(self):
        w = np.array([[1.0, 0.7]])
        out = P.winner_weights(w, [1.0, 1.0], 0.6)             # ratio 0.7: inside the band [0.2, 0.6] → kept fully
        self.assertAlmostEqual(out[0, 1], 0.7)
        out = P.winner_weights(w, [1.0, 1.0], 0.8)             # band [0.6, 0.8]: half weight
        self.assertAlmostEqual(out[0, 1], 0.35)


class Prior(unittest.TestCase):
    def test_similarity_recovers_a_transform(self):
        rng = np.random.default_rng(0)
        src = rng.normal(size=(200, 3))
        t = math.radians(30)
        r = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
        dst = 1.3 * src @ r.T + [0.2, -0.1, 0.5]
        s, r2, tr = P.similarity(src, dst)
        self.assertAlmostEqual(s, 1.3, places=6)
        self.assertTrue(np.allclose(r2, r, atol=1e-6))
        self.assertTrue(np.allclose(tr, [0.2, -0.1, 0.5], atol=1e-6))

    def test_align_prior_turns_by_the_front_difference(self):
        rng = np.random.default_rng(1)
        co = rng.uniform(-1, 1, size=(3000, 3)) * [0.6, 0.3, 1.7] + [0, 0, 1.7]   # an elongated, asymmetric blob
        co = co[co[:, 0] + 0.5 * co[:, 2] > -0.2]
        t = math.radians(-94)
        r = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
        prior = co @ r.T                                  # the same shape, front at another azimuth
        aligned, med = P.align_prior(co, prior, 94)
        self.assertLess(med, 1e-3)

    def test_read_ply_with_colours(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "m.ply")
            head = ("ply\nformat binary_little_endian 1.0\nelement vertex 2\nproperty float x\nproperty float y\n"
                    "property float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\n"
                    "property uchar alpha\nelement face 0\nproperty list uchar uint vertex_indices\nend_header\n")
            dt = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("r", "u1"), ("g", "u1"), ("b", "u1"), ("a", "u1")])
            v = np.array([(0, 1, 2, 255, 0, 0, 255), (3, 4, 5, 0, 255, 0, 255)], dt)
            with open(path, "wb") as f:
                f.write(head.encode())
                f.write(v.tobytes())
            co, col = P.read_ply(path)
            self.assertTrue(np.allclose(co, [[0, 1, 2], [3, 4, 5]]))
            self.assertTrue(np.allclose(col, [[1, 0, 0], [0, 1, 0]]))

    def test_palette_snap_moves_dull_colours_to_the_photo_shades(self):
        rng = np.random.default_rng(2)
        photo = np.r_[np.tile([[0.2, 0.5, 0.2]], (500, 1)), np.tile([[0.55, 0.55, 0.57]], (500, 1))]
        photo += rng.normal(scale=0.01, size=photo.shape)
        dull = np.array([[0.35, 0.45, 0.35], [0.6, 0.6, 0.6]])        # washed-out green, grey
        out, _ = P.palette_snap(dull, np.clip(photo, 0, 1), np.ones(len(photo)), k=2)
        self.assertLess(np.abs(out[0] - [0.2, 0.5, 0.2]).max(), 0.06)
        self.assertLess(np.abs(out[1] - [0.55, 0.55, 0.57]).max(), 0.06)


if __name__ == "__main__":
    unittest.main()
