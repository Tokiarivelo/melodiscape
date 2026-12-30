"""python -m unittest tests.test_fight   (from .kiro/skills/chibi-animate/; needs numba, and meshoptimizer for the tests that thin: they are skipped without it)"""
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
    from motion.fight import bake, body, compare, pool, rays, thin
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
                    mesh = next(m for m in g["meshes"] if m["name"] == "fx_" + kind)["primitives"][0]
                    at = 0
                    for first, count in sorted(ranges.values()):
                        self.assertEqual(first, at)
                        at += count
                    self.assertEqual(3 * at, g["accessors"][mesh["indices"]]["count"])


@unittest.skipUnless(MODULES, "meshoptimizer is not there")
class Effects(unittest.TestCase):
    def shape(self, *balls):
        v, f, at = [], [], 0
        for b in balls:
            v.append(b[0])
            f.append(b[1] + at)
            at += len(b[0])
        v = np.concatenate(v)
        rows = np.ones((len(v), 4)) * 0.5
        return pool.Shape(v, np.zeros((len(v), 3)), rows, rows, rows, np.concatenate(f))

    def test_a_drop_beside_a_wave_stays_a_drop(self):
        s = self.shape(ball(1, (0, 0, 0), 24), ball(0.01, (2, 0, 0)))
        (f,) = pool.lighter([s], [1.0], 0.01)
        drop = s.v[np.unique(f[s.v[f[:, 0], 0] > 1.5])]
        self.assertLess(len(f), 0.6 * len(s.f))
        self.assertTrue((np.ptp(drop, axis=0) > 0.012).all())                            # still as thick as it is wide
        self.assertLess(len(drop), 40)

    def test_what_is_shown_large_keeps_more(self):
        s = self.shape(ball(1, (0, 0, 0), 24))
        small, large = (len(pool.lighter([s], [size], 0.005)[0]) for size in (0.1, 2.0))
        self.assertLess(2 * small, large)


class Bake(unittest.TestCase):
    def test_the_nearest_surface_is_read(self):
        """Two sheets that nearly touch: the one the light skin lies on gives its colour, not the one above it."""
        square = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float) * 0.1
        f = np.array([[0, 1, 2], [0, 2, 3]])
        up = np.tile([0.0, 0, 1], (8, 1))
        full = SimpleNamespace(v=np.r_[square, square + [0, 0, 0.005]], f=np.r_[f, f + 4], n=up, c=np.r_[np.tile([1.0, 0, 0], (4, 1)), np.tile([0, 0, 1.0], (4, 1))], part=np.zeros(4, int), matter=np.array([[0.5, 0.0]]))
        light = SimpleNamespace(v=square + [0, 0, 0.0004], f=f, c=np.zeros((4, 3)))
        uv = np.stack([square[f][..., 0] * 10, square[f][..., 1] * 10], -1)
        kept, bake.hollows = bake.hollows, lambda *_: np.ones((32, 32))
        try:
            colour, normal, matter, lost = bake.bake(full, light, np.zeros(2, int), uv, np.tile([0.0, 0, 1], (2, 3, 1)), {}, 32)
        finally:
            bake.hollows = kept
        self.assertEqual(lost, 0)
        self.assertEqual(colour[16, 16].tolist(), [255, 0, 0])
        self.assertEqual(normal[16, 16].tolist(), [128, 128, 255])

    def sheets(self):
        square = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float) * 0.1
        return square, np.array([[0, 1, 2], [0, 2, 3]])

    def test_a_line_drawn_on_the_skin_is_kept(self):
        """The mouth is a thin part over the head: the light head has its colour there although the skin is nearer."""
        square, f = self.sheets()
        line = square * [0.4, 1, 1] + [0, 0, 0.004]
        full = SimpleNamespace(v=np.r_[square, line], f=np.r_[f, f + 4], n=np.tile([0.0, 0, 1], (8, 1)), c=np.r_[np.tile([1.0, 0, 0], (4, 1)), np.tile([0, 0, 0.0], (4, 1))], part=np.array([0, 0, 1, 1]), matter=np.full((2, 2), 0.5))
        light = SimpleNamespace(v=square, f=f, c=np.ones((4, 3)))
        uv = np.stack([square[f][..., 0] * 10, square[f][..., 1] * 10], -1)
        kept, bake.hollows = bake.hollows, lambda *_: np.ones((32, 32))
        try:
            colour, *_ = bake.bake(full, light, np.zeros(2, int), uv, np.tile([0.0, 0, 1], (2, 3, 1)), {1: 0}, 32)
        finally:
            bake.hollows = kept
        self.assertEqual([colour[16, x].tolist() for x in (4, 24)], [[0, 0, 0], [255, 0, 0]])

    def test_a_cloth_just_under_another_is_as_light(self):
        square, f = self.sheets()
        v = np.r_[square, square * [0.5, 1, 1] + [0, 0, 0.002]]
        flat = np.concatenate([square[f][..., :2] * 10 * 60, square[f][..., :2] * 10 * 60 + [64, 0]])
        b = SimpleNamespace(v=v, f=np.r_[f, f + 4], part=np.zeros(4, int), names=["coat"], player=SimpleNamespace(clips={}))
        kept, body.posed = body.posed, lambda b, *_: b.v
        try:
            im = bake.hollows(b, flat, 128)
        finally:
            body.posed = kept
        c = bake.COARSER
        under, free = im[30 * c, 10 * c], im[30 * c, 50 * c]
        self.assertGreater(under, 0.9)
        self.assertGreater(free, 0.8)

    def test_a_flat_sole_stays_flat_up_to_its_edge(self):
        v = np.array([[0, 0, 0], [1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
        n = bake.corners(v, np.array([[0, 1, 2], [0, 3, 1]]))
        self.assertTrue(np.allclose(np.abs(n[0]) @ [0, 1, 0], 1))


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
