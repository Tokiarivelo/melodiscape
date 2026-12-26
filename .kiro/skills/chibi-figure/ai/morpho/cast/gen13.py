"""Generation 13: Vavahady, "the doorway", who walks through places. An original character: the drawing was made here (`sketch.py`, `refine.py`) after photographs of a driving coat, a bangle and
sparklers, from three ideas (one who opens doors in the air, a tired exorcist in a long coat, a fighter with ten rings) and no costume of anybody.

~/.venvs/bpy/bin/python -m morpho.cast.gen13 OUT.blend [--fine 1.0] [--only NAMES] [--skip NAMES]     (from ai/)
He stands on the scouts' body (`gen12`): same places of the joints, so that their moves and clothes fit him. Own: the face, the hair, what he wears (`gen13_wear`), his ten rings, one part each.
H is the head of the drawing enlarged to 768 x 768 (one and a half times the panel, corner 280, 72).
"""
import argparse
import os

import bpy
import numpy as np

from .. import figure
from ..kit import V, evaluate, mesh, noise, pchip, relax, smooth01, sun
from . import gen12 as scout
from .gen12 import SEE, ear, lock_field, place
from .stage import Stage, column, lathe, mix, rgb
from .toy import poly
from .traced import Rows, Traced, closed, relief

HZ, HO, EYES = 1.5, V(280, 72), V(0, 0, 832)
SKIN, HAIR, WHITE = (206, 164, 132), (40, 33, 50), (236, 234, 238)


def to_head(P):
    """Head frame to picture H."""
    return (SEE(P + EYES)[:, :2] - HO) * HZ


BALD = [(-139, 10, -84, -20), (-136, 36, -96, 0, 2.3, 0), (-129, 60, -106, 24, 2.4, 0), (-118, 84, -114, 52, 2.4, 0), (-103, 105, -119, 80, 2.4, 0), (-79, 124, -123, 114, 2.4, 0), (-52, 136, -126, 136, 2.4, 0),
        (-26, 142, -126, 152, 2.4, 0), (0, 146, -125, 162), (45, 149, -127, 170), (90, 151, -129, 172), (130, 149, -127, 168), (165, 136, -116, 155), (192, 112, -94, 132), (211, 78, -60, 98), (222, 42, -24, 62), (227, 10, 8, 30)]
FACE = Traced(os.path.join(os.path.dirname(__file__), "gen13-face.json"), BALD, to_head, HZ, 2.2, SKIN)
NECK = scout.NECK
TUFT = [(369, 657), (375, 648), (384, 645), (393, 648), (399, 657), (400, 672), (394, 687), (384, 692), (374, 687), (368, 672)]


def skin(P):
    return sun(sun(FACE.skin_field(P), column(P, NECK, 2.0), 10), ear(P), 8)


def skin_colour(v):
    c = FACE.colour(v)
    c = mix(c, 0.35 * smooth01((np.abs(v[:, 0]) - 150) / 14) * (v[:, 2] < 40), rgb(186, 128, 98))
    q = to_head(v)
    beard = smooth01((q[:, 1] - 585 + 0.0016 * (q[:, 0] - 384) ** 2) / 34) * smooth01((10 - v[:, 1]) / 50) * smooth01((v[:, 2] + 150) / 20)      # two days without a razor
    c = mix(c, beard * (0.30 + 0.05 * noise(v, 2.4, 8)), rgb(98, 76, 72))
    tired = np.max([np.exp(-((q[:, 0] - x) / 52) ** 2 - ((q[:, 1] - 548) / 11) ** 2) for x in (264, 506)], 0) * (v[:, 1] < -20)
    return mix(c, 0.30 * tired, rgb(150, 98, 92))


# ---- hair: swept back from the forehead, straight and full on the sides, a white lock whose end falls on the brow
DOME = Rows([(-96, 60, -10, 140), (-86, 116, -30, 170), (-70, 152, -48, 184), (-47, 179, -66, 196), (-15, 198, -84, 207), (33, 207, -108, 216), (84, 208, -130, 221), (134, 205, -146, 220), (177, 194, -152, 211), (214, 174, -142, 193),
             (241, 148, -120, 168), (262, 114, -88, 138), (277, 76, -54, 104), (286, 40, -20, 74), (290, 14, 6, 48)], 2.15)
HAIRLINE = np.array([(0, 168), (18, 168), (36, 160), (50, 128), (60, 60), (70, 0), (78, -14), (86, 12), (97, 28), (106, -6), (114, -66), (128, -84), (150, -92), (180, -94)], float)
HUB = V(0, 26, 118)


def over(x, phi):
    """A place on the dome over the head: phi = 0 looks at the forehead, 90 up, 180 at the back."""
    r = np.arange(30, 330, 1.5)
    a = np.radians(phi)
    p = np.c_[np.full(len(r), float(x)), HUB[1] - r * np.cos(a), HUB[2] + r * np.sin(a)]
    d = evaluate(DOME, p)
    return p[np.flatnonzero(d < 0)[-1]] if (d < 0).any() else p[0]


def out_at(az, z, more=0.0):
    """A place on the dome seen from its axis: azimuth from the front, height."""
    a = np.radians(az)
    r = np.arange(20, 330, 1.5)
    d = evaluate(DOME, np.c_[r * np.sin(a), 30 - r * np.cos(a), np.full(len(r), float(z))])
    m = (r[np.flatnonzero(d < 0)[-1]] if (d < 0).any() else 20.0) + more
    return m * np.sin(a), 30 - m * np.cos(a), z


def swept():
    """Locks from the hairline over the crown to the back; higher in front, leaning to his left as they go."""
    out = {}
    for i, x0 in enumerate((-146, -116, -88, -62, 2, 34, 68, 102, 136)):
        p = []
        first = 13 + 26 * (abs(x0) / 150) ** 2.4
        for t, w in ((0, 0.45), (0.08, 0.80), (0.26, 1.0), (0.46, 1.04), (0.66, 0.95), (0.86, 0.7), (1.0, 0.2)):
            phi = first + (182 - first) * t
            x = x0 * (1 - 0.32 * np.sin(np.pi * min(t * 1.15, 1))) + 30 * np.sin(np.pi * t) * (1 if x0 > -100 else 0.4)
            q = over(x, phi)
            up = (q - HUB) / np.linalg.norm(q - HUB)
            p.append((*(q + up * (9 * np.sin(np.pi * min(t * 1.8, 1)) - 3 + 3 * (i % 2) - 15 * (t == 0))), w * 26))      # the root starts under the skin of the hair
        out["c%d" % i] = np.array(p)
    for s in (-1, 1):                                                                 # from the temples straight back, over what the crown leaves bare
        for i, way in enumerate((((34, 196), (56, 222), (84, 232), (118, 206), (150, 150), (166, 90)), ((40, 168), (62, 184), (88, 190), (118, 158), (144, 96), (156, 40)), ((50, 140), (68, 148), (92, 146), (116, 108), (134, 52), (142, 4)))):
            p = []
            for (az, z), w, deep in zip(way, (0.45, 0.95, 1.0, 1.0, 0.8, 0.2), (-16, 3, 5, 0, -9, -16)):
                p.append((*out_at(az, z, deep - i), w * (30 - 2 * i)))
            out["t%s%d" % ("rl"[s > 0], i)] = np.array(p) * [s, 1, 1, 1]
    return out


def white():
    """The white lock: over the head between two dark ones, and its thin end that comes loose on the forehead."""
    p = []
    for x, phi, w, h in ((-37, 13, 10, -14), (-44, 26, 17, 9), (-46, 40, 19, 14), (-34, 56, 17, 15), (-8, 74, 12, 13), (24, 92, 6, 10), (50, 108, 2, 6)):
        q = over(x, phi)
        up = (q - HUB) / np.linalg.norm(q - HUB)
        p.append((*(q + up * h), w))
    base = lambda P: np.minimum(FACE.bald(P), DOME(P) + 16) - 5
    a = np.array([(336, 222, 7), (324, 252, 8.5), (315, 290, 7), (320, 322, 6.4), (334, 352, 5.6), (356, 378, 4.6), (382, 396, 3.2), (410, 403, 1.2)], float)
    q = FACE.lay(a[:, :2], base)
    return dict(w0=np.array(p)), np.c_[q, a[:, 2] / HZ]


def sides():
    """Locks that fall on the sides and the back, cut straight, their tips turned in."""
    out = {}
    for s in (-1, 1):
        for i, (az, low, wide) in enumerate(((80, -4, 26), (100, -50, 32), (120, -84, 36), (141, -92, 38), (163, -96, 40))):
            p = []
            for t, w in ((0.0, 0.3), (0.2, 0.75), (0.42, 1.0), (0.64, 1.0), (0.84, 0.85), (0.96, 0.5), (1.0, 0.2)):
                z = 232 + (low - 232) * t
                q = out_at(az + 5 * np.sin(5 * t + i), z, 1)
                p.append((s * q[0], q[1], z, w * wide))
            out["%s%d" % ("rl"[s > 0], i)] = np.array(p)
    base = lambda P: DOME(P) + 12
    for k, p in {"ta": [(262, 236, 12), (200, 262, 34), (176, 300, 30), (196, 330, 17), (219, 343, 3)], "tb": [(176, 250, 22), (140, 330, 40), (142, 420, 34), (158, 470, 18), (172, 505, 3)],
                 "tc": [(516, 238, 14), (574, 272, 34), (594, 320, 28), (586, 356, 15), (570, 383, 3)], "td": [(598, 250, 22), (634, 330, 40), (626, 420, 34), (611, 470, 18), (597, 505, 3)]}.items():
        a = np.array(p, float)
        q = FACE.lay(a[:, :2], base)
        out[k] = np.c_[q, a[:, 2] / HZ]
    for s in (-1, 1):                                                                 # the short hair of the nape comes out under the straight cut
        out["n%s0" % "rl"[s > 0]] = np.array([(s * 84, 84, -70, 8), (s * 100, 80, -92, 15), (s * 116, 74, -104, 10), (s * 126, 68, -108, 2)], float)
        out["n%s1" % "rl"[s > 0]] = np.array([(s * 66, 92, -74, 8), (s * 82, 92, -100, 15), (s * 97, 86, -113, 10), (s * 108, 78, -116, 2)], float)
    for i, x in enumerate((-48, -16, 16, 48)):
        out["m%d" % i] = np.array([(x, 128, -70, 10), (1.06 * x, 128, -100, 17), (1.12 * x, 120, -118, 11), (1.2 * x, 112, -128, 2)], float)
    return out


def edge(P):
    return P[:, 2] - pchip(*HAIRLINE.T, np.degrees(np.arctan2(np.abs(P[:, 0]), 30 - P[:, 1])))


def mass(P):
    return np.maximum(DOME(P) + 13, 0.75 * -edge(P))


def hair_colour(v):
    return np.repeat(rgb(*HAIR)[None], len(v), 0) * (0.94 + 0.20 * noise(v * [1, 0.4, 0.5], 26, 6))[:, None]


def build(out, fine=1.0, only=(), skip=()):
    from . import gen13_wear as wear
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
    t = closed([list(p) for p in TUFT])
    on_head("beard", lambda P: relief(P, to_head(P), FACE.skin_field(P), poly(*to_head(P).T, t) / HZ, 2.4, 8.0), *around(FACE.lay(np.array(TUFT, float)), 12), 0.7, hair_colour, "toyhair", 1)
    st.say("face")
    on_head("hair", mass, (-225, -185, -110), (225, 235, 305), 1.8, hair_colour, "toyhair", 4)
    band, end = white()
    for k, c in {**swept(), **sides()}.items():
        on_head("hair_" + k, lock_field(c, 5), *around(c[:, :3], c[:, 3].max() + 8), 1.15, hair_colour, "toyhair", 1)
    for k, c in (("w0", band["w0"]), ("w1", end)):
        on_head("hair_" + k, lock_field(c, 5 if k == "w0" else 3), *around(c[:, :3], c[:, 3].max() + 8), 0.9 if k == "w0" else 0.7, WHITE, "toyhair", 1)
    st.say("hair")
    for name, make in wear.ITEMS.items():
        make(st, fine)
        st.say(name)
    st.solid("plinth", lathe([(0.5, -46), (236, -46), (246, -42), (252, -30), (252, -8), (249, -2), (243, 0), (0.5, 0)], (0, 0, 0), 280), rgb(34, 32, 34), "lacquer")
    bpy.context.scene["rig"] = "left"
    c = (0, 0, 829)
    st.save(out, {"draw": (0, 9, (-24, 0, 567), 1280, 0.8), "front": (0, 4, (0, 0, 545), 1340, 0.8), "face": (0, 4, (0, 0, 824), 440, 1.2), "face_side": (90, 3, c, 680, 1.2), "face_quarter": (38, 3, c, 640, 1.2), "head_back": (180, 6, c, 680, 1.2),
                  "head": (0, 9, (0, 0, 899), 760, 1.1), "back": (180, 4, (0, 0, 545), 1340, 0.8), "side": (90, 4, (0, 0, 545), 1340, 0.8), "quarter": (42, 4, (0, 0, 545), 1340, 0.8), "chest": (0, 6, (0, 0, 500), 480, 1.2),
                  "hand": (-20, 6, (-205, -20, 390), 300, 1.0), "shoes": (15, 18, (0, -20, 90), 460, 1.5)}, "gen13")


__all__ = ["build", "place"]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    build(a.out, a.fine, *([p for p in v.split(",") if p] for v in (a.only, a.skip)))
