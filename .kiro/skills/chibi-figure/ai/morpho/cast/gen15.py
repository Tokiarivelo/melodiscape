"""Generation 15: Landy ("silk"), a swordswoman whose blows are brush strokes of ink, water and fire, and whose breath becomes a dragon.
The drawing was made here (`references/gen15-landy/src`: sketch, four variants, the best parts joined, a second light pass) from the general idea of a third-party picture; her face is nobody's.

~/.venvs/bpy/bin/python -m morpho.cast.gen15 OUT.blend [--fine 1.0] [--only NAMES] [--skip NAMES]     (from ai/)
She stands on the scouts' body (`gen12`): their joints, moves and clothes fit her. Own: the face, the hair, what she wears (`gen15_wear`), the sword.
H is the head of the drawing enlarged to 768 x 768 (one and a half times the panel, corner 280, 72).
"""
import argparse
import os

import bpy
import numpy as np

from .. import figure
from ..kit import V, evaluate, grad, mesh, noise, pchip, relax, smooth01, spline, ssub, sun
from .gen12 import SEE, ear, lock_field
from .stage import Stage, column, lathe, mix, rgb
from .traced import Rows, Traced

HZ, HO, EYES = 1.5, V(280, 72), V(0, 0, 824)                                        # 8 lower than Vavahady's: her pupils are drawn at 500, his at 488
SKIN, HAIR, INNER = (242, 214, 200), (52, 37, 43), (164, 34, 88)


def to_head(P):
    """Head frame to picture H."""
    return (SEE(P + EYES)[:, :2] - HO) * HZ


BALD = [(-138, 9, -88, -20), (-135, 32, -98, 0, 2.3, 0), (-128, 56, -108, 24, 2.4, 0), (-117, 78, -115, 52, 2.4, 0), (-100, 101, -120, 80, 2.4, 0), (-77, 120, -124, 114, 2.4, 0), (-50, 133, -126, 136, 2.4, 0),
        (-26, 140, -126, 152, 2.4, 0), (0, 145, -125, 162), (45, 149, -128, 170), (90, 151, -130, 172), (130, 149, -128, 168), (165, 136, -117, 155), (192, 112, -94, 132), (211, 78, -60, 98), (222, 42, -24, 62), (227, 10, 8, 30)]
FACE = Traced(os.path.join(os.path.dirname(__file__), "gen15-face.json"), BALD, to_head, HZ, 2.2, SKIN)
NECK = [(-262, 0, 12, 40, 40), (-206, 0, 16, 36, 38), (-180, 0, 18, 35, 37), (-90, 0, 22, 38, 40)]


def skin(P):
    return sun(sun(FACE.skin_field(P), column(P, NECK, 2.0), 10), ear(P), 8)


def skin_colour(v):
    return mix(FACE.colour(v), 0.30 * smooth01((np.abs(v[:, 0]) - 150) / 14) * (v[:, 2] < 40), rgb(226, 158, 146))


# ---- hair: a straight bob cut at the shoulders, another colour under it
DOME = Rows([(-212, 208, -86, 214), (-190, 218, -98, 228), (-150, 223, -106, 236), (-95, 227, -116, 240), (-9, 230, -134, 242), (78, 226, -152, 240), (130, 220, -160, 236), (164, 212, -163, 230), (206, 196, -156, 216),
             (240, 174, -142, 196), (266, 144, -118, 168), (286, 106, -86, 130), (299, 66, -52, 90), (306, 24, -16, 52)], 2.3)
HAIRLINE = np.array([(0, 176), (20, 172), (36, 150), (48, 110), (58, 40), (66, -30), (74, -80), (90, -110), (120, -120), (180, -120)], float)
PART = V(-22, -46, 292)                                                              # where the locks leave from, a little to her right
HUB = V(0, 34, 60)


def on_dome(az, el, more=0.0):
    """The dome met from its hub: azimuth from the front (left positive), elevation; under the hub's height it is met level, `el` being then a height below it."""
    a = np.radians(az)
    e = np.radians(max(el, 0))
    c = HUB + [0, 0, min(el, 0)]
    n = V(np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e))
    r = np.arange(20, 330, 1.5)
    d = evaluate(DOME, c + np.outer(r, n))
    return c + n * ((r[np.flatnonzero(d < 0)[-1]] if (d < 0).any() else 20.0) + more)


def fall(az, low, wide, more=0.0, turn=0.0, seed=0):
    """A lock from the parting over the head and straight down to its cut."""
    a, p = PART, []
    top = on_dome(az, 62, more)
    for t in (0.0, 0.33, 0.66):
        q = a + (top - a) * t
        n = (q - HUB) / np.linalg.norm(q - HUB)
        r = np.arange(20, 330, 1.5)
        d = evaluate(DOME, HUB + np.outer(r, n))
        p.append((*(HUB + n * (r[np.flatnonzero(d < 0)[-1]] + more - 9 * (t == 0))), wide * (0.35 + 0.65 * t)))
    for el, w in ((62, 0.95), (36, 1.0), (8, 1.0)):
        p.append((*on_dome(az, el, more), w * wide))
    for z, w in ((20, 1.0), (-60, 1.0), (-140, 0.98), (low + 24, 0.92), (low + 6, 0.8), (low, 0.62)):
        q = on_dome(az + turn * smooth01((-z) / 200) + 1.6 * np.sin(z / 46 + seed), z - HUB[2], more - 16 * smooth01((-z - 130) / 90))
        p.append((q[0], q[1], z, w * wide))
    return np.array(p)


FRINGE = {                                                                           # (x, y, half width) in H, from the parting down
    "a": (5, [(352, 92, 6), (278, 150, 17), (236, 220, 21), (214, 285, 13), (208, 345, 11), (213, 395, 10), (224, 432, 7), (241, 455, 1.5)]),
    "b": (6, [(352, 92, 6), (320, 150, 15), (309, 225, 22), (310, 290, 21), (317, 345, 18), (331, 400, 14), (351, 445, 8), (371, 476, 1.5)]),
    "c": (9, [(354, 92, 6), (386, 155, 17), (424, 228, 26), (443, 290, 23), (458, 345, 18), (472, 392, 14), (484, 426, 9), (495, 453, 1.5)]),
    "d": (12, [(346, 90, 8), (232, 160, 30), (178, 245, 32), (150, 340, 29), (130, 440, 27), (121, 550, 27), (121, 670, 25), (127, 762, 20), (131, 790, 13)]),
    "e": (12, [(358, 90, 8), (470, 150, 36), (556, 235, 42), (605, 335, 35), (632, 440, 29), (642, 550, 27), (642, 670, 25), (637, 762, 20), (633, 790, 13)]),
}
DROP = {"d": {6: (-96, 24), 7: (-88, 18), 8: (-80, 10)}, "e": {6: (-96, 24), 7: (-88, 18), 8: (-80, 10)}}


def fringe():
    out = {}
    for k, (up, p) in FRINGE.items():
        a = np.array(p, float)
        front = lambda P: (lambda w: w * DOME(P) + (1 - w) * (FACE.bald(P) - 10))(smooth01((P[:, 2] - 40) / 120))
        base = DOME if k in "de" else front
        q = FACE.lay(a[:, :2], base)
        n = grad(base, q)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        q = q + n * np.full(len(q), up - 6.0)[:, None]
        top = HUB + (PART - HUB) * 1.0
        lead = []
        for t, r in ((0.0, 7), (0.5, 13)):                                            # from the parting itself: without them the crown had a step behind the fringe
            n = top + (q[0] - top) * t - HUB
            n /= np.linalg.norm(n)
            e = np.arange(20, 330, 1.5)
            d = evaluate(DOME, HUB + np.outer(e, n))
            lead.append((*(HUB + n * (e[np.flatnonzero(d < 0)[-1]] + (-8 if t == 0 else up - 7))), r / HZ))
        for i, (y, _) in DROP.get(k, {}).items():                                     # under the jaw the drawing's sight line meets the back of the bob: depth given
            q[i, 1] = y
        a[0, 2] = max(a[0, 2], 16)
        out[k] = np.r_[lead, np.c_[q, a[:, 2] / HZ]]
    return out


def bob():
    """Outer locks all round, a second row of the other colour under them."""
    out = {}
    for s in (-1, 1):
        for i, az in enumerate((66, 82, 98, 114, 130, 146, 162, 176)):
            out["%s%d" % ("rl"[s > 0], i)] = fall(s * az, -206 - 3 * (i % 2), 35 - 2 * (i % 3), 3 + 3 * (i % 2), 0, i)
    for s in (-1, 1):                                                                 # the crown between the fringe and the bob: bald and shining like a ball without them
        for i, az in enumerate((36, 51)):
            p = fall(s * az, -206, 33, 1 + 3 * i, 0, i)[:3]
            out["top_%s%d" % ("rl"[s > 0], i)] = np.r_[p, [(*on_dome(s * (az + 5 * t), el, 1 + 3 * i - 16 * t ** 3), 33 * (1 - 0.75 * t ** 2)) for t, el in ((0, 62), (0.3, 50), (0.6, 38), (0.85, 28), (1, 20))]]
    return out


def threads():
    """Thin locks of the other colour lying among the outer ones. (Painted as noise they came out as a leopard's spots.)"""
    return {"t%d" % i: fall(az, low, w, 9, 0, i) for i, (az, low, w) in enumerate(((-58, -120, 4.5), (-90, -190, 5), (-122, -196, 5.5), (-154, -200, 5), (74, -186, 5), (106, -194, 5.5), (138, -198, 5), (170, -200, 4.5)))}


def under_bob():
    out = {}
    for s in (-1, 1):
        for i, (az, r, w) in enumerate(((62, 0.70, 19), (74, 0.80, 21), (92, 0.86, 24), (112, 0.86, 27), (134, 0.86, 28), (158, 0.86, 30))):
            p = []
            for z, k in ((-40, 0.6), (-80, 1.0), (-130, 1.05), (-172, 0.95), (-194, 0.6), (-200, 0.2)):
                q = on_dome(s * az, z - HUB[2], 0)
                p.append((q[0] * r, HUB[1] + (q[1] - HUB[1]) * r, z - 4 * (i % 2), w * k))
            out["%s%d" % ("rl"[s > 0], i)] = np.array(p)
    return out


def mass(P):
    """What fills the locks: the crown and a skirt of hair, hollow round the neck."""
    e = P[:, 2] - pchip(*HAIRLINE.T, np.degrees(np.arctan2(np.abs(P[:, 0]), 30 - P[:, 1])))
    d = np.maximum(DOME(P) + 12, 0.75 * -e)
    return ssub(d, np.maximum(DOME(P) + 52, P[:, 2] + 62), 6)


def hair_colour(v):
    c = np.repeat(rgb(*HAIR)[None], len(v), 0) * (0.92 + 0.24 * noise(v * [1, 0.7, 0.22], 22, 6))[:, None]
    return mix(c, 0.34 * np.exp(-((v[:, 2] - 176 - 0.0012 * v[:, 0] ** 2) / 26) ** 2) * smooth01((noise(v * [1, 0.6, 0.1], 11, 2) + 0.25) * 2), rgb(118, 96, 110))      # the light on the crown


def inner_colour(v):
    return np.repeat(rgb(*INNER)[None], len(v), 0) * (0.94 + 0.22 * noise(v * [1, 1, 0.25], 14, 4))[:, None]


def build(out, fine=1.0, only=(), skip=()):
    from . import gen15_wear as wear
    st = Stage()
    st.only, st.skip = only, skip

    def on_head(name, f, lo, hi, step, col, mat, smooth=2):
        if not st.takes(name):
            return
        v, t = mesh(f, lo, hi, step / fine)
        v = relax(v, t, smooth) if smooth else v
        figure.add(name, v + EYES, t, col(v) if callable(col) else rgb(*col), mat)
    around = lambda p, k: (tuple(np.min(p, 0) - k), tuple(np.max(p, 0) + k))
    on_head("head", skin, (-215, -172, -262), (215, 200, 245), 1.6, skin_colour, "toyskin")
    for s in ("r", "l"):
        c = FACE.ball[s][0]
        on_head("eye_" + s, lambda P: FACE.eyeball(P, s), tuple(c - [58, 42, 58]), tuple(c + [58, 48, 58]), 0.75, lambda v: FACE.eye_colour(v, s), "toyeye", 1)
    for name, f, col, pts in FACE.lines():
        on_head(name, f, *around(pts, 9), 0.6, col, "toyhair" if name[:4] == "brow" else "paint", 2)
    st.say("face")
    on_head("hair", mass, (-242, -180, -130), (242, 256, 316), 2.0, hair_colour, "toyhair", 4)
    for k, c in {**fringe(), **bob()}.items():
        on_head("hair_" + k, lock_field(c, 4), *around(c[:, :3], c[:, 3].max() + 8), 1.3 if k[1:] else 1.0, hair_colour, "toyhair", 1)
    for k, c in {**under_bob(), **threads()}.items():
        on_head("hair_in_" + k, lock_field(c, 4), *around(c[:, :3], c[:, 3].max() + 8), 1.3, inner_colour, "toyhair", 1)
    st.say("hair")
    for name, f, lo, hi, step, col, mat in wear.jewels(FACE, DOME, ear):
        on_head(name, f, lo, hi, step, col, mat, 1)
    st.say("jewels")
    for name, make in wear.ITEMS.items():
        make(st, fine)
        st.say(name)
    st.solid("plinth", lathe([(0.5, -46), (236, -46), (246, -42), (252, -30), (252, -8), (249, -2), (243, 0), (0.5, 0)], (0, 0, 0), 280), rgb(34, 32, 34), "lacquer")
    bpy.context.scene["rig"] = "left"
    c = (0, 0, 810)
    st.save(out, {"draw": (0, 9, (-24, 0, 567), 1280, 0.8), "front": (0, 4, (0, 0, 545), 1340, 0.8), "face": (0, 4, (0, 0, 815), 440, 1.2), "face_side": (90, 3, c, 680, 1.2), "face_quarter": (38, 3, c, 640, 1.2), "head_back": (180, 6, c, 680, 1.2),
                  "head": (0, 9, (0, 0, 880), 760, 1.1), "back": (180, 4, (0, 0, 545), 1340, 0.8), "side": (90, 4, (0, 0, 545), 1340, 0.8), "quarter": (42, 4, (0, 0, 545), 1340, 0.8), "chest": (0, 6, (0, 0, 520), 480, 1.2),
                  "hand": (-20, 6, (-205, -20, 330), 340, 1.0), "skirt": (0, 8, (0, 0, 230), 500, 1.2), "shoes": (15, 18, (0, -20, 60), 460, 1.5)}, "gen15")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    build(a.out, a.fine, *([p for p in v.split(",") if p] for v in (a.only, a.skip)))

__all__ = ["build", "spline"]
