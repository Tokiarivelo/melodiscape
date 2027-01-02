"""python -m unittest tests.test_fight   (from .kiro/skills/chibi-animate/; needs numba, and meshoptimizer for the tests that thin: they are skipped without it)"""
import importlib
import json
import os
import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from motion import fx, shapes, skeleton
    from motion.fight import bake, body, compare, lattice, pool, rays, seams, short, solid, thin, unwrap
except ImportError as e:                                                                # numba is only there for this tool
    raise unittest.SkipTest(str(e))

GALLERY = Path(__file__).resolve().parents[4] / "apps/api/chibi-gallery"
FIGHTERS = sorted(GALLERY.glob("*/anim/fight.glb"))
try:
    MODULES = bool(thin.modules())
except SystemExit:
    MODULES = False


def told(path):
    b = Path(path).read_bytes()
    return json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])


def ball(radius, at, n=12):
    """A round shape of about 2 n² triangles that look outwards."""
    a, e = np.meshgrid(np.arange(2 * n) * np.pi / n, np.linspace(-np.pi / 2, np.pi / 2, n + 1))
    v = np.stack([np.cos(e) * np.cos(a), np.sin(e), np.cos(e) * np.sin(a)], -1).reshape(-1, 3)
    k = np.arange(n * 2 * n).reshape(n, 2 * n)
    r = np.roll(k, -1, 1)
    f = np.concatenate([np.stack([k, k + 2 * n, r], -1), np.stack([r, k + 2 * n, r + 2 * n], -1)]).reshape(-1, 3)
    v, one = np.unique(np.round(v, 9), axis=0, return_inverse=True)                       # the poles are one point each
    f = one.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    return v * radius + at, f


def wide(v):
    return np.ptp(v, axis=0).max()


class Files(unittest.TestCase):
    """What the page counts on, for every fight version of the gallery."""

    def test_budget(self):
        for path in FIGHTERS:
            with self.subTest(path.parent.parent.name):
                g = told(path)
                fight = g["scenes"][0]["extras"]["fight"]
                self.assertLessEqual(path.stat().st_size, 4e6)
                self.assertTrue(5 <= sum(len(m["primitives"]) for m in g["meshes"]) <= 10)
                self.assertTrue(15000 <= fight["levels"][0] + fight["face"] + fight["effects"] <= 40000)
                self.assertEqual(sorted(fight["levels"], reverse=True), fight["levels"])
                body_ = next(m for m in g["meshes"] if m["name"] == "fight_body_0")["primitives"][0]
                self.assertEqual(g["accessors"][body_["indices"]]["count"], 3 * fight["levels"][0])

    def test_the_same_moves(self):
        for path in FIGHTERS:
            with self.subTest(path.parent.parent.name):
                full, light = told(next(path.parent.glob("00-*.glb"))), told(path)
                self.assertEqual([a["name"] for a in full["animations"]], [a["name"] for a in light["animations"]])
                long = lambda g, a: max(g["accessors"][s["input"]]["max"][0] for s in a["samplers"])
                for a, b in zip(full["animations"], light["animations"]):
                    self.assertEqual(a["extras"], b["extras"])
                    self.assertAlmostEqual(long(full, a), long(light, b), 4)
                joints = lambda g: [g["nodes"][j]["name"] for j in g["skins"][0]["joints"]]
                self.assertEqual(joints(full), joints(light))

    def test_each_move_has_its_range_of_the_store(self):
        for path in FIGHTERS:
            with self.subTest(path.parent.parent.name):
                g = told(path)
                for kind, ranges in g["scenes"][0]["extras"]["fight"]["ranges"].items():
                    mesh = next((m for m in g["meshes"] if m["name"] == "fx_" + kind), None)
                    self.assertEqual(mesh is None, not ranges)                          # no stone: no mesh, nobody pays for it
                    if mesh is None:
                        continue
                    mesh, at = mesh["primitives"][0], 0
                    for first, count in sorted(ranges.values()):
                        self.assertEqual(first, at)
                        at += count
                    self.assertEqual(3 * at, g["accessors"][mesh["indices"]]["count"])

    def test_the_short_moves_ride_on_the_same_joints(self):
        """`motion.fight.moves`: joints and clips only, for the skeleton and the face of the light file beside it."""
        for path in FIGHTERS:
            with self.subTest(path.parent.parent.name):
                light, moves = told(path), told(path.with_name("moves.glb"))
                self.assertLessEqual(path.with_name("moves.glb").stat().st_size, 8e5)
                self.assertNotIn("images", moves)
                joints = [light["nodes"][j]["name"] for j in light["skins"][0]["joints"]]
                self.assertLessEqual(set(joints), {n["name"] for n in moves["nodes"]})
                faces = lambda g: max(len(m["primitives"][0].get("targets", [])) for m in g["meshes"])
                self.assertEqual(faces(light), faces(moves))
                # Everybody's moves, and the blows only this character has (`own_moves` of its cast module).
                clips = moves["animations"][0]["extras"]["clips"]
                names, own = {c["name"] for c in clips}, {"own", "ownf", "ownb", "ownd", "ownrun", "ownair"}
                self.assertEqual(sorted(names - own), sorted(c.name for c in short.moves()))
                self.assertTrue(all("rule" in c for c in clips if c["name"] in own))
                self.assertFalse(names & {a["name"] for a in light["animations"]})
                # One row after the other in the reel, none lost and none shared.
                self.assertEqual([c["first"] for c in clips[1:]], [c["first"] + c["rows"] for c in clips[:-1]])
                # All of its own blows or none: a character without any fights with everybody's.
                self.assertIn(len(names & own), {0, len(own)})
                self.assertLessEqual({c["rule"]["style"] for c in clips if c["name"] == "own"}, {"water", "dance"})

    def test_every_effect_has_a_bone_its_number_can_say(self):
        """More than 256 effects (Vavahady's doors) do not fit in a byte: the last ones would have moved with the first."""
        for path in FIGHTERS:
            with self.subTest(path.parent.parent.name):
                g = told(path)
                mesh = next(m for m in g["meshes"] if m["name"].startswith("fx_"))["primitives"][0]
                self.assertEqual(g["accessors"][mesh["attributes"]["JOINTS_0"]]["componentType"], 5121 if len(g["skins"][1]["joints"]) <= 256 else 5123)


class Short(unittest.TestCase):
    """The moves every fighter needs (`motion/fight/short.py`)."""

    def test_a_blow_says_when_it_hurts(self):
        for c in short.moves():
            with self.subTest(c.name):
                for a, b in c.extras().get("active", []):
                    self.assertTrue(0.05 < a < b < c.length - 0.15, "no sign, or no recovery")

    def test_what_goes_on_for_ever_closes(self):
        m = importlib.import_module("motion.cast.feo")
        rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
        for c in short.moves():
            if not c.extras().get("loop"):
                continue
            with self.subTest(c.name):
                for (name, path), x in c.bake(rig, ())[0].items():
                    if path == "translation":
                        self.assertLess(np.abs(x[0] - x[-1]).max(), 0.012, name)


def made(*parts):
    """What `motion.fx` built, as the store reads it."""
    p = fx.join(parts)
    return pool.Shape(p.v, p.n, p.c, p.look, p.flow, p.f)


RED = fx.lin(230, 40, 30)


class Effects(unittest.TestCase):
    def test_every_piece_is_a_grid(self):
        s = made(fx.orb(RED), fx.ring(RED), fx.beam(RED))
        for first, n, f in pool.pieces(s):
            rows, k, closed = lattice.frame(f, n)
            self.assertEqual(rows * k, n)
            np.testing.assert_array_equal(lattice.faces(rows, k, closed), f)
        self.assertIsNone(lattice.frame(np.array([[0, 1, 2], [2, 1, 3]]), 4))

    def test_a_drop_beside_a_wave_stays_a_drop(self):
        s = made(fx.ball(RED, fx.BODY, 48, 25), fx.moved(fx.ball(RED, fx.BODY, 14, 9), 0.01, (2, 0, 0)))
        g = pool.lighter(s, 0.2, 0.002)                                                    # a round wave as large as the fighter would keep its circle
        drop = g.f[g.v[g.f[:, 0], 0] > 1.5]
        self.assertLess(len(g.f), 0.6 * len(s.f))
        self.assertTrue((np.ptp(g.v[np.unique(drop)], axis=0) > 0.012).all())          # still as thick as it is wide
        self.assertLess(len(drop), 40)

    def test_a_needle_keeps_its_body(self):
        """A ray of a star, forty times as long as it is thick: measured by its length alone it came out flat."""
        t = np.linspace(0, 1, 9)
        s = made(fx.tube(np.c_[0 * t, t, 0 * t], np.full(9, 0.0125), [RED] * 9, 6, fx.THREAD))
        g = pool.lighter(s, 1.0, 0.02)
        self.assertLess(len(g.f), len(s.f) / 3)
        for ring in (g.v[g.v[:, 1] < 0.01], g.v[g.v[:, 1] > 0.99]):
            self.assertGreaterEqual(np.linalg.matrix_rank(ring - ring.mean(0), 1e-3), 2)

    def test_a_ring_stays_round_and_keeps_its_edge(self):
        s = made(fx.ring(RED))
        g = pool.lighter(s, 1.0, 0.007)
        self.assertLess(len(g.f), len(s.f) * 0.7)
        edge = g.v[np.abs(g.c[:, 3] - 0.95) < 1e-3]
        turn = np.sort(np.arctan2(edge[:, 0], edge[:, 2]))
        self.assertGreaterEqual(len(turn), 24)
        steps = np.diff(np.r_[turn, turn[0] + 2 * np.pi])
        self.assertLess(steps.max(), 1.6 * steps.min())                                 # no long side: a polygon is seen by its longest one

    def test_a_record_keeps_its_grooves(self):
        """Its rows of colour are finer than the surface may move, and all lie flat: thinned as a surface it was one grey plate."""
        s = made(shapes.record(fx.lin(20, 18, 24), RED, fx.WHITE))
        g = pool.lighter(s, 1.28, 0.008)
        self.assertLess(len(g.f), len(s.f) / 2)
        rows = lambda q: len(np.unique(np.hypot(q.v[:, 0], q.v[:, 2])[(np.abs(q.v[:, 1] - 0.012) < 1e-4)].round(3)))
        self.assertGreater(rows(g), 0.6 * rows(s))

    def test_a_block_is_a_box(self):
        """Twelve triangles, turned outwards, of the same colour; a ball is no box."""
        s = made(shapes.box(RED, (0.075, 0.04, 0.05)))
        g = pool.lighter(s, 1.0, 0.008)
        self.assertEqual(len(g.f), 12)
        a, b, c = (g.v[g.f[:, k]] for k in range(3))
        self.assertTrue((((a + b + c) / 3 * np.cross(b - a, c - a)).sum(1) > 0).all())
        inside = lambda q: np.einsum("ij,ij->i", q.v[q.f[:, 0]], np.cross(q.v[q.f[:, 1]], q.v[q.f[:, 2]])).sum() / 6
        self.assertAlmostEqual(inside(g) / inside(s), 1, 2)                             # neither larger nor smaller to the eye
        np.testing.assert_allclose(g.c, np.tile(fx.fade(RED, 1), (len(g.c), 1)), atol=1e-4)
        self.assertGreater(len(pool.lighter(made(fx.moved(fx.ball(RED, fx.BODY), 0.05)), 1.0, 0.008).f), 12)

    def test_a_small_ball_is_no_box(self):
        """The head of a note is so small that its corners would stand out of it by nearly nothing: it is round all the same."""
        g = pool.lighter(made(shapes.note(RED, "crotchet", 0)), 0.07, 0.01)
        head = g.f[(g.v[g.f][:, :, 1] < 0.24).all(1) & (np.abs(g.n[g.f[:, 0]]).max(1) < 0.999)]
        self.assertGreaterEqual(len(head), 20)

    def test_what_touches_keeps_the_same_columns(self):
        """The record and its rim: with other columns there was a gap between them."""
        s = made(shapes.record(fx.lin(20, 18, 24), RED, fx.WHITE))
        g = pool.lighter(s, 1.0, 0.012)
        out = np.hypot(g.v[:, 0], g.v[:, 2]) > 0.95
        turns = [np.unique(np.round(np.arctan2(g.v[row, 0], g.v[row, 2]) + 4, 3) % 6.283) for row in (out & (np.abs(g.v[:, 1] - h) < 1e-4) for h in (0.0, 0.006, 0.012))]
        self.assertEqual({len(t) for t in turns}, {len(turns[0])})
        self.assertLess(len(turns[0]), 72)

    def test_what_is_shown_large_keeps_more(self):
        s = made(fx.ball(RED, fx.BODY, 24, 13))
        small, large = (len(pool.lighter(s, size, 0.005).f) for size in (0.1, 2.0))
        self.assertLess(2 * small, large)


    def test_a_door_of_light_stays_round(self):
        """A glow counts for a part of its form, but a long thread of it draws a line: the rim of a door was an octagon."""
        t = np.linspace(0, 2 * np.pi, 73)
        s = made(fx.tube(np.c_[0.4 * np.cos(t), 0.4 * np.sin(t), 0 * t], np.full(73, 0.03), [RED] * 73, 7, fx.GLOW))
        g = pool.lighter(s, 1.0, 0.0137)
        self.assertLess(len(g.f), 0.4 * len(s.f))
        self.assertGreaterEqual(len(np.unique(np.round(np.arctan2(g.v[:, 1], g.v[:, 0]) % (2 * np.pi), 1))), 11)

    def test_a_small_light_does_not_vanish(self):
        """A ball of light with its two poles alone has no surface: the fireflies had gone."""
        g = pool.lighter(made(fx.ball(RED, fx.GLOW)), 0.02, 0.0137)
        self.assertGreaterEqual(len(g.f), 8)
        self.assertTrue((np.ptp(g.v, axis=0) > 0.8).all())

    def test_the_first_distance_that_holds(self):
        for right in range(len(pool.FAR)):
            self.assertEqual(pool.finest(lambda k: k >= right), right)
        self.assertEqual(pool.finest(lambda k: False), len(pool.FAR) - 1)
        self.assertEqual(pool.finest(lambda k: k >= 3, 7), 7)


@unittest.skipUnless(MODULES, "meshoptimizer is not there")
class Solid(unittest.TestCase):
    """What hides what is behind it: ink and stone (`solid.py`), and a crowd of small things."""

    def setUp(self):
        v, f = ball(0.5, (0, 0, 0), 10)
        n, self.many, self.f = v / 0.5, len(v), f
        line = np.r_[v, v * 1.05], np.r_[n, -n], np.r_[np.tile([0.2, 0.4, 0.9, 1], (len(v), 1)), np.tile([0.01, 0.01, 0.02, 1], (len(v), 1))]
        self.ink = pool.Shape(*line, np.tile([0, 1, 0.3, 1.0], (2 * len(v), 1)), np.zeros((2 * len(v), 4)), np.r_[f, f[:, ::-1] + len(v)], solid="ink")

    def test_ink_and_stone_are_told_from_light(self):
        look, flow = np.tile([0, 1, 0.3, 1.0], (4, 1)), np.zeros((4, 4))
        self.assertEqual(solid.kind(look, flow), "ink")
        self.assertEqual(solid.kind(look, flow - [0, 0, 0, 0.5]), "stone")
        self.assertIsNone(solid.kind(look * [1, 1, 1, 0], flow))
        self.assertIsNone(solid.kind(look * [1, 0, 1, 1], flow))

    def test_a_black_line_is_known_by_its_skin(self):
        cut = [(a, n, f, self.ink.c[a:a + n]) for a, n, f in pool.pieces(self.ink)]
        self.assertEqual(solid.lines(cut), {1: 0})

    @unittest.skipUnless(MODULES, "meshoptimizer is not installed")
    def test_a_line_takes_the_triangles_of_its_skin(self):
        (g,) = solid.faces([(self.ink, 1.0, 0.03)], pool.pieces)
        self.assertLess(len(g), len(self.ink.f) / 2)
        skin, line = np.split(g, 2)
        self.assertTrue((skin == line[:, ::-1] - self.many).all())

    def test_paint_stands_off_its_skin(self):
        self.assertIs(solid.lifted(self.ink, 1.0, 0.02), self.ink.v)
        self.ink.flow[3, 2] = 1
        off = np.linalg.norm(solid.lifted(self.ink, 1.0, 0.02) - self.ink.v, axis=1)
        self.assertGreater(off[3], 0)
        self.assertEqual((off > 0).sum(), 1)

    def test_a_dust_is_thinned_and_a_few_sparks_are_not(self):
        dust = lambda n: fx.join([fx.moved(fx.ball(np.ones(4), fx.FLAT, n=4, rows=3), 0.005, (k % 25 * 0.05, k // 25 * 0.05, 0)) for k in range(n)])
        for many, left in ((500, 167), (60, 60)):
            p = dust(many)
            s = pool.lighter(pool.Shape(p.v, p.n, p.c, p.look, p.flow, p.f), 1.0, 0.02)
            self.assertEqual(len(np.unique(s.piece)), left)

    def test_hairs_on_a_skin_are_drawn_on_it_and_a_head_of_curls_is_not(self):
        v, f = ball(0.05, (0, 0, 0), 40)
        r = np.random.default_rng(1).normal(size=(body.MANY + 20, 3))
        r /= np.linalg.norm(r, axis=1, keepdims=True)

        def hairs(off):
            return (r[:, None] * off + 0.0005 * np.eye(3)[None]).reshape(-1, 3), np.arange(3 * len(r)).reshape(-1, 3)
        sets = [(v, f), hairs(0.0505), hairs(0.065)]
        at = np.cumsum([0] + [len(x) for x, _ in sets])
        b = SimpleNamespace(v=np.concatenate([x for x, _ in sets]), f=np.concatenate([g + a for (_, g), a in zip(sets, at)]), part=np.repeat([0, 1, 2], [len(g) for _, g in sets]))
        self.assertEqual(body.beards(b), {1})


class Brows(unittest.TestCase):
    @unittest.skipUnless(MODULES, "meshoptimizer is not installed")
    def test_a_brow_drawn_on_skin_keeps_its_colours(self):
        from motion.fight import faces
        x, y = np.meshgrid(np.linspace(0, 1, 30), np.linspace(0, 0.3, 20))
        v = np.stack([x, y, 0.05 * x * x], -1).reshape(-1, 3)
        k = np.arange(600).reshape(20, 30)
        f = np.concatenate([np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, :-1]], -1), np.stack([k[1:, :-1], k[:-1, 1:], k[1:, 1:]], -1)]).reshape(-1, 3)
        n, dark = np.tile([0.0, 0, 1], (600, 1)), np.abs(v[:, 1] - 0.15 - 0.05 * np.sin(6 * v[:, 0])) < 0.06
        left = {}
        for name, c in ("plain", np.full((600, 3), 0.1)), ("drawn", np.where(dark[:, None], 0.05, 0.8) * np.ones(3)):
            part = (0, "face_brow_l", dict(POSITION=v, NORMAL=n, COLOR_0=c), f)
            left[name] = faces.face(SimpleNamespace(parts=[part], shapes=[np.array([[[0, 0.1, 0]] * 600])]))
        self.assertLessEqual(len(left["plain"].f), 90)
        self.assertGreater(len(left["drawn"].f), 150)
        self.assertLess(left["drawn"].c.min(), 0.06)


class Curves(unittest.TestCase):
    def test_what_the_eye_knows_as_a_curve(self):
        a = np.linspace(0, 4 * np.pi, 60)
        tube = lambda way: fx.tube(way, np.full(len(way), 0.01), np.ones((len(way), 4)), n=5).v.reshape(len(way), 5, 3)
        self.assertTrue(lattice.round_(tube(np.c_[np.cos(a), 0.1 * a, np.sin(a)])))
        zigzag = np.c_[np.arange(60) * 0.05, 0.05 * (np.arange(60) % 2), np.zeros(60)]
        self.assertFalse(lattice.round_(tube(zigzag)))


class Order(unittest.TestCase):
    def test_the_same_faces_in_another_order(self):
        """Every group keeps its own faces, turned the same way; the points nobody uses are gone."""
        v, f = ball(1, (0, 0, 0))
        v = np.r_[[[9, 9, 9]], v]
        r = np.random.default_rng(1)
        groups = [r.permutation(f[: len(f) // 2] + 1), r.permutation(f[len(f) // 2:] + 1)]
        laid, old = thin.ordered(groups)
        self.assertEqual(len(old), len(v) - 1)

        def told_by(corners):                                                           # each face from its lowest corner on, so that its turn counts and its start does not
            return sorted(tuple(np.roll(c, -min(range(3), key=lambda k: tuple(c[k])), 0).ravel().round(6)) for c in corners)

        for a, b in zip(groups, laid):
            self.assertEqual(told_by(v[a]), told_by(v[old][b]))


class Bake(unittest.TestCase):
    def test_the_nearest_surface_is_read(self):
        """Two sheets that nearly touch: the one the light skin lies on gives its colour, not the one above it."""
        square = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float) * 0.1
        f = np.array([[0, 1, 2], [0, 2, 3]])
        up = np.tile([0.0, 0, 1], (8, 1))
        full = SimpleNamespace(v=np.r_[square, square + [0, 0, 0.005]], f=np.r_[f, f + 4], n=up, c=np.r_[np.tile([1.0, 0, 0], (4, 1)), np.tile([0, 0, 1.0], (4, 1))], part=np.zeros(4, int), matter=np.array([[0.5, 0.0]]))
        light = SimpleNamespace(v=square + [0, 0, 0.0004], f=f, c=np.zeros((4, 3)))
        uv = np.stack([square[f][..., 0] * 10, square[f][..., 1] * 10], -1)
        kept, bake.hollows = bake.hollows, lambda b, uv, side: np.ones((side, side))
        try:
            colour, normal, matter, lost = bake.bake(full, light, np.zeros(2, int), uv, np.tile([0.0, 0, 1], (2, 3, 1)), {}, 32)
        finally:
            bake.hollows = kept
        self.assertEqual(lost, 0)
        self.assertEqual(colour[16, 16].tolist(), [255, 0, 0])
        self.assertEqual(normal[16, 16].tolist(), [128, 128, 255])

    def sheets(self):
        return np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float) * 0.1, np.array([[0, 1, 2], [0, 2, 3]])

    def test_a_line_drawn_on_the_skin_is_kept(self):
        """The mouth is a thin part over the head: the light head has its colour there although the skin is nearer."""
        square, f = self.sheets()
        line = square * [0.4, 1, 1] + [0, 0, 0.004]
        full = SimpleNamespace(v=np.r_[square, line], f=np.r_[f, f + 4], n=np.tile([0.0, 0, 1], (8, 1)), c=np.r_[np.tile([1.0, 0, 0], (4, 1)), np.tile([0, 0, 0.0], (4, 1))], part=np.array([0, 0, 1, 1]), matter=np.full((2, 2), 0.5))
        light = SimpleNamespace(v=square, f=f, c=np.ones((4, 3)))
        uv = np.stack([square[f][..., 0] * 10, square[f][..., 1] * 10], -1)
        kept, bake.hollows = bake.hollows, lambda b, uv, side: np.ones((side, side))
        try:
            colour, *_ = bake.bake(full, light, np.zeros(2, int), uv, np.tile([0.0, 0, 1], (2, 3, 1)), {1: 0}, 32)
        finally:
            bake.hollows = kept
        self.assertEqual([colour[16, x].tolist() for x in (4, 24)], [[0, 0, 0], [255, 0, 0]])

    def test_a_fold_is_dark_and_its_neighbour_on_the_picture_is_not(self):
        """A floor with a wall at its foot, beside a sheet in the open on the picture: the shadow stays on the floor."""
        square, f = self.sheets()
        wall, far = square[:, [2, 1, 0]], square + [5.0, 0, 0]
        b = SimpleNamespace(v=np.r_[square, wall, far], f=np.r_[f, f[:, ::-1] + 4, f + 8], part=np.zeros(6, int), names=["coat"], player=SimpleNamespace(clips={}))
        at = square[f][..., :2] * 10
        uv = np.r_[at * [0.4, 0.9], at * 0.05 + 0.94, at * [0.4, 0.9] + [0.41, 0]]
        kept, body.posed = body.posed, lambda b, *_: b.v
        try:
            light = bake.hollows(b, uv, 128)
        finally:
            body.posed = kept
        self.assertLess(light[64, 3], light[64, 48] - 0.1)
        self.assertGreater(light[64, 53:100].min(), 0.99)
        self.assertGreaterEqual(light.min(), 0)

    def test_a_flat_sole_stays_flat_up_to_its_edge(self):
        v = np.array([[0, 0, 0], [1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
        n = bake.corners(v, np.array([[0, 1, 2], [0, 3, 1]]))
        self.assertTrue(np.allclose(np.abs(n[0]) @ [0, 1, 0], 1))


    def test_a_sliver_does_not_look_its_own_way(self):
        """Two flat sheets joined by a step of 0.001: its faces look sideways, the skin must not."""
        v = np.array([[0, 0, 0], [0.1, 0, 0], [0.1, 0.1, 0], [0, 0.1, 0], [0.1, 0, 0.001], [0.1, 0.1, 0.001], [0.2, 0, 0.001], [0.2, 0.1, 0.001]])
        f = np.array([[0, 1, 2], [0, 2, 3], [4, 6, 7], [4, 7, 5], [1, 5, 2], [1, 4, 5]])
        self.assertGreater(bake.corners(v, f)[4:, :, 2].min(), 0.99)
        # a step ten times as high is a real edge
        v[4:, 2] = 0.01
        self.assertLess(np.abs(bake.corners(v, f)[4:, :, 2]).max(), 0.01)


class Flat(unittest.TestCase):
    """A patch that comes back over itself on the picture."""

    def strip(self, xs):
        n = len(xs)
        uv = np.array([[x, y] for x in xs for y in (0.0, 1.0)])
        f = np.array([q for i in range(n - 1) for q in ([2 * i, 2 * i + 2, 2 * i + 3], [2 * i, 2 * i + 3, 2 * i + 1])])
        return f, uv[f]

    def test_a_fold_is_cut_apart(self):
        f, uv = self.strip([0, 1, 2, 3, 2.5, 1.5, 0.5])
        self.assertGreater(len(unwrap.covering(uv)[0]), 0)
        out, cut = unwrap.unfold(f, uv)
        self.assertGreaterEqual(cut, 1)
        self.assertEqual(len(unwrap.covering(out)[0]), 0)
        self.assertTrue(np.allclose(np.ptp(out, axis=1), np.ptp(uv, axis=1)))            # each face keeps its size

    def test_a_flat_patch_is_left_as_it_is(self):
        f, uv = self.strip([0, 1, 2, 3])
        out, cut = unwrap.unfold(f, uv)
        self.assertEqual(cut, 0)
        self.assertTrue((out == uv).all())


def quilt(n=16):
    """A flat sheet of n x n squares in two halves: each half has its own patch of the picture, one red, one blue, with green between them. Returns (points, faces, picture)."""
    k = n // 2
    x, y = np.meshgrid(np.arange(k + 1), np.arange(n + 1))
    one = np.stack([x, y], -1).reshape(-1, 2)
    at = np.arange(len(one)).reshape(n + 1, k + 1)
    a, b, c, d = at[:-1, :-1].ravel(), at[:-1, 1:].ravel(), at[1:, :-1].ravel(), at[1:, 1:].ravel()
    f = np.r_[np.c_[a, b, c], np.c_[b, d, c]]
    v = np.r_[np.c_[one, 0 * one[:, 0]], np.c_[one + [k, 0], 0 * one[:, 0]]] / n
    uv = np.r_[one * [0.4 / k, 1 / n], one * [0.4 / k, 1 / n] + [0.6, 0]]
    picture = np.zeros((64, 64, 3), np.uint8)
    picture[:, :27, 0] = picture[:, 37:, 2] = picture[:, 27:37, 1] = 255
    return dict(v=v, uv=uv, n=np.tile([0.0, 0, 1], (len(v), 1))), np.r_[f, f + len(one)], picture


class Seams(unittest.TestCase):
    def setUp(self):
        self.points, self.f, self.picture = quilt()
        self.patch = seams.patches(self.f, self.points["uv"])

    def wrong(self, f, points=None):
        points = points or self.points
        return seams.wrong(self.f, f, points["v"], points["uv"], self.picture)[1]

    def test_each_half_is_a_patch(self):
        np.testing.assert_array_equal(self.patch == self.patch[0], np.arange(len(self.patch)) < len(self.patch) // 2)

    def test_a_triangle_across_the_patches_is_found_and_mended(self):
        half = len(self.points["v"]) // 2
        # the corners of the sheet, taken on both halves: green shows between them
        corner = lambda x, y, side: side * half + int(np.flatnonzero((self.points["v"][side * half:side * half + half] == [x, y, 0]).all(1))[0])
        across = np.array([[corner(0, 0, 0), corner(1, 0, 1), corner(0, 1, 0)], [corner(1, 0, 1), corner(1, 1, 1), corner(0, 1, 0)]])
        self.assertGreater(self.wrong(across), 0.15)
        f, points, patch = seams.mended(across, self.points, self.patch)
        self.assertTrue((patch[f] == patch[f][:, :1]).all())
        np.testing.assert_allclose(points["v"][f], self.points["v"][across])
        shown = points["uv"][f][..., 0]
        self.assertTrue(((shown <= 0.4) | (shown >= 0.6)).all())
        self.assertEqual({len(x) for x in points.values()}, {len(patch)})

    def test_a_corner_that_has_a_point_on_the_patch_takes_it(self):
        v, half = self.points["v"], len(self.points["v"]) // 2
        left, right = np.flatnonzero((v == v[np.flatnonzero(np.isclose(v[:half, 0], 0.5))[3]]).all(1))
        t = self.f[(self.f == left).any(1)][:1]
        f, points, _ = seams.mended(np.where(t == left, right, t), self.points, self.patch)
        np.testing.assert_array_equal(f, t)
        self.assertEqual(len(points["v"]), len(v))

    @unittest.skipUnless(MODULES, "meshoptimizer is not installed")
    def test_thinning_crosses_the_seam_and_is_mended(self):
        extra = np.c_[self.points["n"], self.points["uv"]]
        (f, _), = thin.thin([(self.f, self.points["v"], extra, [0.01] * 5, 12, 0.5, ["Permissive"])])
        self.assertLess(len(f), 40)
        f, points, patch = seams.mended(f, self.points, self.patch)
        self.assertTrue((patch[f] == patch[f][:, :1]).all())
        self.assertTrue(((points["uv"][f][..., 0] <= 0.4) | (points["uv"][f][..., 0] >= 0.6)).all())


class Outline(unittest.TestCase):
    def test_gap(self):
        a = np.zeros((40, 40), bool)
        a[10:20, 10:20] = True
        self.assertEqual(compare.gap(a, a), 0)
        b = a.copy()
        b[14, 20:24] = True
        self.assertAlmostEqual(compare.gap(a, b), 4)
        self.assertAlmostEqual(compare.gap(b, a), 4)

    def test_depths_show_a_ball_round(self):
        v, f = ball(0.5, (0, 0, 0), 24)
        s = compare.shadow(v, f, np.zeros(3))
        self.assertEqual(len(s), 8)
        self.assertTrue(np.allclose(s.sum((1, 2)) / (np.pi * (0.5 * body.SIZE / body.SPAN) ** 2), 1, atol=0.03))


if __name__ == "__main__":
    unittest.main()
