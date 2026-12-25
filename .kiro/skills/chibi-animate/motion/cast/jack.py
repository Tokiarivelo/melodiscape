"""Jack (generation 5, arms open): DREAM BIG on his shirt, a watch on his wrist. Dreams he rides, time he stops, a word as tall as he is. Places in GLB units, read on `cast/gen5.py` (open pose); he stands
1.17 high."""
import numpy as np

from .. import fx, shapes
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from ..hands import Hand
from . import common

SKELETON = dict(
    floor=0.065,
    joints=dict(body=(0.004, 0.385, 0), spine=(0.004, 0.465, 0), chest=(0.004, 0.565, -0.002), head=(0.030, 0.800, -0.008), arm_r=(-0.112, 0.668, 0), fore_r=(-0.180, 0.539, 0.008), hand_r=(-0.2226, 0.447, 0.0279),
                arm_l=(0.138, 0.668, 0), fore_l=(0.200, 0.539, 0.008), hand_l=(0.2406, 0.447, 0.0279), thigh_r=(-0.066, 0.360, 0), shin_r=(-0.075, 0.255, 0), foot_r=(-0.085, 0.145, 0),
                thigh_l=(0.080, 0.360, 0), shin_l=(0.108, 0.255, 0), foot_l=(0.136, 0.145, 0)),
    tips=dict(head=(0.013, 1.2, -0.02), hand_r=(-0.245, 0.33, 0.055), hand_l=(0.262, 0.33, 0.055), foot_r=(-0.13, 0.08, 0.08), foot_l=(0.155, 0.08, 0.10)),
    trunk=[(0.360, 0.140, 0.090, 0), (0.400, 0.146, 0.100, 0), (0.440, 0.143, 0.108, 0), (0.480, 0.135, 0.104, 0), (0.520, 0.131, 0.100, 0), (0.560, 0.135, 0.098, 0), (0.600, 0.135, 0.097, 0),
           (0.640, 0.128, 0.096, 0), (0.680, 0.118, 0.090, 0), (0.720, 0.100, 0.080, 0), (0.770, 0.070, 0.070, 0)],
    limb=dict(arm=0.048, leg=0.070))
HANDS = dict(r=Hand((-0.2226, 0.447, 0.0279), np.array([[0.669, -0.622, 0.407], [0.586, 0.778, 0.226], [-0.457, 0.087, 0.885]]), 0.00106, -1),
             l=Hand((0.2406, 0.447, 0.0279), np.array([[0.679, 0.623, -0.388], [-0.584, 0.779, 0.228], [0.444, 0.072, 0.893]]), 0.00106, 1))
FACE = dict(mouth=(-0.003, 0.884, 0.074), brows=dict(l=(0.002, 1.018, 0.072, 1.050), r=(-0.112, 1.008, -0.058, 1.034)))
PARTS = [("arm_?", "~arms"), ("shirt", "~arms"), ("collar", "=chest"), ("print", "on shirt"), ("strap", "=fore_r"), ("watch", "=fore_r"), ("hand_r", "~hand_r"), ("hand_l", "~hand_l"), ("trousers", "~legs"), ("pocket_*", "on trousers"),
         ("shoe_0", "=foot_r"), ("*sole_0", "=foot_r"), ("lace_0_*", "=foot_r"), ("shoe_1", "=foot_l"), ("*sole_1", "=foot_l"), ("lace_1_*", "=foot_l"), ("plinth", "=root"), ("head", "~neck"), ("*", "=head")]

RED, WHITE, BLUE, GOLD, NIGHT, CLOUD = lin(255, 44, 54), lin(255, 246, 236), lin(96, 156, 255), lin(255, 206, 92), lin(96, 92, 220), lin(226, 226, 255)
FLOOR = 0.069
WATCH = ("fore_r", (-0.225, 0.475, 0.056))
FIST = {"r": ("hand_r", (-0.205, 0.47, 0.03), (-0.250, 0.35, 0.05)), "l": ("hand_l", (0.222, 0.47, 0.03), (0.268, 0.35, 0.05))}
POINT = (-0.15, 0.95, 1.0, 1.0, 0.8)
STAND = dict(at=(0, 0, 0), turn=0, hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", fingers_r=0, fingers_l=0, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), squash=0)


def clock(c, t0, t1, at, size, turns, stop, turn=(0, 0, 0), seen=1.0):
    """A dial that opens, whose hands run (turns) until `stop`, then stand still."""
    c.fx(shapes.dial(BLUE, GOLD), (t0, at, 0.2 * size, (turn[0], turn[1], -60)), (t0 + 0.28, at, size, turn, "over"), (t1 - 0.2, at, size, turn, "lin"), (t1, at, 1.25 * size, (turn[0], turn[1], 20)), fade=[(t0, 0), (t0 + 0.15, seen), (t1 - 0.2, seen), (t1, 0)])
    a = np.array(at, float) + 0.02 * np.array([np.sin(np.radians(turn[1])), 0, np.cos(np.radians(turn[1]))])
    for m, long, wide, n in ((shapes.needle(RED, 0.05), 0.78, 0.8, turns), (shapes.needle(WHITE, 0.07), 0.52, 0.8, turns / 12)):
        s = (wide * size, long * size, size)
        c.fx(m, (t0 + 0.12, a, tuple(0.2 * np.array(s)), turn), (t0 + 0.28, a, s, (turn[0], turn[1], -8 * n)), (stop, a, s, (turn[0], turn[1], -360 * n), "lin"), (t1 - 0.2, a, s, (turn[0], turn[1], -360 * n), "lin"), (t1, a, tuple(1.2 * np.array(s)), (turn[0], turn[1], -360 * n - 30)),
             fade=[(t0 + 0.12, 0), (t0 + 0.25, seen), (t1 - 0.2, seen), (t1, 0)])


def puff(c, t0, t1, at, size, seed=0, colour=CLOUD, thick=0.9, move=(0, 0.05, 0)):
    b = np.array(at, float) + move
    c.fx(fx.cloud(colour, 12, seed, thick), (t0, at, 0.2 * size), (t0 + 0.25, at, (size, 0.62 * size, size), None, "over"), (t1 - 0.3, tuple(b), (1.03 * size, 0.62 * size, 1.03 * size), (0, 14, 0), "io"), (t1, tuple(b + [0, 0.05, 0]), (1.5 * size, 0.9 * size, 1.5 * size), (0, 24, 0)),
         fade=[(t0, 0), (t0 + 0.12, 1), (t1 - 0.3, 1), (t1, 0)])


def entrance():
    """He comes down on a cloud, asleep on his feet; it bursts into stars; he lands, wakes up, looks at his watch: right on time."""
    c = Clip("entrance", ("Entrance: out of a dream", "Entrée : sorti d'un rêve"), "entrance", 4.2, active=[(1.70, 1.82)])
    c.keys = [(0, dict(at=(-0.10, 1.35, 0), turn=-40, tuck=1, head=(18, 0, 10), chest=(8, 0, 4), arm_r=(16, 40, 40, 20), arm_l=(16, 40, 40, 20), fingers_r=0.35, fingers_l=0.35, foot_r=(0, 0.02, 0.03, 0), foot_l=(-0.03, 0.01, 0.03, 0)), "io")]
    c.key(0.7, "io", at=(0.07, 0.95, 0), turn=10, head=(20, 0, -8)).key(1.35, "io", at=(0, 0.52, 0), turn=0, head=(16, 0, 4))
    c.key(1.48, "io", at=(0, 0.60, 0), arm_r=(120, 80, 150, 60), arm_l=(120, 80, 150, 60), squash=0.06, head=(-6, 0, 0), foot_r=(0, 0.05, -0.05, 30), foot_l=(-0.04, 0.02, 0.02, 15), fingers_r=-0.15, fingers_l=-0.15)
    c.key(1.70, "in", at=(0, 0.02, 0), squash=0.12).key(1.76, "snap", at=(0, -0.10, 0), tuck=0, hips=(20, 0, 0), chest=(16, 0, 0), head=(-4, 0, 0), arm_r=(70, 80, 90, 50), arm_l=(70, 80, 90, 50), squash=-0.16, foot_r=(-0.02, 0, -0.02, 0), foot_l=(0.02, 0, 0.04, 0))
    c.key(2.00, "out", squash=0.02).key(2.25, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(-6, 0, 0), head=(-6, 0, 0), arm_r=(60, 60, 110, 20), arm_l=(60, 60, 110, 20), squash=0, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0))
    c.key(2.65, "io", arm_r=(42, 10, 96, -62), arm_l=(20, 30, 30, 10), chest=(2, -8, 0), head=(16, -16, -4), fingers_r=0.85, fingers_l=0.2, hand_r=(0, 0, 0)).key(3.15, "io", head=(18, -16, -4)).key(3.32, "snap", head=(-4, 4, 0), chest=(-4, 4, 0))
    c.key(3.75, "io", **STAND).key(4.2)
    for k, s in enumerate((0.42, 0.30, 0.30)):
        x, z = ((0, 0.02), (-0.20, 0.10), (0.20, 0.06))[k]
        c.fx(fx.cloud(CLOUD, 12, k, 0.95), (0, (x - 0.10, 1.34 - 0.02 * k, z), (s, 0.5 * s, s)), (0.7, (x + 0.07, 0.94 - 0.02 * k, z), (s, 0.5 * s, s), None, "io"), (1.40, (x, 0.50 - 0.02 * k, z), (s, 0.5 * s, s), (0, 20, 0), "io"), (1.85, (1.8 * x, 0.34, 1.8 * z), (2.2 * s, 0.9 * s, 2.2 * s), (0, 40, 0)), fade=[(0, 0), (0.25, 1), (1.42, 1), (1.85, 0)])
    c.fx(shapes.stars(GOLD, BLUE, 14, 3), (0, (0, 1.2, 0), (0.5, 0.9, 0.5)), (1.42, (0, 0.4, 0), (0.5, 0.9, 0.5), (0, 120, 0), "io"), (1.95, (0, 0.25, 0), (1.2, 1.2, 1.2), (0, 170, 0)), (2.6, (0, 0.05, 0), (1.3, 1.0, 1.3), (0, 190, 0), "lin"), fade=[(0, 0), (0.4, 0.9), (1.95, 1), (2.6, 0)])
    pw.impact(c, 1.71, (0, FLOOR + 0.05, 0.14), GOLD, 0.42, 1.1, 30, 2)
    pw.shock(c, 1.71, (0, FLOOR, 0), BLUE, 1.6)
    pw.shock(c, 1.83, (0, FLOOR, 0), GOLD, 1.2)
    pw.dust(c, 1.72, (0, FLOOR, 0), CLOUD, 0.8, 1.0, 4, 11, 0.35)
    c.fx(fx.star(WHITE, 5, 2), (3.30, (-0.02, 0.10, 0.09), 0.02), (3.36, (-0.02, 0.10, 0.09), 0.20), (3.62, (-0.02, 0.10, 0.09), 0.05, (0, 0, 60)), follow=WATCH)
    c.look(lids=[(0, 1), (1.36, 1), (1.46, 0)], brows=[(1.36, 0), (1.46, 1), (1.7, 1), (1.8, 0)])
    c.light(NIGHT, (0, (0, 1.6, 0.9), 0.45), (1.4, (0, 1.2, 0.9), 0.6), (1.7, (0, 1.2, 0.9), 0))
    c.dark((0, 0.75), (1.7, 0.7), (2.6, 0.3), (3.3, 0))
    return c.hit(1.71, 0.8, "land").hit(3.32, 0.2, "tick")


def combo():
    """Left straight, right hook, then up and down with both fists."""
    c = Clip("combo", ("Combo: one, two, dream", "Combo : un, deux, rêve"), "attack", 2.6, active=[(0.24, 0.34), (0.66, 0.78), (1.46, 1.60)])
    c.foe(0, 0.62)
    c.key(0.14, "io", at=(0, -0.03, -0.02), hips=(2, 16, 0), chest=(2, 24, 0), head=(0, -34, 0), arm_l=(40, 120, 100, 20), arm_r=(48, 20, 130, -10), fingers_l=1, fingers_r=1, foot_l=(0, 0, 0.05, 0), foot_r=(0, 0, -0.03, 0))
    c.key(0.24, "snap", at=(0, -0.035, 0.07), hips=(6, -18, 0), chest=(6, -34, 0), head=(0, 44, 0), arm_l=(90, -4, 91, -6), foot_l=(0, 0, 0.10, 0), squash=0.03).key(0.34, "lin")
    c.key(0.52, "io", at=(0, -0.045, 0.02), hips=(4, -26, 0), chest=(4, -36, 2), head=(0, 40, 0), arm_l=(50, 30, 130, 0), arm_r=(66, 110, 90, 70), squash=-0.03)
    c.key(0.66, "snap", at=(0, -0.03, 0.09), hips=(6, 26, 0), chest=(6, 42, -4), head=(0, -44, 0), arm_r=(88, 36, 92, -50), foot_r=(0, 0, 0.06, 0), squash=0.03).key(0.78, "lin")
    c.key(1.06, "io", at=(0, -0.10, 0.02), hips=(18, 0, 0), chest=(16, 0, 0), head=(-12, 0, 0), arm_r=(30, 130, 60, 110), arm_l=(30, 130, 60, 110), squash=-0.11, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0.02, 0))
    c.key(1.30, "out", at=(0, 0.36, 0.04), tuck=1, hips=(-12, 0, 0), chest=(-20, 0, 0), head=(6, 0, 0), arm_r=(168, 20, 190, 0), arm_l=(168, 20, 190, 0), squash=0.09, foot_r=(0, 0.03, -0.08, 40), foot_l=(0, 0.06, -0.05, 30))
    c.key(1.46, "in", at=(0, 0.02, 0.10), hips=(26, 0, 0), chest=(28, 0, 0), head=(-6, 0, 0), arm_r=(72, 4, 66, -8), arm_l=(72, 4, 66, -8), squash=0.05).key(1.52, "snap", at=(0, -0.10, 0.08), tuck=0, foot_r=(0, 0, 0.02, 0), foot_l=(0, 0, 0.05, 0), squash=-0.14).key(1.72, "out", squash=0)
    c.key(2.2, "io", **STAND).key(2.6)
    c.wake(BLUE, 0.14, 0.28, *FIST["l"]).wake(RED, 0.52, 0.72, *FIST["r"]).wake(GOLD, 1.28, 1.50, *FIST["l"]).wake(GOLD, 1.28, 1.50, *FIST["r"])
    pw.impact(c, 0.26, (0.02, 0.70, 0.58), BLUE, 0.28, 0.45, 18, 2)
    pw.impact(c, 0.70, (0.0, 0.74, 0.56), RED, 0.36, 0.3, 22, 4)
    pw.impact(c, 1.50, (0, 0.24, 0.56), GOLD, 0.60, 1.2, 40, 3)
    c.fx(shapes.stars(GOLD, RED, 12, 8), (1.50, (0, 0.10, 0.50), 0.1), (1.80, (0, 0.10, 0.50), (0.75, 0.8, 0.6), (0, 30, 0)), (2.3, (0, 0.0, 0.50), (0.9, 0.7, 0.7), (0, 50, 0), "lin"), fade=[(1.50, 1), (1.85, 1), (2.3, 0)])
    pw.shock(c, 1.51, (0, FLOOR, 0.45), GOLD, 1.3)
    pw.split(c, 1.51, (0, FLOOR, 0.45), GOLD, 0.7, 2.4, 2, 10, 0.4)
    c.dark((0, 0), (0.24, 0.25), (1.3, 0.4), (1.5, 0.6), (2.2, 0))
    return c.hit(0.26, 0.4).hit(0.70, 0.55).hit(1.50, 0.95)


def time():
    """He taps his watch. Everything stops; in that one second he strikes three times; then time runs again and the blows arrive."""
    c = Clip("power_1", ("Time-out: the watch stops the world", "Temps mort : la montre arrête le monde"), "power", 4.0, active=[(1.25, 2.95)])
    c.foe(0, 1.0)
    c.key(0.32, "io", chest=(4, -10, 0), hips=(0, -4, 0), head=(18, -18, -4), arm_r=(44, 12, 98, -62), arm_l=(40, 40, 100, -30), fingers_r=0.9, fingers_l=POINT, at=(0, -0.01, 0))
    c.key(0.62, "io", arm_l=(46, 20, 104, -58)).key(0.70, "in", arm_l=(40, 14, 98, -72), head=(20, -18, -4), squash=-0.02).key(0.80, "out", arm_l=(50, 40, 110, -30), squash=0)
    c.key(1.05, "io", chest=(-6, 14, 0), hips=(0, 8, 0), head=(-2, -14, 0), arm_r=(70, 100, 110, 60), arm_l=(30, 60, 90, 20), fingers_r=1, at=(0, -0.04, -0.02), foot_l=(0, 0, 0.05, 0))
    c.key(1.25, "snap", chest=(4, -20, 0), hips=(4, -8, 0), head=(-2, 24, 0), arm_r=(92, -2, 94, -4), fingers_r=-0.2, at=(0, -0.04, 0.05), squash=0.02)            # the hand that says stop
    c.key(1.75, "io", chest=(3, -20, 0), arm_r=(94, -2, 96, -4), head=(-3, 24, 0)).key(2.35, "io", chest=(2, -18, 0), arm_r=(92, 2, 94, 0))
    c.key(2.55, "io", arm_r=(80, 40, 130, 10), fingers_r=(1, 0.3, 1, 1, 0.3), chest=(0, -8, 0)).key(2.64, "snap", fingers_r=(1, 1, 1, 1, 0.2), arm_r=(82, 42, 128, 14), head=(4, 10, 0))      # snaps his fingers
    c.key(3.1, "io").key(3.55, "io", **STAND).key(4.0)
    pw.impact(c, 0.70, (-0.03, 0.02, 0.05), BLUE, 0.22, 0.4, 12, 2, WATCH)
    clock(c, 0.72, 3.0, (0, 0.78, -0.55), 0.92, 6, 1.25, seen=0.9)
    clock(c, 1.20, 2.72, (0, 0.60, 1.0), 0.50, 0.75, 2.62, (0, 180, 0), 0.75)
    c.fx(fx.dome(BLUE), (1.22, (0, FLOOR, 0), 0.1), (1.60, (0, FLOOR, 0), (1.9, 1.7, 1.9)), (2.62, (0, FLOOR, 0), (1.95, 1.72, 1.95), (0, 10, 0), "lin"), (2.85, (0, FLOOR, 0), (0.1, 0.1, 0.1), None, "in"), fade=[(1.22, 0.7), (1.6, 0.32), (2.6, 0.32), (2.85, 0.8)])
    pw.shock(c, 1.24, (0, 0.62, 0.42), BLUE, 0.9, 0.6, (90, 0, 0))
    c.fx(shapes.stars(WHITE, GOLD, 18, 5), (1.25, (0, 0.15, 0.4), (0.9, 1.1, 0.9)), (2.62, (0, 0.17, 0.4), (0.9, 1.1, 0.9), (0, 4, 0), "lin"), (3.1, (0, -0.4, 0.4), (1.1, 1.1, 1.1), (0, 40, 0), "in"), fade=[(1.25, 0), (1.4, 0.9), (2.9, 0.9), (3.1, 0)])        # stars that hang in the air
    for k, (x, y) in enumerate(((-0.12, 0.82), (0.13, 0.55), (0.0, 0.72))):
        t = 1.55 + 0.28 * k
        c.fx(fx.streak((BLUE, GOLD, RED)[k]), (t, (0, 0.62, 0.40), (0.05, 3, 3), (0, -90, 0)), (t + 0.10, (0.5 * x, (0.62 + y) / 2, 0.68), (0.6, 5, 5), (0, -90, 0), "lin"), (t + 0.16, (x, y, 0.93), (0.1, 6, 6), (0, -90, 0), "lin"), (2.62, (x, y, 0.93), (0.1, 6, 6), (0, -90, 0), "lin"))
        pw.impact(c, 2.64 + 0.10 * k, (x, y, 0.95), (BLUE, GOLD, RED)[k], 0.34 + 0.08 * k, 0.0 if k < 2 else 1.0, 22, k)      # one flash for the three
        c.hit(2.64 + 0.10 * k, (0.4, 0.4, 0.9)[k])
    pw.shock(c, 2.86, (0, FLOOR, 1.0), RED, 1.2)
    c.light(BLUE, (0.75, (0, 1.1, 0.9), 0), (1.25, (0, 1.1, 0.9), 0.55), (2.55, (0, 1.1, 0.9), 0.55), (2.62, (0, 1.1, 0.9), 0))
    c.dark((0, 0), (0.7, 0.35), (1.25, 0.85), (2.6, 0.85), (3.4, 0))
    return c.hit(0.70, 0.15, "tick").hit(1.25, 0.4, "freeze")


def dream():
    """Shield: he sweeps a cloud round himself; stars turn in it and throw back whatever comes."""
    c = Clip("power_2", ("Dream cloud: nothing gets in", "Nuage de rêve : rien ne passe"), "power", 3.5, active=[(0.60, 2.65)])
    c.foe(0, 1.12)
    c.key(0.30, "io", at=(0, -0.04, 0), hips=(6, 0, 0), chest=(10, 0, 0), head=(6, 0, 0), arm_r=(20, 20, 60, -40), arm_l=(20, 20, 60, -40), fingers_r=0.5, fingers_l=0.5, squash=-0.04)
    c.key(0.62, "out", at=(0, 0.02, 0), hips=(-2, 0, 0), chest=(-10, 0, 0), head=(-6, 0, 0), arm_r=(100, 85, 130, 70), arm_l=(100, 85, 130, 70), fingers_r=-0.15, fingers_l=-0.15, squash=0.05)
    for k in range(5):
        s = 1 if k % 2 else -1
        c.key(1.0 + 0.38 * k, "io", at=(0.01 * s, 0.015 * (k % 2), 0), squash=0.01, chest=(-6, 6 * s, 3 * s), head=(-4, -4 * s, -3 * s), arm_r=(96 + 8 * s, 80, 126 + 10 * s, 60), arm_l=(96 - 8 * s, 80, 126 - 10 * s, 60))
    c.key(3.05, "io", **STAND).key(3.5)
    n = 9
    for k in range(n):
        a = 2 * np.pi * (k + 0.5) / n
        r = 0.62
        lift = 0.0 if np.cos(a) > 0 else 0.22                                           # low in front: the face stays in sight
        puff(c, 0.45 + 0.03 * k, 2.95, (r * np.sin(a), FLOOR + 0.10 + lift, r * np.cos(a)), 0.36, k, CLOUD if k % 3 else lin(190, 200, 255), 0.85, (0.06 * np.cos(a), 0.03, -0.06 * np.sin(a)))
    c.fx(fx.dome(NIGHT), (0.60, (0, FLOOR, 0), 0.2), (0.95, (0, FLOOR, 0), (0.78, 1.35, 0.78), None, "over"), (2.55, (0, FLOOR, 0), (0.77, 1.33, 0.77), (0, 60, 0), "io"), (2.95, (0, FLOOR, 0), (1.1, 1.4, 1.1), (0, 80, 0)), fade=[(0.60, 0), (0.95, 0.65), (2.5, 0.6), (2.95, 0)])
    c.fx(shapes.stars(GOLD, WHITE, 18, 6, 0.8), (0.55, (0, FLOOR, 0), 0.2), (1.0, (0, FLOOR, 0), (0.74, 1.25, 0.74), (0, 60, 0)), (2.6, (0, FLOOR, 0), (0.74, 1.25, 0.74), (0, 420, 0), "lin"), (3.1, (0, FLOOR, 0), (1.5, 1.4, 1.5), (0, 500, 0)), fade=[(0.55, 0), (0.9, 1), (2.7, 1), (3.1, 0)])
    pw.shock(c, 0.60, (0, FLOOR, 0), CLOUD, 1.5)
    for k, (x, y) in enumerate(((-0.12, 0.80), (0.14, 0.62), (0.0, 0.92))):
        t = 1.35 + 0.42 * k
        pw.impact(c, t, (x, y, 0.80), GOLD, 0.24, 0.35, 16, 9 + k)
        pw.shock(c, t, (x, y, 0.80), CLOUD, 0.34, 0.4, (90, 0, 0))
        c.hit(t, 0.25, "block")
    c.light(NIGHT, (0.6, (0, 0.9, 1.0), 0), (0.95, (0, 0.9, 1.0), 0.6), (2.5, (0, 0.9, 1.0), 0.6), (3.0, (0, 0.9, 1.0), 0))
    c.dark((0, 0), (0.6, 0.6), (2.5, 0.6), (3.1, 0))
    return c


def dream_big():
    """DREAM BIG: he shuts his eyes, the word is written over him, he grows with it, and brings it all down with one fist."""
    c = Clip("ultimate", ("DREAM BIG", "DREAM BIG"), "ultimate", 6.4, startup=1.95, active=[(1.95, 4.4)])
    c.foe(0, 1.25)
    c.key(0.45, "io", at=(0, -0.05, 0), hips=(10, 0, 0), chest=(14, 0, 0), head=(18, 0, 0), arm_r=(48, 10, 110, -48), arm_l=(48, 10, 110, -48), fingers_r=1, fingers_l=1, squash=-0.05).key(1.0, "io", at=(0, -0.07, 0), squash=-0.07)
    c.key(1.30, "over", at=(0, 0.05, 0), hips=(-4, 0, 0), chest=(-16, 0, 0), head=(-14, 0, 0), arm_r=(140, 70, 160, 50), arm_l=(140, 70, 160, 50), fingers_r=-0.2, fingers_l=-0.2, squash=0.06, grow=0.06)
    c.key(1.60, "io", grow=0.14).key(1.95, "over", at=(0, 0, 0), grow=0.36, squash=0, arm_r=(120, 80, 140, 60), arm_l=(120, 80, 140, 60))
    c.key(2.45, "io", chest=(-12, 0, 0), head=(-6, 0, 0), arm_r=(24, 96, 74, -40), arm_l=(24, 96, 74, -40), fingers_r=1, fingers_l=1).key(2.85, "io", at=(0, 0.005, 0))      # fists on the hips, a giant's calm
    c.key(3.15, "io", at=(0, -0.04, -0.03), hips=(-6, 16, 0), chest=(-16, 24, 0), head=(4, -30, 0), arm_r=(170, 60, 200, 30), arm_l=(80, 10, 86, 0), foot_l=(0, 0, 0.05, 0), squash=0.04)
    c.key(3.38, "in", at=(0, -0.10, 0.13), hips=(30, -10, 0), chest=(36, -18, 0), head=(-14, 20, 0), arm_r=(66, 0, 58, 0), arm_l=(40, 120, 60, 100), foot_l=(0, 0, 0.12, 0), squash=-0.03).key(3.44, "snap", at=(0, -0.13, 0.13), squash=-0.12)
    c.key(3.75, "out", squash=0).key(4.5, "io", at=(0, -0.11, 0.12)).key(5.05, "io", grow=0.0, **dict(STAND, squash=0.04)).key(5.3, "io", squash=0, arm_l=(150, 50, 170, 30), fingers_l=POINT, chest=(-8, 0, 0), head=(-10, 0, 0)).key(5.95, "io", **STAND).key(6.4)
    pw.freeze(c, 1.0, (0, 1.05, -0.45), WHITE, 0.7)
    pw.rise(c, 0.3, 1.9, (0, FLOOR, 0), GOLD, 0.7, 1.8, 4, 34)
    c.fx(fx.swirl(BLUE, 1.6, 1.0, 0.40, 0.62, 3), (0.5, (0, FLOOR, 0), (1, 0.4, 1)), (1.9, (0, FLOOR, 0), (1.3, 1.7, 1.3), (0, 500, 0), "io"), (2.2, (0, FLOOR, 0), (2.2, 1.8, 2.2), (0, 560, 0)), draw=[(0.5, -0.1, 0), (1.2, -0.1, 1.1), (1.9, 0.1, 1.1), (2.2, 1.1, 1.1)])
    word = dict(DREAM=(WHITE, 1.84, 0.30, 1.15), BIG=(RED, 1.43, 0.42, 1.55))
    for n, (col, y, s, t) in word.items():
        z = -0.75
        c.fx(shapes.sign(n, col), (t, (0, y + 0.45, z), s), (3.10, (0, y + 0.50, z), 1.04 * s, None, "lin"), (3.38, (0, 0.80 if n == "BIG" else 1.15, 1.15), 1.05 * s, (10, 0, 0), "in"), (3.44, (0, 0.45 if n == "BIG" else 0.90, 1.22), (1.15 * s, 0.75 * s, s), (6, 0, 0)), (4.6, (0, 0.45 if n == "BIG" else 0.90, 1.22), 1.05 * s, (4, 0, 0), "io"), (4.9, (0, 0.6 if n == "BIG" else 1.1, 1.22), 1.3 * s, (0, 0, 0)),
             draw=[(t, -0.1, 0), (t + 0.45, -0.1, 1.1)], fade=[(t, 1), (4.55, 1), (4.9, 0)])
    pw.impact(c, 3.40, (0, FLOOR + 0.10, 1.15), WHITE, 1.0, 1.6, 50, 4)
    for k, col in enumerate((RED, GOLD, BLUE)):
        pw.shock(c, 3.41 + 0.13 * k, (0, FLOOR, 1.1), col, 2.4 - 0.25 * k, 0.9)
    pw.split(c, 3.41, (0, FLOOR, 1.1), RED, 1.3, 5.2, 5, 14, 0.6)
    pw.dust(c, 3.42, (0, FLOOR, 1.1), CLOUD, 1.5, 1.5, 6, 13, 0.4)
    for k in range(3):
        c.fx(shapes.stars((GOLD, WHITE, RED)[k], (RED, BLUE, GOLD)[k], 16, 11 + k), (3.41, (0, 0.2, 1.1), 0.1), (3.95, (0, 0.2 + 0.25 * k, 1.0), (1.0 + 0.35 * k, 1.1, 1.0 + 0.3 * k), (0, 40 * (-1) ** k, 0)), (5.0, (0, -0.1, 0.9), (1.2 + 0.4 * k, 1.0, 1.2 + 0.3 * k), (0, 90 * (-1) ** k, 0), "lin"), fade=[(3.41, 1), (4.2, 1), (5.0, 0)])
    c.view((0.9, 1), (1.6, 1.75), (3.1, 1.75), (3.45, 1.45), (4.6, 1.45), (5.3, 1))
    c.look(lids=[(0.3, 0), (0.5, 1), (1.1, 1), (1.25, 0)])
    c.light(GOLD, (1.2, (0, 1.6, 1.1), 0), (1.95, (0, 1.6, 1.1), 0.8), (3.1, (0, 1.6, 1.1), 0.75), (3.38, (0, 1.6, 1.1), 0))
    c.light(RED, (3.6, (0, 1.1, 1.6), 0.3), (4.4, (0, 1.1, 1.6), 0.5), (4.9, (0, 1.1, 1.6), 0))
    c.dark((0.2, 0), (0.9, 0.85), (1.95, 0.75), (3.3, 0.75), (4.4, 0.6), (5.2, 0))
    return c.hit(1.0, 0.2, "freeze").hit(1.95, 0.45, "grow").hit(3.40, 1.0, "slam").hit(3.90, 0.4)


def victory():
    """A look at the watch, arms crossed no more: a finger to the sky, and his star answers."""
    c = Clip("victory", ("Victory: right on time", "Victoire : pile à l'heure"), "victory", 3.8)
    c.key(0.35, "io", arm_r=(44, 12, 98, -62), chest=(4, -8, 0), head=(18, -16, -4), fingers_r=0.9, arm_l=(26, 92, 74, -46), fingers_l=0.8).key(0.80, "io", head=(20, -16, -4))
    c.key(1.05, "io", at=(0, -0.05, 0), squash=-0.06, head=(6, 0, 0), chest=(8, 0, 0), arm_r=(20, 120, 60, 60))
    c.key(1.30, "out", at=(0, 0.16, 0), tuck=1, squash=0.07, chest=(-10, 0, 0), head=(-14, 0, 6), arm_r=(160, 40, 174, 10), fingers_r=POINT, foot_r=(0, 0.05, -0.05, 30), foot_l=(0, 0, 0, 15)).key(1.50, "in", at=(0, 0, 0)).key(1.56, "snap", at=(0, -0.04, 0), tuck=0, squash=-0.08, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0))
    c.key(1.80, "over", at=(0, 0, 0), squash=0, hips=(0, 0, -3), chest=(-6, 0, 5), head=(-8, 0, 8)).key(2.7, "io", chest=(-5, 0, 3)).key(3.3, "io", **STAND).key(3.8)
    top = (-0.20, 1.62, 0.02)
    c.fx(shapes.star5(GOLD), (1.34, (top[0], 1.25, 0.02), 0.03), (1.75, top, 0.22, (0, 0, 10), "over"), (2.6, (top[0], top[1] + 0.03, 0.02), 0.22, (0, 360, -10), "io"), (3.0, (top[0], top[1] + 0.35, 0.02), 0.05, (0, 720, 0), "in"), fade=[(1.34, 1), (2.8, 1), (3.0, 0)])
    pw.impact(c, 1.72, top, GOLD, 0.40, 0.6, 26, 5)
    pw.shock(c, 1.54, (0, FLOOR, 0), GOLD, 1.3)
    c.fx(shapes.stars(GOLD, RED, 16, 17), (1.70, (-0.1, 1.0, 0), 0.1), (2.15, (-0.05, 0.75, 0), (0.85, 0.95, 0.6), (0, 40, 0)), (3.3, (0, 0.25, 0), (0.95, 0.95, 0.7), (0, 90, 0), "lin"), fade=[(1.70, 1), (2.6, 1), (3.3, 0)])
    c.light(GOLD, (1.6, (-0.1, 1.5, 0.9), 0), (1.9, (-0.1, 1.5, 0.9), 0.6), (2.8, (-0.1, 1.5, 0.9), 0.5), (3.3, (-0.1, 1.5, 0.9), 0))
    c.dark((0, 0), (1.3, 0.4), (2.8, 0.4), (3.4, 0))
    return c.hit(1.55, 0.35, "land")


def sign(c, t):
    top = (0, 1.42, -0.10)
    c.fx(shapes.sign("BIG", RED, 0.075), (t, (0, 1.40, -0.25), 0.02), (t + 0.2, (0, 1.48, -0.25), 0.26, None, "over"), (t + 1.0, (0, 1.52, -0.25), 0.27, None, "io"), (t + 1.25, (0, 1.60, -0.25), 0.34), fade=[(t, 1), (t + 0.95, 1), (t + 1.25, 0)])
    pw.impact(c, t, top, GOLD, 0.34, 0.4, 20, 6)
    c.fx(shapes.stars(GOLD, BLUE, 12, 31, 0.6), (t, (0, 0.8, -0.05), 0.1), (t + 0.4, (0, 0.65, -0.05), (0.8, 0.9, 0.5), (0, 40, 0)), (t + 1.3, (0, 0.35, -0.05), (0.9, 0.9, 0.6), (0, 80, 0), "lin"), fade=[(t, 1), (t + 0.7, 1), (t + 1.3, 0)])


LOOK = dict(colours=(BLUE, RED), floor=FLOOR, dust=CLOUD, sign=sign, tall=1.17, pose=dict(chest=(-6, 0, 0), head=(-4, 0, 4), arm_r=(24, 96, 74, -40), arm_l=(24, 96, 74, -40), fingers_r=1, fingers_l=1))
MORE = common.entrances(LOOK, ("Entrance: on time, just", "Entrée : à l'heure, de justesse"), ("Entrance: over the top", "Entrée : par-dessus tout"), ("Entrance: the door of dreams", "Entrée : la porte des rêves"))


def clips():
    idle = common.idle(("Guard: dreaming", "Garde : il rêve"))
    return [idle, entrance(), *MORE, combo(), time(), dream(), dream_big(), common.hit(), common.down(), victory()]
