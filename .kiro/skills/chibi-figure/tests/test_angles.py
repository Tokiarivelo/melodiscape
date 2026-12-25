"""The true angle of a drawing, the head drawn from its outlines and what is borrowed from an image-to-3D head (skipped without Blender)."""
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "ai"), os.path.dirname(__file__)]
try:
    import bpy  # noqa: F401
    from morpho import head, prior, rectify, turn  # noqa: E402
    from morpho.angles import solve
except ImportError:
    bpy = None

HALF = {"eye_in": 38.0, "eye_out": 86.0, "mouth": 48.0, "ear": 128.0, "nose": 0.0, "lip": 0.0, "chin": 0.0}
DEEP = {"eye_in": -5.0, "eye_out": 14.0, "mouth": -4.0, "ear": 95.0, "nose": -60.0, "lip": -44.0, "chin": -28.0}


def drawings(angles):
    """What each view of one head would show: u = cos(a) x + sin(a) y."""
    views = {}
    for name, a in angles.items():
        t, pts = np.radians(a), {}
        for n, h in HALF.items():
            for s, sign in (("-", -1), ("+", 1)) if h else (("", 0),):
                pts[n + s] = float(np.cos(t) * sign * h + np.sin(t) * DEEP[n] + 7)
        views[name] = {"start": {"face": 0, "quarter": -35, "side": 90}[name], "points": pts}
    return {"half": HALF, "depth": DEEP, "views": views}


@unittest.skipIf(bpy is None, "needs bpy")
class Angles(unittest.TestCase):
    def test_a_tilted_profile_is_found_out(self):
        """The sheet's profile was drawn from 66 degrees and read as 90: the nose came out flat."""
        want = {"face": 2.0, "quarter": -27.0, "side": 66.0}
        ang, y, miss, _ = solve(drawings(want))
        for n, a in want.items():
            self.assertAlmostEqual(ang[n], a, delta=1.5)
        self.assertAlmostEqual(y["ear"] - y["nose"], DEEP["ear"] - DEEP["nose"], delta=6)
        self.assertLess(max(miss.values()), 1.0)


@unittest.skipIf(bpy is None, "needs bpy")
class Oval(unittest.TestCase):
    """The owner's head: no bump on a cheek at any angle, a nose that stands out."""

    @classmethod
    def setUpClass(cls):
        import importlib
        from test_boards import keep, restore
        cls.kept, cls.restore = keep(), staticmethod(restore)
        cls.who = importlib.import_module("morpho.cast.gen5")
        cls.p, cls.n = turn.points(*turn.clay(cls.who, 3.4), density=3.0)

    @classmethod
    def tearDownClass(cls):
        cls.restore(cls.kept)

    def test_no_bump_on_the_cheek(self):
        box = (-190, 190, -190, 170)
        for az in (-60, -45, -27, 20, 35, 50):
            _, mask = turn.view(self.p, self.n, az, 0, 1.3, box)
            z = np.arange(-125, -30, 4.0)                                                  # the far cheek, from under the eye to the jaw
            i = ((box[3] - z) * 1.3).astype(int)
            x = np.array([np.flatnonzero(mask[r])[0 if az > 0 else -1] for r in i]) * (-1 if az > 0 else 1) / 1.3
            bend = np.diff(np.convolve(x, np.ones(3) / 3, "valid"), 2)                      # a cheek is convex; a bump is a hollow beside a hill
            self.assertLess(bend.max(), 2.2, "a dent in the far cheek at %d" % az)

    def test_the_nose_stands_out(self):
        q = np.c_[np.zeros(400), np.linspace(-90, 20, 400), np.zeros(400)]
        front = []
        for z in (-54, -20, -84):
            q[:, 2] = z
            front.append(q[np.argmax(head.skin(q) < 0), 1])
        self.assertLess(front[0], front[1] - 14)                                            # the tip before the bridge
        self.assertLess(front[0], front[2] - 6)                                             # and before the lip's root

    def test_the_face_photo_lies_on_the_sculpted_mouth(self):
        """The photo kept the scale of a head that no longer exists: lips painted 7 units under the lips."""
        import inspect
        src = inspect.getsource(self.who.build)
        self.assertNotIn("K * 231.4 / size", src)


@unittest.skipIf(bpy is None, "needs bpy")
class Prior(unittest.TestCase):
    def test_the_generated_head_faces_us(self):
        with tempfile.TemporaryDirectory() as t:
            path = os.path.join(t, "a.obj")
            with open(path, "w") as f:
                f.write("v 0.5 0 0 1 0 0\nv 0 0.4 0 0 1 0\nv 0 0 0.3 0 0 1\nf 1 2 3\n")
            v, tri, c = prior.load(path)
        self.assertTrue(np.allclose(v, [[0, -0.5, 0], [0.4, 0, 0], [0, 0, 0.3]]))            # its +x is our front (-y)
        self.assertEqual(tri.tolist(), [[0, 1, 2]])
        self.assertTrue(np.allclose(c, np.eye(3)))

    def test_nose_mouth_and_hair_are_not_borrowed(self):
        w = prior.trust(np.array([0.0, 0, 0, 30, 0]), np.array([-60.0, -100, -150, 30, 95]))
        self.assertTrue(np.allclose(w[[0, 1, 2, 4]], 0, atol=0.05))
        self.assertGreater(w[3], 0.8)

    def test_only_what_the_heads_agree_on_is_kept(self):
        """One generation's own noise must not reach the face."""
        z, x = np.mgrid[100:-175:-1, -125:125]
        flat, brow = np.zeros(z.shape), -4.0 * np.exp(-((z - 28) / 10) ** 2)
        odd = -4.0 * np.exp(-(np.hypot(np.abs(x) - 70, z + 40) / 9) ** 2)
        with tempfile.TemporaryDirectory() as t:
            for i, extra in enumerate((0, odd, 0)):
                os.makedirs(os.path.join(t, str(i)))
                np.savez(os.path.join(t, str(i), "depth.npz"), model=flat, prior=brow + extra)
            table, _ = prior.teach([os.path.join(t, str(i)) for i in range(3)])
        rows, zs = np.array(table["rows"]), table["z0"] + table["step"] * np.arange(len(table["rows"]))
        self.assertGreater(rows[np.argmin(abs(zs - 28)), 4], 1.0)                           # forward at the brow
        self.assertLess(abs(rows[np.argmin(abs(zs + 40)), 12]), 0.5)                        # nothing where only one head had it


@unittest.skipIf(bpy is None, "needs bpy")
class Rectify(unittest.TestCase):
    def test_a_hidden_point_gets_no_colour(self):
        u, z = np.zeros(2), np.zeros(2)
        see = rectify.visible(u, z, np.array([0.0, 60.0]), 1.0, -10, 10, (20, 20))
        self.assertEqual(see.tolist(), [True, False])


if __name__ == "__main__":
    unittest.main()
