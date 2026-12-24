"""The control board, its cameras and the owner's chibi: what each once got wrong (skipped without Blender)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ai"))
try:
    import bpy  # noqa: F401
    from PIL import Image, ImageDraw
    from morpho import boards, hair, head, oval, paint, posefit  # noqa: E402
except ImportError:
    bpy = None

OWN = ("NOSE", "EAR_ROOT", "EAR_SIZE", "EAR_RAKE", "EAR_DROP", "EAR_U", "EAR_N", "EYE", "LID", "LINE", "WIDTH", "MIDFACE", "HAIRLINE", "SHAPE", "TILT", "EAR_Y")


def keep():
    """The child's tables: a character module writes its own over them."""
    own = ((head, OWN), (hair, ("STYLE", "RING", "FIT", "FRONT", "FADE", "FRINGE", "MORE")), (paint, ("MOUTH", "NOSTRIL", "FACE_HALF", "FRONT_TO")),
           (oval, ("ROWS", "LINE", "CROWN", "NOSE", "LIPS", "NECK", "NECK_FLAT", "CHEST", "FOLD", "RELIEF")))
    return {(m, k): getattr(m, k) for m, ks in own for k in ks}


def restore(kept):
    for (m, k), v in kept.items():
        setattr(m, k, v)
    head.residue.cache_clear()
    sys.modules.pop("morpho.cast.gen5", None)


@unittest.skipIf(bpy is None, "needs bpy")
class Boards(unittest.TestCase):
    def test_the_nearest_point_wins(self):
        uv = np.array([[2.5, 2.5], [2.5, 2.5]])
        im = boards.splat(uv, np.array([5.0, 1.0]), np.array([boards.DARK, boards.SKIN]), (6, 6))
        self.assertEqual(im[2, 2], boards.SKIN)

    def test_a_front_camera_looks_along_y_and_a_side_one_along_x(self):
        p = np.array([[10.0, 20, 30]])
        x, z, _ = boards.look(p, 0, 0, 0)
        self.assertTrue(np.allclose((x[0], z[0]), (10, 30)))
        x, z, _ = boards.look(p, 90, 0, 0)
        self.assertTrue(np.allclose((x[0], z[0]), (20, 30)))

    def test_white_between_the_legs_is_ground_and_an_eye_is_not(self):
        im = Image.new("RGB", (200, 200), (250, 250, 250))
        d = ImageDraw.Draw(im)
        d.rectangle((40, 20, 160, 180), fill=(40, 36, 38))
        d.rectangle((85, 110, 115, 170), fill=(250, 250, 250))
        d.rectangle((60, 40, 68, 46), fill=(250, 250, 250))
        c = boards.drawn(im)
        self.assertEqual(c[140, 100], boards.GROUND)
        self.assertNotEqual(c[43, 64], boards.GROUND)

    def test_missing_and_extra_have_their_own_colours(self):
        a, b = np.array([[1, 0, 1]]), np.array([[0, 1, 1]])
        d = boards.difference(a, b)[0]
        self.assertGreater(d[0][0], d[0][2])                    # missing on the model: red
        self.assertGreater(d[1][2], d[1][0])                    # sticks out: blue


@unittest.skipIf(bpy is None, "needs bpy")
class Gen5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib
        cls.kept = keep()
        cls.who = importlib.import_module("morpho.cast.gen5")       # writes his tables over the child's: put back after

    @classmethod
    def tearDownClass(cls):
        restore(cls.kept)

    def test_the_chin_turns_with_the_eyes(self):
        """The turn faded out from z = -125: a chin at -180 stayed behind, and one cheek was missing."""
        w = self.who
        o = w.pose(np.zeros((1, 3)))[0]
        x = [(w.pose(np.array([[100.0, 0, z], [0, 0, z]])) @ [0, 1, 0]) for z in (0, -190)]
        self.assertAlmostEqual(x[0][0] - x[0][1], x[1][0] - x[1][1], delta=1.0)
        self.assertEqual(o.shape, (3,))

    def test_unpose_undoes_the_pose(self):
        p = np.random.default_rng(0).uniform(-150, 150, (200, 3))
        self.assertLess(np.abs(posefit.unpose(self.who, self.who.pose(p)) - p).max(), 0.01)

    def test_a_lifted_point_is_seen_where_it_was_read(self):
        q = self.who.lift([(12, -110, 500, 20)])[0]
        self.assertAlmostEqual(self.who.seen(np.array([q[:3]]))[0, 2], 500, delta=1e-6)

    def test_the_jaw_is_not_pressed_into_the_collar(self):
        w = self.who
        jaw = np.array([[-105.0, 40, -110], [105, 40, -110], [0, -30, -186]])
        p = w.pose(jaw)
        self.assertLess(np.abs(w.under_collar(p, jaw) - p).max(), 1.0)

    def test_what_is_not_the_cheek_is_left_out_of_the_photo(self):
        """The far ear drawn beside a turned cheek was projected on the cheek as a scar."""
        import tempfile
        im = np.full((400, 400, 3), (214, 140, 95), np.uint8)
        im[:, :110] = (255, 190, 140)                                 # another skin, left of x = -90
        with tempfile.TemporaryDirectory() as t:
            path = os.path.join(t, "face.png")
            Image.fromarray(im).save(path)
            seen = [paint.FacePhoto(path, 200, 200, 0.0, drop=d).at(np.array([-100.0]), np.array([-20.0]))[0] for d in (None, lambda X, Z: X < -86)]
            want = paint.FacePhoto(path, 200, 200, 0.0).at(np.array([80.0]), np.array([-20.0]))[0]
        self.assertGreater(np.abs(seen[0] - want).max(), 1.3 * np.abs(seen[1] - want).max())

    def test_springs_are_curls_standing_on_the_scalp(self):
        n = np.repeat(np.array([[0.0, 0, 1]]), 3, 0)
        P, u = hair.springs(np.zeros((3, 3)), n, np.full(3, 20.0), np.full(3, 8.0), np.full(3, 1.5), 4, np.random.default_rng(0), 16)
        self.assertEqual(P.shape[1:], (16, 3))
        self.assertGreater(P[..., 2].max(), 12)
        self.assertGreater(np.ptp(P[..., 0]), 8)


if __name__ == "__main__":
    unittest.main()
