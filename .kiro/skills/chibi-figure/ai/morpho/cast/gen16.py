"""Generation 16: Tany ("earth"), who shuts her ears with knitted muffs so as to hear the ground through her feet.
The character is the owner's sheet (not in the repository, not MIT); the chibi was drawn here from it (`references/gen16-tany/src`), her face line by line (`src/face.py`).

~/.venvs/bpy/bin/python -m morpho.cast.gen16 OUT.blend [--fine 1.0] [--only NAMES] [--skip NAMES]     (from ai/)
She stands on the scouts' body (`gen12`): their joints, moves and clothes fit her. Own: the face, the hair, what she wears (`gen16_wear`).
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

HZ, HO, EYES = 1.5, V(280, 72), V(0, 0, 824)
SKIN, HAIR = (238, 206, 193), (36, 33, 39)


def to_head(P):
    """Head frame to picture H."""
    return (SEE(P + EYES)[:, :2] - HO) * HZ


# an oval that narrows from the cheeks to a small round chin, as on the sheet: 0.8 of its width at the mouth
BALD = [(-140, 8, -92, -24), (-137, 24, -101, -4, 2.2, 0), (-130, 43, -110, 20, 2.2, 0), (-118, 64, -117, 48, 2.2, 0), (-100, 86, -121, 78, 2.2, 0), (-78, 106, -124, 112, 2.25, 0), (-50, 123, -126, 136, 2.3, 0),
        (-26, 133, -126, 152, 2.3, 0), (0, 139, -125, 162), (45, 145, -128, 170), (90, 148, -130, 172), (130, 147, -128, 168), (165, 135, -117, 155), (192, 112, -94, 132), (211, 78, -60, 98), (222, 42, -24, 62), (227, 10, 8, 30)]
FACE = Traced(os.path.join(os.path.dirname(__file__), "gen16-face.json"), BALD, to_head, HZ, 2.2, SKIN)
NECK = [(-262, 0, 12, 40, 40), (-206, 0, 16, 36, 38), (-180, 0, 18, 35, 37), (-90, 0, 22, 38, 40)]


def skin(P):
    return sun(sun(FACE.skin_field(P), column(P, NECK, 2.0), 10), ear(P), 8)


def skin_colour(v):
    return mix(FACE.colour(v), 0.30 * smooth01((np.abs(v[:, 0]) - 146) / 14) * (v[:, 2] < 40), rgb(222, 156, 146))


# ---- hair: straight, black, to the waist; it falls behind the arms, two long locks before the cheeks
DOME = Rows([(-420, 176, 62, 150), (-396, 206, 56, 168), (-330, 226, 50, 184), (-260, 232, 34, 200), (-205, 230, -10, 214), (-150, 226, -74, 228), (-95, 226, -112, 238), (-9, 228, -134, 242), (78, 224, -152, 240), (130, 218, -160, 236),
             (164, 210, -163, 230), (206, 194, -156, 216), (240, 172, -142, 196), (266, 142, -118, 168), (286, 104, -86, 130), (299, 66, -52, 90), (306, 24, -16, 52)], 2.3)
HAIRLINE = np.array([(0, 178), (20, 172), (32, 146), (40, 90), (47, 20), (54, -50), (64, -90), (90, -112), (120, -120), (180, -120)], float)
wear_cup = V(214, -20, -2)
PART, HUB = V(-6, -26, 296), V(0, 34, 60)


def outer(c, n):
    r = np.arange(20, 330, 1.5)
    d = evaluate(DOME, c + np.outer(r, n))
    return r[np.flatnonzero(d < 0)[-1]] if (d < 0).any() else 20.0


def on_dome(az, el, more=0.0):
    """The dome met from its hub: azimuth from the front (left positive), elevation; under the hub's height it is met level, `el` being then a height below it."""
    a, e = np.radians(az), np.radians(max(el, 0))
    z = HUB[2] + min(el, 0)
    f, b = DOME.at(np.array([max(z, -418)]))[1:3]
    c = V(0, HUB[1] + ((f[0] + b[0]) / 2 - HUB[1]) * smooth01((-z - 90) / 110), z)      # lower down the hair is a curtain behind her: seen from its own middle
    n = V(np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e))
    return c + n * (outer(c, n) + more)


def fall(az, low, wide, more=0.0, seed=0):
    """A lock from the parting over the head and straight down to its thin end."""
    p, top = [], on_dome(az, 62, more)
    for t in (0.0, 0.33, 0.66):
        n = PART + (top - PART) * t - HUB
        n /= np.linalg.norm(n)
        p.append((*(HUB + n * (outer(HUB, n) + more - 9 * (t == 0))), wide * (0.35 + 0.65 * t)))
    for el, w in ((62, 0.95), (36, 1.0), (8, 1.0)):
        p.append((*on_dome(az, el, more - (13 if el == 8 and abs(az) < 105 else 0)), w * wide))
    for z, w in ((20, 1.0), (-60, 1.0), (-140, 1.0), (-200, 1.0), (-265, 0.96), (-330, 0.86), (low + 34, 0.62), (low + 12, 0.36), (low, 0.08)):
        if z < 20 and z <= low + 40 and w > 0.7:
            continue
        s = np.sign(az) if abs(az) < 179 else 0
        press = 40 * np.exp(-((z + 4) / 78) ** 2) * smooth01((112 - abs(az)) / 14)       # the muffs press the hair in
        q = on_dome(az + 1.6 * np.sin(z / 60 + seed) - s * 5 * smooth01((-z - 200) / 150) * (abs(az) < 100), z - HUB[2], more - press)
        p.append((q[0], q[1], z, w * wide))
    return np.array(p)


UP = dict(a=6, b=7, c=10, d=8, e=6, f=5, g=2, h=2)
SIDE = np.array([(6, 96, 10), (104, 182, 22), (150, 262, 26), (196, 350, 27), (206, 440, 26), (203, 530, 24), (192, 630, 23), (186, 730, 25), (184, 850, 25), (194, 950, 14), (204, 1012, 2)], float)      # her left cheek's lock in H, from the middle; mirrored on the right
SIDE_Y = {5: -104, 6: -104, 7: -101, 8: -97, 9: -92, 10: -88}


def fringe():
    out = {}
    side = {n: np.c_[384 + k * SIDE[:, 0], SIDE[:, 1:]] for k, n in ((-1, "r"), (1, "l"))}
    for k, p in [*FACE.J["fringe"].items(), *side.items()]:
        a = np.array(p, float)
        front = lambda P: (lambda w: w * DOME(P) + (1 - w) * (FACE.bald(P) - 10))(smooth01((P[:, 2] - 40) / 120))
        base, up = DOME if k in "rl" else front, UP.get(k, 11)
        q = FACE.lay(a[:, :2], base)
        if k in "rl":
            for i, y in SIDE_Y.items():
                q[i] = [(a[i, 0] - 384) / HZ, y, 0]
                for _ in range(3):                                                    # the depth is given: only the height is read back through the camera
                    q[i, 2] -= (a[i, 1] - to_head(q[i:i + 1])[0, 1]) / HZ
        n = grad(base, q)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        n[np.arange(len(q)) >= (5 if k in "rl" else 99)] = 0
        q = q + n * (up - 6.0)
        lead = []
        for t, r in ((0.0, 7), (0.5, 13)):
            m = PART + (q[0] - PART) * t - HUB
            m /= np.linalg.norm(m)
            lead.append((*(HUB + m * (outer(HUB, m) + (-8 if t == 0 else up - 7))), r / HZ))
        a[0, 2] = max(a[0, 2], 16)
        out[k] = np.r_[lead, np.c_[q, a[:, 2] / HZ]]
    return out


def curtain():
    out = {}
    for s in (-1, 1):
        for i, az in enumerate((74, 88, 102, 116, 130, 144, 158, 172)):
            out["%s%d" % ("rl"[s > 0], i)] = fall(s * az, -404 - 7 * (i % 3) + (60 if i == 0 else 0), 34 - 2 * (i % 3), 3 + 3 * (i % 2), i + s)
        for i, az in enumerate((36, 55)):                                             # the crown between the fringe and the curtain
            p = fall(s * az, -404, 33, 1 + 3 * i, i)[:3]
            out["top_%s%d" % ("rl"[s > 0], i)] = np.r_[p, [(*on_dome(s * (az + 5 * t), el, 1 + 3 * i - 12 * t ** 3), 33 * (1 - 0.96 * t ** 2.4)) for t, el in ((0, 62), (0.25, 48), (0.5, 34), (0.75, 20), (0.92, 6), (1, -10))]]
    return out


def strands():
    """Thin loose locks over the others: long hair is never one sheet."""
    return {"t%d" % i: fall(az, low, w, 9, i) for i, (az, low, w) in enumerate(((-81, -360, 5), (-109, -412, 6), (-137, -396, 5.5), (-165, -414, 6), (95, -380, 5.5), (123, -414, 6), (151, -398, 5.5), (179, -412, 6)))}


def mass(P):
    """What fills the locks: the crown and a thin curtain behind, hollow round the neck and the shoulders."""
    e = P[:, 2] - pchip(*HAIRLINE.T, np.degrees(np.arctan2(np.abs(P[:, 0]), 30 - P[:, 1])))
    e = np.where(P[:, 2] < -100, P[:, 1] - 20 - 0.12 * np.maximum(-P[:, 2] - 100, 0), e)
    d = np.maximum(np.maximum(DOME(P) + 12, 0.75 * -e), -388 - P[:, 2])
    q = np.c_[np.abs(P[:, 0]), P[:, 1:]] - wear_cup
    d = ssub(d, np.linalg.norm(q / [0.62, 1, 1], axis=1) - 66, 14)
    return ssub(d, np.maximum(DOME(P) + 40, P[:, 2] + 62), 6)


def hair_colour(v):
    c = np.repeat(rgb(*HAIR)[None], len(v), 0) * (0.90 + 0.26 * noise(v * [1, 0.7, 0.16], 18, 6))[:, None]
    return mix(c, 0.36 * np.exp(-((v[:, 2] - 176 - 0.0012 * v[:, 0] ** 2) / 26) ** 2) * smooth01((noise(v * [1, 0.6, 0.1], 11, 2) + 0.25) * 2), rgb(104, 104, 120))      # the light on the crown


def build(out, fine=1.0, only=(), skip=()):
    from . import gen16_wear as wear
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
        on_head(name, f, *around(pts, 9), 0.6, col, "cotton" if name[:4] == "brow" else "paint", 2)
    st.say("face")
    on_head("hair", mass, (-242, -180, -396), (242, 256, 316), 2.2, hair_colour, "toyhair", 4)
    for k, c in {**fringe(), **curtain(), **strands()}.items():
        on_head("hair_" + k, lock_field(c, 4), *around(c[:, :3], c[:, 3].max() + 8), 1.4 if k[1:] else 1.0, hair_colour, "toyhair", 1)
    st.say("hair")
    for name, f, lo, hi, step, col, mat in wear.muffs(DOME):
        on_head(name, f, lo, hi, step, col, mat, 0 if "fur" in name else 1)
    st.say("muffs")
    for name, make in wear.ITEMS.items():
        make(st, fine)
        st.say(name)
    st.solid("plinth", lathe([(0.5, -46), (236, -46), (246, -42), (252, -30), (252, -8), (249, -2), (243, 0), (0.5, 0)], (0, 0, 0), 280), rgb(36, 34, 38), "lacquer")
    bpy.context.scene["rig"] = "left"
    c = (0, 0, 810)
    st.save(out, {"draw": (0, 9, (-24, 0, 567), 1280, 0.8), "front": (0, 4, (0, 0, 545), 1340, 0.8), "face": (0, 4, (0, 0, 815), 440, 1.2), "face_side": (90, 3, c, 680, 1.2), "face_quarter": (38, 3, c, 640, 1.2), "head_back": (180, 6, c, 680, 1.2),
                  "head": (0, 9, (0, 0, 880), 760, 1.1), "back": (180, 4, (0, 0, 545), 1340, 0.8), "side": (90, 4, (0, 0, 545), 1340, 0.8), "quarter": (42, 4, (0, 0, 545), 1340, 0.8), "chest": (0, 6, (0, 0, 520), 480, 1.2),
                  "hand": (-20, 6, (-205, -20, 330), 340, 1.0), "skirt": (0, 8, (0, 0, 230), 500, 1.2), "shoes": (15, 18, (0, -20, 60), 460, 1.5)}, "gen16")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    build(a.out, a.fine, *([p for p in v.split(",") if p] for v in (a.only, a.skip)))

__all__ = ["build", "spline"]
