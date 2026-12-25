"""python -m unittest discover -s tests   (from .kiro/skills/chibi-animate/, any Python with numpy, scipy and Pillow; about 20 s)"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motion import build, face, fx, glb, hands, play, shapes, skeleton, turns  # noqa: E402
from motion.cast import feo, hammer, jack, ondin, ravinala  # noqa: E402
from motion.check import FLASHES, flashes  # noqa: E402
from motion.clip import FPS, Clip, effect_tracks  # noqa: E402

CAST = dict(ravinala=ravinala, ondin=ondin, hammer=hammer, feo=feo, jack=jack)
KINDS = {"idle", "entrance", "attack", "power", "ultimate", "hit", "down", "victory"}


def solved(who):
    m = CAST[who]
    rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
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
            self.assertGreaterEqual(sum(c.kind == "entrance" for c, *_ in rows), 4, who)
            self.assertEqual(len({c.name for c, *_ in rows}), len(rows), who)

    def test_every_blow_says_where_the_rival_stands(self):
        for who, (_, rows) in self.all.items():
            for c, *_ in rows:
                if c.kind in ("attack", "power", "ultimate"):
                    self.assertTrue(0.6 <= c.extras()["foe"][1] <= 1.4, who + " " + c.name)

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
            if c.active and c.kind != "entrance":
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
            self.assertGreater(cos.min(), np.cos(np.radians(70 if c.kind == "down" else 65)), c.name)      # on the back, the floor pushes it


class Effects(unittest.TestCase):
    def test_an_effect_does_not_exist_outside_its_time(self):
        t = np.arange(90) / FPS
        x = effect_tracks([(1.0, (0, 0, 0), 0.5), (2.0, (0, 1, 0), 1.0)], t)
        self.assertEqual(np.abs(x["scale"][(t < 1) | (t > 2)]).max(), 0)
        self.assertGreater(x["scale"][(t > 1.01) & (t < 1.99)].min(), 0.4)


    def test_the_same_shape_is_made_once(self):
        c = fx.lin(80, 160, 255)
        self.assertIs(fx.bolt(c, 3), fx.bolt(c, 3))
        self.assertIsNot(fx.bolt(c, 3), fx.bolt(c, 4))

    def test_every_shape_says_how_it_is_drawn(self):
        c = fx.lin(80, 160, 255)
        for p in (fx.orb(c), fx.pool(c), fx.beam(c), fx.cone(c), fx.dome(c), fx.ring(c), fx.star(c), fx.sparks(c), fx.motes(c), fx.bolt(c), fx.crawl(c), fx.arcs(c), fx.cloud(c), fx.wave(c, c), fx.drops(c),
                  fx.swirl(c), fx.tentacle(c, c), fx.fan(c, c), fx.baobab(c, c), fx.cracks(c), fx.streak(c)):
            self.assertEqual((len(p.look), len(p.flow), len(p.n)), (len(p.v),) * 3)
            self.assertTrue(np.isfinite(p.v).all() and np.isfinite(p.n).all())
            self.assertLess(p.f.max(), len(p.v))
            self.assertTrue((p.look >= 0).all() and (p.look <= 1).all() and (np.abs(p.flow) <= 1).all())

    def test_marks_are_written_in_the_order_of_time(self):
        for who, m in CAST.items():
            rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
            for c in m.clips():
                _, nodes = c.bake(rig, getattr(m, "SPRINGS", ()))
                rows = [*c.marks.get("fade", {}).values(), *c.marks.get("draw", {}).values(), *(q["keys"] for q in c.marks.get("lights", [])), c.marks.get("dark", [])]
                self.assertLessEqual({*c.marks.get("fade", {}), *c.marks.get("draw", {})}, set(nodes))
                for r in rows:
                    self.assertTrue(all(a[0] <= b[0] for a, b in zip(r[:-1], r[1:])), who + " " + c.name)
                self.assertLessEqual(flashes(c.marks.get("lights")), FLASHES, who + " " + c.name)

    def test_flashes_are_counted(self):
        one = lambda t: [[t, 0, 0, 0, 0], [t + 0.02, 0, 0, 0, 1], [t + 0.1, 0, 0, 0, 0]]
        self.assertEqual(flashes([dict(keys=sum((one(0.2 * k) for k in range(5)), []))]), 5)
        self.assertEqual(flashes([dict(keys=one(0) + one(1.5))]), 1)
        self.assertEqual(flashes(None), 0)

    def test_a_trail_follows_the_hand(self):
        rig = skeleton.build(hammer.SKELETON)
        c = Clip("x", "x", "attack", 1.0).key(0.5, "lin", turn=120).key(1.0, "lin", turn=0)
        near, far = rig.rest[rig["hand_r"]], rig.tips[rig["hand_r"]]
        c.wake(fx.lin(1, 2, 3), 0.2, 0.5, "hand_r", near, far)
        _, nodes = c.bake(rig)
        ((mesh, _),) = nodes.values()
        _, X, _ = c.poses(rig)
        for t in (0.2, 1 / 3, 0.5):
            d = np.linalg.norm(mesh.v - X[round(t * FPS), rig["hand_r"]], axis=1).min()
            self.assertLess(d, 0.02)


def head(turned=0):
    """A ball with two eyeballs that show through it, and a mouth line."""
    q = turns.euler((0, turned, 0))
    ball = lambda name, c, r, at: glb.Part(name, turns.spin(q, fx.ball(np.array(c), fx.BODY, 90, 60).v * r + at), fx.ball(np.array(c), fx.BODY, 90, 60).n, np.repeat([c], 5400, 0).astype(float), fx.ball(np.array(c), fx.BODY, 90, 60).f, 0)
    skin, white = (0.8, 0.5, 0.4, 1), (1, 1, 1, 1)
    return glb.Model([ball("head", skin, 0.2, (0, 0, 0)), *(ball("eye_" + s, white, 0.05, (x, 0.02, 0.165)) for s, x in (("l", 0.07), ("r", -0.07))), ball("mouth", (0.2, 0, 0, 1), 0.02, (0, -0.07, 0.176))], [{}])


class Face(unittest.TestCase):
    def test_a_closed_lid_covers_the_eye_and_an_open_one_nothing(self):
        for turned in (0, -20):
            m = head(turned)
            lids = {p.name: p for p in face.parts(m, {})}
            self.assertEqual(set(lids), {"face_lid_l", "face_lid_r", "face_mouth"})
            p, eye = lids["face_lid_l"], m.parts[1]
            front = face.Front([m.parts[2], m.parts[1]])
            area = lambda v: np.linalg.norm(np.cross(v[p.f[:, 1]] - v[p.f[:, 0]], v[p.f[:, 2]] - v[p.f[:, 0]]), axis=1).sum() / 2
            self.assertLess(area(p.v), 0.02 * area(p.v + p.shapes[-1]))
            for part in p.shapes:                                                      # never inside the ball on its way
                self.assertGreater(np.linalg.norm(p.v + part - eye.v.mean(0), axis=1).min(), 0.0495)
            np.testing.assert_allclose(p.c[20, :3], (0.8 * 0.9, 0.5 * 0.9, 0.4 * 0.9), atol=0.06)                 # skin
            self.assertGreater(np.median(p.n @ front.d), 0.5)

    def test_weights_go_through_every_shape(self):
        np.testing.assert_allclose(face.weights([0, 1 / 3, 0.5, 1]), [[0, 0, 0], [1, 0, 0], [0.5, 0.5, 0], [0, 0, 1]], atol=1e-9)

    def test_a_face_starts_and_ends_at_rest(self):
        for m in CAST.values():
            for c in m.clips():
                for x in face.acting(c, np.arange(int(c.length * FPS) + 1) / FPS):
                    self.assertTrue((x >= -1).all() and (x <= 1).all())                 # brows go both ways
                    self.assertEqual(x[-1], 0)
                    if c.kind != "entrance":
                        self.assertEqual(x[0], 0)

    def test_a_part_that_looks_inside_is_turned_out(self):
        p = fx.ball(np.array([1, 1, 1, 1.0]), fx.BODY)
        q = glb.Part("x", p.v + 3, -p.n, p.c, p.f[:, ::-1])
        r = build.outward(q)
        self.assertGreater(((r.v - 3) * r.n).sum(1).min(), 0)
        np.testing.assert_array_equal(r.f, p.f)


class File(unittest.TestCase):
    def test_the_file_plays_what_was_solved(self):
        rig = skeleton.build(ravinala.SKELETON, ravinala.HANDS)
        ball = fx.orb(fx.lin(200, 40, 40))
        parts = []
        for name, j, size in (("tunic", "chest", 0.10), ("head", "head", 0.15), ("hand_r", "hand_r", 0.03), ("boot_l", "foot_l", 0.05)):
            v = (ball.v / np.abs(ball.v).max() * size + rig.rest[rig[j]]).astype(np.float32)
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


class Hands(unittest.TestCase):
    def test_a_fist_brings_the_finger_tips_to_the_palm(self):
        rig = skeleton.build(ondin.SKELETON, ondin.HANDS)
        h = ondin.HANDS["l"]
        p = hands.mesh(h, (0.8, 0.5, 0.4), 0, cells=2.0)
        model = skeleton.skin(glb.Model([p], [{}]), rig, [("hand_l", "~hand_l")])
        c = Clip("x", "x", "attack", 1.0).key(0.4, "lin", fingers_l=0).key(0.8, "lin", fingers_l=1).key(1.0)
        _, X, Q = c.poses(rig)
        reach = lambda t: np.linalg.norm(skeleton.deform(model.parts[0], rig, X[t], Q[t]) - X[t, rig["hand_l"]], axis=1).max()
        self.assertGreater(reach(12), 1.12 * reach(24))
        self.assertLess(p.f.max(), len(p.v))


class Shapes(unittest.TestCase):
    def test_a_note_and_a_word_are_solid(self):
        c = fx.lin(255, 80, 60)
        for p in (*(shapes.note(c, k) for k in ("crotchet", "quaver", "pair")), shapes.clef(c), shapes.sign("DREAM", c), shapes.star5(c)):
            self.assertEqual(len(p.look), len(p.v))
            self.assertTrue(np.isfinite(p.v).all())
            self.assertLess(p.f.max(), len(p.v))


if __name__ == "__main__":
    unittest.main()
