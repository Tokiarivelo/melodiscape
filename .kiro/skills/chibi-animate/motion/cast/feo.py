"""Feo (generation 11): everything she does is on the beat, 120 a minute, one beat = 0.5 s. Notes that fly, a staff that runs, a wall of bass, the drop. Places in GLB units, read on `cast/gen11.py`."""
import numpy as np

from .. import fx, shapes
from .. import powers as pw
from ..clip import Clip
from ..fight.poses import AIR, READY, T, k, own, swaying
from ..fx import lin
from ..hands import Hand
from . import common

SKELETON = dict(
    floor=0.027,
    joints=dict(body=(0, 0.272, -0.004), spine=(0, 0.345, -0.006), chest=(0, 0.440, -0.007), head=(0, 0.578, -0.012), arm_r=(-0.092, 0.532, -0.010), fore_r=(-0.180, 0.402, 0.020), hand_r=(-0.254, 0.425, 0.087),
                arm_l=(0.092, 0.532, -0.010), fore_l=(0.163, 0.430, 0.002), hand_l=(0.208, 0.314, 0.014), thigh_l=(0.062, 0.262, -0.004), shin_l=(0.066, 0.185, -0.003), foot_l=(0.075, 0.100, -0.004)),
    tips=dict(head=(0, 1.0, 0), hand_r=(-0.290, 0.50, 0.104), hand_l=(0.226, 0.215, 0.020), foot_l=(0.092, 0.045, 0.08), foot_r=(-0.092, 0.045, 0.08)),
    extra=[("player", "hand_r", (-0.290, 0.500, 0.104), (-0.30, 0.59, 0.10)), ("record", "root", (0, 0.014, 0), (0, 0.10, 0)), ("puff_r", "head", (-0.135, 0.965, -0.052), (-0.184, 1.030, -0.082)),
           ("puff_l", "head", (0.135, 0.965, -0.052), (0.184, 1.030, -0.082))],
    trunk=[(0.262, 0.118, 0.100, -0.006), (0.320, 0.126, 0.106, -0.006), (0.361, 0.125, 0.105, -0.006), (0.405, 0.107, 0.093, -0.006), (0.455, 0.102, 0.088, -0.006), (0.504, 0.101, 0.085, -0.007),
           (0.544, 0.092, 0.078, -0.008), (0.571, 0.074, 0.066, -0.010), (0.60, 0.054, 0.054, -0.012)],
    limb=dict(arm=0.045, leg=0.058))
SPRINGS = [("puff_r", 0.0, 7.0, 260.0, 16), ("puff_l", 0.0, 7.0, 260.0, 16)]             # two puffs that bounce on every beat

_R = np.array([[0.4270, 0.8819, -0.1996], [-0.8931, 0.4459, 0.0599], [0.1418, 0.1527, 0.9780]])
_g = lambda x, y, z: (x / 1000, (z + 27) / 1000, -y / 1000)
_THUMB = [_g(-250, -74, 414), _g(-239, -98, 436), _g(-243, -118, 453), _g(-256, -126, 470)]
HANDS = dict(l=Hand((0.208, 0.314, 0.014), _R, 0.00098, 1),
             r=Hand(None, None, None, -1, only=("thumb",), given=[[_g(-262, -80, z), _g(-318, -82, z + 8), _g(-340, -99, z + 10), _g(-300, -126, z + 8)] for z in (456, 440, 424, 410)] + [_THUMB], towards=(0, 0, -1)))

PARTS = [("player*", "=player"), ("cable*", ">head player"), ("hand_r", "~hand_r"), ("hand_l", "~hand_l"), ("cuff_r", "=fore_r"), ("cuff_l", "=fore_l"), ("hoodie", "~arms"), ("hood", "=chest"), ("cord_*", "on hoodie"),
         ("pocket", "on hoodie"), ("note", "on hoodie"), ("trousers", "~legs"), ("shoe_r", "=foot_r"), ("sole_r", "=foot_r"), ("midsole_r", "=foot_r"), ("lace_r_*", "=foot_r"), ("shoe_l", "=foot_l"), ("sole_l", "=foot_l"),
         ("midsole_l", "=foot_l"), ("lace_l_*", "=foot_l"), ("plinth", "=record"), ("head", "~neck"), ("puff_r", "=puff_r"), ("puff_l", "=puff_l"), ("*", "=head")]
SEW = dict(hoodie={})                                                                   # sleeves that hang against the side: unpicked (`seams`)

CORAL, SEA, GOLD, CREAM, VIOLET, NIGHT = lin(255, 96, 88), lin(50, 224, 214), lin(255, 200, 84), lin(255, 240, 220), lin(168, 110, 255), lin(24, 20, 34)
COLOURS = (CORAL, SEA, GOLD, VIOLET)
FLOOR = 0.031
PALM = ("hand_l", (0.222, 0.25, 0.03))
TIPS = ("hand_l", (0.205, 0.33, 0.01), (0.245, 0.19, 0.04))
SCREEN = ("player", (-0.294, 0.545, 0.125))
POINT, OPEN, FIST = (-0.15, 0.95, 1.0, 1.0, 0.8), (-0.22, -0.18, -0.18, -0.22, -0.3), 1.0
STAND = dict(at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", fingers_l=0, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), squash=0)


def spin(c, *keys):
    """The record under her feet: (time, turns)."""
    x, y, z = SKELETON["extra"][1][2]
    for i, (t, n) in enumerate(keys):
        c.key(t, "io" if i else "io", free_record=(1, x, y, z, 0, 360 * n, 0))


def fly(c, t0, t1, a, b, colour, kind="quaver", size=0.22, light=0.6):
    """A note thrown from a to b: it turns, leaves a thread of light, bursts."""
    a, b = np.array(a, float), np.array(b, float)
    way = b - a
    yaw = np.degrees(np.arctan2(way[0], way[2]))
    low = np.array([0, -0.5, 0])
    c.fx(shapes.note(colour, kind), (t0, a + low * 0.3 * size, 0.3 * size, (0, 0, -10)), (t0 + 0.06, a + 0.25 * way + low * size, size, (0, 35, 8), "lin"), (t1, b + low * size, 1.1 * size, (0, -35, -8), "lin"), (t1 + 0.03, b + low * size, 0.2))
    c.fx(fx.streak(colour), (t0, a, (0.05, 2, 2), (0, yaw - 90, 0)), (t0 + 0.5 * (t1 - t0), (a + b) / 2, (0.5 * np.linalg.norm(way), 4, 4), (0, yaw - 90, 0), "lin"), (t1, b, (0.7 * np.linalg.norm(way), 4, 4), (0, yaw - 90, 0), "lin"),
         (t1 + 0.12, b, (0.1, 2, 2), (0, yaw - 90, 0)), fade=[(t0, 0.3), (t0 + 0.05, 0.9), (t1, 0.8), (t1 + 0.12, 0)])
    if light:
        c.light(colour, (t0, a, 0), (t0 + 0.04, a, 0.12 * light), (t1, b, light), (t1 + 0.1, b, 0))


def sound(c, t, at, colour, size=0.5, turn=(90, 0, 0), n=3, long=0.45, gap=0.07):
    """Rings of sound, one after the other."""
    for k in range(n):
        pw.shock(c, t + gap * k, at, colour, size * (1 - 0.18 * k), long, turn)


def beat(c, t, colour=SEA, size=0.9):
    """The floor answers the beat."""
    pw.shock(c, t, (0, FLOOR, 0), colour, size, 0.42)


def idle():
    """She listens: the head marks the beat, a foot taps, the fingers play on the air."""
    c = Clip("idle", ("Guard: listening", "Garde : elle écoute"), "idle", 4.0, loop=True, breath=0.7)
    c.keys = [(0, dict(free_record=(1, *SKELETON["extra"][1][2], 0, 0, 0)), "lin")]
    for k in range(8):
        t, s = 0.5 * k, 1 if k // 2 % 2 else -1
        c.key(t + 0.14, "out", head=(6, 3 * s, 3 * s), chest=(1.5, 0, 1.2 * s), hips=(0, 0, -1.4 * s), at=(-0.006 * s, -0.005, 0), foot_l=(0, 0, 0, -14 if k % 2 else 0), fingers_l=(0.35, 0.05, 0.05, 0.1, 0.1) if k % 2 else (0.02, 0.28, 0.32, 0.2, 0.0), fingers_r=(0, 0, 0, 0, 0.25 * (k % 4 == 3)))
        c.key(t + 0.5, "io", head=(-1.5, 3 * s, 3 * s), chest=(0, 0, 1.2 * s), hips=(0, 0, -1.4 * s), at=(-0.006 * s, 0, 0), foot_l=(0, 0, 0, 0), fingers_l=0.05, fingers_r=0)
    c.keys[-1] = (4.0, dict(STAND, fingers_r=0, free_record=(1, *SKELETON["extra"][1][2], 0, 360, 0)), "lin")
    c.keys = [(t, dict(p, free_record=(1, *SKELETON["extra"][1][2], 0, 90 * t, 0)), e) for t, p, e in c.keys]
    return c


def entrance():
    """The record starts, a staff climbs round it, she comes out of the groove and lands on the first beat."""
    c = Clip("entrance", ("Entrance: the needle drops", "Entrée : le disque démarre"), "entrance", 4.0, active=[(1.5, 1.62)])
    c.keys = [(0, dict(grow=-1, at=(0, 0.05, 0), turn=-720, tuck=1, arm_l=(35, 60, 60, 20), fingers_l=FIST), "io")]
    c.key(0.62, "hold").key(0.66, "lin", grow=-0.92).key(1.10, "over", grow=0, at=(0, 0.46, 0), turn=-60, arm_l=(150, 80, 172, 60), squash=0.10, foot_r=(0, 0.03, -0.05, 35), foot_l=(0, 0.06, 0.03, 20), head=(-10, 0, 0), fingers_l=OPEN)
    c.key(1.24, "io", turn=-20, at=(0, 0.47, 0))
    c.key(1.50, "in", turn=0, at=(0, 0.0, 0), squash=0.10).key(1.55, "snap", tuck=0, at=(0, -0.080, 0), hips=(16, 0, 0), chest=(14, 0, 0), head=(-4, 0, 0), arm_l=(70, 75, 88, 40), squash=-0.17, foot_r=(-0.035, 0, -0.03, 0), foot_l=(0.035, 0, 0.03, 0), fingers_l=OPEN)
    c.key(1.80, "out", squash=0.02).key(2.0, "io", squash=0, at=(0, -0.045, 0))
    cup = dict(arm_l=(118, 82, 166, 128), fingers_l=(0.25, 0.25, 0.3, 0.35, 0.1))
    c.key(2.26, "over", at=(0, 0, 0), hips=(0, 0, -3), chest=(-3, 0, 5), head=(8, -6, 10), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), **cup)           # a hand on the headphones, the head on the beat
    for k, t in enumerate((2.5, 3.0)):
        c.key(t, "io", head=(-3, -6, 8), at=(0, 0, 0)).key(t + 0.14, "out", head=(9, -6, 11), at=(0, -0.010, 0))
    c.key(3.45, "io", head=(0, 0, 0), chest=(0, 0, 0), hips=(0, 0, 0), arm_l="rest", fingers_l=0, at=(0, 0, 0)).key(4.0)
    spin(c, (0, 0), (0.5, 0.8), (1.5, 4.0), (3.0, 6.0), (4.0, 6.5))
    c.keys.sort(key=lambda k: k[0])
    c.fx(shapes.record(NIGHT, CORAL, SEA), (0.05, (0, FLOOR, 0), 0.26), (0.5, (0, FLOOR, 0), 0.62, (0, 290, 0), "out"), (1.5, (0, FLOOR, 0), 0.70, (0, 1440, 0), "lin"), (2.6, (0, FLOOR, 0), 0.70, (0, 1900, 0), "lin"), (2.95, (0, FLOOR, 0), 0.26, (0, 2000, 0), "io"), fade=[(0.05, 1), (2.7, 1), (2.95, 0)])
    pw.pillar(c, 0.45, 1.62, (0, FLOOR, 0), SEA, 0.24, 2.4, 0.6, 0.6, -1)
    c.fx(fx.swirl(CORAL, 1.8, 1.0, 0.34, 0.50, 2), (0.25, (0, FLOOR, 0), (1, 0.5, 1)), (1.45, (0, FLOOR, 0), (1.05, 1.15, 1.05), (0, 420, 0), "io"), (1.75, (0, FLOOR + 0.1, 0), (1.5, 1.2, 1.5), (0, 470, 0)), draw=[(0.25, -0.1, 0), (0.95, -0.1, 1.1), (1.4, 0.2, 1.1), (1.75, 1.1, 1.1)])
    c.fx(shapes.notes(CORAL, GOLD, 12, 1), (0.35, (0, FLOOR, 0), (0.42, 0.3, 0.42)), (1.5, (0, FLOOR + 0.05, 0), (0.55, 1.15, 0.55), (0, 420, 0), "io"), (2.1, (0, FLOOR + 0.1, 0), (1.25, 1.3, 1.25), (0, 520, 0)), fade=[(0.35, 0), (0.7, 1), (1.6, 1), (2.1, 0)])
    pw.impact(c, 1.50, (0, FLOOR + 0.05, 0.10), CORAL, 0.38, 1.1, 30, 2)
    for k, col in enumerate((CORAL, SEA)):
        pw.shock(c, 1.50 + 0.14 * k, (0, FLOOR, 0), col, 1.35 - 0.2 * k, 0.65)
    pw.dust(c, 1.51, (0, FLOOR, 0), lin(200, 190, 215), 0.7, 0.9, 4, 9, 0.3)
    for i, t in enumerate((2.5, 3.0)):
        beat(c, t + 0.02, COLOURS[i], 0.75)
        c.fx(shapes.note(COLOURS[i + 1], ("pair", "quaver")[i]), (t, (0.26, 0.86, 0.05), 0.02), (t + 0.18, (0.36, 0.96, 0.08), 0.17, (0, 0, -14), "over"), (t + 0.85, (0.44, 1.18, 0.05), 0.13, (0, 40, 16), "io"), fade=[(t, 1), (t + 0.45, 1), (t + 0.85, 0)])
    c.dark((0, 0.8), (1.45, 0.75), (2.2, 0.4), (3.2, 0))
    return c.hit(1.51, 0.9, "land").hit(2.5, 0.2, "beat").hit(3.0, 0.2, "beat")


def combo():
    """Do, mi, sol: a flick, a turn with the player, a jump with both hands. Each blow throws its note."""
    c = Clip("combo", ("Combo: do, mi, sol", "Combo : do, mi, sol"), "attack", 2.7, active=[(0.25, 0.42), (0.75, 0.92), (1.50, 1.68)])
    c.foe(0, 0.72)
    c.key(0.15, "io", at=(0, -0.025, -0.02), hips=(4, 14, 0), chest=(4, 28, 0), head=(0, -34, 0), arm_l=(70, 120, 60, 40), fingers_l=FIST, foot_r=(-0.02, 0, 0.04, 0), foot_l=(0.02, 0, -0.04, 0))
    c.key(0.25, "snap", hips=(6, -16, 0), chest=(6, -30, 0), head=(0, 36, 0), arm_l=(92, -4, 92, -8), fingers_l=OPEN, at=(0, -0.03, 0.05), squash=0.03).key(0.36, "lin")
    c.key(0.56, "io", turn=-150, at=(0, -0.05, 0), hips=(6, 0, 0), chest=(8, 20, 0), head=(0, 10, 0), arm_r=(75, 60, 85, 50), arm_l=(60, 90, 75, 60), squash=-0.05, fingers_l=0.4)
    c.key(0.76, "snap", turn=-360, at=(0, -0.02, 0.04), hips=(4, 14, 0), chest=(2, 30, 0), head=(-4, -34, 0), arm_r=(98, 12, 104, 4), arm_l=(60, 120, 60, 100), squash=0.04, foot_r=(-0.01, 0, 0.09, 0)).key(0.90, "lin")
    c.key(1.14, "io", at=(0, -0.075, -0.02), hips=(16, 0, 0), chest=(16, 0, 0), head=(-10, 0, 0), arm_r=(40, 130, 70, 100), arm_l=(40, 130, 70, 100), squash=-0.10, foot_r=(-0.02, 0, 0, 0), fingers_l=FIST)
    c.key(1.36, "out", at=(0, 0.24, 0), tuck=1, hips=(-10, 0, 0), chest=(-18, 0, 0), arm_r=(130, 70, 150, 40), arm_l=(130, 70, 150, 40), squash=0.09, foot_r=(0, 0.03, -0.06, 35), foot_l=(0, 0.06, -0.04, 30))
    c.key(1.50, "in", at=(0, 0.10, 0.06), hips=(12, 0, 0), chest=(18, 0, 0), head=(-8, 0, 0), arm_r=(94, 14, 96, 6), arm_l=(94, 14, 96, 6), fingers_l=OPEN).key(1.60, "lin", at=(0, 0.08, 0.05))
    c.key(1.74, "in", at=(0, -0.05, 0.02), tuck=0, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), squash=-0.08).key(2.25, "io", turn=-360, **STAND).key(2.7)
    c.wake(CORAL, 0.15, 0.32, *TIPS).wake(SEA, 0.56, 0.84, "player", (-0.29, 0.47, 0.10), (-0.30, 0.60, 0.10)).wake(GOLD, 1.38, 1.56, *TIPS).wake(GOLD, 1.38, 1.56, "player", (-0.29, 0.47, 0.10), (-0.30, 0.60, 0.10))
    fly(c, 0.25, 0.38, (0.06, 0.52, 0.30), (0.02, 0.62, 0.74), CORAL, "crotchet", 0.22)
    fly(c, 0.77, 0.90, (-0.05, 0.56, 0.32), (0.0, 0.66, 0.74), SEA, "quaver", 0.26)
    fly(c, 1.50, 1.62, (0.0, 0.62, 0.34), (0.0, 0.62, 0.78), GOLD, "pair", 0.38, 0.9)
    pw.impact(c, 0.38, (0.02, 0.62, 0.74), CORAL, 0.26, 0.28, 16, 2)
    pw.impact(c, 0.90, (0.0, 0.66, 0.74), SEA, 0.32, 0.35, 20, 4)
    pw.impact(c, 1.62, (0.0, 0.62, 0.78), GOLD, 0.48, 1.3, 34, 5)
    sound(c, 0.38, (0.02, 0.62, 0.74), CORAL, 0.30, n=2)
    sound(c, 0.90, (0.0, 0.66, 0.74), SEA, 0.38, n=2)
    sound(c, 1.50, (0.0, 0.60, 0.40), GOLD, 0.72, n=3)
    c.fx(shapes.notes(CORAL, SEA, 9, 5), (1.62, (0, 0.45, 0.78), (0.05, 0.1, 0.05)), (1.95, (0, 0.35, 0.80), (0.42, 0.55, 0.30), (0, 50, 0)), (2.35, (0, 0.25, 0.80), (0.50, 0.55, 0.36), (0, 70, 0), "lin"), fade=[(1.62, 1), (1.95, 1), (2.35, 0)])
    c.dark((0, 0), (0.25, 0.3), (1.3, 0.4), (1.55, 0.6), (2.2, 0))
    return c.hit(0.38, 0.4).hit(0.90, 0.5).hit(1.62, 0.9)


def staff():
    """She conducts once, twice, then throws the staff: five lines run at the rival and their notes go off one by one."""
    c = Clip("power_1", ("The staff: a melody that hits", "La portée : une mélodie qui frappe"), "power", 3.4, active=[(1.05, 2.15)])
    c.foe(0, 1.02)
    c.key(0.28, "io", at=(0, -0.02, 0), chest=(-4, 14, 0), hips=(0, 6, 0), head=(-4, -10, 0), arm_l=(128, 75, 150, 40), fingers_l=POINT)
    c.key(0.50, "io", arm_l=(80, 10, 96, -20), chest=(4, -12, 0), head=(4, 6, 0), fingers_l=POINT).key(0.74, "io", arm_l=(120, 95, 140, 90), chest=(-4, 22, 0), hips=(-4, 10, 0), head=(-2, -20, 0), at=(0, -0.03, -0.03))
    c.key(0.90, "io", arm_l=(140, 100, 160, 120), chest=(-10, 30, 0), squash=-0.04, foot_l=(0.02, 0, -0.05, 0), foot_r=(-0.02, 0, 0.03, 0), fingers_l=FIST)
    c.key(1.05, "snap", arm_l=(94, 2, 94, -2), chest=(10, -22, 0), hips=(8, -12, 0), head=(-2, 26, 0), at=(0, -0.045, 0.06), foot_r=(-0.02, 0, 0.09, 0), squash=0.03, fingers_l=OPEN)
    for k in range(5):
        t = 1.25 + 0.2 * k
        c.key(t, "io", arm_l=(94 + (5 if k % 2 else -4), 2, 95 + (8 if k % 2 else -5), -2), fingers_l=(0.5, -0.2, 0.4, -0.2, 0) if k % 2 else (-0.2, 0.5, -0.2, 0.4, 0), head=(3 if k % 2 else -4, 26, 0))
    c.key(2.35, "io", arm_l=(100, 40, 130, 20), fingers_l=FIST, chest=(0, -8, 0), head=(0, 6, 0)).key(2.95, "io", **STAND).key(3.4)
    c.wake(SEA, 0.10, 0.98, *TIPS, keep=0.40)
    c.fx(shapes.clef(CORAL), (0.30, (0.30, 0.70, 0.26), 0.30), (0.62, (0.30, 0.68, 0.26), 0.36, (0, 10, 0)), (0.98, (0.16, 0.52, 0.30), 0.30, (0, 0, 0), "io"), (1.12, (0.05, 0.45, 0.46), 0.05, (0, 0, 0), "in"), draw=[(0.30, -0.1, 0), (0.75, -0.1, 1.1)], fade=[(0.30, 1), (1.05, 1), (1.12, 0)])
    at, long = (0.02, 0.56, 0.26), 0.92
    c.fx(shapes.staff(SEA, CORAL, 1.2, 1), (1.05, at, (1.5, 1.5, long)), (1.55, at, (1.6, 1.6, long), (0, 0, 7), "io"), (2.10, at, (1.6, 1.6, long), (0, 0, -7), "io"), (2.45, at, (2.0, 2.0, 1.1 * long), (0, 0, 0)), draw=[(1.05, -0.1, 0), (1.27, -0.1, 1.1), (2.05, 0.1, 1.1), (2.40, 1.1, 1.1)], fade=[(1.05, 1), (2.2, 1), (2.45, 0)])
    pw.impact(c, 1.05, (0.02, 0.56, 0.30), SEA, 0.26, 0.6, 14, 2)
    sound(c, 1.06, (0.02, 0.56, 0.42), SEA, 0.42, n=2)
    for k, (x, y) in enumerate(((-0.05, 0.70), (0.08, 0.50), (-0.02, 0.86), (0.05, 0.62))):
        t = 1.28 + 0.27 * k
        col = COLOURS[k]
        pw.impact(c, t, (x, y, 1.04), col, 0.26 + 0.06 * (k == 3), 0.55, 18, 6 + k)
        sound(c, t, (x, y, 1.02), col, 0.30 + 0.12 * (k == 3), n=2)
        c.fx(shapes.note(col, ("quaver", "crotchet", "pair", "pair")[k]), (t, (x, y, 1.04), 0.04), (t + 0.22, (1.6 * x, y + 0.12, 1.10), 0.22, (0, 120, 10)), (t + 0.65, (2.6 * x, y + 0.30, 1.14), 0.10, (0, 260, -10), "lin"), fade=[(t, 1), (t + 0.3, 1), (t + 0.65, 0)])
        c.hit(t, 0.35 if k < 3 else 0.8)
    c.light(SEA, (1.0, (0.25, 0.75, 0.75), 0), (1.2, (0.25, 0.75, 0.75), 0.7), (2.1, (0.25, 0.75, 0.75), 0.6), (2.5, (0.25, 0.75, 0.75), 0))
    c.dark((0, 0), (0.4, 0.4), (1.05, 0.65), (2.2, 0.55), (2.9, 0))
    return c


def bass():
    """She turns the volume up with her thumb: columns of bass come out of the floor in an arc and take every blow."""
    c = Clip("power_2", ("Wall of bass: the shield that pulses", "Mur de basses : le bouclier qui pulse"), "power", 3.4, active=[(0.60, 2.55)])
    c.foe(0, 1.12)
    c.key(0.30, "io", at=(0, 0.01, -0.01), hips=(-4, 0, 0), chest=(-8, -8, 0), head=(4, 10, 0), arm_r=(78, 30, 120, 10), arm_l=(40, 110, 70, 100), fingers_l=FIST, fingers_r=0.9, squash=0.03)
    c.key(0.44, "io", fingers_r=-0.1).key(0.52, "io", fingers_r=0.9, foot_l=(0.01, 0.06, 0.03, -10))
    c.key(0.60, "in", at=(0, -0.05, 0.01), hips=(10, 0, 0), chest=(8, 6, 0), head=(-8, -4, 0), arm_l=(88, 12, 110, 6), fingers_l=OPEN, foot_l=(0.03, 0, 0.05, 0), foot_r=(-0.03, 0, -0.04, 0), squash=-0.07)
    for k in range(7):
        t = 0.75 + 0.25 * k
        c.key(t, "io", at=(0, -0.045 + (0.010 if k % 2 else -0.004), 0.01), head=(-3 if k % 2 else -9, -4, 0), squash=0.012 if k % 2 else -0.012, arm_l=(88 + 4 * (k % 2), 12, 112, 6))
    c.key(2.95, "over", fingers_r=0, **STAND).key(3.4)
    n = 11
    r = np.random.default_rng(3)
    for k in range(n):
        a = np.radians(np.linspace(-78, 78, n)[k])
        at, col = (0.56 * np.sin(a), FLOOR, 0.60 * np.cos(a)), SEA
        tall = 0.62 * (1 - 0.35 * abs(k - 5) / 5)
        c.fx(shapes.bar(col, VIOLET, 10), (0.58, at, (0.72, 1.0, 0.8), (0, np.degrees(a), 0)), (2.85, at, (0.72, 1.0, 0.8), (0, np.degrees(a), 0)),
             draw=[(0.58, -1, 0), (0.70 + 0.02 * abs(k - 5), -1, tall)] + [(0.80 + 0.125 * j, -1, tall * ((1.05 if j % 4 == 0 else 0.45 if j % 2 else 0.75) + r.uniform(-0.12, 0.12))) for j in range(1, 15)] + [(2.85, -1, 0)], fade=[(0.58, 1), (2.7, 1), (2.85, 0)])
    c.fx(fx.dome(SEA), (0.60, (0, FLOOR, 0), 0.2), (0.90, (0, FLOOR, 0), (0.72, 1.16, 0.76), None, "over"), (2.45, (0, FLOOR, 0), (0.70, 1.14, 0.74), (0, 60, 0), "io"), (2.80, (0, FLOOR, 0), (0.95, 1.2, 0.95), (0, 70, 0)), fade=[(0.60, 0), (0.9, 0.6), (2.4, 0.5), (2.8, 0)])
    for k in range(4):
        beat(c, 0.60 + 0.5 * k, (CORAL, SEA)[k % 2], 1.15 if k == 0 else 0.85)
    pw.impact(c, 0.60, (0, FLOOR + 0.05, 0.25), CORAL, 0.30, 0.8, 22, 3)
    c.fx(shapes.notes(GOLD, CORAL, 9, 8), (0.8, (0, FLOOR, 0), (0.6, 0.6, 0.6)), (2.8, (0, FLOOR + 0.45, 0), (0.7, 1.0, 0.7), (0, 160, 0), "lin"), fade=[(0.8, 0), (1.2, 0.9), (2.3, 0.9), (2.8, 0)])
    for k, (x, y) in enumerate(((-0.10, 0.66), (0.12, 0.52), (0.0, 0.78))):
        t = 1.35 + 0.375 * k
        pw.impact(c, t, (x, y, 0.70), GOLD, 0.20, 0.35, 14, 9 + k)
        sound(c, t, (x, y, 0.70), GOLD, 0.30, n=2, long=0.35)
        c.hit(t, 0.25, "block")
    c.light(SEA, (0.6, (0, 0.55, 0.95), 0), (0.9, (0, 0.55, 0.95), 0.55), (2.4, (0, 0.55, 0.95), 0.5), (2.8, (0, 0.55, 0.95), 0))
    c.dark((0, 0), (0.5, 0.5), (2.4, 0.5), (3.0, 0))
    return c.hit(0.60, 0.5, "beat")


def drop():
    """The drop: silence, a clef as tall as a house, the rise, then everything falls on the beat, four times."""
    c = Clip("ultimate", ("The drop", "Le drop"), "ultimate", 6.4, startup=1.95, active=[(1.95, 4.6)])
    c.foe(0, 0.95)
    c.key(0.30, "io", at=(0, -0.02, 0), chest=(6, -8, 0), head=(12, 8, 0), arm_r=(76, 10, 118, -20), arm_l=(96, 30, 158, -32), fingers_l=POINT, fingers_r=0)            # a finger on the lips
    c.key(0.55, "io", fingers_r=1.0).key(0.75, "io", fingers_r=0, head=(6, 0, 0))
    c.key(1.05, "io", at=(0, -0.03, 0), arm_l=(110, 80, 130, 60), arm_r=(110, 80, 130, 60), chest=(-8, 0, 0), head=(-10, 0, 0), fingers_l=0.6).key(1.45, "io", at=(0, -0.09, 0), arm_l=(50, 70, 60, 40), arm_r=(50, 70, 60, 40), hips=(18, 0, 0), chest=(16, 0, 0), head=(-4, 0, 0), squash=-0.12, fingers_l=FIST)
    c.key(1.75, "out", at=(0, 0.62, 0), tuck=1, turn=360, hips=(-6, 0, 0), chest=(-14, 0, 0), head=(-10, 0, 0), arm_l=(165, 40, 175, 20), arm_r=(150, 60, 165, 30), squash=0.10, foot_r=(0, 0.02, -0.06, 35), foot_l=(0, 0.07, -0.02, 20))
    c.key(1.98, "in", at=(0, 0.0, 0), hips=(22, 0, 0), chest=(20, 0, 0), head=(0, 0, 0), arm_l=(70, 10, 66, 0), arm_r=(84, 60, 110, 30), squash=0.10).key(2.04, "snap", at=(0, -0.085, 0.02), tuck=0, squash=-0.18, foot_r=(-0.04, 0, -0.03, 0), foot_l=(0.04, 0, 0.05, 0), fingers_l=OPEN).key(2.25, "out", squash=0.02)
    up = (dict(arm_l=(158, 70, 170, 50), arm_r=(60, 80, 100, 40)), dict(arm_l=(60, 95, 95, 60), arm_r=(150, 70, 165, 50)))
    for k in range(5):                                                                  # she dances on the beat: one arm up, the other low, the hips the other way
        t, s = 2.5 + 0.5 * k, 1 if k % 2 else -1
        c.key(t - 0.12, "io", at=(0.01 * s, 0.045, 0), squash=0.03, tuck=0, hips=(0, 0, 0), chest=(-4, 0, 0))
        c.key(t + 0.04, "in", at=(0.030 * s, -0.045, 0), squash=-0.06, hips=(4, -10 * s, -7 * s), chest=(-4, 14 * s, 9 * s), head=(8, 0, -8 * s), foot_l=(0.03, 0.04 * (s > 0), 0, 0), foot_r=(-0.03, 0.04 * (s < 0), 0, 0), fingers_l=OPEN if s < 0 else FIST, **up[k % 2])
    c.key(5.05, "over", at=(0, 0, 0), hips=(-3, 0, 0), chest=(-8, 0, 0), head=(-8, 0, 0), arm_l=(160, 60, 172, 40), arm_r="rest", squash=0, foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0), fingers_l=(-0.15, 0.05, 1, 1, 0.9))
    c.key(5.5, "io", chest=(-6, 0, 0)).key(6.0, "io", turn=360, **STAND).key(6.4)
    pw.freeze(c, 0.55, (0, 0.92, -0.50), CREAM, 0.8)
    c.fx(shapes.clef(CORAL), (0.62, (0.0, 0.02, -0.55), 1.62), (1.6, (0.0, 0.04, -0.55), 1.68, (0, 8, 0), "io"), (1.98, (0, 0.30, -0.50), 1.80, (0, 0, 0), "io"), (2.20, (0, 0.30, -0.50), 2.30), draw=[(0.62, -0.1, 0), (1.45, -0.1, 1.1)], fade=[(0.62, 1), (1.98, 1), (2.20, 0)])
    c.light(CORAL, (0.7, (0, 1.2, -0.9), 0), (1.4, (0, 1.2, 0.9), 0.7), (1.95, (0, 1.2, 0.9), 0.9), (2.1, (0, 1.2, 0.9), 0))
    for k, t in enumerate((1.0, 1.25, 1.5, 1.625, 1.75, 1.875)):                          # the rise: faster and faster
        pw.shock(c, t, (0, FLOOR, 0), SEA, 0.5 + 0.08 * k, 0.24)
    pw.rise(c, 0.9, 2.0, (0, FLOOR, 0), SEA, 0.55, 1.6, 8, 30)
    pw.impact(c, 1.98, (0, FLOOR + 0.06, 0.18), CREAM, 0.62, 1.6, 44, 4)
    for k, col in enumerate((CORAL, SEA, GOLD)):
        pw.shock(c, 1.98 + 0.13 * k, (0, FLOOR, 0), col, 2.1 - 0.2 * k, 0.8)
    pw.dust(c, 1.99, (0, FLOOR, 0), lin(190, 180, 215), 1.2, 1.3, 6, 12, 0.3)
    c.fx(shapes.record(NIGHT, CORAL, SEA), (1.98, (0, FLOOR, 0), 0.2), (2.25, (0, FLOOR, 0), 1.28, (0, 120, 0)), (4.75, (0, FLOOR, 0), 1.28, (0, 1500, 0), "lin"), (5.2, (0, FLOOR, 0), 0.26, (0, 1620, 0), "io"), fade=[(1.98, 1), (4.9, 1), (5.2, 0)])
    n = 24
    r = np.random.default_rng(5)
    for k in range(n):
        a = 2 * np.pi * (k + 0.5) / n
        if np.cos(a) > -0.3:                                                            # nothing stands between her and the public, nor her rival
            continue
        at = (1.12 * np.sin(a), FLOOR, 1.12 * np.cos(a))
        t = 2.0 + 0.02 * (k % 8)
        c.fx(shapes.bar(VIOLET if k % 2 else SEA, CORAL if k % 2 else GOLD, 10), (t, at, (0.95, 1.15, 0.9), (0, np.degrees(a), 0)), (4.9, at, (0.95, 1.15, 0.9), (0, np.degrees(a), 0)),
             draw=[(t, -1, 0)] + [(max(t + 0.02, 2.125 + 0.125 * j), -1, (0.95 if j % 4 == 3 else 0.30 if j % 2 == 0 else 0.55) + r.uniform(-0.14, 0.14)) for j in range(21)] + [(4.9, -1, 0)], fade=[(t, 1), (4.8, 1), (4.9, 0)])
    for k, y in enumerate((0.42, 0.86)):
        c.fx(shapes.staff((SEA, GOLD)[k], (CORAL, VIOLET)[k], 1.4, 3 + k), (2.05, (0, y, 0), 0.1, (0, 180 * k, 0)), (2.5, (0, y, 0), (1.3, 1.3, 1.02), (0, 200 + 180 * k, 0)), (4.6, (0, y + 0.1, 0), (1.3, 1.3, 1.06), (0, 200 + 180 * k + (420 if k else -420), 0), "lin"), (4.95, (0, y + 0.25, 0), (1.5, 1.5, 1.3), (0, 230 + 180 * k + (470 if k else -470), 0)),
             draw=[(2.05, -0.1, 0), (2.5, -0.1, 1.1), (4.6, 0, 1.1), (4.95, 1.1, 1.1)], fade=[(2.05, 1), (4.6, 1), (4.95, 0)])
    for k in range(3):
        t = 2.15 + 0.8 * k
        c.fx(shapes.notes(COLOURS[k], COLOURS[(k + 1) % 4], 13, 10 + k), (t, (0, 1.35, 0), (1.05, 0.9, 1.05)), (t + 1.5, (0, -0.05, 0), (1.12, 0.9, 1.12), (0, 90, 0), "lin"), fade=[(t, 0), (t + 0.2, 1), (t + 1.15, 1), (t + 1.5, 0)])
    for k in range(5):
        t = 2.5 + 0.5 * k
        beat(c, t + 0.02, COLOURS[k % 4], 1.7)
        pw.impact(c, t + 0.02, ((0.12, -0.10, 0.06, -0.05, 0)[k], (0.55, 0.75, 0.6, 0.8, 0.65)[k], 0.98), COLOURS[k % 4], 0.34 if k < 4 else 0.55, 0.55, 22, k)
        c.hit(t + 0.02, 0.45 if k < 4 else 1.0, "impact")
    c.view((0.7, 1), (1.4, 1.35), (4.8, 1.35), (5.5, 1))
    c.light(GOLD, (2.1, (0, 0.95, 1.05), 0), (2.5, (0, 0.95, 1.05), 0.8), (4.6, (0, 0.95, 1.05), 0.8), (5.1, (0, 0.95, 1.05), 0))
    c.dark((0.2, 0), (0.5, 0.92), (1.95, 0.92), (2.1, 0.45), (4.6, 0.5), (5.5, 0))
    return c.hit(0.55, 0.3, "freeze").hit(1.98, 0.85, "slam")


def victory():
    """Two steps to the left, two to the right, a turn, two fingers up."""
    c = Clip("victory", ("Victory: encore!", "Victoire : encore !"), "victory", 3.6)
    for k in range(4):
        t, s = 0.25 + 0.5 * k, (1, 1, -1, -1)[k]
        c.key(t - 0.02 if k else 0.12, "io", at=(0.02 * s, 0.035, 0), squash=0.03)
        c.key(t + 0.12, "in", slide=((0.07, 0.13, 0.06, 0)[k], 0), at=(0.02 * s, -0.035, 0), squash=-0.05, hips=(0, 8 * s, 6 * s), chest=(-2, -10 * s, -8 * s), head=(8, 0, 8 * s), arm_l=(70 + 50 * (k % 2), 80, 150, 50), arm_r=(60, 70, 110, 30), fingers_l=(FIST, OPEN)[k % 2], foot_l=(0.02, 0, 0, 0), foot_r=(-0.02, 0, 0, 0))
    c.key(2.02, "io", at=(0, -0.05, 0), slide=(0, 0), turn=0, arm_l=(50, 100, 60, 90), squash=-0.06, hips=(6, 0, 0), chest=(6, 0, 0), head=(0, 0, 0), fingers_l=FIST)
    c.key(2.30, "out", at=(0, 0.20, 0), tuck=1, turn=250, squash=0.07, foot_r=(0, 0.04, -0.04, 30), foot_l=(0, 0, 0, 20)).key(2.48, "in", at=(0, 0, 0), turn=360).key(2.54, "snap", at=(0, -0.045, 0), tuck=0, squash=-0.10, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0))
    c.key(2.78, "over", at=(0, 0, 0), squash=0, hips=(0, 0, -4), chest=(-4, 0, 6), head=(-2, 0, 9), arm_l=(120, 60, 162, 20), arm_r="rest", fingers_l=(-0.2, -0.2, 1, 1, 0.9))
    c.key(3.15, "io").key(3.6, "io", turn=360, **STAND)
    for k in range(4):
        t = 0.36 + 0.5 * k
        beat(c, t, COLOURS[k], 0.8)
        s = (1, 1, -1, -1)[k]
        c.fx(shapes.note(COLOURS[k], ("quaver", "pair", "crotchet", "pair")[k]), (t, (0.20 * s, 0.75, 0.10), 0.02), (t + 0.2, (0.36 * s, 0.92, 0.12), 0.20, (0, 0, -12 * s), "over"), (t + 1.1, (0.48 * s, 1.28, 0.10), 0.14, (0, 60, 14 * s), "io"), fade=[(t, 1), (t + 0.6, 1), (t + 1.1, 0)])
        c.hit(t, 0.2, "beat")
    pw.shock(c, 2.52, (0, FLOOR, 0), CORAL, 1.1)
    pw.impact(c, 2.80, (0, 0, 0), GOLD, 0.24, 0.5, 18, 4, PALM)
    c.fx(shapes.notes(CORAL, SEA, 14, 21), (2.52, (0, 0.45, 0), 0.1), (2.95, (0, 0.40, 0), (0.70, 0.75, 0.55), (0, 60, 0)), (3.5, (0, 0.20, 0), (0.82, 0.8, 0.62), (0, 90, 0), "lin"), fade=[(2.52, 1), (3.0, 1), (3.5, 0)])
    c.light(GOLD, (0.3, (0, 1.0, 0.85), 0), (0.6, (0, 1.0, 0.85), 0.45), (3.0, (0, 1.0, 0.85), 0.5), (3.5, (0, 1.0, 0.85), 0))
    c.dark((0, 0), (0.4, 0.35), (3.0, 0.35), (3.5, 0))
    return c.hit(2.52, 0.4, "land")


def sign(c, t):
    pw.shock(c, t, (0, FLOOR, 0), SEA, 1.2)
    for k in range(3):
        s = (-1, 1, -1)[k]
        c.fx(shapes.note(COLOURS[k], ("pair", "quaver", "crotchet")[k]), (t + 0.06 * k, (0.15 * s, 0.70, 0.05), 0.02), (t + 0.3 + 0.06 * k, ((0.44, 0.40, 0.56)[k] * s, (0.98, 0.86, 0.62)[k], 0.06), 0.20, (0, 0, -10 * s), "over"), (t + 1.2, ((0.50, 0.46, 0.62)[k] * s, (1.22, 1.10, 0.82)[k], 0.04), 0.13, (0, 40, 12 * s), "io"),
             fade=[(t + 0.06 * k, 1), (t + 0.7, 1), (t + 1.2, 0)])


HOLD = (60, 50, 118, 10)                                                                # the player stays in front of her
LOOK = dict(colours=(CORAL, SEA), floor=FLOOR, dust=lin(200, 190, 215), sign=sign, run=dict(arm_r=HOLD), fly=dict(arm_r=HOLD), walk=dict(arm_r="rest"),
            pose=dict(hips=(0, 0, -4), chest=(-3, 0, 6), head=(-2, 0, 9), arm_l=(120, 60, 162, 20), fingers_l=(-0.2, -0.2, 1, 1, 0.9)))
MORE = common.entrances(LOOK, ("Entrance: late for the show", "Entrée : en retard au concert"), ("Entrance: stage jump", "Entrée : saut sur scène"), ("Entrance: through the speaker", "Entrée : à travers l'enceinte"))


def clips():
    return [idle(), entrance(), *MORE, combo(), staff(), bass(), drop(), common.hit(), common.down(), victory()]


# ---- the duel: everything on the beat, a hundred and twenty a minute (steps of capoeira and of breaking: the body gives way, the leg answers) ----
NEAR_HER = (60, 40, 122, 0)                                                              # the player held close while she turns


def half_moon():
    """She steps off the line, a hand to the floor, and the heel comes round behind her like a needle on its record."""
    c = own("ownb", ("Half-moon", "Demi-lune"), dict(length=48, under=[3, 20], strikes=[dict(at=[18, 22], height="mid", damage=88, stun=31, guard=17, push=54, reach=1060, cost=130, juggle=2, power=700, mark="spin")], slides=[[2, 8, -16], [10, 18, 22]], into="special"))
    k(c, 7, "io", at=(0, -0.09, -0.04), turn=-64, hips=(20, -20, 0), chest=(26, -26, 0), head=(-18, 78, 0), arm_l=(60, 60, 70, 40), arm_r=NEAR_HER, foot_l=(0.02, 0, 0.05, 0), squash=-0.05)
    k(c, 13, "io", at=(0, -0.05, 0.0), turn=-128, hips=(56, -10, 0), chest=(38, -10, 0), head=(-34, 40, 0), arm_l=(96, 20, 92, 10), foot_r=(0.0, 0.10, -0.10, 40))
    k(c, 18, "snap", at=(0, -0.01, -0.03), turn=-190, slide=(0, 0.10), hips=(72, 0, 0), chest=(34, 0, 0), head=(-40, 0, 0), arm_l=(104, 14, 100, 6), foot_r=(0.0, 0.47, -0.30, 80), squash=0.05)
    k(c, 23, "lin", turn=-236, foot_r=(-0.02, 0.44, -0.28, 74)), k(c, 34, "io", at=(0, -0.09, 0.0), turn=-338, slide=(0, 0.04), hips=(24, -10, 0), chest=(20, 4, 0), head=(-18, 10, 0), arm_l=(60, 40, 100, 10), foot_r=(-0.02, 0.02, -0.06, 0), squash=-0.04)
    return k(c, 48, "io", READY, turn=-360, arm_r="rest").wake(CORAL, 8 / T, 26 / T, "foot_r", 0.1, 2.6, late=0.20, keep=0.20)


def two_step():
    """One kick on the beat, a cross step, the other one a little after it."""
    c = own("own", ("Two-step", "Deux temps"), dict(style="dance", length=50, strikes=[dict(at=[10, 12], height="mid", damage=36, stun=26, guard=14, push=8, reach=900, cost=60, power=300, mark="belly"), dict(at=[25, 28], height="mid", damage=52, stun=26, guard=14, push=30, reach=960, cost=80, power=500, mark="head")], slides=[[2, 10, 16], [16, 25, 18]], into="special"))
    k(c, 5, "io", at=(0, -0.05, -0.02), hips=(-6, 14, 0), chest=(6, 10, 0), head=(-4, -20, 0), foot_l=(0.01, 0.14, 0.04, 10), arm_l=(60, 90, 96, 60), arm_r=NEAR_HER, squash=-0.03)
    k(c, 10, "snap", at=(0, -0.01, 0.02), slide=(0, 0.08), hips=(-24, -20, 0), chest=(-4, -4, 0), head=(16, 18, 0), foot_l=(0.02, 0.20, 0.32, -60), arm_l=(64, 130, 78, 110), squash=0.03), k(c, 13, "lin")
    k(c, 19, "io", at=(0, -0.08, 0.05), slide=(0, 0.10), turn=-10, hips=(10, -34, 0), chest=(10, -24, 0), head=(-10, 50, 0), foot_l=(-0.05, 0, 0.14, 0), foot_r=(0.0, 0.03, -0.06, 30), arm_l=(60, 20, 116, -20), squash=-0.06)
    k(c, 25, "snap", at=(0, 0.01, 0.04), slide=(0, 0.15), turn=0, hips=(-30, 34, 0), chest=(-10, 16, 0), head=(22, -36, 0), foot_r=(0.02, 0.28, 0.32, -66), foot_l=(0, 0, 0.03, 18), arm_l=(66, 120, 80, 100), squash=0.05), k(c, 30, "lin")
    return k(c, 50, "io", READY, arm_r="rest").wake(CORAL, 6 / T, 13 / T, "foot_l", 0.1, 2.4, late=0.14, keep=0.13).wake(CORAL, 20 / T, 29 / T, "foot_r", 0.1, 2.4, late=0.16, keep=0.15)


def offbeat():
    """A start that is not one: the knee comes up, comes down, and on the beat nobody waited for the whole leg goes round."""
    c = own("ownf", ("Offbeat", "Contretemps"), dict(length=46, strikes=[dict(at=[21, 24], height="high", damage=92, stun=30, guard=18, push=34, reach=1060, cost=140, juggle=2, power=700, mark="spin")], slides=[[2, 7, 18], [13, 21, 30]], into="special"))
    k(c, 5, "out", at=(0, -0.02, 0.0), hips=(-10, 18, 0), chest=(4, 8, 0), head=(4, -20, 0), foot_r=(0.0, 0.18, 0.06, 20), arm_l=(70, 60, 110, 20), arm_r=NEAR_HER, squash=0.03)
    k(c, 11, "io", at=(0, -0.09, -0.01), hips=(10, -30, 0), chest=(10, -22, 0), head=(-10, 46, 0), foot_r=(-0.02, 0, -0.10, 16), arm_l=(54, 0, 120, -30), squash=-0.07), k(c, 14, "lin")
    k(c, 21, "snap", at=(0, 0.02, 0.02), slide=(0, 0.13), turn=62, hips=(-6, 24, 34), chest=(0, 10, 18), head=(4, -70, -24), foot_r=(-0.30, 0.42, 0.06, -10), foot_l=(0.0, 0, 0, 26), arm_l=(80, 110, 80, 100), squash=0.06), k(c, 26, "out", turn=96)
    k(c, 35, "io", at=(0, -0.07, 0), turn=30, slide=(0, 0.05), hips=(8, -10, 0), chest=(10, 0, 0), head=(-8, 0, 0), foot_r=(-0.01, 0.02, -0.04, 0), foot_l=(0.01, 0, 0.07, 0), arm_l=(56, 40, 110, 0), squash=-0.03)
    return k(c, 46, "io", READY, turn=0, arm_r="rest").wake(CORAL, 14 / T, 26 / T, "foot_r", 0.1, 2.6, late=0.18, keep=0.18)


def floor_step():
    """Down on one hand, the legs pass one after the other under it, as on a cardboard in the street."""
    c = own("ownd", ("Floor step", "Pas au sol"), dict(length=46, under=[3, 32], strikes=[dict(at=[10, 12], height="low", damage=28, stun=24, guard=10, push=6, reach=880, tall=120, cost=40, power=250, mark="legs"), dict(at=[25, 28], height="low", damage=34, guard=11, push=12, lift=26, reach=960, tall=160, cost=50, juggle=2, power=400, mark="legs")], slides=[[12, 24, 14]]))
    k(c, 5, "io", at=(0, -0.15, -0.03), turn=-30, hips=(16, -10, 0), chest=(16, -14, 0), head=(-18, 46, 0), arm_l=(80, 40, 80, 20), arm_r=NEAR_HER, foot_r=(-0.03, 0, 0.0, 0), squash=-0.06)
    k(c, 10, "in", turn=88, slide=(0, 0.09), at=(0, -0.14, 0), hips=(16, 0, 10), chest=(16, 6, 0), head=(-18, -50, 0), arm_l=(70, 110, 60, 110), foot_r=(-0.27, 0.02, 0.03, -8)), k(c, 13, "lin", turn=130)
    k(c, 19, "lin", turn=236, at=(0, -0.10, 0.02), hips=(56, 0, 0), chest=(34, 0, 0), head=(-36, 20, 0), arm_l=(100, 16, 96, 6), foot_r=(-0.03, 0.02, -0.12, 20), foot_l=(0.03, 0.02, -0.06, 20))
    k(c, 25, "snap", turn=292, slide=(0, 0.14), at=(0, -0.09, -0.02), hips=(48, 0, -12), chest=(30, 0, 0), head=(-34, 50, 0), foot_l=(0.32, 0.06, 0.0, 10), foot_r=(-0.02, 0, 0.02, 10)), k(c, 28, "lin", turn=326)
    k(c, 37, "io", at=(0, -0.09, 0), turn=360, slide=(0, 0.04), hips=(14, -14, 0), chest=(12, 2, 0), head=(-16, 10, 0), foot_l=(0.01, 0, 0.075, 0), foot_r=(-0.01, 0, -0.06, 0), arm_l=(54, 30, 110, 0))
    return k(c, 46, "io", READY, turn=360, arm_r="rest").wake(CORAL, 6 / T, 14 / T, "foot_r", 0.1, 2.4, late=0.16, keep=0.16).wake(CORAL, 20 / T, 30 / T, "foot_l", 0.1, 2.4, late=0.16, keep=0.16)


def freeze_kick():
    """From the run onto one hand, both feet up into the other one; and she stays there, on the picture."""
    c = own("ownrun", ("Freeze kick", "Pose suspendue"), dict(length=52, under=[4, 20], jumps=True, strikes=[dict(at=[15, 20], height="mid", damage=74, guard=15, push=14, lift=46, reach=880, tall=900, cost=120, juggle=2, power=600, mark="head")], slides=[[2, 12, 46]]))
    k(c, 5, "io", at=(0, -0.10, 0.03), turn=70, hips=(40, 0, 0), chest=(30, 0, 0), head=(-26, 30, 0), arm_l=(110, 20, 100, 10), arm_r=NEAR_HER, foot_r=(-0.02, 0.02, -0.08, 24), squash=-0.07)
    k(c, 10, "lin", at=(0, 0.20, 0), slide=(0, 0.05), tuck=1, turn=150, hips=(96, 0, 0), chest=(14, 0, 0), head=(-10, 0, 0), arm_l=(150, 14, 150, 6), foot_l=(0, 0.14, 0.02, 20), foot_r=(0, 0.12, 0.0, 20), squash=-0.03)
    k(c, 15, "snap", at=(0, 0.46, 0.0), slide=(0, 0.12), turn=180, hips=(168, 0, 6), chest=(4, 0, 0), head=(-12, 0, 8), arm_l=(168, 14, 168, 6), foot_l=(0.05, -0.03, -0.16, 60), foot_r=(-0.02, 0.0, -0.04, 40), squash=0.07), k(c, 29, "lin", at=(0, 0.44, 0.0), hips=(164, 0, 2))
    k(c, 39, "io", at=(0, -0.10, 0), tuck=0, turn=300, slide=(0, 0.05), hips=(30, -6, 0), chest=(22, 0, 0), head=(-24, 20, 0), arm_l=(70, 30, 100, 0), foot_l=(0.01, 0, 0.06, 0), foot_r=(-0.02, 0, -0.06, 0), squash=-0.05)
    return k(c, 52, "io", READY, turn=360, arm_r="rest").wake(CORAL, 9 / T, 18 / T, "foot_l", 0.1, 2.4, late=0.18, keep=0.18)


def syncope():
    """Two kicks in one jump, the second where the ear does not wait for it."""
    c = own("ownair", ("Syncope", "Syncope"), dict(length=36, strikes=[dict(at=[6, 9], height="over", damage=34, stun=18, guard=11, push=10, reach=800, tall=1200, cost=50, power=250, mark="head"), dict(at=[16, 20], height="over", damage=46, stun=22, guard=13, push=22, reach=840, tall=1200, cost=70, power=450, mark="slam")]))
    c.keys = [(0, dict(AIR), "io")]
    k(c, 6, "snap", hips=(-14, 18, 0), chest=(-4, 6, 0), head=(14, -16, 0), foot_r=(0, 0.10, 0.25, -50), foot_l=(0, 0.13, 0.0, 30), arm_r=NEAR_HER, arm_l=(70, 120, 90, 100)), k(c, 10, "lin")
    k(c, 13, "io", hips=(16, 0, 0), chest=(14, 0, 0), head=(-18, 0, 0), foot_r=(0, 0.13, 0.0, 30), foot_l=(0, 0.14, 0.02, 20), squash=-0.06)
    k(c, 16, "snap", hips=(-22, -26, 0), chest=(-8, -10, 0), head=(20, 26, 0), foot_l=(0, 0.06, 0.29, -44), foot_r=(0, 0.12, -0.08, 44), arm_l=(100, 130, 110, 110), squash=0.05), k(c, 23, "lin")
    return k(c, 36, "io", AIR, arm_r="rest").wake(CORAL, 1 / T, 9 / T, "foot_r", 0.1, 2.4, late=0.12, keep=0.11).wake(CORAL, 12 / T, 19 / T, "foot_l", 0.1, 2.4, late=0.14, keep=0.13)


def own_moves():
    return [two_step(), offbeat(), half_moon(), floor_step(), freeze_kick(), syncope()]


_UP, _DOWN = dict(at=(0, -0.020, 0.006), squash=0.012, head=(-9, 10, 0)), dict(READY, chest=(10, 6, 0), head=(-3, 10, 0))
DUEL = dict(stance=swaying("ready", ("Stance", "En garde"), 120, _UP, dict(_DOWN, hips=(6, -18, -3), chest=(10, 8, 3)), _UP, _DOWN, _UP, dict(_DOWN, hips=(6, -14, 3), chest=(10, 4, -3)), _UP))
