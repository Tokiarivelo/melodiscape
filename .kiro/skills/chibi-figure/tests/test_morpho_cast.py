"""The other characters of the morpho modeller: hands, crease wash and the collar's opening (skipped without Blender)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ai"))
try:
    import bpy  # noqa: F401
    from morpho import hand, kit  # noqa: E402
    from morpho.cast import stage  # noqa: E402
except ImportError:
    bpy = None


@unittest.skipIf(bpy is None, "needs bpy")
class Cast(unittest.TestCase):
    def test_wash_darkens_creases_not_crests(self):
        def two(P):
            return np.minimum(kit.ell(P, (-18, 0, 0), (20, 20, 20)), kit.ell(P, (18, 0, 0), (20, 20, 20)))
        v = np.array([[-38.0, 0, 0], [-1.0, 10.5, 0]])          # far side of a ball, the groove between both
        w = stage.wash(two, v, 0.6)
        self.assertGreater(w[0], 0.95)
        self.assertLess(w[1], w[0] - 0.1)

    def test_drawn_toy_face_options(self):
        from morpho.cast import gen2, gen3
        self.assertEqual((gen2.FACE.line, gen2.FACE.soft, gen2.FACE.flat, gen2.FACE.gaze), (False, False, 2.0, 0.0))    # the options leave the shield hero as he was
        F = gen3.FACE
        for s in (-1, 1):
            b = F.face * [s, 1, 1]
            v, _ = kit.mesh(lambda P: F.eyeball(P, s), tuple(b - gen3.EYE_BOX), tuple(b + gen3.EYE_BOX), 3.0)
            out = v[(F.skin_field(v) > 1.5) & (v[:, 1] < 0)]
            self.assertLess(np.abs(out - b)[:, [0, 2]].max(), gen3.EYE_BOX - 5)                                           # what shows is never cut by the meshing box
            self.assertGreater(len(out), 200)                                                                            # the eye shows
            self.assertLess(F.opening(out).max(), 6)                                                                     # and only inside its opening (units beyond the lid), not at the temple
        r = [gen3.FACE.LOOK[s][0] for s in (-1, 1)]
        self.assertGreater(min(r), 0)                                                                                    # both eyes look the same way, each by its own amount
        self.assertNotEqual(*r)

    def test_drawn_paint_bends_onto_its_pins_and_never_blurs_to_black(self):
        import json
        from morpho import drawnpaint as D
        J = json.load(open(os.path.join(os.path.dirname(D.__file__), "cast", "gen3-pins.json")))
        p = np.array(J["pins"])
        gap = np.linalg.norm(D.bend(p)(p[:, 2:]) - p[:, :2], axis=1)
        self.assertLess(np.median(gap), 8)
        im, m = np.full((60, 200, 3), 0.5), np.zeros((60, 200), bool)
        m[20:30, 5:15] = True
        self.assertGreater(D.blurred(im, m, 3).min(), 0.45)                                                               # far from any known pixel too

    def test_drawn_steel_mirrors_a_room_by_direction(self):
        """What stands to the right of the camera shows on the steel turned half way to it, and a tone is averaged without drifting."""
        import tempfile
        from PIL import Image
        from morpho import drawnpaint as D
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "room.png")
            D.room(lambda m: np.repeat((0.5 + m[:, :1]) * 1.0, 3, 1), f, 64)                                              # brighter where the steel looks right
            a = np.asarray(Image.open(f)).astype(int)[32, :, 0]
        self.assertGreater(a[64], a[0] + 60)                                                                             # the middle column is world +x (right), the edges -x
        o = bpy.data.objects.new("t", bpy.data.meshes.new("t"))
        o.data.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)], [], [(0, 1, 3, 2)])
        e = D.even(o, np.array([0.0, 1, 0, 1]))
        self.assertTrue(0.2 < e.min() < e.max() < 0.8)

    def test_the_two_front_locks_are_not_one_mirrored(self):
        from morpho.cast import gen3
        a, b = (np.array(gen3.FRONT_LOCK[s], float) for s in (1, -1))
        self.assertLess(b[-1, 0], b[len(b) // 2, 0] - 20)                                                                # the far one flicks out at its tip
        self.assertLess(abs(a[-1, 0] - a[len(a) // 2, 0]), 30)                                                           # the near one falls straight
        x, y, z, r = a[8]
        self.assertGreater(gen3.SKULL.skin_field(np.array([[x, y, z]]))[0] + r, 0)                                       # and shows on the cheek instead of sinking into it

    def test_helmet_patterns_are_laid_along_the_surface(self):
        from morpho.cast import gen3
        for name in ("ARCH", "BACK_ARCH"):
            q = np.array(gen3.wrapped(name))
            self.assertEqual(len(q), len(getattr(gen3, name)))
            self.assertTrue((np.diff(q[:, 0]) > 0).all())                                                                # further round at each point: no fold, no tear
        P = np.array([[0.0, -300, 60], [0, -300, 40]])
        d = gen3.rim(P)
        self.assertAlmostEqual(d[1] - d[0], 20, delta=2)                                                                 # flat edge: plain height
        a = np.radians(87)
        s = np.array([[240 * np.sin(a), 20 - 240 * np.cos(a), -100.0]])
        e = kit.pchip(*np.array(gen3.RIM, float).T, 87) + 100
        self.assertLess(abs(gen3.rim(s)[0]), 0.5 * abs(e))                                                               # steep edge: the distance square to it, much less than the height

    def test_the_hammer_hand_closes_round_the_handle(self):
        from morpho.cast import gen3
        H = gen3.HANDLE
        side = np.cross(H, [0, 0, 1.0])
        side /= np.linalg.norm(side)
        up = np.cross(H, side)
        t = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        ring = gen3.HAND_R + H * 4 + 30 * (np.cos(t)[:, None] * side + np.sin(t)[:, None] * up)
        self.assertGreater((gen3.grasp(ring) < 0).mean(), 0.95)

    def test_wings_are_nearly_as_deep_as_wide(self):
        from morpho.cast import gen3
        v, _ = kit.mesh(gen3.wing, (-425, -80, 20), (425, 110, 418), 4.0)
        r = v[(v[:, 0] > 0) & (np.abs(v[:, 2] - 200) < 6)]
        self.assertGreater(np.ptp(r[:, 1]), 0.7 * np.ptp(r[:, 0]))

    def test_fist_is_shorter_than_the_relaxed_hand(self):
        def reach(*pose):
            v, _ = kit.mesh(lambda P: hand.skin(P, *pose), (90, -90, 180), (230, 80, 360), 4.0)
            return v[:, 2].min()
        self.assertGreater(reach(hand.FIST, hand.FIST_THUMB), reach() + 5)

    def test_a_fist_shows_no_finger_nail(self):
        self.assertEqual(hand.nails(hand.FIST, hand.FIST_THUMB), [])

    def test_ears_are_rooted_in_the_skull(self):
        """A raked ear once floated beside the head and was dropped from the print file."""
        from unittest import mock
        from scipy.ndimage import label
        from morpho import head
        g = np.stack(np.meshgrid(np.arange(60, 190, 3.0), np.arange(60, 215, 3.0), np.arange(-105, 45, 3.0), indexing="ij"), -1)
        for rake, drop in ((head.EAR_RAKE, head.EAR_DROP), ((0.0, 2.0), 6.0)):                    # generation 8, generation 5
            with mock.patch.multiple(head, EAR_RAKE=rake, EAR_DROP=drop):
                _, n = label((head.skin(g.reshape(-1, 3)) < 0).reshape(g.shape[:3]))
            self.assertEqual(n, 1)


if __name__ == "__main__":
    unittest.main()
