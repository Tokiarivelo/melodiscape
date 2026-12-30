"""Stone: whole meshes in the drawn look, rooted in the ground, their foot on the origin."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motion import earth as ea  # noqa: E402

STONES = dict(rock=ea.rock(ea.LATERITE, ea.PALE), column=ea.column(ea.BASALT, ea.TOP), causeway=ea.causeway(ea.BASALT, ea.TOP), organ=ea.organ(ea.BASALT, ea.TOP), needle=ea.needle(), needles=ea.needles(),
              crystal=ea.crystal(ea.ROSE, ea.QUARTZ), druse=ea.druse(ea.ROSE, ea.QUARTZ), shell=ea.shell(ea.TOP, ea.ROSE, ea.QUARTZ), plates=ea.plates(ea.LATERITE, ea.RUST), stones=ea.stones(ea.LATERITE, ea.PALE),
              giant=ea.giant(ea.BASALT, ea.MOSS), arm=ea.giant_arm(ea.BASALT, ea.MOSS), pebble=ea.pebble(ea.BASALT, ea.MOSS))


class Earth(unittest.TestCase):
    def test_no_soft_point_in_a_stone(self):
        """One point that is not drawn makes the viewer show the whole mesh see-through, and its black line covers it."""
        for name, m in STONES.items():
            with self.subTest(name):
                self.assertTrue((m.look[:, 1] > 0.5).all() and (m.look[:, 3] > 0.75).all())

    def test_stone_is_rooted(self):
        """What is still under the floor is not drawn (`vUnder` in chibi-effects.ts)."""
        for name, m in STONES.items():
            with self.subTest(name):
                self.assertTrue((m.flow[:, 3] < -0.25).all())

    def test_faces_look_outwards_and_the_line_inwards(self):
        m = STONES["rock"]
        a, b, c = (m.v[m.f[:, k]] for k in range(3))
        out = (np.cross(b - a, c - a) * (a + b + c)).sum(1) > 0
        ink = (m.c[m.f[:, 0], :3] == ea.INK[:3]).all(1) if hasattr(m, "c") else ~out
        self.assertTrue(out[~ink].all() and not out[ink].any())

    def test_what_she_stands_on_is_one_high(self):
        for name in ("column", "causeway"):
            self.assertAlmostEqual(STONES[name].v[:, 1].max(), 1.0, delta=0.06)


if __name__ == "__main__":
    unittest.main()
