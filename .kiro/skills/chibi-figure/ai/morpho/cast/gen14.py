"""Generation 14: Sakamanga, "the blue cat", an elf child of the moon in a fleece suit. The design is the owner's picture (somebody else's advertisement: the drawing itself stays out of the repository).

~/.venvs/bpy/bin/python -m morpho.cast.gen14 OUT.blend [--fine 1.0] [--only NAMES] [--skip NAMES] [--wide]     (from ai/)
Frame: 1 unit = 1 pixel of the drawing set on 1024 x 1280 (eyes at row 398, soles at 1200, middle at 536: the marks of generations 12 and 13). The drawing holds its arms out: `--wide` builds them so,
to be compared with it; the figure itself lets them hang a little open. H is the head of the drawing enlarged to 768 x 768.
"""
import argparse
import os

import bpy
import numpy as np

from .. import figure
from ..kit import V, bump, curve, ell, evaluate, grad, mesh, noise, pchip, relax, smooth01, sun
from . import gen12 as scout
from .gen12 import SEE, lock_field
from .stage import Stage, column, lathe, mix, rgb
from .toy import poly, star
from .traced import Rows, Traced

HZ, HO, EYES = 1.5 / 1.009, V(536 - 250.7 * 1.009, 1200 - 1165 * 1.009), V(0, 0, 832)
SKIN, PINK = (250, 224, 212), (236, 168, 158)


def to_head(P):
    """Head frame to picture H."""
    return (SEE(P + EYES)[:, :2] - HO) * HZ


BALD = [(-126, 22, -56, 0), (-122, 56, -88, 22, 2.4, 0), (-114, 88, -104, 46, 2.5, 0), (-102, 114, -114, 72, 2.6, 0), (-85, 135, -121, 100, 2.6, 0), (-60, 152, -126, 128, 2.6, 0), (-30, 161, -128, 148, 2.5, 0), (0, 165, -128, 160),
        (50, 166, -130, 172), (100, 164, -131, 174), (150, 154, -124, 165), (190, 134, -106, 146), (220, 104, -76, 116), (240, 66, -40, 80), (248, 16, 0, 40)]
FACE = Traced(os.path.join(os.path.dirname(__file__), "gen14-face.json"), BALD, to_head, HZ, 2.2, SKIN)
NECK = [(z, a, b, 0.86 * c, 0.86 * d) for z, a, b, c, d in scout.NECK]
EAR = np.array([(140, 34), (186, 22), (224, 6), (256, -20), (280, -48), (289, -66), (281, -72), (252, -74), (214, -77), (176, -82), (140, -84)], float)


def ear(P):
    """A long ear that lies outwards, hollow in front; behind the side hair, before the tails."""
    x, z = np.abs(P[:, 0]), P[:, 2]
    e = poly(x, z, EAR)
    y = P[:, 1] - (22 + 0.10 * (x - 150))
    t = smooth01(-e / 22)
    d = np.hypot(np.maximum(e + 9, 0), y) - 9
    return np.where(e < -9, np.abs(y + 5 * t) - 9 + 2.5 * t, d) * 0.85


def skin(P):
    return sun(sun(FACE.skin_field(P), column(P, NECK, 2.0), 10), ear(P), 10)


def skin_colour(v):
    c = FACE.colour(v)
    e = poly(np.abs(v[:, 0]), v[:, 2], EAR)
    c = mix(c, 0.55 * smooth01((-e - 7) / 12) * (np.abs(v[:, 0]) > 172) * (v[:, 1] < 26), rgb(*PINK))
    return mix(c, 0.20 * smooth01((np.abs(v[:, 0]) - 235) / 50), rgb(*PINK))


# ---- hair: a round head of it, a fringe in three locks, sides that close on the cheeks, two long tails
DOME = Rows([(-138, 110, -20, 150), (-116, 164, -62, 184), (-72, 196, -98, 204), (-20, 211, -126, 216), (40, 218, -150, 222), (100, 219, -165, 224), (150, 213, -168, 218), (200, 196, -160, 204), (240, 170, -140, 182),
             (272, 134, -110, 152), (294, 94, -72, 114), (307, 52, -32, 74), (313, 16, 2, 42)], 2.15)
HAIRLINE = np.array([(0, 176), (18, 172), (34, 130), (46, 60), (56, -10), (66, -92), (80, -112), (100, -118), (130, -126), (180, -128)], float)
TIES = {s: V(s * 184, 34, 268) for s in (-1, 1)}                                    # where the tails leave the head


def out_at(az, z, more=0.0):
    """A place on the dome seen from its axis: azimuth from the front, height."""
    a = np.radians(az)
    r = np.arange(20, 330, 1.5)
    d = evaluate(DOME, np.c_[r * np.sin(a), 30 - r * np.cos(a), np.full(len(r), float(z))])
    m = (r[np.flatnonzero(d < 0)[-1]] if (d < 0).any() else 20.0) + more
    return m * np.sin(a), 30 - m * np.cos(a), z


FRINGE = {                                                                          # picture H: x, y, half width; how far over the dome
    "m1": (5, [(368, 152, 9), (330, 230, 32), (311, 330, 37), (318, 430, 34), (350, 516, 28), (396, 565, 15), (442, 584, 3)]),
    "m3": (4, [(392, 152, 9), (432, 230, 29), (450, 330, 27), (452, 420, 23), (440, 500, 15), (426, 546, 3)]),
    "m2": (9, [(382, 152, 9), (392, 250, 38), (399, 350, 42), (397, 450, 37), (386, 530, 27), (362, 581, 14), (339, 602, 3)]),
    "l1": (3, [(364, 146, 10), (290, 212, 28), (238, 300, 38), (204, 400, 41), (166, 476, 25), (142, 514, 4)]),
    "r1": (3, [(394, 146, 10), (468, 212, 28), (520, 300, 38), (554, 400, 41), (590, 476, 25), (610, 514, 4)]),
    "l2": (4, [(352, 138, 12), (240, 178, 46), (150, 290, 57), (96, 420, 56), (86, 540, 50), (112, 640, 42), (168, 716, 26), (238, 757, 4)]),
    "r2": (4, [(404, 138, 12), (516, 178, 46), (606, 290, 57), (656, 420, 56), (668, 540, 50), (644, 640, 42), (590, 716, 26), (522, 745, 4)]),
    "l3": (8, [(128, 420, 14), (124, 520, 30), (136, 610, 31), (172, 667, 17), (252, 686, 3)]),
    "r3": (8, [(626, 420, 14), (630, 520, 30), (616, 610, 31), (580, 667, 17), (512, 684, 3)]),
    "k": (13, [(92, 176, 5), (44, 250, 12), (14, 330, 14), (18, 384, 13), (54, 408, 12), (96, 388, 8), (120, 356, 2)])}


FREE = {("l2", 6): -72, ("l2", 7): -108, ("r2", 6): -72, ("r2", 7): -108}              # below the chin the drawing's line of sight meets no head: depth given


def fringe():
    """Each point goes along its line of sight to the head or its hair, then out by its own height."""
    side = DOME                                                                     # one body alone: near its top a form's distance is far too short, and "minus 7" there made a false hit 260 in front of the head

    def front(P):                                                                   # over the brow the locks leave the round of the hair and lie down on the face
        w = smooth01((P[:, 2] - 10) / 110)
        return w * side(P) + (1 - w) * (FACE.bald(P) - 9)
    out = {}
    for k, (up, p) in FRINGE.items():
        a = np.array(p, float)
        if k == "k":                                                                # the curl that stands off, on her right: beside the head, no surface under it
            x = (a[:, 0] / HZ + HO[0] - 536) - 0.0
            z = (1200 - 832 * 0.9877 - (a[:, 1] / HZ + HO[1])) / 0.9877
            y = np.array([-40, -56, -62, -70, -84, -112, -128.0])
            out[k] = np.c_[x, y, z - 0.158 * y * -1, a[:, 2] / HZ]
            continue
        base = front if k in ("m1", "m2", "m3", "l1", "r1") else side
        q = FACE.lay(a[:, :2], base)
        n = grad(base, q)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        q = q + n * (up + 7 * np.array([-2.2 if i == 0 else 1 for i in range(len(q))]))[:, None]      # the root dives under the crown's locks
        for i in range(len(q)):
            if (k, i) in FREE:
                q[i, 1] = FREE[k, i]
        out[k] = np.c_[q, a[:, 2] / HZ]
    return out


def crown():
    """What closes the top and the back: locks from the parting over the head, cut round at the nape, their tips turned in."""
    out = {}
    for s in (-1, 1):
        for i, (az, low, wide) in enumerate(((74, -118, 36), (92, -126, 38), (111, -132, 40), (131, -136, 42), (152, -138, 42), (172, -140, 40))):
            p = []
            for t, w in ((0.0, 0.25), (0.10, 0.6), (0.26, 0.95), (0.50, 1.0), (0.74, 1.0), (0.90, 0.72), (1.0, 0.2)):
                z = 296 + (low - 296) * t ** 0.9
                q = out_at(az + 4 * np.sin(5 * t + i), z, 4 + 3 * (i % 2) - 14 * (t > 0.95))
                p.append((s * q[0], q[1], z, w * wide))
            out["b%s%d" % ("rl"[s > 0], i)] = np.array(p)
        for i, x in enumerate((22, 62, 104)):                                       # over the crown, from the forehead to the back
            p = []
            for phi, w in ((44, 0.12), (56, 0.6), (74, 1.0), (100, 1.0), (128, 0.8), (150, 0.3)):
                a = np.radians(phi)
                r = np.arange(30, 330, 1.5)
                l = np.c_[np.full(len(r), s * x * (0.12 + 0.88 * smooth01((phi - 40) / 45))), 26 - r * np.cos(a), 118 + r * np.sin(a)]
                d = evaluate(DOME, l)
                p.append((*l[np.flatnonzero(d < 0)[-1]], w * 34))
            q = np.array(p)
            q[1:, 2] += 3 + 2 * (i % 2)
            q[0] -= [0, -10, 8, 0]
            out["c%s%d" % ("rl"[s > 0], i)] = q
    return out


def sprouts():
    """The leaf that stands on her head, and the two threads beside it."""
    return {"leaf": np.array([(4, -6, 296, 7), (3, -4, 330, 13), (8, 0, 362, 18), (18, 4, 392, 14), (28, 8, 420, 2)], float),
            "a0": np.array([(-2, -10, 298, 6), (-14, -12, 328, 10), (-40, -14, 356, 9), (-76, -16, 362, 7), (-110, -18, 338, 1.5)], float),
            "a1": np.array([(-4, 2, 298, 5), (-22, 6, 330, 7), (-54, 10, 340, 5), (-84, 14, 328, 1.2)], float),
            "a2": np.array([(6, 2, 298, 5), (22, 4, 326, 8), (48, 6, 340, 6), (82, 8, 336, 1.2)], float)}


WAY = np.array([(184, 34, 268, 30), (232, 44, 252, 46), (266, 58, 190, 60), (290, 84, 96, 74), (302, 112, -20, 98), (312, 132, -140, 128), (318, 142, -260, 146), (316, 142, -380, 136), (308, 136, -480, 96), (300, 130, -560, 40)], float)       # middle and radius of a tail


def tails():
    """Each tail is fourteen locks round its middle line: smooth at the top, in long curls from the shoulder down, each ending in a hook."""
    out = {}
    for s in (-1, 1):
        rng = np.random.default_rng(5 + s)
        for i in range(14):
            a0 = 2.399 * i + 0.4
            deep = np.sqrt((i + 0.5) / 14)
            end = 1.0 - 0.16 * rng.random() - 0.10 * (1 - deep)
            wave = 0.55 + 0.35 * rng.random()
            p = []
            for t in np.linspace(0, end, 15):
                x, y, z, r = pchip(np.linspace(0, 1, len(WAY)), WAY, np.array([t]))[0]
                low = smooth01((t - 0.42) / 0.3)
                a = a0 + 0.5 * np.sin(3 * t + i) + low * 1.5 * np.sin(9.5 * t * wave + 1.7 * i)
                k = r * deep * 0.80
                u = t / end
                w = (0.30 + 0.70 * smooth01(u / 0.22)) * (1 - 0.35 * low * u) * (1 - smooth01((u - 0.80) / 0.22) * 0.72)
                p.append((s * (x + k * np.cos(a)), y + k * np.sin(a) * 0.80, z, w * (28 + 40 * low) * (1.12 - 0.25 * deep)))
            p = np.array(p)
            e, side = p[-1].copy(), np.array([s * np.cos(a), 0.7 * np.sin(a)])
            p = np.r_[p, [[e[0] + side[0] * 30, e[1] + side[1] * 30, e[2] - 12, 17], [e[0] + side[0] * 58, e[1] + side[1] * 58, e[2] + 12, 3]]]
            out["%s%d" % ("rl"[s > 0], i)] = p
    return out


STOPS = np.array([(-560, 96, 104, 190), (-420, 80, 106, 192), (-260, 88, 130, 204), (-140, 86, 134, 210), (-80, 94, 148, 216), (20, 116, 170, 224), (130, 146, 194, 230), (240, 166, 208, 234), (320, 178, 216, 236), (430, 150, 198, 230)], float)


def hair_colour(v):
    c = np.array([rgb(*q) for q in pchip(STOPS[:, 0], STOPS[:, 1:], np.linspace(-600, 440, 105))])
    i = np.clip((v[:, 2] + 600) / 10, 0, 103.999)
    k = i.astype(int)
    c = c[k] + (c[k + 1] - c[k]) * (i - k)[:, None]
    c = c * (0.96 + 0.12 * noise(v * [1, 0.7, 0.3], 26, 6))[:, None]
    inside = np.abs(v[:, 0]) < 200
    band = v[:, 2] - (172 + 0.0038 * v[:, 0] ** 2)                                    # the light on her crown, drawn as a ragged ring
    rag = 9 * noise(np.c_[v[:, 0], 0 * v[:, 0], 0 * v[:, 0]], 9, 3)
    return mix(c, 0.42 * smooth01((17 + rag - np.abs(band)) / 9) * inside * (v[:, 1] < 10) * (np.abs(v[:, 0]) > 0), rgb(226, 243, 250))


def mass(P):
    e = P[:, 2] - pchip(*HAIRLINE.T, np.degrees(np.arctan2(np.abs(P[:, 0]), 30 - P[:, 1])))
    return np.maximum(DOME(P) + 11, 0.75 * -e)


POMS = [(-179, 6, 322, 45), (-207, 4, 256, 42), (178, 6, 324, 45), (207, 4, 259, 42)]


def fluff(d, P, high, fine=9.0, seed=0):
    """Fleece and fur: small tufts on a smooth form, nothing far from it."""
    near = np.abs(d) < 14
    if near.any():
        d = d.copy()
        d[near] -= high * noise(P[near], fine, seed) + 0.6 * high * noise(P[near], fine * 0.55, seed + 1)
    return d


def build(out, fine=1.0, only=(), skip=(), wide=False):
    from . import gen14_wear as wear
    st = Stage()
    st.only, st.skip = only, skip

    def on_head(name, f, lo, hi, step, col, mat, smooth=2):
        if not st.takes(name):
            return
        v, t = mesh(f, lo, hi, step / fine)
        v = relax(v, t, smooth) if smooth else v
        figure.add(name, v + EYES, t, col(v) if callable(col) else rgb(*col), mat)
    around = lambda p, k: (tuple(np.min(p, 0) - k), tuple(np.max(p, 0) + k))
    on_head("head", skin, (-300, -178, -262), (300, 200, 262), 1.7, skin_colour, "toyskin")
    for s in ("r", "l"):
        c = FACE.ball[s][0]
        on_head("eye_" + s, lambda P: FACE.eyeball(P, s), tuple(c - [72, 46, 62]), tuple(c + [72, 58, 62]), 0.75, lambda v: FACE.eye_colour(v, s), "toyeye", 1)
    for name, f, col, pts in FACE.lines():
        on_head(name, f, *around(pts, 9), 0.6, col, "toyhair" if name[:4] == "brow" else "paint", 2)
    st.say("face")
    on_head("hair", mass, (-235, -195, -150), (235, 240, 325), 1.9, hair_colour, "toyhair", 4)
    for k, c in {**fringe(), **crown()}.items():
        on_head("hair_" + k, lock_field(c, 5), *around(c[:, :3], c[:, 3].max() + 8), 1.15, hair_colour, "toyhair", 1)
    for k, c in sprouts().items():
        on_head("hair_" + k, lock_field(c, 3), *around(c[:, :3], c[:, 3].max() + 8), 0.9, hair_colour, "toyhair", 1)
    st.say("hair")
    for k, c in tails().items():
        on_head("hair_tail_" + k, lock_field(c, 4), *around(c[:, :3], c[:, 3].max() + 8), 1.5, hair_colour, "toyhair", 1)
    st.say("tails")
    for i, (x, y, z, r) in enumerate(POMS):
        n = "%s%d" % ("rl"[x > 0], i % 2)
        on_head("hat_pom_" + n, lambda P: fluff(ell(P, (x, y, z), (r, r, r)), P, 1.7, 8, i), (x - r - 8, y - r - 8, z - r - 8), (x + r + 8, y + r + 8, z + r + 8), 1.2, lambda v: np.repeat(rgb(152, 174, 222)[None], len(v), 0) * (1 + 0.16 * noise(v, 8, i))[:, None], "cotton", 0)
    for s, n in ((-1, "r"), (1, "l")):
        q = star(s * 163, 290, 21, 0.36)
        on_head("hat_star_" + n, lambda P: np.maximum(poly(P[:, 0], P[:, 2], q), np.abs(P[:, 1] + 36) - 7 + 0.28 * np.hypot(P[:, 0] - s * 163, P[:, 2] - 290)) * 0.8, (s * 163 - 26, -50, 264), (s * 163 + 26, -22, 316), 0.7, (222, 178, 104), "gold", 1)
    st.say("ties")
    for name, make in wear.items(wide).items():
        make(st, fine)
        st.say(name)
    st.solid("plinth", lathe([(0.5, -46), (246, -46), (256, -42), (262, -30), (262, -8), (259, -2), (253, 0), (0.5, 0)], (0, 0, 0), 280), rgb(232, 238, 250), "lacquer")
    bpy.context.scene["rig"] = "left"
    c = (0, 0, 829)
    st.save(out, {"draw": (0, 9, (-24, 0, 567), 1280, 0.8), "front": (0, 4, (0, 0, 595), 1440, 0.8), "face": (0, 4, (0, 0, 854), 560, 1.2), "face_side": (90, 3, c, 760, 1.2), "face_quarter": (38, 3, c, 760, 1.2), "head_back": (180, 6, c, 760, 1.2),
                  "head": (0, 9, (0, 0, 899), 760, 1.1), "back": (180, 4, (0, 0, 595), 1440, 0.8), "side": (90, 4, (0, 0, 595), 1440, 0.8), "quarter": (42, 4, (0, 0, 595), 1440, 0.8), "chest": (0, 6, (0, 0, 520), 560, 1.2),
                  "hand": (-20, 6, (-275, -20, 370), 300, 1.0), "shoes": (15, 18, (0, -20, 110), 500, 1.5)}, "gen14")


__all__ = ["bump", "build", "curve"]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    ap.add_argument("--wide", action="store_true")
    a = ap.parse_args()
    build(a.out, a.fine, *([p for p in v.split(",") if p] for v in (a.only, a.skip)), a.wide)
