"""python -m unittest discover -s tests   (from .kiro/skills/chibi-animate/, any Python with numpy, scipy and Pillow; seven minutes in one go, under two class by class, four at a time)"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motion import build, cats, cloth, detail, doors, dragon, face, feline, fx, glb, hands, mend, play, pose, prowl, seams, shapes, skeleton, stride, turns, wear  # noqa: E402
from motion.cast import fanilo, feo, hammer, jack, jiro, landy, lokanga, nofy, ondin, ravinala, rivotra, sakamanga, tany, vavahady, voninafo  # noqa: E402
from motion.check import FLASHES, flashes  # noqa: E402
from motion.clip import FPS, Clip, effect_tracks  # noqa: E402

CAST = dict(ravinala=ravinala, ondin=ondin, hammer=hammer, feo=feo, jack=jack, voninafo=voninafo, fanilo=fanilo, lokanga=lokanga, jiro=jiro, rivotra=rivotra, vavahady=vavahady, sakamanga=sakamanga, landy=landy, tany=tany, nofy=nofy)
KINDS = {"idle", "entrance", "attack", "power", "ultimate", "hit", "down", "victory"}


def solved(who):
    m = CAST[who]
    rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
    return rig, [(c, *c.poses(rig, getattr(m, "SPRINGS", ()))) for c in m.clips()]



class Gait(unittest.TestCase):
    """On foot: what makes it a walk and not a chess piece that is pushed."""

    def every(self):
        for who, m in CAST.items():
            rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
            for c in m.clips():
                if c.gaits:
                    yield who, c, rig, c.poses(rig)

    def test_a_foot_on_the_ground_stays_where_it_is(self):
        seen = set()
        for who, c, rig, (ch, X, Q) in self.every():
            seen.add(who)
            for f, a, b, run, rise in stride.drifts(c, rig, X, Q):
                self.assertLess(run, 0.008, "%s %s: foot %s from %.2f to %.2f" % (who, c.name, f, a, b))
                self.assertLess(rise, 0.014, "%s %s" % (who, c.name))
        self.assertGreaterEqual(len(seen), 12)

    def test_the_hips_carry_the_weight_and_the_shoulders_answer(self):
        m = lokanga
        rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
        c = next(c for c in m.clips() if c.name == "entrance_4")
        ch, X, Q = c.poses(rig)
        g = c.gaits[0]
        k = slice(int((g.t0 + 0.5) * 30), int((g.t1 - 0.5) * 30))
        feet = X[k, skeleton.LEG["r"] + 2, 2] - X[k, skeleton.LEG["l"] + 2, 2]
        self.assertGreater(np.corrcoef(feet, ch["hips"][k, 1])[0, 1], 0.9)               # the hip of the leg in front goes forward
        self.assertLess(np.corrcoef(ch["hips"][k, 1], (ch["hips"] + ch["chest"])[k, 1])[0, 1], -0.9)
        hands = X[k, skeleton.ARM["r"] + 2, 2] - X[k, skeleton.ARM["l"] + 2, 2]
        self.assertLess(np.corrcoef(feet, hands)[0, 1], -0.7)                           # the arms against the legs
        self.assertGreater(np.ptp(X[k, skeleton.BODY, 1]), 0.005)
        look = ch["hips"] + ch["chest"] + ch["head"]
        self.assertLess(np.abs(look[k, 1]).max(), 6)                                    # and the eyes stay on the public
        self.assertGreater(ch["foot_r"][k, 3].max(), 35)                                # up on the toes behind, down on the heel in front
        self.assertLess(ch["foot_r"][k, 3].min(), -12)

    def test_it_starts_and_ends_standing(self):
        for who, c, rig, (ch, X, Q) in self.every():
            for g in c.gaits:
                if g.moving:
                    continue
                k = int(np.ceil((g.t1 + 0.14) * 30))
                np.testing.assert_allclose([X[k, skeleton.MOVER, 0], X[k, skeleton.MOVER, 2]], g.b, atol=0.012, err_msg="%s %s" % (who, c.name))
                self.assertLess(np.abs(np.diff(ch["slide"], axis=0)).max(), 0.09, "%s %s" % (who, c.name))

    def test_who_turns_on_the_spot_does_it_on_one_foot(self):
        m = lokanga
        rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
        c = Clip("turn", "Turn", "attack", 1.6)
        c.key(0.4).key(1.0, "lin", turn=360).key(1.6, turn=360)
        ch, X, Q = c.poses(rig)
        feet = {f: X[21, skeleton.LEG[f] + 2] for f in "rl"}
        self.assertGreater(feet["r"][1] - feet["l"][1], 0.008)
        self.assertLess(np.hypot(*feet["l"][[0, 2]]), 0.09)
        np.testing.assert_allclose(X[-1, : skeleton.LEG["l"] + 3], X[0, : skeleton.LEG["l"] + 3], atol=0.01)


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
            home = pose.solve(rig, pose.bake(rig, [(0, {})], 0, lag=False))[0][0][:18]                    # the stance: the arms of the drawing, not of the model
            np.testing.assert_allclose(X[-1][:18], home, atol=0.012, err_msg=self.told)
            if c.kind != "entrance":                                                   # an entrance starts from nothing
                np.testing.assert_allclose(X[0][:18], home, atol=0.012, err_msg=self.told)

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

    def test_eye_shadow_goes_down_with_the_lid(self):
        """Made-up eyes that shut on bare skin are somebody else's."""
        high, low = (0.2, 0.1, 0.5), (0.1, 0.05, 0.4)
        lid = next(p for p in face.parts(head(0), dict(lids=(high, low))) if p.name == "face_lid_l")
        c = lid.c.reshape(-1, 40, 4)
        np.testing.assert_allclose(c[0, 5, :3], high, atol=0.01)
        self.assertLess(np.abs(c[-4, 5, :3] - low).max(), 0.06)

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



class Wardrobe(unittest.TestCase):
    def test_every_figure_has_a_table_with_known_slots_and_two_titles(self):
        self.assertEqual(set(wear.CAST), set(CAST))                                   # the real child of generation 8 is not in it, on purpose
        for who, c in wear.CAST.items():
            self.assertLessEqual(set(c["slots"]), set(wear.SLOTS), who)
            self.assertTrue(all(en and fr and parts for en, fr, parts in c["slots"].values()), who)
            self.assertEqual({s for s in c["slots"] if s.startswith("prop")}, set(c.get("hold", {})), who)

    def test_a_part_goes_to_one_slot_a_cable_to_two_and_the_body_to_none(self):
        self.assertEqual(wear.slot_of("feo", "puff_l"), ("hair",))
        self.assertEqual(wear.slot_of("feo", "cable"), ("hat", "prop_r"))
        self.assertEqual(wear.slot_of("jiro", "head"), ())
        self.assertEqual(wear.slot_of("ondin", "hand_r"), ())

    def test_every_hand_can_hold(self):
        for who, m in CAST.items():
            holds, closed = wear.grips(who, m, skeleton.build(m.SKELETON, getattr(m, "HANDS", {})))
            for s in "rl":
                up, out = np.array(holds[s]["up"]), np.array(holds[s]["out"])
                self.assertAlmostEqual(np.linalg.norm(up), 1, 2, who)
                self.assertGreater(np.linalg.norm(np.cross(up, out)), 0.5, who)
            self.assertTrue(all(abs(np.linalg.norm(q) - 1) < 1e-2 for q in closed.values()), who)

    def test_the_skull_of_a_ball_is_a_ball(self):
        d = np.random.default_rng(0).normal(size=(20000, 3))
        v = 0.2 * d / np.linalg.norm(d, axis=1, keepdims=True) + [0, 0.9, 0]
        ball = glb.Model([glb.Part("head", v, v, v, np.zeros((1, 3), int))], [])
        rows = np.array(wear.shell(ball, dict(x=0, w=0.2, back=-0.2, front=0.2, eye=0.9, top=1.1)))
        self.assertEqual(rows.shape, (wear.ROWS, wear.COLS))
        np.testing.assert_allclose(rows, 0.2, atol=2e-3)

    def test_curls_are_thinned_without_losing_their_place(self):
        n = 90
        u, w = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
        v = np.c_[u.ravel(), w.ravel(), 0 * u.ravel()] * 0.1
        i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).ravel()
        f = np.r_[np.c_[i, i + 1, i + n], np.c_[i + 1, i + n + 1, i + n]]
        thin = wear.thin(glb.Part("curls", v, np.tile([0, 0, 1.0], (len(v), 1)), np.ones((len(v), 4)), f), 1000)
        self.assertLessEqual(len(thin.v), 1000)
        self.assertGreater(len(thin.f), 500)
        self.assertLess(thin.f.max(), len(thin.v))
        np.testing.assert_allclose(thin.v.mean(0), v.mean(0), atol=2e-3)


class Doors(unittest.TestCase):
    def test_doors_are_shapes_like_the_others(self):
        c = fx.lin(80, 160, 255)
        for p in (doors.rim(c), doors.night(c, c), doors.hoop(c)):
            self.assertEqual((len(p.look), len(p.flow), len(p.n)), (len(p.v),) * 3)
            self.assertTrue(np.isfinite(p.v).all() and np.isfinite(p.n).all())
            self.assertLess(p.f.max(), len(p.v))

    def test_nobody_is_seen_between_two_doors(self):
        c = Clip("x", "x", "attack", 2.0)
        doors.blink(c, 0.8, (0, 0), (0.5, 0.7), fx.lin(200, 90, 255), fx.lin(9, 9, 20))
        ch = pose.bake(skeleton.build(vavahady.SKELETON, vavahady.HANDS), c.keys, 2.0)
        t = np.arange(len(ch["grow"])) / FPS
        moving = np.abs(np.diff(ch["slide"], axis=0)).max(1) > 1e-6
        self.assertTrue(moving.any())
        self.assertLess(ch["grow"][:-1][moving].max(), -0.9)
        self.assertEqual(ch["grow"][t > 1.1].min(), 0)
        np.testing.assert_allclose(ch["slide"][-1], (0.5, 0.7))

    def test_ten_rings_leave_and_come_home_without_touching_the_ground(self):
        rig = skeleton.build(vavahady.SKELETON, vavahady.HANDS)
        rings = [rig["ring_" + n] for n in vavahady.RINGS]
        self.assertEqual(len(rings), 10)
        far = 0
        for c in vavahady.clips():
            ch, X, _ = c.poses(rig, ())
            here = ch["grow"][:, 0] > -0.5
            self.assertGreater(X[here][:, rings, 1].min(), rig.rest[skeleton.MOVER, 1], c.name)
            np.testing.assert_allclose(X[-1, rings], X[0, rings] if c.loop else rig.rest[rings], atol=0.012, err_msg=c.name)
            far = max(far, np.linalg.norm(X[:, rings] - rig.rest[rings], axis=2).max())
        self.assertGreater(far, 1.0)


class Dragons(unittest.TestCase):
    P = dragon.coil((0, 0), 0.6, 0.6, 0.2, 1.2, 1.5)

    def test_every_paint_makes_a_dragon_drawn_in_two_tones_with_its_line(self):
        for paint in dragon.PAINT:
            for p in (dragon.head(paint), dragon.arms(paint), dragon.tail(paint), dragon.body(paint, self.P, 0.06)):
                self.assertTrue(np.isfinite(p.v).all())
                self.assertLess(p.f.max(), len(p.v))
                self.assertTrue((p.look[:, 1] == dragon.CEL).all() and (p.look[:, 3] == 1).all(), "a point that is not cel makes the whole mesh see-through")
                dark = np.isclose(p.c, dragon.INK, atol=1e-6).all(1)
                self.assertGreater(dark.mean(), 0.2, "no black line round " + paint)

    def test_the_line_is_outside_and_faces_in(self):
        ball = dragon.egg((1, 0, 0, 1), (0.1, 0.1, 0.1), (0, 0, 0))
        q = fx.join(dragon.inked([ball], 0.01))
        far = np.linalg.norm(q.v, axis=1)
        line = np.isclose(q.c, dragon.INK, atol=1e-6).all(1)
        self.assertAlmostEqual(far[line].mean() - far[~line].mean(), 0.01, 3)
        a, b, c = (q.v[q.f[:, k]] for k in range(3))
        out = (np.cross(b - a, c - a) * (a + b + c)).sum(1) > 0
        inside = line[q.f[:, 0]]
        self.assertTrue(out[~inside].mean() > 0.95 and out[inside].mean() < 0.05)

    def test_the_head_swims_along_its_way_in_front_of_the_body(self):
        c = Clip("x", "x", "power", 3.0)
        dragon.fly(c, "water", self.P, 0.5, 2.0, 0.3)
        head = dragon.head("water")
        rows = [e for e in c.effects if len(e[0].v) == len(head.v)]
        self.assertEqual(len(rows), 1)
        t = np.arange(90) / FPS
        at = effect_tracks(rows[0][1], t)["translation"]
        for k in (0.8, 1.2, 1.7):
            self.assertLess(np.linalg.norm(self.P - at[round(k * FPS)], axis=1).min(), 0.12)
        self.assertLess(np.linalg.norm(at[59] - self.P[-1]), 0.2)

    def test_one_head_serves_every_dragon_of_a_paint(self):
        self.assertIs(dragon.head("fire", 0.8), dragon.head("fire", 0.8))


class Cats(unittest.TestCase):
    def test_a_garment_in_one_piece_is_cut_without_losing_a_face(self):
        part = fx.tube(np.array([[0, y, 0] for y in np.linspace(0, 1, 9)]), np.full(9, 0.1), (1, 1, 1, 1))
        part.name = "top_cloth"
        top, low = hands.halves(part, "bottom_cloth", 0.5, 0.3)
        self.assertEqual((top.name, low.name), ("top_cloth", "bottom_cloth"))
        self.assertEqual(len(top.f) + len(low.f), len(part.f))
        self.assertLess(low.v[low.f].mean(1)[:, 1].max(), 0.5)
        self.assertGreaterEqual(top.v[top.f].mean(1)[:, 1].min(), 0.5)

    def test_a_joint_follows_an_effect_and_comes_home(self):
        rig = skeleton.build(sakamanga.SKELETON)
        c = Clip("x", "x", "power", 2.0)
        c.key(0.6, chest=(10, 0, 0)).key(1.4, chest=(0, 0, 0)).carry("tail_r1", (0.5, (0, 1, 1), 1), (1.0, (0, 1.5, 1), 1), (1.5, (0, 1, 1), 1))
        free = c.poses(rig, ())[0]["free_tail_r1"]
        self.assertTrue((free[18:44, 0] == 1).all() and free[5, 0] == 0 and free[-3, 0] == 0)
        np.testing.assert_allclose(free[30, 1:4], (0, 1.5, 1), atol=0.02)

    def test_every_cat_and_paw_is_whole(self):
        sky = fx.lin(120, 170, 255)
        for p in (cats.yarn(sky, sky), cats.carton(sky, sky), feline.paw("great")):
            self.assertTrue(np.isfinite(p.v).all())
            self.assertLess(p.f.max(), len(p.v))

    def test_a_cat_is_one_skin_on_its_bones(self):
        p = feline.skin("snow")
        self.assertTrue(np.isfinite(p.v).all() and np.isfinite(p.n).all())
        self.assertLess(p.f.max(), len(p.v))
        self.assertLess(p.joints.max(), len(p.bones))
        np.testing.assert_allclose(p.weights.sum(1), 1, atol=1e-4)
        self.assertIs(feline.skin("snow"), p)                                           # nine cats, one mesh

    def test_a_paw_on_the_ground_stays_where_it_is_put(self):
        n = feline.Cat(0, 1.0).at(0, (0, 0, 0), 0, 0.5).at(1.0, (0, 0, 2.4), 0, 0.5, "lin").gallop(0, 1.0, 1.9)
        _, place, X, _, _ = n.solved()
        for toe in ("paw_l", "paw_r", "toe_l", "toe_r"):
            j = feline.NAMES.index(toe)
            z, y = place[:, 2] + 0.5 * X[:, j, 2], X[:, j, 1]
            low = np.abs(y - feline.REST[j, 1]) < 0.004                                 # flat on the floor
            still = low[1:] & low[:-1]
            self.assertGreater(still.sum(), 2, toe)
            self.assertLess(np.abs(np.diff(z))[still].max(), 0.035, toe)                # it goes 0.08 a frame

    def test_the_run_of_a_cat_keeps_its_head_level_and_bends_its_back(self):
        c = feline.running(np.linspace(0, 1, 60), 1.9)
        self.assertGreater(np.ptp(c["bend"]), 40)
        self.assertLess(np.ptp(c["head"][:, 0]), 12)

    def test_an_effect_with_bones_is_written_as_a_skin(self):
        rig = skeleton.build(sakamanga.SKELETON)
        c = Clip("x", "x", "power", 1.0)
        feline.Cat(0.2, 0.8).at(0.2, (0, 0, 0), 0, 0.5).pose(0.2, **feline.SIT).go(c, feline.skin("snow"), shade=0)
        tracks, nodes = c.bake(rig)
        self.assertEqual(list(nodes), ["fx_x_0"])
        first, rows = tracks["bone_x_0_head", "translation"]
        self.assertEqual((first, len(rows)), (6, 19))
        self.assertEqual([k[1] for k in (c.marks["fade"]["fx_x_0"][0], c.marks["fade"]["fx_x_0"][-1])], [0, 0])

    def test_she_puts_her_hand_where_the_floor_is(self):
        P = prowl.Prowl(sakamanga.SKELETON)
        p = P.fours(at=(0, -0.09, -0.1), pitch=80, right=(0.18, 0), left=(0.12, 0))
        X, _ = pose.solve(P.rig, pose.bake(P.rig, [(0, p)], 0, lag=False))
        for s, z in (("r", 0.18), ("l", 0.12)):
            w = X[0, skeleton.ARM[s] + 2]
            self.assertAlmostEqual(w[2], z, delta=0.012)
            self.assertAlmostEqual(w[1], P.floor + P.wrist, delta=0.012)

    def test_the_hands_of_the_chase_do_not_slide(self):
        c = sakamanga.chase()
        rig = skeleton.build(sakamanga.SKELETON)
        ch, X, _ = c.poses(rig, ())
        for s in "rl":
            w = X[int(1.47 * FPS):int(1.60 * FPS), skeleton.ARM[s] + 2]
            self.assertLess(np.ptp(w[:, 0]), 0.03)
            self.assertLess(np.ptp(w[:, 1]), 0.03)


class Stance(unittest.TestCase):
    def test_rest_is_the_stance_and_a_wheel_turns_about_its_axle(self):
        rig = skeleton.build(rivotra.SKELETON, rivotra.HANDS)
        np.testing.assert_allclose(pose.rest_of(rig, "arm_r"), rivotra.STANCE["arm_r"])
        solve = lambda **p: [x[0] for x in pose.solve(rig, pose.bake(rig, [(0, p)], 0, lag=False))]
        (X0, Q0), (X1, Q1) = solve(), solve(roll_wheel=(90,))
        j = rig["wheel"]
        np.testing.assert_allclose(X0[j], X1[j], atol=1e-9)
        self.assertAlmostEqual(abs(float(Q0[j] @ Q1[j])), np.cos(np.radians(45)), 6)


class Detail(unittest.TestCase):
    """The full model's detail as pictures (`motion.detail`)."""

    @staticmethod
    def ball(n, rough=0.0):
        a, b = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n))
        v = np.stack([np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)], -1).reshape(-1, 3)
        k = (np.arange(2 * n - 1)[:, None] * n + np.arange(n - 1)).reshape(-1)
        f = np.concatenate([np.stack([k, k + 1, k + n], 1), np.stack([k + 1, k + n + 1, k + n], 1)])
        c = np.full((len(v), 3), 0.25)
        c[:, 0] += rough * (v[:, 1] > 0)
        normal = v + rough * np.stack([np.zeros(len(v)), np.sin(20 * v[:, 0]), np.zeros(len(v))], 1)
        return glb.Part("head", v, normal, c, f)

    def test_no_two_patches_share_a_texel_and_every_point_is_kept(self):
        part, side = self.ball(24), 256
        ((old, uv, f),), fine, _ = detail.lay([part], side, 1.0)
        np.testing.assert_array_equal(np.sort(old[f], 1), np.sort(part.f, 1))
        self.assertGreater(fine, 20)
        self.assertTrue(((uv >= 0) & (uv < side)).all())
        way, patch = detail.patches(part.v, part.f)
        owner = np.full(side * side, -1)
        for t, who, _ in detail.texels(uv, f, side):
            p = patch[who]
            self.assertTrue(((owner[t] == -1) | (owner[t] == p)).all())
            owner[t] = p

    def test_a_file_tells_what_was_lost_and_nothing_where_nothing_was(self):
        light, side = self.ball(24), 128
        laid, _, _ = detail.lay([light], side, 1.0)

        class Full:
            parts = [self.ball(120, 0.3)]
        turn, tone, far, used = detail.bake([light], laid, Full, side)
        self.assertGreater(np.abs(turn).max(), 0.1)
        self.assertAlmostEqual(float(tone[..., 0].max()), 0.55 ** 0.5 - 0.5, 1)
        self.assertLess(float(np.abs(tone[..., 1:]).max()), 1e-3)
        self.assertLess(far, 0.05)
        Full.parts = [light]
        turn, tone, _, _ = detail.bake([light], laid, Full, side)
        self.assertLess(float(np.abs(tone).max()), 1e-3)

    def test_the_file_is_read_back(self):
        part = self.ball(12)
        laid, _, _ = detail.lay([part], 64, 1.0)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "detail.glb"
            detail.write(path, [part], laid, 64, b"one", b"two")
            g, data = glb.chunks(path)
        told = g["scenes"][0]["extras"]["detail"]
        self.assertEqual((told["parts"][0]["name"], told["parts"][0]["points"]), ("head", len(part.v)))
        view = g["bufferViews"][told["parts"][0]["old"]]
        np.testing.assert_array_equal(np.frombuffer(data, "<u2", view["byteLength"] // 2, view["byteOffset"]), laid[0][0])


GALLERY = Path(__file__).resolve().parents[4] / "apps/api/chibi-gallery"


def welded(rig, step=0.011):
    """A coat as the voxels make it: a trunk and two hanging arms in one surface (marching tetrahedra)."""
    lo, hi = np.array([-0.32, 0.28, -0.2]), np.array([0.32, 0.80, 0.2])
    n = np.ceil((hi - lo) / step).astype(int)
    P = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * step for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
    y, hw, hd, cz = rig.trunk.T
    q = np.clip(P[:, 1], 0.32, 0.72)
    d = (np.hypot(P[:, 0] / np.interp(q, y, hw), (P[:, 2] - np.interp(q, y, cz)) / np.interp(q, y, hd)) - 1.1) * 0.12 + np.abs(P[:, 1] - q)
    for s in "rl":
        a, b, c = rig.rest[skeleton.ARM[s]:skeleton.ARM[s] + 3]
        d = np.minimum(d, np.minimum(skeleton.on_line(P, a, b)[1], skeleton.on_line(P, b, c)[1]) - 0.05)
    at = lambda i, j, k: (i * n[1] + j) * n[2] + k                                       # noqa: E731
    I = np.stack(np.meshgrid(*[np.arange(m - 1) for m in n], indexing="ij"), -1).reshape(-1, 3).T
    c = [at(I[0] + (k >> 2 & 1), I[1] + (k >> 1 & 1), I[2] + (k & 1)) for k in range(8)]
    tets = np.concatenate([np.stack([c[0], c[a], c[b], c[7]], 1) for a, b in ((4, 6), (6, 2), (2, 3), (3, 1), (1, 5), (5, 4))])
    tets = np.take_along_axis(tets, np.argsort(d[tets], 1), 1)
    inside = (d[tets] < 0).sum(1)
    tri = []
    for k, corners in ((1, [((0, 1), (0, 2), (0, 3))]), (3, [((0, 3), (1, 3), (2, 3))]), (2, [((0, 2), (0, 3), (1, 3)), ((0, 2), (1, 3), (1, 2))])):
        t = tets[inside == k]
        tri += [np.stack([np.sort(t[:, list(e)], 1) for e in three], 1) for three in corners]
    e, back = np.unique(np.concatenate(tri).reshape(-1, 2), axis=0, return_inverse=True)
    u = (d[e[:, 0]] / (d[e[:, 0]] - d[e[:, 1]]))[:, None]
    v, f = P[e[:, 0]] * (1 - u) + P[e[:, 1]] * u, back.reshape(-1, 3)
    out = v - np.stack([0 * v[:, 0], v[:, 1], 0 * v[:, 2]], 1)
    return glb.Part("top_cloth", v, out / np.linalg.norm(out, axis=1, keepdims=True), np.ones((len(v), 4)), f)


class Sleeves(unittest.TestCase):
    """A sleeve that hangs against the side is one surface with it: cut, or the side goes up with the hand (a flying squirrel)."""

    @classmethod
    def setUpClass(cls):
        cls.rig = cloth.rig_of(jiro)
        cls.coat = welded(cls.rig)

    def skinned(self, *parts):
        return skeleton.skin(glb.Model(list(parts), []), self.rig, jiro.PARTS).parts

    def web(self, part, pose_="up"):
        return cloth.measure(self.rig, [part], cloth.POSES[pose_])[0][1]

    def test_the_side_stays_down_when_the_arm_goes_up(self):
        whole = glb.Part("top_cloth", self.coat.v, self.coat.n, self.coat.c, self.coat.f)
        self.assertGreater(self.web(self.skinned(whole)[0]), 0.02)
        part, _ = seams.unpick(self.coat, self.rig)
        part = self.skinned(part)[0]
        for p in ("up", "out", "ahead"):
            self.assertLess(self.web(part, p), 0.002, p)

    def test_the_cut_is_told_and_nothing_else_moves(self):
        part, told = seams.unpick(self.coat, self.rig)
        n = len(self.coat.v)
        self.assertEqual(len(told.source), len(part.f))
        self.assertLess(np.abs(part.v[:n] - self.coat.v).max(), 0.02)
        self.assertLess((np.abs(part.v[:n] - self.coat.v).max(1) > 1e-9).mean(), 0.15)                      # both lips are smoothed over a few rows
        old = told.source >= 0
        self.assertTrue((~old).any())
        np.testing.assert_allclose(told.where.sum(2), 1, atol=1e-6)
        place = np.einsum("fij,fjk->fik", told.where[old], self.coat.v[self.coat.f[told.source[old]]])
        far = np.linalg.norm(place - part.v[part.f[old]], axis=2)
        self.assertLess(np.percentile(far, 80), 1e-6)                                       # but for the drawn line, the crumbs and the smoothed lips
        self.assertEqual(set(np.sign(np.round(part.arm, 1))), {-1.0, 0.0, 1.0})

    def test_a_pocket_beside_the_sleeve_stays_on_the_coat(self):
        part, _ = seams.unpick(self.coat, self.rig)
        f = part.f[(np.abs(part.arm[part.f]) < 0.1).all(1) & (np.linalg.norm(part.v[part.f].mean(1) - [0.11, 0.44, 0.07], axis=1) < 0.05)]
        self.assertGreater(len(f), 20)
        used, f = np.unique(f, return_inverse=True)
        pocket = glb.Part("top_belt", part.v[used] + 0.008 * part.n[used], part.n[used], part.c[used], f.reshape(-1, 3))
        pocket = self.skinned(part, pocket)[1]
        arms = [self.rig[a + s] for a in ("arm_", "fore_", "hand_") for s in "rl"]
        self.assertLess(np.where(np.isin(pocket.joints, arms), pocket.weights, 0).sum(), 0.05)

    def test_a_loose_sleeve_belongs_to_its_arm(self):
        v = np.array([[0.13, 0.50, 0.0], [0.14, 0.48, 0.02], [0.13, 0.46, 0.01]])
        W = skeleton.garment(self.rig, v, ["arm_l"], np.ones(3))
        self.assertAlmostEqual(float(W[:, [self.rig["arm_l"], self.rig["fore_l"]]].sum()), 3)

    def test_a_long_hem_follows_the_shins(self):
        knee = self.rig.rest[skeleton.LEG["l"] + 1, 1]
        W = skeleton.garment(self.rig, np.array([[0.06, knee + 0.06, 0.1], [0.06, knee - 0.06, 0.1]]), ["skirt"])
        shin = W[:, self.rig["drop_l"]]
        self.assertLess(shin[0], 0.02)
        self.assertGreater(shin[1], 0.25)

    def test_no_figure_of_the_gallery_has_wings(self):
        seen = 0
        for who, m in CAST.items():
            for path in GALLERY.glob("*/anim/00-*%s*.glb" % ("ravinala" if who == "ravinala" else who)):
                rig, some = cloth.rig_of(m), [p for p in cloth.parts(path) if cloth.soft(m, p)]
                seen += 1
                for p in ("up", "out", "ahead"):
                    web = {r[0]: r[1] for r in cloth.measure(rig, some, cloth.POSES[p])}
                    self.assertLess(sum(web.values()), cloth.WEB, "%s %s" % (who, p))
                    for name in getattr(m, "SEW", {}):
                        self.assertLess(web[name], 0.002, "%s %s %s" % (who, p, name))
        self.assertGreaterEqual(seen, 13)

    def test_the_fine_detail_was_cut_with_the_figure(self):
        for path in GALLERY.glob("*/anim/detail.glb"):
            points = {"skin_" + p.name: len(p.v) for p in cloth.parts(next(path.parent.glob("00-*.glb")))}
            g, rows = mend.load(path)
            for d in g["scenes"][0]["extras"]["detail"]["parts"]:
                if d["name"] not in points:
                    continue
                self.assertEqual(d["points"], points[d["name"]], "%s %s" % (path, d["name"]))
                old = np.frombuffer(rows[d["old"]], "<u2" if d["points"] < 65536 else "<u4")
                index = np.frombuffer(rows[d["index"]], "<u2" if len(rows[d["uv"]]) // 4 < 65536 else "<u4")
                self.assertLess(old.max(), d["points"])
                self.assertEqual(index.max() + 1, len(old))


class Hanging(unittest.TestCase):
    """What hangs on moving legs, and the armpit of a raised arm."""

    @classmethod
    def setUpClass(cls):
        cls.rig = cloth.rig_of(landy)

    def test_the_feet_go_round_with_the_hips(self):
        yaw = np.linspace(-800, 800, 3201)
        feet = pose.carried(yaw)
        self.assertLess(np.abs(np.diff(feet)).max(), 1.2)                                   # half a degree of the hips a step
        self.assertLess(np.abs(yaw - feet).max(), 75)
        np.testing.assert_allclose(pose.carried(np.array([-60, -20, 0, 45, 360, -720])), [0, 0, 0, 0, 360, -720], atol=1e-9)
        for who in ("landy", "vavahady", "ondin", "lokanga"):                               # those who spin in the air or kick above the level
            rig, all_ = solved(who)
            for c, ch, X, Q in all_:
                self.assertLess(cloth.twist(rig, Q).max(), 90, "%s %s" % (who, c.name))

    def test_a_joint_of_the_cloth_goes_half_way_and_never_jumps(self):
        a = np.linspace(200, 0, 41)                                                         # an arm thrown past half a circle, and home
        q = pose.halfway(np.array([turns.about((0, 0, 1), x) for x in a]).reshape(-1, 4))
        far = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))
        self.assertLess(far.max(), 2.6)
        self.assertAlmostEqual(float(np.degrees(2 * np.arccos(q[0, 3]))), 100, delta=0.1)
        np.testing.assert_allclose(q[-1], [0, 0, 0, 1], atol=1e-6)

    def test_cloth_behind_a_leg_stays_down_until_it_is_pushed(self):
        knee, ankle = np.array([0.0, -0.1, 0]), np.array([0.0, -0.1, 0])
        still = np.array([[0.0, 0, 0, 1]])
        way = lambda q: float(np.degrees(np.arctan2(*-turns.spin(q, np.array([[0.0, -1, 0]]))[0, [2, 1]])))
        turn = lambda x: turns.about((1, 0, 0), np.array([float(x)]))
        self.assertGreater(way(pose.fall(turn(-90), turn(90), knee, ankle)), -25)            # a raised knee
        self.assertAlmostEqual(way(pose.fall(turn(35), still, knee, ankle)), 35, delta=0.1)  # a leg thrown back
        self.assertGreater(way(pose.fall(still, turn(80), knee, ankle)), 30)                 # a heel that comes up
        hem = turns.mul(turn(0), pose.drop(turn(0), turn(80), ankle))
        self.assertLess(way(hem), 9)                                                         # the front does not go with it
        knee_up = turns.mul(turn(-90), pose.drop(turn(-90), turn(60), ankle))
        self.assertAlmostEqual(way(knee_up), -30, delta=0.1)

    def test_a_badge_stays_flat_and_a_border_follows_its_cloth(self):
        g = np.stack(np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9)), -1).reshape(-1, 2)
        f = np.array([t for i in range(8) for j in range(8) for t in ((9 * i + j, 9 * i + j + 1, 9 * i + j + 9), (9 * i + j + 1, 9 * i + j + 10, 9 * i + j + 9))])
        W = np.c_[g[:, 0], 1 - g[:, 0]]
        for size, spread in ((0.03, 0), (0.6, 1)):
            v = np.c_[g * size, 0 * g[:, 0]]
            out = skeleton.sewn(glb.Part("x", v, v, np.ones((len(v), 4)), f), W)
            self.assertAlmostEqual(float(np.ptp(out[:, 0])), spread, delta=1e-6)

    def test_the_new_side_goes_under_a_belt_and_over_a_shirt(self):
        rig = cloth.rig_of(jiro)
        coat = welded(rig)
        free = seams.unpick(coat, rig)[0]
        new = np.arange(len(free.v)) >= len(coat.v)
        flank = new & (free.arm == 0)
        far, turn, y = seams.oval(rig, free.v[flank])
        a = np.linspace(-np.pi, np.pi, 240, endpoint=False)
        ring = lambda r: np.concatenate([seams.from_oval(rig, np.full(240, r), a, np.full(240, z)) for z in np.arange(y.min() - 0.02, y.max() + 0.02, 0.006)])
        belt, shirt = ring(1.45), ring(0.85)
        part = seams.unpick(coat, rig, others=[("worn", belt), ("worn", shirt)])[0]
        self.assertEqual(len(part.v), len(free.v))
        now = seams.oval(rig, part.v[flank])[0]
        self.assertLess(np.percentile(now, 98), 1.45)
        self.assertGreater(np.percentile(now, 2), 0.85)

    def test_the_files_of_the_gallery_hang_in_every_leap(self):
        leaps = dict(landy=(("skirt", "bottom_cloth"), ("combo", 1.4), ("ultimate", 6.9), ("power_2", 0.8)), vavahady=(("coat", "top_cloth"), ("entrance_4", 0.8), ("combo", 1.8), ("down", 1.8)), ondin=(("coat", "coat"), ("entrance", 1.0), ("combo", 0.95)))
        for who, ((_, name), *times) in leaps.items():
            m = CAST[who]
            rig = cloth.rig_of(m)
            p = next(p for p in cloth.parts(next(GALLERY.glob("*/anim/00-%s.glb" % who))) if p.name == name)
            for clip, t in times:
                X, Q = next(c for c in m.clips() if c.name == clip).poses(rig, getattr(m, "SPRINGS", ()))[1:]
                i = int(round(t * FPS))
                self.assertGreater(cloth.hung(rig, p, X[i], Q[i]), 0.8, "%s %s" % (who, clip))

    def test_the_files_of_the_gallery_move_as_the_code_says(self):
        """Every joint of the cloth is in the file, and the legs of its clips are the ones `pose.solve` gives."""
        for who, m in CAST.items():
            path = next(GALLERY.glob("*/anim/00-*%s*.glb" % who))
            rig = cloth.rig_of(m)
            g, data = glb.chunks(path)
            names = [n["name"] for n in g["nodes"]]
            self.assertEqual([names[j] for j in g["skins"][0]["joints"]], rig.names, who)
            clips = {c.name: c for c in m.clips()}
            for clip in [a for a in g["animations"] if a["name"] in ("combo", "down")]:
                Q = clips[clip["name"]].poses(rig, getattr(m, "SPRINGS", ()))[2]
                turn = {names[c["target"]["node"]]: clip["samplers"][c["sampler"]] for c in clip["channels"] if c["target"]["path"] == "rotation"}
                for n in ("thigh_l", "thigh_r", "hip_l", "fall_r", "drop_l", "cap_r"):
                    j = rig.names.index(n)
                    at, q = (glb.accessor(g, data, turn[n][k]) for k in ("input", "output"))
                    want = turns.mul(turns.inv(Q[:, rig.parents[j]]), Q[:, j])[np.clip(np.round(at.ravel() * FPS).astype(int), 0, len(Q) - 1)]
                    off = np.degrees(2 * np.arccos(np.clip(np.abs((want * q).sum(1)), 0, 1)))
                    self.assertLess(off.max(), 3.5, "%s %s %s" % (who, clip["name"], n))


if __name__ == "__main__":
    unittest.main()
