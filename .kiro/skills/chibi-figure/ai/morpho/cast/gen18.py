"""Generation 18: Nofy ("dream"), who wears the other world on her forehead and lends it to whoever stands before her.
Her look is the lady of an advertisement the owner sent (a head in profile; the picture is not in the repository, not MIT); the body, the clothes and the powers were made here.

~/.venvs/bpy/bin/python -m morpho.parallel gen18 OUT.blend --at_once 4 --split "head,eye,lash,crease,brow,mouth|hat|hair!hair_r,hair_l,hair_in|hair_r|hair_l|hair_in|top|bottom,shoes,hand,plinth"     (from ai/, 4 minutes)
She stands on the scouts' body (`gen12`). Own: the face, whose middle line is the photograph's profile (`Profiled`), the bob combed from the crown, the headset, what she wears (`gen18_wear`).
H is the head of the drawing enlarged to 768 x 768 (one and a half times the panel, corner 280, 72). The shot `photo` is the photograph's own view.
"""
import argparse
import os

import bpy
import numpy as np

from .. import figure
from ..kit import V, bump, curve, ell, evaluate, mesh, noise, pchip, relax, smooth01, spline, ssub, sun
from .gen12 import SEE, lock_field
from .stage import Stage, column, lathe, mix, rgb
from .toy import poly
from .traced import Rows, Traced

HZ, HO, EYES = 1.5, V(280, 72), V(0, 0, 824)
SKIN, HAIR, DEEP, PALE = (246, 214, 204), (156, 119, 187), (92, 62, 120), (222, 202, 238)
LOWER = 6.0                                                                          # eyes and lips are laid along the drawing's sight, 9 degrees from above: so far out they come this much lower, and the nose goes with them
FACE_HIGH = 140.0                                                                    # from the eyes to the under side of the chin


def to_head(P):
    """Head frame to picture H."""
    return (SEE(P + EYES)[:, :2] - HO) * HZ


# high cheeks, a jaw that is seen, a small firm chin
BALD = [(-140, 9, -92, -26), (-137, 26, -102, -6, 2.2, 0), (-130, 45, -111, 18, 2.2, 0), (-118, 66, -117, 48, 2.25, 0), (-100, 88, -120, 78, 2.3, 0), (-78, 107, -121, 112, 2.3, 0), (-50, 124, -122, 136, 2.3, 0),
        (-26, 134, -124, 152, 2.3, 0), (0, 139, -124, 162), (45, 145, -128, 170), (90, 148, -130, 172), (130, 147, -128, 168), (165, 135, -117, 155), (192, 112, -94, 132), (211, 78, -60, 98), (222, 42, -24, 62), (227, 10, 8, 30)]


class Profiled(Traced):
    """A traced face whose middle line is a measured profile: bridge, tip, root of the lip, lips, fold and chin stand as far out, and as low, as on the photograph."""

    def smooth_skin(self, P):
        S = self.J["shares"]
        d = self.bald(P)
        near = (P[:, 1] < -40) & (np.abs(P[:, 0]) < 90) & (P[:, 2] < 40)
        for c, _, b in self.ball.values():
            r = np.linalg.norm(P - c, axis=1)
            k = r < 75
            if k.any():
                e = sun(d[k], np.linalg.norm(P[k] - b, axis=1) - self.J["ball"] - 2.6 + 0.05 * np.maximum(r[k] - 48, 0) ** 1.5, 16)
                d[k] = d[k] + (e - d[k]) * smooth01((75 - r[k]) / self.J["fade"])
        if not near.any():
            return self.jaw(P, d)                                                     # the mesh is made in blocks: what cuts one must cut all
        Q, e = P[near], d[near]
        z = lambda k: -S[k][1] * FACE_HIGH - LOWER * (0.5 if k == "chin" else 1)
        y0 = -121.0                                                                   # the face's own line, at the root of the upper lip
        out = lambda k: y0 - S[k][0] * FACE_HIGH
        # the ridge of the nose: thin between the eyes, straight, its tip a little up
        ridge = [(0, y0 + 9, 14, 7), (0, out("root") + 4.5, z("root"), 7), (0, out("bridge") + 6.4, z("bridge"), 7.4), (0, out("tip") + 7.2, z("tip") + 1.0, 9.4)]
        n = curve(Q, ridge, 24)
        q = np.c_[np.abs(Q[:, 0]), Q[:, 1:]]
        n = sun(n, ell(q, V(7.6, out("under") - 6.5, z("under") + 9.0), (7.4, 9.5, 6.6)), 9)                    # the wings
        n = sun(n, ell(q, V(0, out("under") - 6, z("under") + 7.5), (5.0, 10, 5.0)), 9)                             # what parts the nostrils
        e = sun(e, n, 11)
        e = sun(e, ell(Q, V(0, y0 + 13, z("chin")), (22, 16, 13)), 16)                                         # the chin
        e = e - 2.6 * np.exp(-((q[:, 0] - 0) / 34) ** 4 - ((Q[:, 2] - z("mouth")) / 15) ** 2)                    # the mouth stands on a soft rise
        e = e + 1.5 * bump(Q[:, 2] - z("fold"), 6) * np.exp(-(Q[:, 0] / 24) ** 2)
        e = e + 0.9 * bump(Q[:, 0], 3.2) * smooth01((Q[:, 2] - z("upper")) / 4) * smooth01((z("under") - Q[:, 2]) / 4)      # the groove under the nose
        d[near] = e
        return self.jaw(P, d)

    def jaw(self, P, d):
        """The under side of the jaw: round from side to side, rising to the neck."""
        under = -140 + 13.5 * (1 - np.exp(-(P[:, 0] / 48) ** 2)) + 9 * smooth01((P[:, 1] + 112) / 90) - P[:, 2]
        return ssub(d, -under * 0.9, 12)

    def colour(self, P):
        """Make-up over the skin: indigo at the lashes, violet above and at the outer corner, a rose line under the eye; the blue of the headset on the brow."""
        c, q, f = super().colour(P), self.to(P), P[:, 1] < -20
        o = self.opening(P, q)
        T = self.J["shade"]
        for s in ("r", "l"):
            m = np.mean(self.lid[s], 0)
            k = (P[:, 0] < 0) == (s == "r")
            u = (q[:, 0] - m[0]) * (-1 if s == "r" else 1) / self.px                    # outwards
            v = (m[1] - q[:, 1]) / self.px                                            # up
            wide = smooth01((u + 46) / 16) * smooth01((64 - u) / 22)
            over = smooth01((v + 0.10 * u + 2) / 9)
            mix(c, 0.80 * k * f * wide * over * smooth01((33 + 0.14 * u - o) / 17), rgb(*T["violet"]))
            mix(c, 0.92 * k * f * wide * over * smooth01((21 + 0.16 * u - o) / 14), rgb(*T["indigo"]))
            under = smooth01((4 - v) / 8) * smooth01((u + 34) / 26) * smooth01((58 - u) / 14)
            mix(c, 0.78 * k * f * under * smooth01((11.5 - o) / 8), rgb(*T["rose"]))
            mix(c, 0.78 * k * f * under * smooth01((5.2 - o) / 3.6), rgb(*T["indigo"]))
        mix(c, 0.38 * f * smooth01((P[:, 2] - 26) / 26), rgb(140, 186, 246))
        return c


FACE = Profiled(os.path.join(os.path.dirname(__file__), "gen18-face.json"), BALD, to_head, HZ, 2.2, SKIN)
NECK = [(-262, 0, 12, 38, 38), (-206, 0, 16, 33, 35), (-180, 0, 18, 32, 34), (-90, 0, 22, 36, 38)]


def skin(P):
    return sun(FACE.skin_field(P), column(P, NECK, 2.0), 14)                             # no ears: hair and discs cover them


def skin_colour(v):
    return mix(FACE.colour(v), 0.30 * smooth01((np.abs(v[:, 0]) - 146) / 14) * (v[:, 2] < 40), rgb(222, 150, 150))


# ---- hair: a bob combed from the crown, straight fringe under the band, the ends turned in under the jaw
DOME = Rows([(-196, 196, -82, 200), (-176, 211, -96, 220), (-145, 219, -108, 234), (-95, 225, -116, 241), (-9, 228, -132, 243), (78, 225, -150, 241), (130, 219, -158, 237), (164, 211, -161, 231), (206, 195, -154, 217),
             (240, 173, -140, 197), (266, 143, -116, 169), (286, 105, -84, 131), (299, 66, -50, 91), (306, 24, -14, 53)], 2.25)
HAIRLINE = np.array([(0, 120), (30, 118), (46, 112), (58, 92), (65, 40), (71, -30), (78, -80), (90, -110), (120, -120), (180, -120)], float)
CROWN, HUB = V(0, 22, 303), V(0, 34, 60)


def outer(c, n):
    r = np.arange(20, 330, 1.5)
    d = evaluate(DOME, c + np.outer(r, n))
    return r[np.flatnonzero(d < 0)[-1]] if (d < 0).any() else 20.0


def on_dome(az, el, more=0.0):
    """The dome met from its hub: azimuth from the front (left positive), elevation; under the hub's height it is met level, `el` being then a height below it."""
    a, e = np.radians(az), np.radians(max(el, 0))
    c = HUB + [0, 0, min(el, 0)]
    n = V(np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e))
    return c + n * (outer(c, n) + more)


def from_crown(az, wide, more):
    """The first half of every lock: out of the crown, over the dome."""
    top, p = on_dome(az, 62, more), []
    for t in (0.0, 0.33, 0.66):
        n = CROWN + (top - CROWN) * t - HUB
        n /= np.linalg.norm(n)
        p.append((*(HUB + n * (outer(HUB, n) + more - 9 * (t == 0))), wide * (0.30 + 0.70 * t)))
    return p


def fall(az, low, wide, more=0.0, seed=0, turn=0.0, near=0.0):
    """A lock from the crown straight down, its end curled in under the jaw; `turn` degrees towards the face on its way, `near` units closer to the cheek under the band."""
    p = from_crown(az, wide, more)
    for el, w in ((62, 0.95), (36, 1.0), (8, 1.0)):
        p.append((*on_dome(az, el, more - near * (el < 20)), w * wide))
    for z, w in ((20, 1.0), (-60, 1.0), (-125, 1.0), (low + 26, 0.96), (low + 9, 0.78), (low, 0.30)):
        q = on_dome(az - np.sign(az) * turn * smooth01((-z - 40) / 130) + 1.4 * np.sin(z / 50 + seed), z - HUB[2], more - near - 20 * smooth01((-z - 118) / 80) ** 1.4)
        p.append((q[0], q[1], z, w * wide))
    return np.array(p)


def locks():
    out = {}
    for i, az in enumerate((-46, -37, -28.5, -20.5, -12, -4, 4, 12, 20.5, 28.5, 37, 46, -54.5, 54.5, -62.5, 62.5, -70, 70)):      # the fringe: it goes under the band and ends there
        up = 1.5 + 2.2 * (i % 2)
        out["f%d" % i] = np.array(from_crown(az, 17, up) + [(*on_dome(az, el, up - (9 if el < 20 else 0)), 17 * k) for el, k in ((62, 0.95), (44, 1.0), (27, 1.0), (12, 0.95), (4 if abs(az) < 50 else 0, 0.5))])
    for s in (-1, 1):
        for i, az in enumerate(np.r_[64, 70, 76.6, np.arange(83.2, 180, 7.2)]):
            low = -184 - 15 * smooth01((az - 60) / 40) - 2.5 * (i * 7 % 3)
            out["%s%d" % ("rl"[s > 0], i)] = fall(s * az, low, 19.5 - (i % 3), 1.5 + 2.2 * (i % 2), i + s, 20 * smooth01((92 - az) / 28), 34 * smooth01((90 - az) / 26))      # as on the photograph: from the disc, aslant, to the jaw; the cheek is free
    return out


def strands():
    """Thin loose hairs over the others, lighter, and two that fall before the cheeks: the photograph is full of them."""
    a = [(-74, -170, 5), (-91, -190, 6), (-107, -196, 5), (-137, -199, 6), (-165, -200, 5), (77, -174, 5.5), (95, -192, 5), (121, -197, 6), (151, -200, 5), (179, -201, 6)]
    out = {"t%d" % i: fall(az, low, w, 9, i) for i, (az, low, w) in enumerate(a)}
    for i, (az, w) in enumerate(((-41, 2.4), (-14, 2.8), (27, 2.5))):
        out["tf%d" % i] = np.array([(x, y, z, r * 0.8) for x, y, z, r in from_crown(az, w, 9)] + [(*on_dome(az, el, 9 + 8 * (el < 60)), w * k) for el, k in ((62, 1), (44, 1), (28, 0.9), (15, 0.8), (5, 0.4))])
    for s, n in ((-1, "r"), (1, "l")):                                                    # two wisps in front of the ear
        out["w" + n] = np.array([(s * x, y, z, w) for x, y, z, w in ((172, -52, 62, 2.4), (171, -60, 20, 2.4), (163, -76, -30, 2.3), (149, -90, -76, 2.0), (134, -92, -112, 1.6), (127, -84, -136, 0.8))], float)
    return out


def under():
    """A second row, darker, inside the bob: seen under the jaw and from below."""
    out = {}
    for s in (-1, 1):
        for i, (az, r, w) in enumerate(((63, 0.72, 18), (70, 0.76, 22), (84, 0.84, 25), (104, 0.86, 28), (126, 0.86, 29), (150, 0.86, 30), (172, 0.86, 30))):
            p = []
            for z, k in (((58, 0.7), (10, 0.9)) if i == 0 else ()) + ((-30, 0.6 if i else 1.0), (-80, 1.0), (-130, 1.0), (-168, 0.9), (-184, 0.5)):
                q = on_dome(s * az, z - HUB[2], 0)
                p.append((q[0] * r, HUB[1] + (q[1] - HUB[1]) * r, z - 4 * (i % 2), w * k))
            out["%s%d" % ("rl"[s > 0], i)] = np.array(p)
    return out


def mass(P):
    """What fills the locks: the crown and a skirt of hair, hollow round the neck."""
    e = P[:, 2] - pchip(*HAIRLINE.T, np.degrees(np.arctan2(np.abs(P[:, 0]), 30 - P[:, 1])))
    d = np.maximum(DOME(P) + 12, 0.75 * -e)
    return ssub(np.maximum(d, -176 - P[:, 2]), np.maximum(DOME(P) + 50, P[:, 2] + 62), 6)


def along(v, fine, long_, seed):
    """Noise drawn out along the hair: it changes from strand to strand, hardly from the crown to the ends. (Read in space it made a leopard.)"""
    a = np.arctan2(v[:, 0], 34 - v[:, 1])
    return noise(np.c_[a * 230, 0 * a, v[:, 2] * fine / long_], fine, seed)


def shine(v, c):
    """The light on the crown, as on the photograph: a broad pale ring, broken by the strands; the ends paler, the middle plum."""
    t = along(v, 7, 90, 2)
    ring = np.exp(-((v[:, 2] - 200 - 16 * t - 0.0008 * v[:, 0] ** 2) / 40) ** 2) * (0.55 + 0.45 * t)
    mix(c, 0.80 * np.clip(ring, 0, 1), rgb(*PALE))
    mix(c, 0.40 * np.exp(-((v[:, 2] + 158 + 14 * t) / 34) ** 2) * np.clip(0.6 + 0.5 * along(v, 9, 70, 7), 0, 1), rgb(*PALE))
    return mix(c, 0.34 * np.exp(-((v[:, 2] + 10) / 80) ** 2) * smooth01((np.abs(v[:, 0]) - 110) / 60), rgb(*DEEP))


def hair_colour(v):
    return shine(v, np.repeat(rgb(*HAIR)[None], len(v), 0) * (0.96 + 0.26 * along(v, 5, 120, 11) + 0.15 * along(v, 16, 160, 6))[:, None])


def pale_colour(v):
    return shine(v, np.repeat(rgb(192, 162, 212)[None], len(v), 0) * (0.98 + 0.15 * along(v, 9, 100, 3))[:, None])


def deep_colour(v):
    return np.repeat(rgb(*DEEP)[None], len(v), 0) * (0.95 + 0.25 * noise(v * [1, 1, 0.2], 14, 4))[:, None]


def build(out, fine=1.0, only=(), skip=()):
    from . import gen18_wear as wear
    st = Stage()
    st.only, st.skip = only, skip

    def on_head(name, f, lo, hi, step, col, mat, smooth=2):
        if not st.takes(name):
            return
        v, t = mesh(f, lo, hi, step / fine)
        v = relax(v, t, smooth) if smooth else v
        figure.add(name, v + EYES, t, col(v) if callable(col) else rgb(*col), mat)
    around = lambda p, k: (tuple(np.min(p, 0) - k), tuple(np.max(p, 0) + k))
    on_head("head", skin, (-215, -172, -262), (215, 200, 245), 1.5, skin_colour, "toyskin")
    for s in ("r", "l"):
        c = FACE.ball[s][0]
        on_head("eye_" + s, lambda P: FACE.eyeball(P, s), tuple(c - [58, 42, 58]), tuple(c + [58, 48, 58]), 0.75, lambda v: FACE.eye_colour(v, s), "toyeye", 1)
    for name, f, col, pts in FACE.lines():
        on_head(name, f, *around(pts, 9), 0.6, col, "cotton" if name[:4] == "brow" else "paint", 2)
    st.say("face")
    on_head("hair", mass, (-242, -180, -182), (242, 256, 316), 2.0, deep_colour, "toyhair", 4)
    for k, c in {**locks(), **strands()}.items():
        on_head("hair_" + k, lock_field(c, 4 if k[0] in "frl" else 3), *around(c[:, :3], c[:, 3].max() + 8), 1.2 if k[0] != "w" else 0.8, pale_colour if k[0] in "tw" else hair_colour, "toyhair", 1)
    for k, c in under().items():
        on_head("hair_in_" + k, lock_field(c, 4), *around(c[:, :3], c[:, 3].max() + 8), 1.5, deep_colour, "toyhair", 1)
    st.say("hair")
    for name, f, lo, hi, step, col, mat in wear.headset(DOME):
        on_head(name, f, lo, hi, step, col, mat, 1)
    st.say("headset")
    for name, make in wear.ITEMS.items():
        make(st, fine)
        st.say(name)
    st.solid("plinth", lathe([(0.5, -46), (236, -46), (246, -42), (252, -30), (252, -8), (249, -2), (243, 0), (0.5, 0)], (0, 0, 0), 280), rgb(38, 32, 46), "lacquer")
    bpy.context.scene["rig"] = "left"
    c = (0, 0, 810)
    st.save(out, {"draw": (0, 9, (-24, 0, 567), 1280, 0.8), "front": (0, 4, (0, 0, 545), 1340, 0.8), "face": (0, 4, (0, 0, 815), 440, 1.2), "face_side": (90, 3, c, 680, 1.2), "face_quarter": (38, 3, c, 640, 1.2), "head_back": (180, 6, c, 680, 1.2),
                  "photo": (72, -13, (0, 20, 850), 640, 1.05), "head": (0, 9, (0, 0, 880), 760, 1.1), "back": (180, 4, (0, 0, 545), 1340, 0.8), "side": (90, 4, (0, 0, 545), 1340, 0.8), "quarter": (42, 4, (0, 0, 545), 1340, 0.8), "chest": (0, 6, (0, 0, 520), 480, 1.2),
                  "hand": (-20, 6, (-205, -20, 330), 340, 1.0), "legs": (0, 8, (0, 0, 230), 500, 1.2), "shoes": (15, 18, (0, -20, 60), 460, 1.5)}, "gen18")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    build(a.out, a.fine, *([p for p in v.split(",") if p] for v in (a.only, a.skip)))

__all__ = ["build", "poly", "spline"]
