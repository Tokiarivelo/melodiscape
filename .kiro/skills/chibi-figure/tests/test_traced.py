"""The traced face (task 2.50): lines read on a drawing land on the head where the drawing has them, the eye is flush, the face is scored alone."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
import bpy  # noqa: E402,F401
from morpho import facescore  # noqa: E402
from morpho.cast import gen10, gen9, stage, traced  # noqa: E402

F = gen9.FACE


class Traced(unittest.TestCase):
    def test_points_land_on_the_head_under_the_drawing(self):
        pts = np.array([[440, 533], [636, 525], [534, 634], [527, 583]], float)
        q = F.lay(pts)
        self.assertLess(np.abs(F.to(q) - pts).max(), 1.5)
        self.assertLess(np.abs(F.bald(q)).max(), 3)

    def test_eyes_are_open_flush_and_measured_apart(self):
        for s in ("r", "l"):
            c = F.ball[s][0]
            y = c[1] + np.arange(-12, 12, 0.25)
            P = np.stack([0 * y + c[0], y, 0 * y + c[2]], 1)
            ball, lids = [y[np.flatnonzero(f(P) < 0)[0]] for f in (lambda q: F.eyeball(q, s), F.smooth_skin)]
            self.assertTrue(1 < ball - lids < 5, (s, ball - lids))
            self.assertGreater(F.skin_field(c[None])[0], 0)
        self.assertNotEqual(F.J["eyes"]["r"]["iris"], F.J["eyes"]["l"]["iris"])

    def test_the_iris_is_where_it_is_drawn(self):
        for s in ("r", "l"):
            x, y, rx, _ = F.J["eyes"][s]["iris"]
            c = F.eye_colour(F.lay(np.array([[x - 0.75 * rx, y + 8], [x - 1.12 * rx, y + 8]])), s)
            self.assertGreater(c[1].sum(), c[0].sum() * 1.5)

    def test_every_line_is_a_part_on_the_skin(self):
        names = [n for n, *_ in F.lines()]
        self.assertEqual(sorted(names), sorted(["lash_r", "lash_l", "crease_r", "crease_l", "brow_r", "brow_l", "mouth"]))
        for n, f, _, pts in F.lines():
            m = pts.mean(0) if n[:4] == "brow" else pts[len(pts) // 2]
            self.assertLess(np.abs(F.bald(m[None])[0]), 12, n)

    def test_rows_are_true_distances(self):
        d = traced.Rows([(-60, 40, -50, 50), (0, 60, -60, 60), (60, 40, -50, 50)], 2.0)
        self.assertAlmostEqual(d(np.array([[70.0, 0, 0]]))[0], 10, delta=1.5)
        self.assertAlmostEqual(d(np.array([[0.0, -52, 0]]))[0], -8, delta=1.5)

    def test_a_double_point_is_a_corner(self):
        a = traced.closed([(0, 0), (0, 0), (10, 5), (20, 0), (20, 0), (10, -5)])
        self.assertLess(np.linalg.norm(a - [20, 0], axis=1).min(), 0.6)

    def test_optional_features_leave_the_first_face_alone(self):
        self.assertFalse({"lips", "wing", "nose_size", "nostril"} & set(F.J))
        names = [n for n, *_ in gen10.FACE.lines()]
        self.assertFalse([n for n in names if n.startswith("crease")])
        self.assertTrue([n for n, *_ in F.lines() if n.startswith("crease")])

    def test_drawn_lips_stand_out_and_are_painted(self):
        G = gen10.FACE
        lip, chin = G.lay(np.array([(385, 648), (385, 668)], float))
        c = G.colour(np.array([lip, chin]))
        self.assertGreater(c[0, 0] / c[0, 1], c[1, 0] / c[1, 1] * 1.15)
        n = np.array([0, -1, 0.0])
        self.assertLess(G.skin_field((lip + n * 1.5)[None])[0], 0)

    def test_the_captain_lies_on_his_drawing(self):
        q = np.array([(300, 300), (610, 367), (250, 600)], float)
        P = np.stack([gen10.at(x, y, -120.0) for x, y in q])
        self.assertLess(np.abs(gen10.b_px(P) - q).max(), 7)                                # 6 units: `at` leaves the perspective out, the fields go through the camera

    def test_the_figure_keeps_the_drawings_pose(self):
        self.assertTrue(np.allclose(gen9.HEAD @ gen9.HEAD.T, np.eye(3)))
        self.assertLess((gen9.HEAD @ [0, -1, 0])[0], -0.15)                          # turned to the image's left


    def test_full_cheeks_and_a_shifted_jaw(self):
        plain, full = traced.Rows([(-50, 60, -50, 50), (50, 60, -50, 50)]), traced.Rows([(-50, 60, -50, 50, 3.4, 8), (50, 60, -50, 50, 3.4, 8)])
        corner = np.array([[50.0, -42, 0]])
        self.assertGreater(plain(corner)[0], 0)
        self.assertLess(full(corner)[0], 0)                                             # the front quarter is fuller
        self.assertLess(full(np.array([[66.0, 0, 0]]))[0], 0)                          # and the row has moved with its middle
        self.assertGreater(full(np.array([[-60.0, 0, 0]]))[0], 0)

    def test_a_stage_builds_only_what_it_is_asked(self):
        st = stage.Stage()
        st.only, st.skip = ("coat", "cuff"), ("cuff_l",)
        self.assertEqual([n for n in ("coat", "cuff_l", "cuff_r", "hair") if st.takes(n)], ["coat", "cuff_r"])


class FaceScore(unittest.TestCase):
    def test_a_moved_mouth_is_seen(self):
        im = np.full((120, 160, 3), 220.0)
        im[60:64, 50:110] = 60
        b = np.roll(im, 5, 0)
        same, moved = [facescore.compare(im, k, {"mouth": (30, 40, 130, 90)}) for k in (im, b)]
        self.assertEqual(same["mouth"], 0)
        self.assertGreater(moved["mouth"], 2)
        self.assertEqual(same["colour"], 0)


if __name__ == "__main__":
    unittest.main()
