"""morpho: the anatomical modeller's volumes and cloth, on the real measures (no Blender needed)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ai"))
from morpho import cloth, hair, hand, head, kit  # noqa: E402


def open_edges(faces):
    e = np.sort(np.concatenate([f[:, [i, (i + 1) % f.shape[1]]] for f in faces for i in range(f.shape[1])]), 1)
    _, n = np.unique(e, axis=0, return_counts=True)
    return int((n != 2).sum())


class Kit(unittest.TestCase):
    def test_sparse_mesh_is_a_closed_sphere(self):
        v, f = kit.mesh(lambda P: kit.ell(P, (3, 0, 0), (20, 20, 20)), (-30, -30, -30), (36, 30, 30), 1.0)
        r = np.linalg.norm(v - [3, 0, 0], axis=1)
        self.assertLess(np.abs(r - 20).max(), 0.05)
        self.assertEqual(open_edges([f]), 0)

    def test_smooth_union_only_adds(self):
        a, b = np.random.default_rng(1).normal(0, 9, (2, 500))
        u = kit.sun(a, b, 4)
        self.assertTrue((u <= np.minimum(a, b) + 1e-9).all() and (u >= np.minimum(a, b) - 1.01).all())

    def test_sheet_is_closed(self):
        x, y = np.meshgrid(np.arange(6.0), np.arange(5.0))
        _, f = kit.sheet(np.stack([x, y, 0 * x], -1), 0.4)
        self.assertEqual(open_edges([f]), 0)


class Head(unittest.TestCase):
    def surface(self, x, z):
        return cloth.front_of(lambda P: head.skin(P, ears=False), np.atleast_1d(float(x)), np.atleast_1d(float(z)), 0.0, -90, 60)[0]

    def test_profile_follows_the_panel(self):
        for z, y in head.LINE[1:-3]:                              # forehead, nasion, nose tip, both lips, chin: read on the profile
            self.assertAlmostEqual(self.surface(0, z), y, delta=1.6, msg="z %.1f" % z)

    def test_face_is_as_wide_as_the_front_panel(self):
        for z in (0, -20, -40, -60, -80, -100, -120):            # between the eye and the ear, cheeks, jaw
            x, y = np.meshgrid(np.arange(60, 160, 0.5), np.arange(0, 126, 3.0))
            d = head.skin(np.c_[x.ravel(), y.ravel(), 0 * x.ravel() + z], ears=False).reshape(x.shape)
            self.assertAlmostEqual(x[0][(d < 0).any(0)][-1], dict(head.WIDTH)[z], delta=2, msg="z %d" % z)

    def test_nose_leads_lips_and_the_lips_part(self):
        self.assertLess(self.surface(0, -44.5), self.surface(0, -83) - 2)
        self.assertGreater(self.surface(0, -98.5), max(self.surface(0, -83), self.surface(0, -107)) + 3)

    def test_the_eye_runs_back_to_the_temple(self):
        """The ball fills the lids up to the outer corner, which lies well behind the iris; nothing dark shows in between."""
        x = np.linspace(head.LID[0, 0] + 5, head.LID[-1, 0] - 3, 12)
        front = [cloth.front_of(lambda P: head.eyeball(P, 1), np.array([a]), np.array([0.0]), 0.0, -40, 40)[0] for a in x]
        self.assertGreater(front[-1] - min(front), 14)
        P = np.c_[x, np.array(front) + 1, 0 * x]
        self.assertTrue((hair.cap(P) > 0).all())

    def test_eyes_are_open_and_the_ball_shows(self):
        P = np.array([[s * head.EYE["iris_x"], head.EYE["y"] - head.EYE["r"], 0.0] for s in (-1, 1)])
        self.assertTrue((head.skin(P) > 0).all())
        self.assertTrue(all(abs(head.eyeball(P[[i]], s)[0]) < 4 for i, s in enumerate((-1, 1))))

    def test_hair_grows_on_the_crown_not_the_face(self):
        P = np.array([[0, 100, 216], [0, 240, 80], [0, -45, 60], [60, -20, -60.0]])
        e = hair.edge(P)
        self.assertTrue((e[:2] > 20).all() and (e[2:] < 0).all())


class Body(unittest.TestCase):
    def test_vest_is_closed_and_fits_the_panel(self):
        v, faces, c = cloth.vest(nu=252, nv=120)
        self.assertEqual(open_edges(faces), 0)
        self.assertEqual(len(v), len(c))
        self.assertTrue(-168 < v[:, 0].min() < -148 and 156 < v[:, 0].max() < 176)

    def test_collar_lies_on_the_vest(self):
        self.assertLess(cloth.trunk_field(np.array([[4, 0, 450.0]]))[0], -50)
        self.assertGreater(cloth.trunk_field(np.array([[4, -160, 450.0]]))[0], 20)

    def test_five_fingers(self):
        self.assertEqual(len(hand.FINGERS) + 1, 5)
        for j in hand.FINGERS + [hand.THUMB]:
            p = np.array(j)[:, :3] + [cloth.CX, 0, 0]
            self.assertTrue((hand.skin(p) < 0).all())           # every joint inside the flesh
        gap = np.array([[150 + cloth.CX, -24, 251.0]])           # daylight between the thumb and the index
        self.assertGreater(hand.skin(gap)[0], 0)

    def test_legs_apart_and_feet_on_the_floor(self):
        self.assertGreater(cloth.trousers(np.array([[cloth.CX, 0, 160.0]]))[0], 0)
        for s in (-1, 1):
            v, _ = kit.mesh(lambda P: cloth.sole(P, s), *sorted_box(s), 3.0)
            self.assertAlmostEqual(v[:, 2].min(), cloth.FOOT["floor"], delta=0.6)


def sorted_box(s):
    lo, hi = sorted((cloth.CX + s * 15, cloth.CX + s * 200))
    return (lo, -150, -26), (hi, 80, 10)


if __name__ == "__main__":
    unittest.main()
