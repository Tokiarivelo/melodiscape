"""Landy, "the painter" (generation 15): what her sword draws in the air is wet paint, and what she breathes into it comes alive. Three breaths, three dragons: the river (water), the ember (fire), the night (ink).
The moves, the names and the shapes are our own. Places in GLB units, read on `cast/gen15_wear.py`; the body is the scouts'."""
import numpy as np

from .. import dragon, fx, shapes
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from ..hands import Hand
from . import common, scout
from .scout import FLOOR, OPEN, SOFT, lamp

RIVER, FOAM, EMBER, FLAME, NIGHT, IVORY, ROSE, PALE, SEAL, DUST = (lin(58, 140, 240), lin(206, 236, 255), lin(255, 96, 28), lin(255, 206, 96), lin(74, 60, 110), lin(240, 228, 214), lin(246, 120, 170), lin(255, 224, 234), lin(214, 40, 62), lin(200, 180, 176))
SKELETON = dict(scout.SKELETON, stance={}, extra=[("sash", "body", (0, 0.486, 0.092), (0, 0.318, 0.112)), ("tassel", "hand_r", (-0.262, 0.400, -0.058), (-0.268, 0.318, -0.062))])
HANDS = dict(l=Hand((0.204, 0.442, 0.013), scout.TURN[1], 0.00114, 1))                 # the right one stays shut on its handle
SPRINGS = [("sash", 5.0, 5.0, 45.0, 34), ("tassel", 10.0, 3.0, 4.0, 80)]
PARTS = [("prop_tassel", "=tassel"), ("prop_*", "=hand_r"), ("hand_r", "=hand_r"), ("hand_l", "~hand_l"), ("plinth", "=root"), ("head", "~neck"), ("shoes_*_r", "=foot_r"), ("shoes_*_l", "=foot_l"),
         ("bottom_cloth", "~arms skirt"), ("bottom_under", "~arms skirt"), ("bottom_leg", "~legs"), ("bottom_trim", "on bottom_cloth"), ("bottom_*", "on bottom_cloth"),
         ("top_tail_*", "=sash"), ("top_skin", "~trunk"), ("top_cloth", "~trunk"), ("top_obi", "~trunk"), ("top_gold", "~trunk"), ("top_sash", "~trunk"), ("top_arm_*", "~arms"), ("top_sleeve_*", "~arms"), ("top_cuff_r", "on top_sleeve_r"),
         ("top_cuff_l", "on top_sleeve_l"), ("top_ring_*", "~arms"), ("top_tassel_r", "with top_sleeve_r"), ("top_tassel_l", "with top_sleeve_l"), ("top_pearls_r", "on top_arm_r"), ("top_pearls_l", "on top_arm_l"),
         ("top_nape", "=chest"), ("top_*", "on top_cloth"), ("*", "=head")]
FACE = dict(mouth=(0.0, 0.7715, 0.040))
BLADE = ("hand_r", (-0.2443, 0.315, 0.032), (-0.2407, 0.171, 0.156))                    # near the guard, the point
TIP = ("hand_r", (-0.2407, 0.171, 0.156))
LIPS = ("head", (0, 0.772, 0.135))
HOME = dict(common.STRAIGHT, fingers_l="rest")
LINE = dict(hand_r=(42, 0, 0))                                                          # the blade in line with the forearm
SWORD_UP = dict(arm_r=(60, 20, 150, 0), hand_r=(24, 0, 0))                              # upright before the face
STAND = dict(HOME)


def petals(c, t, at, size=0.8, long=1.6, seed=0, drop=0.35):
    x, y, z = at
    c.fx(shapes.petals(ROSE, PALE, 22, seed % 2), (t, at, 0.12 * size), (t + 0.28 * long, (x, y + 0.05, z), (size, 0.8 * size, size), (0, 70, 0)), (t + long, (x, y - drop, z), (1.25 * size, size, 1.25 * size), (0, 150, 0), "lin"), fade=[(t, 1), (t + 0.65 * long, 0.95), (t + long, 0)])


def inhale(c, t0, t1, colour):
    """The breath: threads of air drawn to her lips, a light behind them that grows."""
    for k in range(2):
        a = t0 + k * (t1 - t0) / 2.2
        c.fx(dragon.breath(colour, 6, k), (a, (0, 0, 0), 0.62, (0, 0, 0)), (t1, (0, 0, 0), 0.50, (0, 0, 120), "lin"), follow=LIPS, draw=[(a, -0.6, -0.1), (t1, 0.95, 1.1)], fade=[(a, 0), (a + 0.12, 0.9), (t1 - 0.05, 0.9), (t1, 0)])


def exhale(c, t0, t1, colour, long=0.55):
    """A plume out of the lips, thin and level."""
    c.fx(fx.cone(colour, 0.16, 1.0), (t0, (0, 0, 0), (0.1, 0.1, 0.05), (6, 0, 0)), (t0 + 0.3 * (t1 - t0), (0, 0, 0), (1, 1, long), (6, 0, 0)), (t1, (0, 0, 0.12), (1.5, 1.5, 1.2 * long), (6, 0, 60), "lin"), follow=LIPS, fade=[(t0, 0), (t0 + 0.05, 0.55), (t1 - 0.2, 0.35), (t1, 0)])


def stamp(c, t, at, size, until, turn=(0, 0, -8)):
    """The red seal that a finished picture gets."""
    c.fx(dragon.seal(SEAL), (t - 0.10, at, 2.1 * size, turn), (t, at, size, turn, "in"), (until, at, size, turn), fade=[(t - 0.10, 0), (t, 1), (until - 0.3, 1), (until, 0)])


def splash(c, t, at, size=0.8, seed=0):
    x, y, z = at
    c.fx(fx.wave(RIVER, lin(14, 52, 130), seed), (t, at, (0.1, 0.2, 0.1)), (t + 0.32, at, (size, 1.25 * size, size)), (t + 0.95, at, (1.55 * size, 0.10, 1.55 * size), (0, 20, 0), "io"), fade=[(t, 1), (t + 0.6, 0.9), (t + 0.95, 0)])
    c.fx(fx.drops(FOAM, 60, seed), (t, at, (0.15, 0.2, 0.15)), (t + 0.34, at, (0.95 * size, 1.5 * size, 0.95 * size)), (t + 0.95, (x, y - 0.1, z), (1.3 * size, 0.1, 1.3 * size), None, "in"), fade=[(t, 1), (t + 0.8, 1), (t + 0.95, 0)])


def fires(c, t, at, size, until, n=6, radius=0.4):
    for k in range(n):
        a = 2 * np.pi * (k + 0.5) / n
        p = (at[0] + radius * np.sin(a), at[1], at[2] + radius * np.cos(a))
        s = size * (0.8 + 0.4 * (k % 2))
        c.fx(shapes.flame(EMBER, FLAME, k % 3), (t + 0.02 * k, p, (0.1, 0.05, 0.1)), (t + 0.14 + 0.02 * k, p, s, (0, 60, 0)), (until - 0.2, p, 0.8 * s, (0, 200, 0), "lin"), (until, p, (0.1, 0.02, 0.1), (0, 220, 0), "in"), fade=[(t + 0.02 * k, 1), (until - 0.15, 1), (until, 0)])


def idle():
    c = common.idle(("Guard: she counts her breaths", "Garde : elle compte ses souffles"))
    exhale(c, 1.3, 2.3, PALE, 0.22)
    exhale(c, 3.7, 4.7, PALE, 0.22)
    c.fx(shapes.petal(ROSE, PALE), (0.2, (-0.40, 1.28, 0.16), 0.055, (0, 0, 40)), (2.0, (-0.26, 0.72, 0.26), 0.055, (60, 160, 100), "lin"), (3.6, (-0.44, 0.07, 0.30), 0.055, (88, 260, 60), "lin"), (4.6, (-0.44, 0.066, 0.30), 0.055, (88, 260, 60)), fade=[(0.2, 0), (0.6, 1), (4.0, 1), (4.6, 0)])
    return c


def entrance():
    """A dragon of ink swims in from the dark, winds itself round an empty stage, climbs, and flies off. Where it was coiled she stands, as if it had just painted her."""
    c = Clip("entrance", ("Entrance: painted by a dragon", "Entrée : peinte par un dragon"), "entrance", 5.8)
    P = dragon.chain([(-2.6, 2.0, -1.0), (-1.7, 1.0, -0.1)], dragon.coil((0, 0), 0.66, 0.44, 0.20, 1.18, 2.7, -110), [(0.55, 1.65, 0.25), (1.4, 2.1, -0.4), (2.7, 2.6, -1.2)])
    dragon.fly(c, "ink", P, 0.10, 3.10, 0.40, 8.0, light=0.45, seed=1)
    c.keys = [(0, dict(grow=-1, chest=(10, 0, 0), head=(26, 0, 0), arm_r=(40, 30, 130, -10), arm_l=(40, 30, 130, -10), hand_r=(20, 0, 0)), "io")]
    c.key(1.55, "hold").key(2.05, "out", grow=0)
    c.fx(fx.swirl(PALE, 1.8, 1.2, 0.44, 0.40, 3), (1.35, (0, FLOOR, 0), (0.8, 0.3, 0.8)), (2.0, (0, FLOOR, 0), (1, 1.1, 1), (0, 260, 0)), (2.7, (0, FLOOR, 0), (1.2, 1.2, 1.2), (0, 420, 0), "lin"), fade=[(1.35, 0), (1.7, 0.8), (2.7, 0)])
    petals(c, 1.62, (0, 0.45, 0), 0.9, 2.6, 0, 0.30)
    petals(c, 2.75, (0, 1.0, 0), 0.9, 2.2, 1, 0.7)
    pw.rise(c, 0.8, 2.6, (0, FLOOR, 0), ROSE, 0.6, 1.3, 2, 24)
    c.key(2.75, "io", chest=(6, 0, 0)).key(3.20, "io", chest=(-4, 0, 0), head=(-4, 0, 0), fingers_l=OPEN)
    c.key(3.55, "io", at=(0, -0.03, 0), chest=(2, -26, 0), hips=(0, -10, 0), head=(0, 34, 0), arm_r=(50, 130, 80, 110), arm_l=(66, 20, 100, -10), foot_l=(0, 0, 0.05, 0), **LINE)
    c.key(3.72, "snap", chest=(2, 26, 0), hips=(0, 10, 0), head=(0, -30, 0), arm_r=(88, 60, 90, 80), arm_l=(40, 120, 60, 110)).key(4.35, "io")
    dragon.cut(c, "ink", 3.58, 3.76, (0, 0.62, 0.05), 0.74, 70, -80, tilt=-6, wide=0.26, late=0.8, seed=2)
    pw.shock(c, 3.70, (0, FLOOR, 0), IVORY, 1.5)
    stamp(c, 4.05, (0.46, 1.10, 0.12), 0.10, 5.1)
    c.key(5.2, "io", **HOME).key(5.8)
    c.look(lids=[(0, 1), (3.05, 1), (3.22, 0)])
    lamp(c, IVORY, 1.5, 4.4, (0, 1.2, 0.9), 0.5)
    c.view((0, 1.3), (2.9, 1.2), (3.6, 1))
    c.dark((0, 0.8), (3.0, 0.7), (4.4, 0.35), (5.2, 0))
    return c.hit(2.0, 0.25, "flare").hit(3.70, 0.4).hit(4.05, 0.15, "tick")


def rider():
    """She comes down standing on the neck of a river dragon, steps off as one steps off a tram, and lets it go on."""
    c = Clip("entrance_2", ("Entrance: she steps off her dragon", "Entrée : elle descend de son dragon"), "entrance", 4.6)
    size = 0.46
    P = dragon.way([(-3.2, 2.5, -1.5), (-2.0, 1.55, -0.6), (-1.0, 0.70, 0.0), (0.0, 0.40, 0.10), (0.9, 0.62, 0.05), (1.8, 1.4, -0.5), (3.0, 2.6, -1.5)])
    t0, t1 = 0.0, 2.5
    dragon.fly(c, "water", P, t0, t1, size, 7.5, seed=2)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    on = lambda t: np.array([np.interp((t - t0) / (t1 - t0) - 0.85 * size / L[-1], L / L[-1], P[:, k]) for k in range(3)])
    ride = dict(tuck=1, turn=62, hips=(8, 0, 0), chest=(2, 14, 0), head=(-4, 20, 0), arm_r=(52, 120, 60, 100), arm_l=(76, 60, 84, 40), foot_r=(0, 0.02, -0.07, 0), foot_l=(0, 0.02, 0.09, 0), hand_r=(30, 0, 0), fingers_l=OPEN)
    leave = 1.32
    c.keys = []
    for i, t in enumerate(np.arange(0.0, leave + 0.01, 0.11)):
        p = on(t)
        c.key(float(t), "lin", slide=(float(p[0]), float(p[2])), at=(0, float(p[1]) + 0.10 * size + 0.02, 0), **(dict(ride, grow=0) if i == 0 else dict(hips=(8 + 3 * (-1) ** i, 0, 3 * (-1) ** i))))
    p = on(leave)
    c.key(1.62, "out", slide=(float(p[0]) * 0.35, 0.12), at=(0, 0.72, 0), turn=20, hips=(-4, 0, 0), chest=(-6, 0, 0), arm_r=(96, 90, 100, 84), arm_l=(96, 90, 100, 84), foot_r=(0, 0.02, -0.06, 30), foot_l=(0, 0.07, 0.04, 10))
    c.key(2.02, "in", slide=(0, 0), at=(0, 0.01, 0), turn=0).key(2.10, "snap", tuck=0, at=(0, -0.075, 0), squash=-0.09, hips=(12, 0, 0), chest=(10, 0, 0), head=(0, 0, 0), foot_r=(-0.01, 0, -0.05, 14), foot_l=(0.01, 0, 0.05, 0), arm_r=(66, 96, 70, 90), arm_l=(66, 96, 70, 90))
    c.key(2.45, "io", squash=0).key(2.95, "io", at=(0, 0, 0), hips=(0, 0, 0), chest=(-3, 0, 0), head=(-4, 18, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), arm_r="rest", hand_r="rest", arm_l=(96, 70, 120, 60)).key(3.15, "io", hand_l=(0, 0, 24)).key(3.35, "io", hand_l=(0, 0, -24)).key(3.55, "io", hand_l=(0, 0, 20)).key(4.1, "io", **HOME).key(4.6)
    splash(c, 2.04, (0, FLOOR, 0), 0.55, 1)
    pw.shock(c, 2.05, (0, FLOOR, 0), FOAM, 1.5)
    for k in range(5):
        t = 0.25 + 0.22 * k
        q = on(t)
        c.fx(fx.drops(FOAM, 60, k % 2), (t, tuple(q), 0.08), (t + 0.3, tuple(q + [0, 0.05, 0]), 0.30), (t + 0.7, tuple(q - [0, 0.35, 0]), (0.4, 0.2, 0.4), None, "in"), fade=[(t, 0.9), (t + 0.5, 0.8), (t + 0.7, 0)])
    c.view((0, 1.35), (1.4, 1.2), (2.3, 1))
    c.dark((0, 0.55), (2.0, 0.45), (3.6, 0))
    return c.hit(2.06, 0.5, "land")


def circle():
    """A brush nobody holds draws a circle in one breath. It is a door; she comes out of the paper."""
    c = Clip("entrance_3", ("Entrance: one circle, one breath", "Entrée : un cercle, un souffle"), "entrance", 4.6)
    at = (0, 0.80, -0.34)
    ring = dragon.stroke("ink", 338, 0.30, 5)
    c.fx(ring, (0.10, at, 0.84, (0, 0, 200)), (3.3, at, 0.86, (0, 0, 204)), (3.9, at, 1.05, (0, 0, 212)), draw=[(0.10, -0.1, 0), (0.95, -0.1, 1.05), (3.2, -0.1, 1.05), (3.9, 0.9, 1.05)], fade=[(0.10, 1), (3.3, 1), (3.9, 0)])
    c.fx(fx.pool(IVORY), (0.85, at, 0.10, (90, 0, 0)), (1.20, at, 0.64, (90, 0, 0)), (1.9, at, 0.66, (90, 0, 0)), (2.3, at, 0.3, (90, 0, 0)), fade=[(0.85, 0), (1.1, 0.8), (1.9, 0.7), (2.3, 0)])
    c.keys = [(0, dict(grow=-1, slide=(0, -0.34), chest=(4, 0, 0), head=(14, 0, 0), arm_r=(30, 60, 60, 20), arm_l=(30, 60, 60, 20)), "io")]
    c.key(1.05, "hold").key(1.32, "out", grow=0)
    for k in range(1, 4):
        s = 1 if k % 2 else -1
        c.key(1.32 + 0.30 * k - 0.15, "lin", at=(0, 0.016, 0), foot_r=(0, 0.04 * (s > 0), 0.02, 0), foot_l=(0, 0.04 * (s < 0), 0.02, 0), slide=(0, -0.34 + 0.34 * (k - 0.5) / 3))
        c.key(1.32 + 0.30 * k, "lin", at=(0, -0.008, 0), hips=(0, -4 * s, 0), chest=(2, 6 * s, 0), slide=(0, -0.34 + 0.34 * k / 3), foot_r=(0, 0, 0 if k == 3 else 0.05 * s, 0), foot_l=(0, 0, 0 if k == 3 else -0.05 * s, 0), head=(10 - 4 * k, 0, 0))
    petals(c, 1.15, (0, 0.8, -0.25), 0.7, 2.2, 0, 0.5)
    pw.shock(c, 1.12, at, IVORY, 1.5, 0.6, (90, 0, 0))
    stamp(c, 2.72, (0.52, 0.34, -0.26), 0.11, 3.7)
    lamp(c, IVORY, 0.9, 3.4, (0, 1.2, 0.8), 0.5)
    c.dark((0, 0.7), (1.8, 0.6), (3.2, 0.35), (4.0, 0))
    c.key(2.50, "io", hips=(0, 0, 0), chest=(0, 0, 0)).key(2.95, "over", **dict(HOME, chest=(-4, 4, 0), head=(-2, -4, 0), arm_l=(54, 40, 128, -30), fingers_l=SOFT, **SWORD_UP)).key(3.6, "io").key(4.2, "io", **HOME).key(4.6)
    return c.hit(1.12, 0.3, "flare").hit(2.72, 0.15, "tick")


def leaf():
    """The wind brings petals, then more petals, then her: she turns down like one of them and lands on one toe."""
    c = Clip("entrance_4", ("Entrance: what the wind brings", "Entrée : ce que le vent apporte"), "entrance", 4.4)
    c.keys = [(0, dict(grow=-1, at=(0, 1.55, 0), tuck=1, arm_r=(96, 90, 100, 84), arm_l=(96, 90, 100, 84), foot_r=(0, 0.10, -0.10, 40), foot_l=(0, 0.0, 0.0, 34), chest=(-6, 0, 0), head=(6, 0, 0), hips=(0, -900, 0), fingers_l=OPEN), "io")]
    c.key(0.50, "hold", hips=(0, -860, 0)).key(0.72, "out", grow=0, hips=(0, -720, 0), at=(0.05, 1.38, 0))
    c.key(1.25, "lin", at=(-0.10, 0.90, 0), hips=(0, -400, 4)).key(1.75, "lin", at=(0.06, 0.42, 0), hips=(0, -150, -4)).key(2.20, "io", at=(0, 0.05, 0), hips=(0, 0, 0))
    c.key(2.38, "io", at=(0, 0.0, 0), foot_l=(0, 0, 0, 0)).key(2.60, "io", tuck=0, at=(0, -0.02, 0), foot_r=(0, 0, 0, 0), hips=(6, 0, 0), chest=(4, 0, 0), head=(12, 0, 0), arm_r=(60, 70, 60, 60), arm_l=(60, 70, 60, 60))
    for k in range(3):
        at = (0, 1.5 - 0.45 * k, 0)
        c.fx(shapes.petals(ROSE, PALE, 22, k % 2), (0.05 + 0.30 * k, (0, 1.9 - 0.3 * k, 0), (0.7, 0.9, 0.7), (0, -400, 0)), (2.1 + 0.1 * k, (0, 0.05 + 0.2 * k, 0), (0.62, 0.8, 0.62), (0, 420 - 60 * k, 0), "lin"), (3.3 + 0.2 * k, (0, 0.02, 0), (1.15, 0.10, 1.15), (0, 560 - 60 * k, 0)), fade=[(0.05 + 0.30 * k, 0), (0.5 + 0.30 * k, 1), (2.9, 1), (3.3 + 0.2 * k, 0)])
        c.fx(fx.swirl(ROSE if k % 2 else PALE, 1.5, 1.1, 0.46, 0.60, 3), (0.2 + 0.4 * k, at, (0.8, 0.8, 0.8), (0, -200, 0)), (1.5 + 0.3 * k, (0, 0.3, 0), 1.0, (0, 300, 0), "lin"), (2.4 + 0.2 * k, (0, FLOOR, 0), (1.4, 0.3, 1.4), (0, 460, 0), "lin"), fade=[(0.2 + 0.4 * k, 0), (0.6 + 0.4 * k, 0.6), (2.0, 0.5), (2.4 + 0.2 * k, 0)])
    pw.shock(c, 2.24, (0, FLOOR, 0), PALE, 1.4)
    lamp(c, PALE, 0.4, 3.0, (0, 1.2, 0.9), 0.5)
    c.dark((0, 0.55), (2.2, 0.45), (3.6, 0))
    c.look(lids=[(0, 1), (2.45, 1), (2.65, 0)])
    c.key(3.10, "io", **dict(HOME, head=(-3, 0, 4), arm_l=(50, 50, 130, -10), fingers_l=SOFT)).key(3.6, "io").key(4.0, "io", **HOME).key(4.4)
    return c.hit(0.72, 0.2, "flare").hit(2.24, 0.2, "land")


def combo():
    """Three strokes, three paints: ink across, water back, fire from the sky down."""
    c = Clip("combo", ("Combo: ink, water, fire", "Combo : encre, eau, feu"), "attack", 3.0, active=[(0.28, 0.40), (0.76, 0.88), (1.52, 1.66)])
    c.foe(0, 0.86)
    c.key(0.17, "io", at=(0, -0.03, -0.02), hips=(2, -22, 0), chest=(0, -34, 0), head=(0, 46, 0), arm_r=(76, 130, 92, 120), arm_l=(70, 20, 96, 0), foot_l=(0, 0, 0.06, 0), fingers_l=OPEN, **LINE)
    c.key(0.30, "snap", at=(0, -0.04, 0.07), hips=(4, 16, 0), chest=(4, 34, 0), head=(0, -44, 0), arm_r=(86, 0, 90, -30), arm_l=(50, 120, 70, 120), foot_l=(0, 0, 0.09, 0)).key(0.42, "lin")
    c.key(0.62, "io", chest=(2, 44, 0), arm_r=(82, -20, 100, -70), squash=-0.03)
    c.key(0.78, "snap", hips=(4, -18, 0), chest=(4, -34, 0), head=(0, 42, 0), arm_r=(86, 60, 88, 80), foot_r=(0, 0, 0.07, 0), foot_l=(0, 0, 0, 0), squash=0.02, at=(0, -0.03, 0.09)).key(0.90, "lin")
    c.key(1.14, "io", at=(0, -0.09, 0), hips=(14, 0, 0), chest=(10, 0, 0), head=(-10, 0, 0), arm_r=(120, 40, 160, 20), arm_l=(120, 40, 160, 20), foot_r=(0, 0, 0, 0), squash=-0.10)
    c.key(1.36, "out", at=(0, 0.34, 0.03), tuck=1, hips=(-10, 200, 0), chest=(-16, 0, 0), arm_r=(172, 20, 188, 0), arm_l=(160, 30, 176, 10), foot_r=(0, 0.04, -0.08, 40), foot_l=(0, 0.07, -0.05, 30), squash=0.08)
    c.key(1.52, "in", at=(0, 0.02, 0.09), hips=(20, 360, 0), chest=(20, 0, 0), arm_r=(82, 4, 84, 0), arm_l=(60, 60, 80, 40), squash=0.05).key(1.58, "snap", tuck=0, at=(0, -0.09, 0.07), squash=-0.12, foot_r=(0, 0, 0.0, 0), foot_l=(0, 0, 0.06, 0)).key(1.90, "out", squash=0)
    c.key(2.55, "io", **dict(HOME, hips=(0, 360, 0))).key(3.0)
    dragon.cut(c, "ink", 0.18, 0.33, (0, 0.62, 0.05), 0.80, -120, 62, wide=0.30, seed=1)
    dragon.cut(c, "water", 0.65, 0.81, (0, 0.60, 0.05), 0.86, 100, -72, tilt=8, wide=0.32, seed=2)
    dragon.cut(c, "fire", 1.36, 1.56, (0, 0.62, 0.05), 0.92, -70, 118, plane=28, wide=0.34, late=0.6, seed=3)
    pw.impact(c, 0.31, (0.03, 0.62, 0.74), NIGHT, 0.26, 0.35, 18, 2)
    pw.impact(c, 0.79, (-0.03, 0.62, 0.74), RIVER, 0.30, 0.35, 20, 4)
    pw.impact(c, 1.57, (0, 0.28, 0.80), EMBER, 0.44, 1.0, 40, 3)
    fires(c, 1.57, (0, FLOOR, 0.80), 0.40, 2.5, 5, 0.26)
    pw.shock(c, 1.57, (0, FLOOR, 0.78), FLAME, 1.3)
    pw.split(c, 1.57, (0, FLOOR, 0.78), EMBER, 0.6, 2.5, 4, 9, 0.3)
    c.dark((0, 0), (0.3, 0.3), (1.4, 0.5), (2.4, 0))
    return c.hit(0.31, 0.4).hit(0.79, 0.45).hit(1.57, 0.95)


def river():
    """Breath of the river. She breathes in, draws one circle, and it swims away from her blade: round the rival, up, and down on them like a fall."""
    c = Clip("power_1", ("Breath of the river", "Le souffle du fleuve"), "power", 4.2, active=[(1.55, 2.75)])
    z = 1.15
    c.foe(0, z)
    c.key(0.35, "io", at=(0, 0.004, 0), chest=(-6, 0, 0), head=(-6, 0, 0), arm_l=(54, 40, 128, -30), fingers_l=SOFT, **SWORD_UP).key(0.72, "io", chest=(-9, 0, 0), squash=0.025)
    c.key(0.90, "io", at=(0, -0.05, -0.02), squash=-0.03, hips=(4, -26, 0), chest=(4, -36, 0), head=(0, 52, 0), arm_r=(60, 150, 70, 150), arm_l=(70, 10, 100, -10), foot_l=(0, 0, 0.07, 0), fingers_l=OPEN, **LINE)
    c.key(1.12, "snap", at=(0, -0.05, 0.07), squash=0.02, hips=(4, 14, 0), chest=(4, 24, 0), head=(-2, -30, 0), arm_r=(100, 6, 96, 0), arm_l=(60, 130, 70, 130), foot_l=(0, 0, 0.10, 0)).key(1.6, "io", arm_r=(118, 16, 124, 8), chest=(-2, 18, 0))
    c.key(2.30, "io", arm_r=(160, 20, 168, 10), chest=(-10, 6, 0), hips=(0, 6, 0), head=(-12, -4, 0), at=(0, -0.01, 0.03)).key(2.55, "in", arm_r=(74, 4, 70, 0), chest=(16, 0, 0), hips=(8, 0, 0), head=(-10, 0, 0), at=(0, -0.07, 0.05), squash=-0.05).key(3.0, "io", squash=0).key(3.6, "io", **HOME).key(4.2)
    inhale(c, 0.12, 0.74, FOAM)
    dragon.cut(c, "water", 0.92, 1.12, (0, 0.62, 0.05), 0.82, -170, 60, tilt=-14, wide=0.34, late=0.55, seed=4)
    P = dragon.chain([(0.45, 0.70, 0.30), (0.20, 0.72, 0.55), (-0.45, 0.60, 0.80)], dragon.coil((0, z), 0.60, 0.50, 0.42, 1.10, 1.75, -80), [(0.10, 1.50, z - 0.50), (0.0, 1.72, z - 0.15), (0, 1.30, z), (0, 0.10, z)])
    dragon.fly(c, "water", P, 1.02, 2.60, 0.34, 6.5, seed=5, ease=lambda x: x if x < 0.75 else 0.75 + 0.25 * ((x - 0.75) / 0.25) ** 1.5)
    splash(c, 2.60, (0, FLOOR, z), 0.95, 2)
    splash(c, 2.74, (0, FLOOR, z), 0.62, 3)
    pw.impact(c, 2.60, (0, 0.20, z), FOAM, 0.55, 1.1, 44, 6)
    pw.shock(c, 2.60, (0, FLOOR, z), FOAM, 2.0, 0.8)
    pw.shock(c, 2.74, (0, FLOOR, z), RIVER, 1.6, 0.7)
    c.view((0.8, 1), (1.4, 1.4), (2.9, 1.4), (3.6, 1))
    c.look(lids=[(0.10, 0), (0.25, 1), (0.80, 1), (0.88, 0)], mouth=[(0.1, 0), (0.25, 0.25), (0.74, 0.25), (0.86, 0), (1.05, 0), (1.12, 0.5), (1.4, 0)])
    c.dark((0, 0), (0.6, 0.6), (2.5, 0.6), (3.5, 0))
    return c.hit(1.12, 0.3).hit(1.75, 0.35).hit(2.05, 0.4).hit(2.60, 1.0)


def ember():
    """Breath of the ember. She turns low, the point of her sword lights the ground; the line of fire runs to the rival, and what sleeps under the floor wakes up."""
    c = Clip("power_2", ("Breath of the ember", "Le souffle de la braise"), "power", 4.4, active=[(0.98, 3.0)])
    z = 1.10
    c.foe(0, z)
    c.key(0.45, "io", at=(0, -0.04, 0), hips=(8, 0, 0), chest=(8, -20, 0), head=(4, 20, 0), arm_r=(50, 110, 60, 110), arm_l=(54, 40, 128, -30), fingers_l=SOFT, **LINE).key(0.66, "io", at=(0, -0.09, -0.02), hips=(12, -40, 0), chest=(10, -30, 0), head=(0, 50, 0), squash=-0.05)
    c.key(0.98, "out", hips=(12, 340, 0), chest=(10, 20, 0), head=(-6, -20, 0), arm_r=(56, 30, 58, 20), arm_l=(66, 120, 80, 120), fingers_l=OPEN, at=(0, -0.09, 0.03), foot_l=(0.02, 0, 0.09, 0), foot_r=(-0.02, 0, -0.05, 10))
    c.key(1.35, "io", squash=0, hips=(10, 360, 0), chest=(8, 0, 0), head=(-10, 0, 0)).key(1.62, "snap", at=(0, -0.01, 0.02), hips=(-2, 360, 0), chest=(-12, 0, 0), head=(-12, 0, 0), arm_r=(150, 10, 162, 0), arm_l=(120, 60, 140, 50), foot_l=(0, 0, 0.05, 0), foot_r=(0, 0, 0, 0), squash=0.05).key(2.0, "io", squash=0).key(2.85, "io", arm_r=(164, 14, 172, 4))
    c.key(3.05, "snap", arm_r=(80, 40, 70, 30), chest=(4, 0, 0), hips=(2, 360, 0), head=(4, 0, 0), arm_l=(40, 60, 60, 30)).key(3.75, "io", **dict(HOME, hips=(0, 360, 0))).key(4.4)
    inhale(c, 0.08, 0.56, FLAME)
    dragon.cut(c, "fire", 0.66, 0.98, (0, 0.16, 0), 0.72, -40, 300, wide=0.26, late=0.9, seed=6)
    for k in range(6):                                                                  # the line runs
        t = 0.98 + 0.05 * k
        fires(c, t, (0.05 * (-1) ** k, FLOOR, 0.42 + 0.11 * k), 0.17 + 0.02 * k, t + 1.0, 1, 0.0)
    at = (0, FLOOR, z)
    pw.split(c, 1.28, at, EMBER, 0.95, 3.4, 5, 13, 0.4)
    P = dragon.chain([(0.25, -0.75, z), (0.36, -0.25, z + 0.10)], dragon.coil((0, z), 0.46, 0.52, 0.02, 0.92, 2.2, 60), [(-0.34, 1.20, z + 0.10), (-0.16, 1.44, z - 0.12), (0.12, 1.46, z - 0.06), (0.26, 1.28, z + 0.30)])
    dragon.fly(c, "fire", P, 1.42, 2.55, 0.38, 9.5, seed=7, stay=3.35, out_=0.5, ease=lambda x: 1 - (1 - x) ** 1.35)
    pw.impact(c, 1.60, (0, 0.18, z), FLAME, 0.50, 1.0, 44, 3)
    pw.pillar(c, 1.60, 3.0, at, EMBER, 0.44, 2.2, 0.0, 0.55, 1)
    pw.shock(c, 1.60, at, FLAME, 1.9, 0.8)
    fires(c, 1.62, at, 0.46, 3.2, 7, 0.56)
    pw.rise(c, 1.6, 3.2, at, FLAME, 0.7, 1.7, 5, 34)
    pw.impact(c, 2.72, (0, 0.62, z), EMBER, 0.60, 0.8, 50, 8)
    pw.shock(c, 2.72, (0, 0.62, z), EMBER, 1.5, 0.6)
    pw.dust(c, 2.75, at, lin(90, 70, 70), 1.0, 1.3, 4, 11, 0.4)
    c.view((0.9, 1), (1.6, 1.45), (3.0, 1.45), (3.7, 1))
    c.look(lids=[(0.05, 0), (0.18, 1), (0.56, 1), (0.64, 0)], mouth=[(1.55, 0), (1.62, 0.6), (2.0, 0)], brows=[(0.6, 0), (0.9, -0.8), (2.8, -0.6), (3.2, 0)])
    c.dark((0, 0), (0.5, 0.6), (1.4, 0.7), (3.0, 0.55), (3.7, 0))
    return c.hit(0.98, 0.3).hit(1.60, 0.9).hit(2.72, 0.8)


def three():
    """The living picture. Three strokes, three breaths; river, ember and night leave the paper, plait themselves over the rival and fall together. One cut through all of it. The picture is finished: it flowers."""
    c = Clip("ultimate", ("The living painting", "La peinture vivante"), "ultimate", 8.4, startup=1.95, active=[(2.0, 6.1)])
    z = 1.40
    c.foe(0, z)
    c.key(0.45, "io", at=(0, 0.0, 0), chest=(-4, 0, 0), head=(6, 0, 0), arm_l=(54, 40, 128, -30), fingers_l=SOFT, **SWORD_UP).key(0.95, "io", chest=(-8, 0, 0), head=(-4, 0, 0), squash=0.03)
    inhale(c, 0.15, 0.95, PALE)
    pw.freeze(c, 1.00, (0, 0.92, -0.50), ROSE, 0.7)
    c.key(1.16, "io", squash=0, at=(0, -0.04, 0), hips=(2, -20, 0), chest=(2, -34, 0), head=(0, 44, 0), arm_r=(80, 130, 96, 130), arm_l=(70, 60, 90, 60), fingers_l=OPEN, **LINE)
    c.key(1.32, "snap", hips=(2, 16, 0), chest=(2, 34, 0), head=(0, -40, 0), arm_r=(92, 0, 92, -30)).key(1.52, "io", chest=(2, 40, 0)).key(1.68, "snap", hips=(2, -16, 0), chest=(2, -34, 0), head=(0, 40, 0), arm_r=(80, 60, 84, 80))
    c.key(1.88, "io", hips=(6, 0, 0), chest=(6, 0, 0), head=(0, 0, 0), arm_r=(40, 20, 50, 10)).key(2.06, "snap", at=(0, 0.0, 0.02), hips=(-2, 0, 0), chest=(-12, 0, 0), head=(-14, 0, 0), arm_r=(160, 10, 172, 0), arm_l=(130, 60, 150, 50), squash=0.04)
    dragon.cut(c, "ink", 1.17, 1.34, (0, 0.62, 0.05), 0.82, -120, 60, wide=0.30, late=0.7, seed=1)
    dragon.cut(c, "water", 1.53, 1.70, (0, 0.64, 0.05), 0.88, 100, -70, tilt=10, wide=0.32, late=0.7, seed=2)
    dragon.cut(c, "fire", 1.90, 2.08, (0, 0.62, 0.05), 0.92, 150, -10, plane=32, wide=0.34, late=0.7, seed=3)
    top = 1.62
    for k, (paint, t, start, a0) in enumerate((("ink", 1.34, (0.6, 0.62, 0.5), 60), ("water", 1.70, (-0.6, 0.62, 0.45), 180), ("fire", 2.08, (0.0, 1.35, 0.35), 300))):
        side = (1, -1, 0.2)[k]
        way = dragon.chain([start, (1.35 * side, 1.0 + 0.2 * k, 0.55), (1.30 * side, 1.35, z + 0.2)], dragon.coil((0, z), 0.80, 0.50, 0.95 + 0.23 * k, top - 0.24 + 0.12 * k, 1.25, a0), dragon.coil((0, z), 0.42, 0.20, top - 0.10, 0.12, 1.6, a0 + 90))
        dragon.fly(c, paint, way, t, 4.62 + 0.06 * k, 0.36, 7.0, seed=8 + k, light=0.4, ease=lambda x: x if x < 0.72 else 0.72 + 0.28 * ((x - 0.72) / 0.28) ** 1.25)
    c.key(3.2, "io", arm_r=(168, 20, 176, 8), chest=(-10, 0, 0)).key(3.95, "io", arm_r=(172, -10, 178, -10), head=(-18, 0, 0)).key(4.30, "io", at=(0, 0.01, 0))
    c.key(4.58, "in", arm_r=(70, 6, 66, 0), arm_l=(60, 110, 70, 110), chest=(16, 0, 0), hips=(8, 0, 0), head=(-8, 0, 0), at=(0, -0.07, 0.04), foot_l=(0, 0, 0.08, 0), squash=-0.05).key(4.75, "out", squash=0)
    at = (0, FLOOR, z)
    for k, (col, s) in enumerate(((IVORY, 2.2), (RIVER, 1.9), (EMBER, 1.6))):
        pw.shock(c, 4.62 + 0.10 * k, at, col, s, 0.8)
    pw.impact(c, 4.63, (0, 0.30, z), PALE, 0.70, 1.2, 56, 9)
    splash(c, 4.66, at, 0.95, 4)
    fires(c, 4.72, at, 0.50, 5.6, 7, 0.60)
    pw.split(c, 4.63, at, ROSE, 1.05, 6.6, 7, 13, 0.0)
    # she sheathes nothing: she crouches, everything goes dark, and she is on the other side
    c.key(5.05, "io", at=(0, -0.10, -0.03), hips=(20, -20, 0), chest=(14, -24, 0), head=(-22, 38, 0), arm_r=(40, 160, 50, 160), arm_l=(60, 10, 100, -20), foot_l=(0, 0, 0.10, 0), foot_r=(0, 0, -0.06, 10), squash=-0.04)
    c.key(5.32, "lin").key(5.40, "lin", slide=(0.26, z + 0.72), at=(0, -0.08, 0.02), tuck=0, hips=(18, 20, 0), chest=(10, 34, 0), head=(-10, -40, 0), arm_r=(88, 100, 92, 110), arm_l=(60, 130, 70, 130), squash=0)
    c.key(5.95, "io").key(6.10, "snap", hand_r=(42, 0, 30), arm_r=(60, 90, 60, 90)).key(6.30, "io", hips=(0, 0, 0), chest=(0, 0, 0), head=(6, 0, 0), at=(0, 0, 0), foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0), arm_r="rest", arm_l="rest", hand_r="rest", fingers_l="rest")
    line = (0, 0.62, z)
    c.fx(fx.streak(WHITE_), (5.34, (0, 0.62, z - 0.9), (0.2, 2, 2), (0, 90, 0)), (5.41, line, (3.2, 3, 3), (0, 78, 6)), (5.95, line, (3.4, 1.2, 1.2), (0, 78, 6)), (6.06, line, (3.4, 0.2, 0.2), (0, 78, 6)), fade=[(5.34, 0), (5.40, 1), (5.9, 0.8), (6.06, 0)])
    c.fx(shapes.blossom(ROSE, PALE, FLAME), (6.06, at, (0.05, 0.05, 0.05)), (6.34, at, (0.95, 0.90, 0.95), (0, 40, 0), "over"), (7.2, at, (1.05, 0.70, 1.05), (0, 60, 0), "lin"), (7.6, at, (0.8, 0.03, 0.8), (0, 70, 0), "in"), fade=[(6.06, 1), (7.3, 1), (7.6, 0)])
    pw.impact(c, 6.07, (0, 0.55, z), PALE, 0.95, 1.2, 60, 11)
    pw.shock(c, 6.08, at, ROSE, 2.3, 0.9)
    petals(c, 6.08, (0, 0.55, z), 1.5, 2.1, 0, 0.5)
    petals(c, 6.14, (0, 0.95, z), 1.2, 2.1, 1, 0.8)
    stamp(c, 6.62, (0.95, 1.55, z - 0.1), 0.20, 7.8)
    c.key(6.55, "io", at=(0, -0.06, 0), squash=-0.05).key(6.95, "out", at=(0, 0.85, 0), tuck=1, slide=(0.62, 0.55 * z), squash=0.03, hips=(0, 180, 0), foot_r=(0, 0.06, -0.06, 30), foot_l=(0, 0.02, 0, 30), arm_r=(96, 90, 100, 84), arm_l=(96, 90, 100, 84))
    c.key(7.35, "in", at=(0, 0.02, 0), slide=(0, 0), hips=(4, 360, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(7.42, "snap", tuck=0, at=(0, -0.05, 0), squash=-0.07).key(7.95, "io", **dict(HOME, hips=(0, 360, 0))).key(8.4)
    c.view((0.9, 1), (1.6, 1.8), (7.0, 1.8), (7.8, 1))
    c.look(lids=[(0.15, 0), (0.30, 1), (1.02, 1), (1.10, 0), (5.45, 0), (5.60, 1), (6.05, 1), (6.35, 1), (6.55, 0)], brows=[(1.0, 0), (1.2, -0.7), (5.4, -0.8), (5.9, 0)], mouth=[(2.0, 0), (2.08, 0.6), (2.5, 0.1), (3.0, 0)])
    lamp(c, PALE, 1.2, 4.3, (0, 1.2, 0.9), 0.4)
    c.dark((0.2, 0), (0.95, 0.85), (4.5, 0.78), (5.2, 0.95), (5.9, 0.95), (6.4, 0.5), (7.6, 0))
    return c.hit(1.0, 0.3, "freeze").hit(3.6, 0.3).hit(4.63, 1.0).hit(5.40, 0.4, "freeze").hit(6.07, 1.0).hit(6.62, 0.15, "tick")


WHITE_ = lin(255, 250, 244)


def hit():
    c = common.hit()
    petals(c, 0.06, (0, 0.8, 0), 0.45, 0.9, 1, 0.3)
    return c


def victory():
    """A river dragon no longer than her arm comes to be praised. It sneezes. She forgives it."""
    c = Clip("victory", ("Victory: the small one", "Victoire : le petit"), "victory", 5.6)
    c.key(0.55, "io", arm_l=(74, 46, 112, 34), fingers_l=OPEN, head=(4, 26, 0), chest=(0, 8, 0), hand_l=(-30, 0, 0))
    P = dragon.chain([(1.1, 0.25, 0.5), (0.7, 0.35, 0.45)], dragon.coil((0.46, 0.24), 0.20, 0.12, 0.40, 0.92, 2.1, 70), [(0.50, 1.06, 0.32), (0.40, 1.16, 0.36), (0.25, 1.09, 0.38)])
    dragon.fly(c, "water", P, 0.35, 2.0, 0.17, 6.5, seed=3, stay=4.6, out_=0.35, opened=0.2, light=0.25, ease=lambda x: 1 - (1 - x) ** 1.6)
    c.key(1.4, "io", head=(6, 34, 4)).key(2.1, "io", head=(-2, 28, 8), hips=(0, 0, -2)).key(2.9, "io", head=(-6, 30, 6))
    nose = (0.15, 1.04, 0.41)
    c.fx(fx.drops(FOAM, 60, 1), (3.10, nose, 0.03), (3.28, (nose[0] - 0.05, nose[1] + 0.02, nose[2] + 0.04), 0.17), (3.8, (nose[0] - 0.07, nose[1] - 0.30, nose[2] + 0.05), 0.20, None, "in"), fade=[(3.10, 1), (3.6, 0.9), (3.8, 0)])
    pw.impact(c, 3.10, nose, FOAM, 0.13, 0.0, 10, 2)
    c.key(3.06, "io").key(3.14, "snap", head=(-14, 8, -6), chest=(-6, 0, 0), squash=-0.02).key(3.6, "io", head=(6, 28, 8), chest=(0, 8, 0), squash=0).key(4.3, "io", head=(8, 20, 6))
    petals(c, 4.45, (0.28, 0.85, 0.28), 0.35, 1.0, 0, 0.3)
    c.key(5.0, "io", **HOME).key(5.6)
    c.look(brows=[(0.6, 0), (1.0, 0.5), (3.05, 0.3), (3.14, 1.0), (3.5, 0.2), (4.6, 0)], lids=[(3.08, 0), (3.13, 1), (3.35, 1), (3.5, 0.0), (3.9, 0.55), (4.4, 0.55), (4.6, 0)], mouth=[(3.4, 0), (3.6, 0.35), (4.2, 0)])
    c.dark((0, 0), (0.6, 0.35), (4.3, 0.35), (5.0, 0))
    return c.hit(3.10, 0.12, "tick")


def sign(c, t):
    at = (0, 0.84, -0.32)
    c.fx(dragon.stroke("ink", 338, 0.30, 5), (t, at, 0.72, (0, 0, 200)), (t + 1.2, at, 0.76, (0, 0, 206)), draw=[(t, -0.1, 0), (t + 0.4, -0.1, 1.05), (t + 0.9, -0.1, 1.05), (t + 1.2, 0.9, 1.05)], fade=[(t, 1), (t + 0.9, 1), (t + 1.2, 0)])
    petals(c, t + 0.1, (0, 0.8, 0), 0.6, 1.2)


LOOK = dict(colours=(ROSE, IVORY), floor=FLOOR, dust=DUST, sign=sign, tall=1.05, pose=dict(chest=(-4, 0, 0), arm_l=(54, 40, 128, -30), **SWORD_UP))


def clips():
    return [idle(), entrance(), rider(), circle(), leaf(), combo(), river(), ember(), three(), hit(), scout.down(), victory()]
