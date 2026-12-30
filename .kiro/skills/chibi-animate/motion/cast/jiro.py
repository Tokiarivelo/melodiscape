"""Jiro, "the light" (generation 12, fourth scout): a bronze lamp that dazzles, heals and, once in a fight, becomes the sun. Places in GLB units."""
import numpy as np

from .. import fx, shapes
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from . import common, scout
from .scout import FIST, FLOOR, HANDS, OPEN, POINT, SPRINGS, STAND, held, lamp

STANCE = dict(arm_l=(12, 80, 84, -16), fingers_l=0.9)
SKELETON, PARTS, FACE, SEW = scout.skeleton((-41, 0, -110), STANCE), scout.parts(True), scout.FACE, scout.SEW

SUN, AMBER, PALE, BRONZE, DUST = lin(255, 214, 110), lin(255, 150, 50), lin(255, 246, 214), lin(170, 110, 60), lin(196, 170, 136)
LAMP = ("prop", held((-41, 0, -105), False))
SWING = ("prop", held((-10, 0, -20), False), held((-70, 0, -200), False))
GRIP = held((0, 0, 0), False)
BRIM = dict(arm_l=(136, 60, 176, -30), fingers_l=(0.5, 0.6, 0.7, 0.8, 0.2))
HIGH = (120, 82, 134, 76)


def shine(c, a, b, size=0.18, power=0.5, colour=SUN, seen=0.85):
    c.fx(fx.orb(colour), (a, (0, 0, 0), 0.3 * size), (a + 0.15, (0, 0, 0), size), (b - 0.15, (0, 0, 0), size), (b, (0, 0, 0), 0.3 * size), follow=LAMP, fade=[(a, 0), (a + 0.15, seen), (b - 0.15, seen), (b, 0)])
    if power:
        c.light(colour, (a, (0, 0.04, 0.2), 0), (a + 0.15, (0, 0.04, 0.2), power), (b - 0.15, (0, 0.04, 0.2), power), (b, (0, 0.04, 0.2), 0), follow=LAMP)


def fireflies(c, t0, t1, at, wide, high, n=20, seed=0, turn=240):
    x, y, z = at
    c.fx(fx.motes(SUN, n, seed), (t0, at, (0.3 * wide, 0.2 * high, 0.3 * wide)), (t0 + 0.4 * (t1 - t0), at, (wide, high, wide), (0, 0.5 * turn, 0)), (t1, (x, y + 0.12, z), (1.1 * wide, high, 1.1 * wide), (0, turn, 0), "lin"), fade=[(t0, 0), (t0 + 0.25, 1), (t1 - 0.4, 1), (t1, 0)])


def idle():
    c = common.idle(("Guard: the lamp is low", "Garde : la lampe en veilleuse"))
    c.fx(fx.orb(AMBER, False), (0, (0, 0, 0), 0.09), (2.4, (0, 0, 0), 0.115, None, "io"), (4.8, (0, 0, 0), 0.09, None, "io"), follow=LAMP, fade=[(0, 0.4), (2.4, 0.6), (4.8, 0.4)])
    return c


def entrance():
    """The stage is black. A beam looks for somebody, passes, comes back: him, his hat over his eyes."""
    c = Clip("entrance", ("Entrance: in the beam", "Entrée : dans le faisceau"), "entrance", 4.4)
    c.keys = [(0, dict(head=(24, 0, 0), chest=(4, 0, 0), arm_r="rest", grow=-1, **BRIM), "io")]
    c.key(0.62, "hold").key(0.64, "lin", grow=0).key(1.9, "io", head=(24, 0, 0)).key(2.25, "over", head=(-6, 0, 4), chest=(-5, 0, 0), arm_l=(146, 62, 172, -10)).key(2.7, "io", head=(-5, 0, 5))        # he lifts the brim
    c.key(2.95, "io", arm_r=HIGH, chest=(-6, -8, 0), arm_l="rest", fingers_l="rest").key(3.5, "io", chest=(-5, -6, 0)).key(4.0, "io", **STAND).key(4.4)
    c.fx(fx.beam(PALE, 1, 1, False), (0.08, (-1.3, FLOOR, 0.1), (0.36, 2.6, 0.36)), (0.60, (1.0, FLOOR, 0.1), (0.36, 2.6, 0.36), None, "io"), (1.05, (-0.25, FLOOR, 0), (0.38, 2.6, 0.38), None, "io"), (1.25, (0, FLOOR, 0), (0.42, 2.6, 0.42), None, "io"), (2.9, (0, FLOOR, 0), (0.44, 2.6, 0.44), None, "lin"), (3.4, (0, FLOOR, 0), (0.7, 2.6, 0.7)), fade=[(0.08, 0), (0.2, 0.55), (1.3, 0.42), (2.9, 0.40), (3.4, 0)])
    c.fx(fx.pool(PALE), (0.08, (-1.3, FLOOR, 0.1), 0.42), (0.60, (1.0, FLOOR, 0.1), 0.42, None, "io"), (1.05, (-0.25, FLOOR, 0), 0.46, None, "io"), (1.25, (0, FLOOR, 0), 0.5, None, "io"), (2.9, (0, FLOOR, 0), 0.55, None, "lin"), (3.4, (0, FLOOR, 0), 0.9), fade=[(0.08, 0), (0.2, 0.9), (2.9, 0.7), (3.4, 0)])
    c.light(PALE, (0.08, (-1.2, 1.5, 0.9), 0), (0.2, (-1.2, 1.5, 0.9), 0.4), (0.60, (1.0, 1.5, 0.9), 0.4), (1.15, (0, 1.6, 0.9), 0.95), (2.9, (0, 1.6, 0.9), 0.85), (3.4, (0, 1.6, 0.9), 0))
    shine(c, 2.85, 4.2, 0.22, 0.6)
    pw.impact(c, 2.92, (0, 0, 0), SUN, 0.42, 0.0, 22, 3, LAMP)
    fireflies(c, 2.9, 4.3, (0, FLOOR, 0), 0.8, 1.3, 24, 2)
    c.dark((0, 0.95), (2.7, 0.9), (3.2, 0.5), (4.1, 0))
    return c.hit(2.25, 0.2, "tick").hit(2.92, 0.35, "flare")


def combo():
    """A straight, the lamp in the ribs, the lamp from above."""
    c = Clip("combo", ("Combo: fist, bronze, bronze", "Combo : poing, bronze, bronze"), "attack", 2.6, active=[(0.24, 0.34), (0.66, 0.78), (1.42, 1.56)])
    c.foe(0, 0.68)
    c.key(0.14, "io", at=(0, -0.03, -0.02), hips=(2, 14, 0), chest=(2, 24, 0), head=(0, -34, 0), arm_l=(40, 120, 100, 20), arm_r=(48, 60, 80, 40), fingers_l=FIST, foot_l=(0, 0, 0.05, 0))
    c.key(0.24, "snap", at=(0, -0.035, 0.07), hips=(6, -16, 0), chest=(6, -34, 0), head=(0, 44, 0), arm_l=(90, -4, 91, -6), foot_l=(0, 0, 0.10, 0), squash=0.03).key(0.34, "lin")
    c.key(0.52, "io", at=(0, -0.045, 0.02), hips=(4, -26, 0), chest=(4, -36, 0), head=(0, 40, 0), arm_l=(50, 30, 130, 0), arm_r=(70, 120, 80, 110), squash=-0.03)
    c.key(0.68, "snap", at=(0, -0.03, 0.09), hips=(6, 24, 0), chest=(6, 40, 0), head=(0, -44, 0), arm_r=(80, 20, 92, -30), foot_r=(0, 0, 0.06, 0), squash=0.03).key(0.78, "lin")
    c.key(1.06, "io", at=(0, -0.07, 0), hips=(6, -10, 0), chest=(4, -24, 0), head=(-6, 20, 0), arm_r=(130, 120, 150, 110), arm_l=(90, 20, 100, 0), squash=-0.08, foot_r=(0, 0, 0, 0))
    c.key(1.28, "out", at=(0, 0.16, 0.03), tuck=1, chest=(-14, -10, 0), hips=(-6, 0, 0), arm_r=(178, 40, 196, 20), squash=0.07, foot_r=(0, 0.02, -0.06, 30), foot_l=(0, 0.05, -0.02, 20))
    c.key(1.42, "in", at=(0, 0.0, 0.08), chest=(24, 14, 0), hips=(20, 6, 0), head=(-6, -10, 0), arm_r=(70, 4, 60, -4), arm_l=(60, 110, 70, 110), squash=0.04).key(1.48, "snap", at=(0, -0.085, 0.07), tuck=0, squash=-0.12, foot_r=(0, 0, 0.0, 0), foot_l=(0, 0, 0.06, 0)).key(1.7, "out", squash=0)
    c.key(2.15, "io", **STAND).key(2.6)
    shine(c, 0.1, 2.3, 0.15, 0.35)
    c.wake(BRONZE, 0.52, 0.74, *SWING).wake(SUN, 1.22, 1.48, *SWING)
    pw.impact(c, 0.25, (0.02, 0.70, 0.60), PALE, 0.26, 0.4, 16, 2)
    pw.impact(c, 0.69, (0.0, 0.58, 0.62), AMBER, 0.36, 0.45, 24, 4)
    pw.impact(c, 1.45, (0, 0.26, 0.62), SUN, 0.58, 1.1, 40, 3)
    pw.shock(c, 1.46, (0, FLOOR, 0.55), SUN, 1.2)
    pw.dust(c, 1.46, (0, FLOOR, 0.55), DUST, 0.7, 1.0, 5, 10, 0.4)
    c.dark((0, 0), (0.6, 0.3), (1.4, 0.5), (2.1, 0))
    return c.hit(0.25, 0.35).hit(0.69, 0.5).hit(1.45, 0.95)


def dazzle():
    """He opens the lamp: a beam as wide as a door, and the rival is a shadow in it."""
    c = Clip("power_1", ("Full beam", "Pleins feux"), "power", 3.4, active=[(0.90, 2.1)])
    c.foe(0, 1.05)
    c.key(0.40, "io", at=(0, -0.03, -0.02), hips=(2, -10, 0), chest=(2, -16, 0), head=(8, 16, 0), arm_r=(60, 30, 90, 0), arm_l=(66, 20, 108, -30), fingers_l=0.2, foot_l=(0, 0, 0.05, 0))
    c.key(0.72, "io", chest=(4, -20, 0), head=(12, 18, 0), at=(0, -0.045, -0.03), squash=-0.03)
    c.key(0.90, "snap", at=(0, -0.03, 0.05), hips=(4, 8, 0), chest=(0, 14, 0), head=(-2, -14, 0), arm_r=(100, 6, 104, 0), arm_l=(70, 110, 90, 110), fingers_l=OPEN, squash=0.03)
    for k in range(4):
        c.key(1.15 + 0.26 * k, "io", at=(0, -0.032 + 0.006 * (k % 2), 0.045 - 0.008 * k), chest=(-2 * (k % 2), 14, 0))
    c.key(2.7, "io", **STAND).key(3.4)
    c.fx(fx.orb(SUN), (0.35, (0, 0, 0), 0.04), (0.86, (0, 0, 0), 0.20, None, "in"), (0.94, (0, 0, 0), 0.34), (2.0, (0, 0, 0), 0.26, None, "io"), (2.3, (0, 0, 0), 0.04), follow=LAMP, fade=[(0.35, 0.3), (0.86, 1), (2.0, 1), (2.3, 0)])
    m = ("prop", GRIP)
    for k in range(2):
        c.fx(fx.cone(PALE if k else SUN, 0.42 - 0.14 * k, 1.0), (0.90, (-0.02, -0.08, 0.03), (0.05, 0.05, 0.2)), (1.02, (-0.02, -0.08, 0.03), (1.0, 1.0, 1.7)), (2.0, (-0.02, -0.08, 0.03), (1.08, 1.08, 1.75), (0, 0, 60), "lin"), (2.25, (-0.02, -0.08, 0.03), (0.1, 0.1, 1.75)), follow=m, fade=[(0.90, 0.5), (1.0, 1), (2.0, 0.9), (2.25, 0)])
    pw.shock(c, 0.92, (-0.12, 0.60, 0.42), SUN, 0.7, 0.5, (90, 0, 0))
    for k in range(4):
        t = 1.04 + 0.27 * k
        pw.impact(c, t, ((-0.06, 0.70, 0.98), (0.08, 0.58, 0.98), (-0.04, 0.55, 0.98), (0.0, 0.66, 0.98))[k], PALE, 0.22 + 0.05 * k, 0.0, 16, k)
        c.hit(t, 0.3 + 0.12 * k)
    c.light(PALE, (0.88, (0, 0.75, 0.75), 0), (0.98, (0, 0.75, 0.75), 1.1), (2.0, (0, 0.75, 0.75), 0.9), (2.3, (0, 0.75, 0.75), 0))
    pw.dust(c, 1.0, (0, FLOOR, 1.05), DUST, 0.6, 1.4, 4, 10, 0.35)
    c.dark((0, 0), (0.6, 0.7), (1.0, 0.55), (2.1, 0.55), (2.8, 0))
    return c


def heal():
    """The lamp on the ground of his hand: a hundred small lights come and make a house of light round him."""
    c = Clip("power_2", ("The house of fireflies", "La maison des lucioles"), "power", 3.8, active=[(0.80, 2.8)])
    c.foe(0, 1.10)
    c.key(0.45, "io", at=(0, -0.03, 0), hips=(4, 0, 0), chest=(6, 0, 0), head=(14, 0, 0), arm_r=(56, 24, 92, -8), arm_l=(60, 24, 98, -34), fingers_l=0.1)
    c.key(0.85, "over", at=(0, 0.01, 0), hips=(-3, 0, 0), chest=(-8, 0, 0), head=(-8, 0, 0), arm_r=(130, 70, 146, 50), arm_l=(120, 90, 145, 70), fingers_l=OPEN, squash=0.03).key(1.6, "io", head=(-6, 8, 3), squash=0, chest=(-6, 0, 0)).key(2.3, "io", head=(-6, -8, -3), chest=(-8, 0, 0))
    c.key(3.1, "io", **STAND).key(3.8)
    at = (0, FLOOR, 0)
    shine(c, 0.3, 3.4, 0.22, 0.6)
    fireflies(c, 0.55, 3.5, at, 0.72, 1.35, 34, 4, 420)
    fireflies(c, 0.75, 3.4, at, 0.95, 1.10, 26, 8, -300)
    c.fx(fx.dome(SUN, 0.7), (0.80, at, 0.15), (1.10, at, (0.80, 1.24, 0.82), None, "over"), (2.7, at, (0.80, 1.24, 0.82), (0, 80, 0), "lin"), (3.05, at, (1.1, 1.4, 1.1), (0, 95, 0)), fade=[(0.80, 0), (1.1, 0.75), (2.7, 0.6), (3.05, 0)])
    pw.pillar(c, 0.82, 1.9, at, SUN, 0.34, 2.6, 0.5, 0.45, -1)
    pw.shock(c, 0.85, at, SUN, 1.4, 0.7)
    for k in range(3):
        t = 1.40 + 0.45 * k
        x, y = ((-0.14, 0.72), (0.16, 0.5), (0.02, 0.85))[k]
        pw.impact(c, t, (x, y, 0.80), PALE, 0.22, 0.3, 14, 9 + k)
        pw.shock(c, t, (x, y, 0.80), SUN, 0.35, 0.4, (90, 0, 0))
        c.hit(t, 0.22, "block")
    c.dark((0, 0), (0.6, 0.55), (2.7, 0.5), (3.3, 0))
    return c.hit(0.85, 0.4, "flare")


def midnight():
    """He throws the lamp into the sky. It stays there: it is noon at midnight. Then the sun falls."""
    c = Clip("ultimate", ("The midnight sun", "Le soleil de minuit"), "ultimate", 6.6, startup=2.0, active=[(2.6, 4.7)])
    c.foe(0, 1.20)
    rest = (0, *GRIP, 0, 0, 0)
    c.key(0.40, "io", at=(0, -0.02, 0), chest=(6, 0, 0), head=(20, 0, 0), arm_r=(50, 20, 80, -6), **BRIM).key(0.85, "io", head=(16, 0, 0))
    c.key(1.10, "io", at=(0, -0.09, -0.01), hips=(14, 0, 0), chest=(14, -10, 0), head=(-4, 8, 0), arm_r=(20, 150, 20, 150), arm_l=(60, 40, 90, 20), squash=-0.12, fingers_l=0.4)
    c.key(1.32, "snap", at=(0, 0.06, 0), hips=(-6, 0, 0), chest=(-16, 6, 0), head=(-24, 0, 0), arm_r=(172, 30, 178, 10), arm_l=(60, 90, 80, 80), squash=0.10, free_prop=rest).key(1.33, "hold", free_prop=(1, -0.14, 1.20, 0.10, 0, 0, 0))
    c.key(1.85, "out", at=(0, 0.0, 0), squash=0, free_prop=(1, 0, 2.05, 0.05, 0, 540, 0), arm_r=(150, 60, 160, 40)).key(2.40, "io", head=(-20, 0, 0), arm_r=(160, 40, 170, 20), arm_l=(150, 50, 165, 30), fingers_l=OPEN)
    c.key(2.62, "in", at=(0, -0.04, 0.03), hips=(8, 0, 0), chest=(12, 0, 0), head=(-6, 0, 0), arm_r=(88, 14, 90, 6), arm_l=(88, 14, 90, 6), squash=-0.04, foot_l=(0, 0, 0.05, 0)).key(3.9, "io", chest=(8, 0, 0), at=(0, -0.03, 0.02), free_prop=(1, 0, 2.05, 0.05, 0, 1300, 0))
    c.key(4.15, "io", arm_r=(165, 40, 175, 20), arm_l=(165, 40, 175, 20), chest=(-12, 0, 0), head=(-14, 0, 0), at=(0, 0.01, 0), squash=0.03).key(4.42, "in", arm_r=(74, 10, 70, 0), arm_l=(74, 10, 70, 0), chest=(18, 0, 0), hips=(12, 0, 0), head=(-8, 0, 0), at=(0, -0.07, 0.04), squash=-0.08)
    c.key(4.95, "io", chest=(6, 0, 0), hips=(2, 0, 0), at=(0, 0, 0), squash=0, arm_r=(140, 60, 160, 40), arm_l="rest", fingers_l="rest", head=(-16, 0, 0), free_prop=(1, -0.10, 1.75, 0.10, 0, 1700, 0), foot_l=(0, 0, 0, 0)).key(5.38, "in", free_prop=(1, -0.24, 1.02, 0.14, 0, 1800, 0)).key(5.44, "snap", free_prop=(0, -0.24, 1.0, 0.14, 0, 1800, 0), arm_r=(120, 80, 132, 74), at=(0, -0.02, 0)).key(6.05, "io", **STAND).key(6.6)
    pw.freeze(c, 0.55, (0, 0.95, -0.50), SUN, 0.8)
    shine(c, 0.3, 1.4, 0.2, 0.5)
    high = (0, 2.0, 0.05)
    c.fx(fx.streak(SUN), (1.34, (-0.10, 1.2, 0.1), (0.1, 6, 6), (0, 0, 90)), (1.60, (0, 1.8, 0.05), (0.8, 9, 9), (0, 0, 90)), (1.95, high, (0.1, 4, 4), (0, 0, 90)), fade=[(1.34, 0.4), (1.5, 1), (1.95, 0)])
    c.fx(fx.orb(SUN), (1.55, high, 0.08), (2.05, high, 0.42, None, "over"), (4.1, high, 0.52, None, "lin"), (4.44, (0, 0.55, 1.18), 0.44, None, "in"), (4.75, (0, 0.55, 1.18), 0.95), fade=[(1.55, 0.6), (1.9, 1), (4.44, 1), (4.75, 0)])
    c.fx(fx.star(SUN, 17, 5), (1.80, high, 0.1), (2.10, high, 1.0), (4.1, high, 1.05, (0, 0, 90), "lin"), (4.25, high, 0.4, (0, 0, 100)), fade=[(1.80, 0), (2.1, 0.8), (4.1, 0.75), (4.25, 0)])
    for k in range(2):
        c.fx(fx.ring(PALE if k else AMBER), (2.0 + 0.2 * k, high, 0.1, (90, 0, 0)), (2.6 + 0.2 * k, high, (0.75 + 0.18 * k, 1, 0.75 + 0.18 * k), (90, 0, 0)), (4.05, high, (0.8 + 0.18 * k, 1, 0.8 + 0.18 * k), (90, 0, 0), "lin"), (4.2, high, 0.2, (90, 0, 0)), fade=[(2.0 + 0.2 * k, 0), (2.4, 0.7), (4.0, 0.6), (4.2, 0)])
    for k in range(5):                                                                  # rays that strike like spears
        t = 2.62 + 0.27 * k
        x, z = 0.20 * np.sin(2.4 * k), 1.18 + 0.12 * np.cos(2.4 * k)
        pw.pillar(c, t - 0.05, t + 0.36, (x, FLOOR, z), (SUN, PALE)[k % 2], 0.10 + 0.012 * k, 3.0, 0.0, 1.0, 1, True)
        pw.impact(c, t, (x, FLOOR + 0.05, z), SUN, 0.32 + 0.03 * k, 0.45, 24, k)
        pw.split(c, t, (x, FLOOR, z), AMBER, 0.42, t + 1.4, k, 6, 0.0)
        c.hit(t, 0.4)
    pw.impact(c, 4.44, (0, 0.50, 1.18), PALE, 1.05, 1.5, 64, 9)
    for k, col in enumerate((SUN, AMBER)):
        pw.shock(c, 4.45 + 0.13 * k, (0, FLOOR, 1.18), col, 2.2 - 0.3 * k, 0.8)
    pw.split(c, 4.45, (0, FLOOR, 1.18), AMBER, 1.1, 5.9, 6, 13, 0.4)
    pw.dust(c, 4.46, (0, FLOOR, 1.18), DUST, 1.2, 1.3, 8, 12, 0.4)
    c.light(SUN, (1.7, (0, 1.9, 0.7), 0), (2.2, (0, 1.9, 0.7), 1.1), (4.1, (0, 1.9, 0.7), 1.1), (4.3, (0, 1.9, 0.7), 0))
    shine(c, 5.35, 6.4, 0.2, 0.4)
    c.view((0.9, 1), (1.6, 1.5), (4.7, 1.5), (5.7, 1))
    c.dark((0.2, 0), (0.55, 0.92), (1.8, 0.85), (2.2, 0.35), (4.3, 0.45), (5.8, 0))
    return c.hit(0.55, 0.3, "freeze").hit(4.44, 1.0).hit(5.44, 0.15, "tick")


def victory():
    """He blows on the lamp, tips his hat."""
    c = Clip("victory", ("Victory: good night", "Victoire : bonne nuit"), "victory", 3.6)
    c.key(0.40, "io", at=(0, -0.01, 0), chest=(-4, -8, 0), head=(4, -14, 0), arm_r=(96, 40, 134, 0)).key(0.80, "io", chest=(-8, -8, 0), head=(-4, -14, 0), squash=0.02).key(1.0, "snap", chest=(4, -8, 0), head=(12, -16, 0), squash=-0.01)
    c.key(1.55, "io", chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", squash=0, **BRIM).key(1.95, "io", head=(18, 6, 6), chest=(8, 0, 0), hips=(4, 0, 0)).key(2.35, "over", head=(-4, 6, 7), chest=(-3, 0, 3), hips=(0, 0, -3), arm_l=(148, 70, 160, 20)).key(3.1, "io", **STAND).key(3.6)
    c.look(mouth=[(0.85, 0), (0.95, 0.7), (1.15, 0.6), (1.25, 0)])
    shine(c, 0.15, 1.12, 0.2, 0.6)
    c.fx(shapes.plume(lin(230, 224, 214), 3, 14, 0.5), (1.05, (0, 0.02, 0), (0.25, 0.05, 0.25)), (1.9, (0, 0.05, 0), (0.6, 0.55, 0.6), (0, 60, 0)), (3.0, (0, 0.2, 0), (0.9, 0.7, 0.9), (0, 120, 0), "lin"), follow=LAMP, fade=[(1.05, 0), (1.3, 0.9), (2.2, 0.6), (3.0, 0)])
    fireflies(c, 1.0, 3.4, (0, FLOOR, 0), 0.75, 1.3, 26, 5)
    c.dark((0, 0.0), (0.4, 0.4), (1.05, 0.65), (2.6, 0.5), (3.3, 0))
    return c.hit(1.06, 0.15, "tick")


def sign(c, t):
    pw.impact(c, t, (0, 0, 0), SUN, 0.40, 0.8, 24, 4, LAMP)
    c.fx(fx.star(PALE, 13, 6), (t, (0, 0.95, -0.6), 0.1), (t + 0.35, (0, 0.95, -0.6), 1.1), (t + 1.1, (0, 0.95, -0.6), 1.15, (0, 0, 50), "lin"), (t + 1.4, (0, 0.95, -0.6), 0.3, (0, 0, 60)), fade=[(t, 0), (t + 0.3, 0.32), (t + 1.1, 0.25), (t + 1.4, 0)])
    fireflies(c, t, t + 1.5, (0, FLOOR, 0), 0.8, 1.3, 24, 7)
    pw.shock(c, t, (0, FLOOR, 0), SUN, 1.3)


LOOK = dict(colours=(SUN, AMBER), floor=FLOOR, dust=DUST, sign=sign, tall=1.05, pose=dict(chest=(-6, -6, 0), head=(-4, 4, 4), arm_r=HIGH), **scout.HUNG)
MORE = common.entrances(LOOK, ("Entrance: the last train", "Entrée : le dernier train"), ("Entrance: off the roof", "Entrée : depuis le toit"), ("Entrance: the lit doorway", "Entrée : le seuil éclairé"))


def clips():
    return [idle(), entrance(), *MORE, combo(), dazzle(), heal(), midnight(), common.hit(), common.down(), victory()]
