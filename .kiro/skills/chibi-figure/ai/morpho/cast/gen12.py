"""Generation 12: one boy, five outfits. The body, the face, the hair and the hands are modelled once; hats, clothes, shoes, gloves and held things are parts of their own, so that everybody can wear them (`gen12_wear.py`).

~/.venvs/bpy/bin/python -m morpho.cast.gen12 VARIANT OUT.blend [--fine 1.0] [--only NAMES] [--skip NAMES]     (from ai/; VARIANT 1 to 5, 0: the boy in plain clothes)
Frame: 1 unit = 1 pixel of a panel (400 x 500) enlarged to 1024 x 1280; the soles at z = 0. The cameras of the panels look down 8 to 11 degrees (ellipse of the base).
The figure is modelled upright, arms hanging: the pose of each panel is given by its skeleton (`motion.still`), never carved.
H is the head of panel 4 enlarged to 768 x 768: the most frontal one, both ears seen.
"""
import argparse
import functools
import os

import bpy
import numpy as np

from .. import figure, head as human
from ..drawnpaint import camera
from ..kit import V, bump, curve, evaluate, mesh, noise, pchip, relax, smooth01, sun
from .stage import Stage, column, lathe, mix, rgb
from .traced import Rows, Traced, pose, relief

EL = 9
CAM = dict(az=0, el=EL, centre=(-24, 0, 567), span=1280, aspect=0.8, height=1280)
SEE = camera(CAM)[0]
AT = V(0, 0, 834)                                                                   # between the eyes: 21 lower than read, the chin rests on the collar in every panel
HZ, HO = 1.5, V(281.6, 51.2)                                                        # picture H in the panel: scale, corner
READ, READ_AT = pose(-3.8, 1.2, 0), V(-4, 0, 855)                                   # how the head is held on panel 4: the lines are read through it, the figure stands straight
SKIN, HAIR = (240, 204, 176), (58, 36, 30)


def place(v):
    return v + AT


def to_head(P):
    """Head frame to picture H."""
    return (SEE(P @ READ.T + READ_AT)[:, :2] - HO) * HZ


# z: half width, front, back[, fullness of the front quarters, shift]
BALD = [(-149, 16, -78, -20), (-145, 45, -92, 0, 2.4, 0), (-138, 73, -103, 24, 2.6, 0), (-127, 100, -112, 52, 2.7, 0), (-113, 116, -118, 80, 2.8, 0), (-96, 127, -122, 102, 2.8, 0), (-76, 135, -125, 122, 2.7, 0),
        (-52, 140, -127, 140, 2.6, 0), (-26, 143, -126, 154, 2.4, 0), (0, 146, -125, 164), (45, 149, -128, 171), (90, 151, -130, 173), (130, 149, -128, 169), (165, 136, -117, 155), (192, 112, -94, 132), (211, 78, -60, 98), (222, 42, -24, 62), (227, 10, 8, 30)]
FACE = Traced(os.path.join(os.path.dirname(__file__), "gen12-face.json"), BALD, to_head, HZ, 2.2, SKIN)
EAR_AT, EAR_K = V(141, 10, -26), 1.0
NECK = [(-262, 0, 12, 44, 44), (-206, 0, 16, 40, 42), (-180, 0, 18, 40, 42), (-90, 0, 22, 42, 44)]


def ear(P):
    q = (np.c_[np.abs(P[:, 0]), P[:, 1:]] - EAR_AT) / EAR_K + [122, 116, -26]
    d = np.full(len(P), 60.0)
    near = (np.abs(q[:, 0] - 135) < 60) & (np.abs(q[:, 1] - 140) < 75) & (np.abs(q[:, 2] + 26) < 80)
    if near.any():
        d[near] = human.ear(q[near]) * EAR_K
    return d


def skin(P):
    return sun(sun(FACE.skin_field(P), column(P, NECK, 2.0), 10), ear(P), 8)


def skin_colour(v):
    c = FACE.colour(v)
    return mix(c, 0.35 * smooth01((np.abs(v[:, 0]) - 150) / 14) * (v[:, 2] < 40), rgb(226, 160, 132))


# ---- hair: a dome, locks laid on it, each one a bundle of strands that meet at the tip
DOME = Rows([(-152, 84, -60, 120), (-130, 128, -80, 158), (-95, 172, -100, 186), (-45, 190, -130, 204), (2, 201, -142, 214), (53, 208, -150, 219), (103, 202, -156, 216), (154, 178, -146, 196), (190, 146, -122, 166), (220, 100, -84, 124), (236, 58, -48, 84), (243, 20, -10, 46)], 2.15)
HAIRLINE = np.array([(0, 146), (16, 142), (30, 118), (42, 78), (54, 30), (64, -4), (76, -22), (86, 10), (97, 26), (106, -10), (114, -92), (128, -132), (150, -142), (180, -146)], float)       # azimuth from the front, height
FRINGE = {"a": [(434, 208, 9), (384, 186, 26), (326, 200, 36), (292, 246, 33), (294, 306, 22), (325, 346, 3)], "b": [(424, 178, 12), (338, 160, 33), (250, 206, 44), (206, 292, 38), (198, 366, 24), (214, 421, 3)],
          "c": [(390, 150, 14), (270, 146, 38), (172, 222, 46), (128, 330, 42), (130, 440, 30), (164, 537, 4)], "d": [(300, 130, 14), (180, 176, 36), (100, 270, 42), (76, 370, 34), (62, 424, 20), (28, 446, 3)],
          "e": [(436, 200, 10), (478, 204, 30), (524, 262, 42), (530, 336, 35), (561, 398, 21), (556, 463, 3)], "f": [(444, 178, 12), (528, 180, 34), (604, 262, 50), (620, 368, 42), (604, 452, 27), (571, 546, 4)],
          "g": [(470, 156, 14), (580, 184, 36), (652, 286, 42), (668, 372, 30), (678, 412, 18), (706, 433, 3)]}


@functools.lru_cache(None)
def radial(az, z):
    """The dome's radius seen from its axis."""
    r = np.arange(20, 330, 1.5)
    a = np.radians(az)
    d = evaluate(DOME, np.c_[r * np.sin(a), 30 - r * np.cos(a), np.full(len(r), float(z))])
    return r[np.flatnonzero(d < 0)[-1]] if (d < 0).any() else 20.0


def behind():
    """Locks of the sides and the back: from the crown down the dome, a wave on the way, the tip curled out."""
    out = {}
    for s in (-1, 1):
        for i, (az, low, wide, curl) in enumerate(((88, 34, 36, 10), (112, -104, 38, 24), (129, -128, 38, 20), (146, -134, 40, 22), (163, -138, 40, 20))):
            top = 236 - 0.12 * (az - 88)
            p = []
            for t, w in ((0.0, 0.25), (0.16, 0.62), (0.36, 0.95), (0.58, 1.0), (0.78, 0.92), (0.92, 0.66), (1.0, 0.36)):
                z = top + (low - top) * t
                a = az + 10 * np.sin(6.5 * t + i) * t - (18 if t == 0 else 0)
                p.append((a, z, radial(a, z) - 2, w * wide))
            p.append((p[-1][0] - 7, low + 4, p[-1][2] + curl * 0.8, 0.2 * wide))
            p.append((p[-1][0] - 5, low + curl * 0.7, p[-1][2] + curl * 0.35, 0.05 * wide))
            out["%s%d" % ("rl"[s > 0], i)] = np.array([(s * r * np.sin(np.radians(a)), 30 - r * np.cos(np.radians(a)), z, w) for a, z, r, w in p])
    for i, (az, z0, low) in enumerate(((180, 236, -140), (150, 70, -150), (171, 60, -152), (-171, 60, -152), (-150, 70, -150), (122, 40, -128), (-122, 40, -128))):         # a second row, under and between
        s, az = np.sign(az), abs(az)
        p = [(s * radial(a, z) * k * np.sin(np.radians(a)), 30 - radial(a, z) * k * np.cos(np.radians(a)), z, w) for a, z, k, w in
             [(az + 5 * np.sin(5 * t), z0 + (low - z0) * t, 0.95 + 0.05 * t, w) for t, w in ((0, 12), (0.3, 34), (0.6, 36), (0.85, 26), (1, 12))]]
        a = np.array(p[-1])
        out["u%d" % i] = np.array([*p, (*(a[:3] * [1.10, 1.08, 1] + [0, 0, 9]), 3)])
    return out


def flicks():
    """The curls that stand out behind the ears and round the nape, seen in panels 2, 3 and 5: fat commas, turned outwards and up at the tip. (x, y, z, radius)"""
    way = [((160, 40, 104, 12), (196, 45, 62, 23), (222, 46, 34, 19), (244, 42, 30, 11), (256, 38, 42, 2)), ((164, 58, 56, 12), (198, 61, 12, 24), (222, 60, -12, 19), (243, 54, -14, 11), (254, 49, -2, 2)),
           ((160, 72, 6, 12), (190, 74, -34, 23), (211, 71, -58, 18), (230, 63, -62, 10), (241, 57, -51, 2)), ((140, 84, -30, 12), (166, 88, -74, 22), (186, 84, -97, 17), (204, 75, -100, 10), (214, 68, -90, 2)),
           ((112, 92, -50, 12), (132, 99, -98, 22), (150, 97, -122, 17), (166, 87, -126, 10), (176, 79, -117, 2)), ((78, 98, -60, 12), (92, 108, -108, 20), (105, 107, -132, 16), (118, 95, -137, 9), (126, 86, -129, 2))]
    out = {}
    for s in (-1, 1):
        for i, p in enumerate(way):
            a = np.array(p, float)
            a[1:, 0] = 150 + 0.86 * (a[1:, 0] - 150) if i < 4 else 0.95 * a[1:, 0]    # measured on the overlays: they stood out by two hundredths of the height too much
            a[1:, 2] += 0 if s > 0 else (6, -6, 5, -4, 4, -3)[i]                        # the two sides are not twins
            a[1:, 0] += 0 if s > 0 else (-4, 3, -5, 3, -3, 2)[i]
            out["f%s%d" % ("rl"[s > 0], i)] = a * [s, 1, 1, 1]
    return out


def flick_field(c):
    """One fat curl, two grooves along it."""
    side = c * [1, 1, 1, 0.80] + [0, 0, 0, 0]
    k = np.array([0.45, 0.50, 0.50, 0.35, 0.0])[:, None] * c[:, 3:]
    over, under = side + np.c_[0.35 * np.sign(c[:, :1]) * k, -0.3 * k, k, 0 * k], side - np.c_[0.35 * np.sign(c[:, :1]) * k, 0.5 * k, k, 0 * k]
    return lambda P: sun(sun(curve(P, over, 24), curve(P, under, 24), 1.5), curve(P, c * [1, 1, 1, 0.84] + [0, 6, 0, 0], 24), 1.5)


def strands(c, n=5, lift=0.62):
    """A lock from its middle line (x, y, z, half width): n strands side by side over a flat arch, all ending in the tip."""
    from ..kit import spline
    s = spline(np.asarray(c, float), 26)
    p, w = s[:, :3], np.maximum(s[:, 3], 1.2)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    o = (p - V(0, 30, 20)) * [1, 1, 0.6]
    o -= (o * t).sum(1, keepdims=True) * t
    o /= np.linalg.norm(o, axis=1, keepdims=True)
    b = np.cross(t, o)
    out = []
    for u in np.linspace(-1, 1, n):
        out.append(np.c_[p + b * (u * 0.80 * w)[:, None] + o * (lift * w * (np.sqrt(1 - 0.80 * u * u) - 0.55))[:, None], np.maximum(w * (1.55 / n) * (1.05 - 0.25 * abs(u)) + 1.0, 1.6)])
    return out


def lock_field(c, n=5):
    """Distance to the bundle, read on dense points of each strand (a tree each: twenty times faster than segments)."""
    from scipy.spatial import cKDTree
    from ..kit import spline
    dense = max(160, int(np.linalg.norm(np.diff(np.asarray(c)[:, :3], axis=0), axis=1).sum() / 1.6))      # a long lock on 160 points shows beads
    S = [spline(s, dense) for s in strands(c, n)]
    T = [(cKDTree(s[:, :3]), s[:, 3]) for s in S]

    def f(P):
        d = None
        for t, r in T:
            m, i = t.query(P, workers=-1)
            e = m - r[i]
            d = e if d is None else sun(d, e, 1.6)
        return d
    return f


def fringe():
    out = {}
    base = lambda P: DOME(P) + 13
    for k, p in FRINGE.items():
        a = np.array(p, float)
        q = FACE.lay(a[:, :2], base)
        q[:, 1] += np.linspace(6, 0, len(q))
        out[k] = np.c_[q, a[:, 2] / HZ]
    return out


def edge(P):
    return P[:, 2] - pchip(*HAIRLINE.T, np.degrees(np.arctan2(np.abs(P[:, 0]), 30 - P[:, 1])))


def mass(P):
    return np.maximum(DOME(P) + 15, 0.75 * -edge(P))


def hair_colour(v):
    return np.repeat(rgb(*HAIR)[None], len(v), 0) * (0.94 + 0.20 * noise(v * [1, 1, 0.3], 26, 6))[:, None]


def dressed(who):
    from . import gen12_wear as wear
    return wear.OUTFITS[who], wear


def build(who, out, fine=1.0, only=(), skip=()):
    st = Stage()
    st.only, st.skip = only, skip

    def on_head(name, f, lo, hi, step, col, mat, smooth=2):
        if not st.takes(name):
            return
        v, t = mesh(f, lo, hi, step / fine)
        v = relax(v, t, smooth) if smooth else v
        figure.add(name, place(v), t, col(v) if callable(col) else rgb(*col), mat)
    around = lambda p, k: (tuple(np.min(p, 0) - k), tuple(np.max(p, 0) + k))
    on_head("head", skin, (-215, -172, -262), (215, 200, 245), 1.6, skin_colour, "toyskin")
    for s in ("r", "l"):
        c = FACE.ball[s][0]
        on_head("eye_" + s, lambda P: FACE.eyeball(P, s), tuple(c - [58, 42, 58]), tuple(c + [58, 48, 58]), 0.75, lambda v: FACE.eye_colour(v, s), "toyeye", 1)
    for name, f, col, pts in FACE.lines():
        on_head(name, f, *around(pts, 9), 0.6, col, "toyhair" if name[:4] == "brow" else "paint", 2)
    st.say("face")
    on_head("hair", mass, (-225, -185, -165), (225, 235, 262), 1.8, hair_colour, "toyhair", 4)
    for k, c in {**fringe(), **behind(), **flicks()}.items():
        on_head("hair_" + k, flick_field(c) if k[0] == "f" and len(k) == 3 else lock_field(c, 5), *around(c[:, :3], c[:, 3].max() + 8), 1.15, hair_colour, "toyhair", 1)
    st.say("hair")
    outfit, wear = dressed(who)
    for item in outfit:
        wear.ITEMS[item](st, fine)
        st.say(item)
    st.solid("plinth", lathe([(0.5, -46), (236, -46), (246, -42), (252, -30), (252, -8), (249, -2), (243, 0), (0.5, 0)], (0, 0, 0), 280), rgb(28, 25, 26), "lacquer")
    bpy.context.scene["rig"] = "left"
    c = (0, 0, 829)
    st.save(out, {"draw": (0, EL, (-24, 0, 567), 1280, 0.8), "front": (0, 4, (0, 0, 545), 1340, 0.8), "face": (0, 4, (0, 0, 824), 440, 1.2), "face_side": (90, 3, c, 680, 1.2), "face_quarter": (38, 3, c, 640, 1.2), "head_back": (180, 6, c, 680, 1.2),
                  "head": (0, EL, (0, 0, 899), 760, 1.1), "back": (180, 4, (0, 0, 545), 1340, 0.8), "side": (90, 4, (0, 0, 545), 1340, 0.8), "quarter": (42, 4, (0, 0, 545), 1340, 0.8), "chest": (0, 6, (0, 0, 500), 480, 1.2),
                  "hand": (-20, 6, (-215, -20, 350), 260, 1.0), "shoes": (15, 18, (0, -20, 90), 460, 1.5)}, "gen12")


__all__ = ["V", "bump", "build", "relief"]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", type=int)
    ap.add_argument("out")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    build(a.variant, a.out, a.fine, *([p for p in v.split(",") if p] for v in (a.only, a.skip)))
