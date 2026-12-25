"""python -m unittest discover -s tests   (from .kiro/skills/chibi-animate/, any Python with numpy, scipy and Pillow; about 20 s)"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motion import fx, glb, play, skeleton, turns  # noqa: E402
from motion.cast import hammer, ondin, ravinala  # noqa: E402
from motion.clip import FPS, effect_tracks  # noqa: E402

CAST = dict(ravinala=ravinala, ondin=ondin, hammer=hammer)
KINDS = {"idle", "entrance", "attack", "power", "ultimate", "hit", "victory"}


def solved(who):
    m = CAST[who]
    rig = skeleton.build(m.SKELETON)
    return rig, [(c, *c.poses(rig, getattr(m, "SPRINGS", ()))) for c in m.clips()]


class Turns(unittest.TestCase):
    def test_a_turn_then_its_inverse_is_none(self):
        q, v = turns.euler((20, -50, 130)), np.array([0.3, -0.2, 0.9])
        np.testing.assert_allclose(turns.spin(turns.inv(q), turns.spin(q, v)), v, atol=1e-9)

    def test_between_brings_one_direction_on_the_other(self):
        a, b = turns.unit(np.array([1.0, 2, 3])), turns.unit(np.array([-2.0, 0.1, 1]))
        np.testing.assert_allclose(turns.spin(turns.between(a, b), a), b, atol=1e-6)


class Moves(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = {w: solved(w) for w in CAST}

    def each(self):
        for who, (rig, rows) in self.all.items():
            for c, ch, X, Q in rows:
                self.told = who + " " + c.name
                yield rig, c, ch, X, Q

    def test_every_figure_has_the_whole_set(self):
        for who, (_, rows) in self.all.items():
            self.assertEqual({c.kind for c, *_ in rows}, KINDS, who)
            self.assertEqual(sum(c.kind == "power" for c, *_ in rows), 2, who)

    def test_a_clip_ends_where_the_next_one_starts(self):
        for rig, c, _, X, Q in self.each():
            np.testing.assert_allclose(X[-1][:18], rig.rest[:18], atol=0.012, err_msg=self.told)
            if c.kind != "entrance":                                                   # an entrance starts from nothing
                np.testing.assert_allclose(X[0][:18], rig.rest[:18], atol=0.012, err_msg=self.told)

    def test_bones_keep_their_length(self):
        for rig, _, _, X, _ in self.each():
            for s in "rl":
                for j in (skeleton.ARM[s] + 1, skeleton.ARM[s] + 2, skeleton.LEG[s] + 1):
                    p = rig.parents[j]
                    np.testing.assert_allclose(np.linalg.norm(X[:, j] - X[:, p], axis=1), np.linalg.norm(rig.rest[j] - rig.rest[p]), atol=0.004)

    def test_a_planted_foot_stays_where_it_is(self):
        for rig, _, ch, X, _ in self.each():
            for s in "rl":
                still = (np.abs(ch["foot_" + s]).max(1) < 1e-6) & (np.abs(ch["turn"][:, 0]) < 1e-6) & (ch["tuck"][:, 0] < 1e-6) & (np.abs(ch["slide"]).max(1) < 1e-6) & (ch["at"][:, 1] < 0.005) & (ch["at"][:, 1] > -0.03)
                np.testing.assert_allclose(X[still, skeleton.LEG[s] + 2], np.repeat(rig.rest[skeleton.LEG[s] + 2][None], still.sum(), 0), atol=0.016, err_msg=self.told)

    def test_a_blow_is_announced_and_the_hand_given_back(self):
        for _, c, *_ in self.each():
            if c.active:
                self.assertTrue(0.15 <= c.startup <= 2)
                self.assertGreaterEqual(c.length - c.active[-1][1], 0.4)
                self.assertTrue(all(0 <= a < b <= c.length for a, b in c.active))
            self.assertTrue(all(0 <= e["t"] <= c.length and 0 < e["power"] <= 1 for e in c.events))

    def test_a_cape_never_comes_round_to_the_front(self):
        rig, rows = self.all["hammer"]
        j = rig["cape_1"]
        for c, _, _, Q in rows:
            chest = Q[:, skeleton.CHEST]
            a = turns.spin(Q[:, j], rig.tips[j] - rig.rest[j])
            b = turns.spin(chest, rig.tips[j] - rig.rest[j])
            cos = (a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1)
            self.assertGreater(cos.min(), np.cos(np.radians(65)), c.name)


class Effects(unittest.TestCase):
    def test_an_effect_does_not_exist_outside_its_time(self):
        t = np.arange(90) / FPS
        x = effect_tracks([(1.0, (0, 0, 0), 0.5), (2.0, (0, 1, 0), 1.0)], t)
        self.assertEqual(np.abs(x["scale"][(t < 1) | (t > 2)]).max(), 0)
        self.assertGreater(x["scale"][(t > 1.01) & (t < 1.99)].min(), 0.4)


class File(unittest.TestCase):
    def test_the_file_plays_what_was_solved(self):
        rig = skeleton.build(ravinala.SKELETON)
        ball = fx.orb(fx.lin(200, 40, 40))
        parts = []
        for name, j, size in (("tunic", "chest", 0.10), ("head", "head", 0.15), ("hand_r", "hand_r", 0.03), ("boot_l", "foot_l", 0.05)):
            v = (ball.v * size + rig.rest[rig[j]]).astype(np.float32)
            parts.append(glb.Part(name, v, ball.n, ball.c, ball.f, 0))
        model = skeleton.skin(glb.Model(parts, [{"pbrMetallicRoughness": {}}]), rig, ravinala.PARTS)
        for p in model.parts:
            np.testing.assert_allclose(p.weights.sum(1), 1, atol=1e-4)
        clip = next(c for c in ravinala.clips() if c.name == "power_1")
        ch, X, Q = clip.poses(rig)
        tracks, effects = clip.bake(rig)
        plain = [t for t in range(10, len(X) - 10) if abs(ch["squash"][t, 0]) < 1e-6]   # squash is a scale of the whole figure, `deform` leaves it out
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "x.glb")
            glb.write(f, model, rig, {clip.name: dict(tracks=tracks, extras=clip.extras())}, effects, FPS)
            again = play.Player(f)
            self.assertEqual(again.clips["power_1"]["extras"]["startup"], round(clip.startup, 3))
            for t in plain[:: max(1, len(plain) // 5)]:
                shown = {n: v for n, v, *_ in again.at("power_1", t / FPS)}
                for q in model.parts:
                    np.testing.assert_allclose(shown["skin_" + q.name], skeleton.deform(q, rig, X[t], Q[t]), atol=0.004)


if __name__ == "__main__":
    unittest.main()
