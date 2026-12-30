"""Rivotra, "the wind" (generation 12, fifth scout): the wheel on his staff turns, and the air does what it says. Places in GLB units."""
import numpy as np

from .. import fx, shapes
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from . import common, scout
from .scout import FIST, FLOOR, FREE, HANDS, OPEN, STAND, burst, held, lamp

STANCE = dict(arm_r=(46, 92, 66, 70), grip_r=(1, -98, -33, 114), arm_l=(40, 93, 40, 37), fingers_l=0.9)
HUB = (-70, 0, 186)
SKELETON, PARTS, FACE, SEW = scout.skeleton(None, STANCE, HUB), scout.parts(), scout.FACE, scout.SEW

AIR, SKY, STRAW, LEAF, DUST = lin(190, 244, 236), lin(110, 214, 226), lin(255, 232, 160), lin(150, 206, 90), lin(206, 196, 170)
WHEEL = ("wheel", held(HUB))
RIM = ("hand_r", held((0, 0, 90)), held((-70, 0, 300)))
FOE = np.array([0, 0.55, 1.05])
UP = dict(arm_r=(146, 84, 162, 70), grip_r=(1, -90, 12, 0))
FRONT = dict(arm_r=(82, 10, 88, 0), grip_r=(1, -90, 0, 0))                             # the staff upright before him, the wheel to the public


def turning(c, *keys):
    """How far the wheel has turned: (time, turns)."""
    for t, n in keys:
        c.key(t, "io", roll_wheel=(360 * n,))
    c.keys.sort(key=lambda k: k[0])
    return c


def wheel(c, a, b, size=0.17, colour=AIR):
    """The air the wheel throws, a disc of light round it."""
    c.fx(fx.ring(colour), (a, (0, 0, 0.02), 0.3 * size, (90, 0, 0)), (a + 0.2, (0, 0, 0.02), (size, 0.4, size), (90, 0, 90)), (b - 0.2, (0, 0, 0.02), (1.05 * size, 0.4, 1.05 * size), (90, 0, 900), "lin"), (b, (0, 0, 0.02), 0.3 * size, (90, 0, 960)), follow=WHEEL, fade=[(a, 0), (a + 0.2, 0.7), (b - 0.2, 0.7), (b, 0)])


def gust(c, t, at, size=1.0, long=0.7, colour=AIR, turn=0, high=1.0, a=0.8):
    """One turn of wind round a place."""
    c.fx(fx.swirl(colour, 1.2, high, 0.42, 0.62, 3), (t, at, (0.6 * size, 0.5, 0.6 * size), (0, turn, 0)), (t + long, at, (1.15 * size, 1.05, 1.15 * size), (0, turn + 260, 0)), draw=[(t, -0.1, 0), (t + 0.45 * long, -0.1, 1.1), (t + 0.6 * long, 0.2, 1.1), (t + long, 1.1, 1.1)], fade=[(t, a), (t + 0.7 * long, a), (t + long, 0)])


def leaves(c, t0, t1, a, b, wide=0.6, high=0.9, seed=0, turn=500, n=16):
    """Leaves carried from a to b, turning."""
    c.fx(shapes.petals(LEAF, STRAW, n, seed, "leaf"), (t0, a, (0.2 * wide, 0.3 * high, 0.2 * wide)), (t0 + 0.35 * (t1 - t0), tuple((np.array(a) + b) / 2), (wide, high, wide), (0, 0.5 * turn, 0), "lin"), (t1, b, (1.15 * wide, high, 1.15 * wide), (0, turn, 0)), fade=[(t0, 0), (t0 + 0.15, 1), (t1 - 0.4, 1), (t1, 0)])


def idle():
    c = common.idle(("Guard: a light breeze", "Garde : petite brise"))
    c.keys = [(t, dict(p, roll_wheel=(360 * t / 4.8,)), "lin" if e == "lin" else e) for t, p, e in c.keys]
    leaves(c, 0.2, 4.6, (-0.55, 0.30, -0.35), (0.65, 0.55, -0.30), 0.32, 0.4, 3, 260, 6)
    return c


def entrance():
    """He comes down from the sky hung on his staff, the wheel above him like a rotor; the leaves come with him."""
    c = Clip("entrance", ("Entrance: carried by the wind", "Entrée : porté par le vent"), "entrance", 4.0, active=[(1.95, 2.1)])
    hang = dict(arm_r=(172, 60, 178, 40), grip_r=(1, -92, 0, 0), arm_l=(70, 90, 80, 80), fingers_l=0.3)
    c.keys = [(0, dict(at=(0, 2.0, 0), tuck=1, turn=-900, hips=(6, 0, 0), chest=(-6, 0, 0), head=(14, 0, 0), foot_r=(0, 0.02, -0.06, 30), foot_l=(0, 0.05, 0.02, 20), **hang), "io")]
    c.key(0.9, "lin", at=(0.02, 0.85, 0), turn=-360, hips=(4, 0, 6)).key(1.45, "lin", at=(-0.02, 0.28, 0), turn=-90, hips=(2, 0, -6), head=(8, 0, 0)).key(1.92, "out", at=(0, 0.02, 0), turn=0, hips=(0, 0, 0))
    c.key(2.02, "io", at=(0, -0.055, 0.01), tuck=0, foot_r=(-0.02, 0, -0.02, 0), foot_l=(0.02, 0, 0.03, 0), hips=(8, 0, 0), chest=(6, 0, 0), squash=-0.06)
    c.key(2.45, "over", at=(0, 0, 0), hips=(-3, 0, 0), chest=(-8, 0, 0), head=(-5, 0, 4), squash=0, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), arm_l="rest", fingers_l="rest", **UP).key(3.0, "io", chest=(-6, 0, 0)).key(3.5, "io", **STAND).key(4.0)
    turning(c, (0, 0), (1.9, 9), (3.0, 11.5), (4.0, 12))
    wheel(c, 0.05, 3.1, 0.22)
    c.fx(shapes.twister(AIR, SKY), (0.1, (0, FLOOR, 0), (0.5, 1.9, 0.5)), (1.5, (0, FLOOR, 0), (0.9, 1.4, 0.9), (0, 900, 0), "lin"), (2.0, (0, FLOOR, 0), (1.6, 0.6, 1.6), (0, 1200, 0)), (2.4, (0, FLOOR, 0), (2.6, 0.2, 2.6), (0, 1300, 0)), fade=[(0.1, 0), (0.5, 0.7), (1.8, 0.8), (2.4, 0)])
    c.fx(shapes.petals(LEAF, STRAW, 28, 4, "leaf"), (0.1, (0, 1.2, 0), (0.6, 0.9, 0.6)), (1.9, (0, FLOOR, 0), (0.75, 0.9, 0.75), (0, 800, 0), "io"), (3.6, (0, FLOOR - 0.1, 0), (1.4, 0.7, 1.4), (0, 960, 0)), fade=[(0.1, 0), (0.5, 1), (3.0, 1), (3.6, 0)])
    pw.shock(c, 1.98, (0, FLOOR, 0), AIR, 1.7, 0.8)
    pw.dust(c, 1.96, (0, FLOOR, 0), DUST, 0.9, 1.2, 4, 12, 0.45)
    gust(c, 2.35, (0, FLOOR, 0), 1.0, 0.9)
    lamp(c, SKY, 0.3, 3.0, (0.3, 1.1, 0.8), 0.5)
    c.dark((0, 0.5), (2.0, 0.45), (3.3, 0))
    return c.hit(1.98, 0.45, "land")


def combo():
    """The foot of the staff, the wheel in the face, a jump on the wind."""
    c = Clip("combo", ("Combo: north, south, updraught", "Combo : nord, sud, courant d'air"), "attack", 2.7, active=[(0.26, 0.38), (0.70, 0.82), (1.36, 1.52)])
    c.foe(0, 0.78)
    c.key(0.16, "io", at=(0, -0.03, 0), chest=(2, -24, 0), hips=(0, -14, 0), head=(0, 34, 0), arm_r=(60, 130, 80, 110), arm_l=(60, 50, 90, 20), fingers_l=FIST, foot_l=(0, 0, 0.05, 0), **FREE)
    c.key(0.28, "snap", at=(0, -0.03, 0.07), chest=(4, 30, 0), hips=(4, 16, 0), head=(0, -38, 0), arm_r=(88, 6, 90, -20), hand_r=(76, 0, 0), foot_l=(0, 0, 0.09, 0)).key(0.38, "lin")
    c.key(0.54, "io", chest=(2, 44, 0), arm_r=(84, -14, 98, -60), at=(0, -0.045, 0.03)).key(0.72, "snap", at=(0, -0.03, 0.08), chest=(4, -34, 0), hips=(4, -18, 0), head=(0, 42, 0), arm_r=(88, 54, 92, 62), foot_r=(0, 0, 0.06, 0)).key(0.82, "lin")
    c.key(1.06, "io", at=(0, -0.09, 0.02), chest=(14, 10, 0), hips=(12, 6, 0), head=(-10, -10, 0), arm_r=(30, 60, 30, 40), hand_r=(60, 0, 0), arm_l=(60, 90, 80, 80), squash=-0.10, foot_r=(0, 0, 0, 0))
    c.key(1.38, "out", at=(0, 0.34, 0.06), tuck=1, turn=360, chest=(-16, -8, 0), hips=(-8, 0, 0), head=(0, 6, 0), arm_r=(150, 10, 164, 0), hand_r=(70, 0, 0), squash=0.08, foot_r=(0, 0.02, -0.07, 35), foot_l=(0, 0.07, 0.0, 10)).key(1.56, "io", at=(0, 0.36, 0.06))
    c.key(1.78, "in", at=(0, 0, 0.03), chest=(4, 0, 0), hips=(4, 0, 0), arm_r=(90, 60, 100, 40)).key(1.84, "snap", at=(0, -0.06, 0.02), tuck=0, squash=-0.09, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(2.0, "out", squash=0)
    c.key(2.35, "io", turn=360, **STAND).key(2.7)
    turning(c, (0, 0), (0.9, 2), (1.5, 6), (2.7, 8))
    c.wake(AIR, 0.16, 0.34, *RIM).wake(SKY, 0.54, 0.80, *RIM).wake(STRAW, 1.10, 1.46, *RIM)
    pw.impact(c, 0.29, (0.04, 0.62, 0.72), AIR, 0.30, 0.4, 18, 2)
    pw.impact(c, 0.73, (-0.03, 0.74, 0.72), SKY, 0.36, 0.4, 22, 4)
    pw.impact(c, 1.34, (0, 0.85, 0.72), STRAW, 0.48, 0.9, 34, 3)
    c.fx(shapes.twister(AIR, SKY), (1.08, (0, FLOOR, 0.55), (0.3, 0.1, 0.3)), (1.40, (0, FLOOR, 0.60), (0.8, 1.25, 0.8), (0, 500, 0)), (2.1, (0, FLOOR + 0.2, 0.65), (1.1, 1.4, 1.1), (0, 900, 0), "lin"), fade=[(1.08, 0.3), (1.3, 0.6), (1.7, 0.5), (2.1, 0)])
    leaves(c, 1.1, 2.4, (0, FLOOR, 0.5), (0, 0.5, 0.6), 0.45, 0.8, 5, 700)
    pw.dust(c, 1.10, (0, FLOOR, 0.45), DUST, 0.6, 1.0, 6, 10, 0.4)
    c.dark((0, 0), (0.6, 0.2), (1.4, 0.35), (2.2, 0))
    return c.hit(0.29, 0.4).hit(0.73, 0.5).hit(1.34, 0.85)


def whirlwind():
    """He winds the wheel up, points: a whirlwind walks to the rival and keeps him."""
    c = Clip("power_1", ("The whirlwind that walks", "Le tourbillon qui marche"), "power", 3.8, active=[(1.35, 2.7)])
    c.foe(0, 1.05)
    c.key(0.40, "io", at=(0, -0.03, -0.02), chest=(-4, -20, 0), hips=(0, -10, 0), head=(0, 28, 0), arm_l=(80, 20, 96, 6), fingers_l=OPEN, **UP).key(0.80, "io", chest=(-8, -26, 0), head=(-2, 34, 0))
    c.key(0.98, "snap", at=(0, -0.04, 0.06), chest=(10, 24, 0), hips=(6, 12, 0), head=(-6, -30, 0), arm_r=(92, 14, 92, 0), hand_r=(58, 0, 0), grip_r=(0, 0, 0, 0), arm_l=(50, 120, 60, 110), foot_l=(0, 0, 0.06, 0), squash=0.02)
    c.key(1.7, "io", chest=(6, 18, 0), at=(0, -0.03, 0.04)).key(2.0, "io", arm_r=(110, 20, 120, 0)).key(2.3, "io", arm_r=(120, 30, 135, 0), head=(-10, -26, 0))
    c.key(3.1, "io", **STAND).key(3.8)
    turning(c, (0, 0), (0.95, 6), (2.6, 16), (3.8, 17))
    wheel(c, 0.2, 2.9, 0.20)
    c.wake(AIR, 0.84, 1.04, *RIM)
    m = shapes.twister(AIR, SKY)
    way = [(1.0, 0.0, 0.42, 0.25), (1.18, 0.20, 0.62, 0.65), (1.36, -0.10, 0.90, 0.95), (1.55, 0.0, 1.05, 1.10), (2.6, 0.0, 1.05, 1.20), (3.1, 0.1, 1.15, 1.35)]
    for k in range(2):
        c.fx(m, *[(t, (x, FLOOR, z), (s * (1 + 0.35 * k), 1.15 * s, s * (1 + 0.35 * k)), (0, (900 if k == 0 else -640) * (t - 1.0), 5 * np.sin(6 * t)), "lin") for t, x, z, s in way], fade=[(1.0, 0), (1.2, 0.60 - 0.25 * k), (2.6, 0.5 - 0.2 * k), (3.1, 0)])
    leaves(c, 1.05, 3.2, (0, FLOOR, 0.5), (0, FLOOR + 0.2, 1.05), 0.50, 1.1, 6, 1400, 22)
    for k, t in enumerate((1.0, 1.4, 1.9)):
        pw.dust(c, t, (0, FLOOR, 0.45 + 0.3 * k), DUST, 0.45 + 0.1 * k, 1.1, 12 + k, 9, 0.4)
    for k in range(4):
        t = 1.50 + 0.32 * k
        pw.impact(c, t, ((-0.1, 0.5, 1.0), (0.1, 0.7, 1.0), (-0.05, 0.85, 1.0), (0.0, 0.7, 1.0))[k], AIR, 0.24 + 0.06 * k, 0.4, 18, k)
        c.hit(t, 0.3 + 0.15 * k)
    lamp(c, SKY, 1.0, 3.0, (0.3, 0.9, 1.4), 0.45)
    c.dark((0, 0), (0.6, 0.3), (2.6, 0.35), (3.2, 0))
    return c


def headwind():
    """The wheel before him, faster than the eye: nobody walks against it."""
    c = Clip("power_2", ("Headwind", "Vent de face"), "power", 3.4, active=[(0.70, 2.3)])
    c.foe(0, 1.0)
    c.key(0.30, "io", at=(0, -0.02, -0.03), chest=(-4, 0, 0), head=(4, 0, 0), arm_l=(60, 30, 90, 0), fingers_l=0.5, **UP)
    c.key(0.66, "snap", at=(0, -0.05, 0.04), hips=(8, 0, 0), chest=(6, 0, 0), head=(-6, 0, 0), arm_l=(84, 20, 92, 0), fingers_l=OPEN, foot_l=(0.02, 0, 0.07, 0), foot_r=(-0.02, 0, -0.07, 0), squash=-0.03, **FRONT)
    for k in range(6):
        c.key(0.92 + 0.26 * k, "io", at=(0, -0.05 - 0.004 * (k % 2), 0.04 - 0.006 * k), chest=(6 + 1.5 * (k % 2), 0, 0))
    c.key(2.85, "io", **STAND).key(3.4)
    turning(c, (0, 0), (0.6, 3), (2.4, 21), (3.4, 23))
    wheel(c, 0.4, 2.7, 0.30)
    at = ("hand_r", held(HUB))
    for k in range(3):
        c.fx(fx.swirl((AIR, SKY, STRAW)[k], 1.4, 1.0, 0.16, 0.75, 4), (0.68 + 0.1 * k, (0, 0.62, 0.42), (0.4, 0.1, 0.4), (90, 0, 120 * k)), (1.1 + 0.1 * k, (0, 0.62, 0.42), (0.9, 0.9, 0.9), (90, 0, 120 * k + 260)), (2.3, (0, 0.62, 0.42), (1.0, 1.05, 1.0), (90, 0, 120 * k + 1100), "lin"), (2.7, (0, 0.62, 0.7), (1.3, 1.1, 1.3), (90, 0, 120 * k + 1250)),
             draw=[(0.68, -0.1, 0), (1.1, -0.1, 1.1), (2.3, 0.0, 1.1), (2.7, 1.1, 1.1)], fade=[(0.68, 0.7), (2.3, 0.6), (2.7, 0)])
    r = np.random.default_rng(2)
    for k in range(14):                                                                 # lines of air that leave towards the rival
        a, q, t = r.uniform(0, 6.28), r.uniform(0.12, 0.55), 0.72 + 0.115 * k
        x, y = q * np.cos(a), 0.62 + 0.8 * q * np.sin(a)
        c.fx(fx.streak(AIR), (t, (x, y, 0.45), (0.05, 3, 3), (0, -90, 0)), (t + 0.18, (1.1 * x, y, 0.95), (0.45, 4, 4), (0, -90, 0), "lin"), (t + 0.36, (1.3 * x, y, 1.6), (0.1, 2, 2), (0, -90, 0), "lin"), fade=[(t, 0), (t + 0.08, 0.7), (t + 0.36, 0)])
    leaves(c, 0.75, 2.8, (0, 0.40, 0.5), (0, 0.35, 1.7), 0.6, 0.7, 8, 300, 18)
    for k in range(3):
        t = 0.95 + 0.48 * k
        pw.shock(c, t, (0, 0.62, 0.50), AIR, 0.9, 0.5, (90, 0, 0))
        pw.impact(c, t + 0.05, ((0.08, 0.6, 0.95), (-0.08, 0.7, 0.95), (0, 0.6, 0.95))[k], AIR, 0.26, 0.35, 16, k)
        c.hit(t + 0.05, 0.35, "block")
    pw.dust(c, 0.75, (0, FLOOR, 0.6), DUST, 0.8, 1.8, 5, 12, 0.35)
    c.dark((0, 0), (0.7, 0.25), (2.3, 0.25), (3.0, 0))
    return c.hit(0.68, 0.4, "land")


def cyclone():
    """The wheel goes up, and the whole sky begins to turn with it. He is the eye."""
    c = Clip("ultimate", ("The eye of the cyclone", "L'œil du cyclone"), "ultimate", 6.6, startup=2.0, active=[(2.2, 4.9)])
    c.foe(0, 1.15)
    c.key(0.45, "io", at=(0, -0.03, 0), hips=(4, 0, 0), chest=(6, 0, 0), head=(16, 0, 0), arm_l=(60, 30, 104, -40), fingers_l=FIST, **FRONT).key(0.95, "io", head=(12, 0, 0))
    c.key(1.35, "io", at=(0, -0.09, 0), hips=(14, 0, 0), chest=(12, 0, 0), arm_r=(60, 80, 90, 60), arm_l=(60, 90, 70, 90), squash=-0.11)
    c.key(1.95, "out", at=(0, 0.42, 0), tuck=1, turn=360, hips=(-4, 0, 0), chest=(-12, 0, 0), head=(-4, 0, 0), arm_l=(110, 90, 130, 80), fingers_l=OPEN, squash=0.06, foot_r=(0, 0.02, -0.06, 30), foot_l=(0, 0.07, 0.0, 18), **UP)
    for k in range(5):                                                                  # he floats
        c.key(2.4 + 0.42 * k, "io", at=(0.015 * (-1) ** k, 0.46 + 0.035 * (k % 2), 0), turn=360 + 24 * (-1) ** k, hips=(-4, 0, 3 * (-1) ** k), chest=(-10, 0, -3 * (-1) ** k), head=(2, -20 * (-1) ** k, 0))
    c.key(4.40, "io", at=(0, 0.62, 0), turn=360, hips=(-8, 0, 0), chest=(-18, 0, 0), head=(4, 0, 0), arm_r=(170, 30, 190, 10), grip_r=(0, 0, 0, 0), arm_l=(160, 40, 180, 20))
    c.key(4.62, "in", at=(0, 0.0, 0.04), hips=(22, 0, 0), chest=(22, 0, 0), head=(-6, 0, 0), arm_r=(76, 8, 72, 0), hand_r=(62, 0, 0), arm_l=(76, 12, 72, 0), squash=0.07).key(4.68, "snap", at=(0, -0.09, 0.03), tuck=0, squash=-0.16, foot_r=(-0.03, 0, -0.03, 0), foot_l=(0.03, 0, 0.05, 0)).key(4.95, "out", squash=0)
    c.key(5.7, "io", turn=360, **STAND).key(6.6)
    turning(c, (0, 0), (1.4, 5), (4.4, 40), (5.4, 45), (6.6, 46))
    pw.freeze(c, 0.60, (0, 0.95, -0.50), SKY, 0.8)
    wheel(c, 0.3, 4.6, 0.26)
    at = (0, FLOOR, 0)
    m = shapes.twister(AIR, SKY)
    for k, (s, h, n) in enumerate(((2.6, 1.9, 1200), (3.4, 2.1, -760))):               # the great one, round everybody
        c.fx(m, (1.45 + 0.2 * k, at, (0.4 * s, 0.1, 0.4 * s)), (2.4, at, (s, h, s), (0, 0.3 * n, 0)), (4.3, at, (1.05 * s, 1.04 * h, 1.05 * s), (0, n, 0), "lin"), (4.66, (0, FLOOR, 0.5), (0.4 * s, 1.1 * h, 0.4 * s), (0, 1.3 * n, 0), "in"), (5.1, (0, FLOOR, 0.8), (1.5 * s, 0.25, 1.5 * s), (0, 1.5 * n, 0)), fade=[(1.45 + 0.2 * k, 0), (2.2, 0.32 - 0.08 * k), (4.4, 0.34 - 0.08 * k), (4.7, 0.6), (5.1, 0)])
    c.fx(m, (2.0, (0, FLOOR, 1.15), (0.2, 0.1, 0.2)), (2.4, (0, FLOOR, 1.15), (0.9, 1.25, 0.9), (0, 500, 0)), (4.5, (0, FLOOR, 1.15), (1.1, 1.5, 1.1), (0, 3000, 0), "lin"), (4.9, (0, FLOOR, 1.15), (2.2, 0.3, 2.2), (0, 3300, 0)), fade=[(2.0, 0), (2.3, 0.5), (4.6, 0.5), (4.9, 0)])
    for k in range(3):
        c.fx(shapes.petals(LEAF, STRAW, 26, 10 + k, "leaf"), (1.5 + 0.2 * k, at, (0.5, 0.2, 0.5)), (2.5 + 0.2 * k, at, (1.0 + 0.25 * k, 1.5, 1.0 + 0.25 * k), (0, 420, 0)), (4.5, at, (1.1 + 0.25 * k, 1.7, 1.1 + 0.25 * k), (0, 1500 + 200 * k, 0), "lin"), (6.0, (0, FLOOR - 0.1, 0.3), (1.7 + 0.2 * k, 0.8, 1.7 + 0.2 * k), (0, 1650 + 200 * k, 0)), fade=[(1.5 + 0.2 * k, 0), (2.1 + 0.2 * k, 1), (5.3, 1), (6.0, 0)])
    for k in range(4):
        pw.dust(c, 1.6 + 0.6 * k, (0, FLOOR, 0.3 * k), DUST, 1.2, 1.4, 20 + k, 12, 0.35)
    for k in range(6):
        t = 2.35 + 0.34 * k
        a = 2.2 * k
        pw.impact(c, t, (0.14 * np.sin(a), 0.45 + 0.09 * k, 1.12), (AIR, STRAW)[k % 2], 0.30 + 0.03 * k, 0.5 if k % 2 == 0 else 0, 22, k)
        c.hit(t, 0.35)
    c.wake(STRAW, 4.40, 4.72, *RIM)
    pw.impact(c, 4.66, (0, FLOOR + 0.12, 0.95), AIR, 0.95, 1.4, 56, 9)
    for k, col in enumerate((AIR, SKY, STRAW)):
        pw.shock(c, 4.67 + 0.12 * k, (0, FLOOR, 0.8), col, 2.3 - 0.3 * k, 0.8)
    pw.split(c, 4.67, (0, FLOOR, 0.9), SKY, 1.0, 5.9, 4, 12, 0.3)
    pw.dust(c, 4.68, (0, FLOOR, 0.8), DUST, 1.4, 1.4, 9, 13, 0.5)
    lamp(c, SKY, 1.8, 4.6, (0, 1.4, 1.2), 0.55)
    c.view((0.9, 1), (2.0, 1.5), (4.8, 1.5), (5.8, 1))
    c.dark((0.3, 0), (0.6, 0.85), (2.0, 0.6), (4.7, 0.5), (5.8, 0))
    return c.hit(0.60, 0.3, "freeze").hit(4.67, 1.0, "slam")


def victory():
    """The staff goes round his hand, the wheel sings, he laughs in the wind."""
    c = Clip("victory", ("Victory: fair wind", "Victoire : bon vent"), "victory", 3.6)
    c.key(0.25, "io", at=(0, -0.03, 0), chest=(4, 10, 0), arm_r=(80, 40, 100, 10), **FREE).key(0.60, "lin", hand_r=(0, 0, 200), arm_r=(90, 50, 110, 20)).key(0.92, "lin", hand_r=(0, 0, 360), arm_r=(130, 70, 150, 40)).key(0.93, "hold", hand_r=(0, 0, 0))
    c.key(1.20, "over", at=(0, 0.03, 0), squash=0.03, hips=(0, 0, -4), chest=(-8, 0, 5), head=(-10, 0, 7), arm_l=(110, 90, 140, 70), fingers_l=OPEN, foot_l=(0.02, 0, 0.03, 0), **UP)
    for k in range(3):
        c.key(1.55 + 0.4 * k, "io", at=(0, 0, 0), squash=0, chest=(-8, 6 * (-1) ** k, 5 * (-1) ** k), head=(-10, 0, 7 * (-1) ** k), hips=(0, 0, -4 * (-1) ** k))
    c.key(3.1, "io", **STAND).key(3.6)
    turning(c, (0, 0), (1.1, 4), (2.6, 13), (3.6, 15))
    c.wake(AIR, 0.30, 1.05, *RIM)
    wheel(c, 0.8, 3.0, 0.22)
    gust(c, 1.05, (0, FLOOR, 0), 1.0, 1.0)
    gust(c, 1.7, (0, FLOOR, 0), 1.15, 1.1, STRAW, 90, 1.1, 0.6)
    c.fx(shapes.petals(LEAF, STRAW, 28, 9, "leaf"), (1.05, (0, FLOOR, 0), (0.3, 0.3, 0.3)), (1.8, (0, FLOOR, 0), (0.75, 1.2, 0.75), (0, 260, 0)), (3.4, (0, FLOOR, 0), (1.05, 1.1, 1.05), (0, 620, 0), "lin"), fade=[(1.05, 0), (1.3, 1), (2.9, 1), (3.4, 0)])
    lamp(c, SKY, 0.9, 3.1, (0.2, 1.1, 0.8), 0.4)
    return c.hit(1.12, 0.35, "flare")


def sign(c, t):
    gust(c, t, (0, FLOOR, 0), 1.0, 0.9)
    pw.shock(c, t, (0, FLOOR, 0), AIR, 1.4)
    wheel(c, t - 0.1, t + 1.3, 0.22)
    burst(c, t, (0, 0.5, -0.05), LEAF, shapes.petals(LEAF, STRAW, 22, 5, "leaf"), 0.95, 1.5, 200)


LOOK = dict(colours=(SKY, STRAW), floor=FLOOR, dust=DUST, sign=sign, tall=1.05, pose=dict(chest=(-8, 0, 0), head=(-6, 0, 5), arm_l="rest", fingers_l="rest", **UP), **scout.STAFF)
MORE = [turning(c, (0, 0), (1.6, 7), (c.length - 0.9, 12), (c.length, 13)) for c in common.entrances(LOOK, ("Entrance: tailwind", "Entrée : vent dans le dos"), ("Entrance: the gust", "Entrée : la bourrasque"), ("Entrance: the open window", "Entrée : la fenêtre ouverte"))]


def clips():
    return [idle(), entrance(), *MORE, combo(), whirlwind(), headwind(), cyclone(), common.hit(), scout.down(), victory()]
