"""Stone: whole meshes of real matter (`chibi-stone.ts`), rooted in the ground, their foot on the origin."""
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
        """One point that is not solid makes the viewer show the whole mesh as light, see-through."""
        for name, m in STONES.items():
            with self.subTest(name):
                self.assertTrue((m.look[:, 1] > 0.5).all() and (m.look[:, 3] > 0.75).all())

    def test_stone_is_rooted(self):
        """What is still under the floor is not drawn (`vUnder` in chibi-effects.ts)."""
        for name, m in STONES.items():
            with self.subTest(name):
                self.assertTrue((m.flow[:, 3] < -0.25).all())

    def test_no_ink(self):
        """Real matter, not drawing: no black shell turned inside out round a stone, and its faces look outwards."""
        for name in ("rock", "column", "needle", "crystal"):
            m = STONES[name]
            with self.subTest(name):
                a, b, c = (m.v[m.f[:, k]] for k in range(3))
                volume = (a * np.cross(b, c)).sum() / 6
                self.assertGreater(volume, 0)
                facing = (np.cross(b - a, c - a) * m.n[m.f].sum(1)).sum(1) > 0
                self.assertGreater(facing.mean(), 0.97)

    def test_stone_has_edges_and_hollows(self):
        """What makes a rock look like one before any light: worn edges paler, hollows darker, no even colour."""
        for name in ("rock", "column", "causeway", "needles", "giant"):
            m = STONES[name]
            with self.subTest(name):
                self.assertGreater(m.c[:, :3].mean(1).std() / m.c[:, :3].mean(), 0.08)
                self.assertGreater(m.flow[:, 0].max(), 0.10 if name == "rock" else 0.15)       # a boulder is round: small hollows only

    def test_few_meshes_for_many_bursts(self):
        from motion.clip import Clip
        c = Clip("x", ("x", "x"), "attack", 2.0)
        for k in range(12):
            ea.burst(c, 0.1, (0, 0, 0), seed=k, n=10 + k)
        self.assertLessEqual(len({id(e[0]) for e in c.effects if (e[0].flow[:, 3] < -0.25).all()}), 5)

    def test_what_she_stands_on_is_one_high(self):
        for name in ("column", "causeway"):
            self.assertAlmostEqual(STONES[name].v[:, 1].max(), 1.0, delta=0.06)


if __name__ == "__main__":
    unittest.main()
