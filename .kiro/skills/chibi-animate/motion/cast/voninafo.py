"""Voninafo, "the flower of fire" (generation 12, first scout): the red bud of his staff opens, throws, sows. Places in GLB units."""
import numpy as np

from .. import fx, shapes
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from . import common, scout
from .scout import FIST, FLOOR, FREE, HANDS, OPEN, STAND, burst, held, lamp, shot

STANCE = dict(arm_r=(26, 86, 66, 44), grip_r=(1, -102, -56, 84), fingers_l=0.4)
SKELETON, PARTS, FACE, SEW = scout.skeleton(None, STANCE), scout.parts(), scout.FACE, scout.SEW

FIRE, EMBER, HEART, RUBY, SMOKE = lin(255, 104, 24), lin(255, 40, 20), lin(255, 226, 130), lin(214, 20, 40), lin(150, 120, 116)
BUD = ("hand_r", held((0, 0, 250)))
BLADE = ("hand_r", held((0, 0, 60)), held((0, 0, 300)))
FOE = np.array([0, 0.55, 1.0])
UP = dict(arm_r=(138, 88, 158, 80), grip_r=(1, -88, 10, -6))


def fire(c, t, at, high=0.5, long=0.8, seed=0, wide=1.0):
    """A tongue of fire that leaps up and goes out."""
    x, y, z = at
    s = (wide * high, high, wide * high)
    c.fx(shapes.flame(FIRE, HEART, seed % 4), (t, at, (0.5 * s[0], 0.1 * high, 0.5 * s[2])), (t + 0.14, at, s, None, "over"), (t + 0.6 * long, at, (0.9 * s[0], 0.95 * high, 0.9 * s[2]), (0, 40, 0), "lin"), (t + long, (x, y + 0.25 * high, z), (0.3 * s[0], 0.9 * high, 0.3 * s[2]), (0, 70, 0), "in"),
         fade=[(t, 0.4), (t + 0.1, 1), (t + 0.7 * long, 0.9), (t + long, 0)])


def flower(c, t, at, size, long=1.2, turn=60, light=0.0):
    """A blossom of fire: a bud comes out of the ground, opens at once, burns away."""
    x, y, z = at
    c.fx(shapes.blossom(FIRE, RUBY, HEART), (t, at, (0.18 * size, 0.2 * size, 0.18 * size)), (t + 0.10, at, (0.34 * size, 1.35 * size, 0.34 * size), (0, 0.2 * turn, 0)), (t + 0.26, at, (size, 0.95 * size, size), (0, 0.5 * turn, 0), "over"),
         (t + 0.75 * long, at, (1.05 * size, 0.85 * size, 1.05 * size), (0, 0.8 * turn, 0), "lin"), (t + long, at, (0.5 * size, 0.1 * size, 0.5 * size), (0, turn, 0), "in"), fade=[(t, 1), (t + 0.8 * long, 1), (t + long, 0)])
    pw.shock(c, t + 0.22, at, FIRE, 1.7 * size, 0.5)
    fire(c, t + 0.20, (x, y + 0.12 * size, z), 1.1 * size, 0.8 * long, int(10 * t), 0.8)
    if light:
        c.light(FIRE, (t, (x, y + 0.5, z + 0.3), 0), (t + 0.24, (x, y + 0.5, z + 0.3), light), (t + 0.7 * long, (x, y + 0.5, z + 0.3), 0.5 * light), (t + long, (x, y + 0.5, z + 0.3), 0))


def candle(c, a, b, size=0.13):
    """The bud burns between a and b."""
    c.fx(shapes.flame(FIRE, HEART, 1), (a, (0, 0, 0), 0.3 * size), (a + 0.12, (0, 0, 0), size, None, "over"), (b - 0.12, (0, 0, 0), size, (0, 200, 0), "lin"), (b, (0, 0, 0), 0.3 * size, (0, 220, 0)), follow=BUD, fade=[(a, 0), (a + 0.12, 1), (b - 0.12, 1), (b, 0)])


def idle():
    c = common.idle(("Guard: the ember", "Garde : la braise"))
    c.key(1.2, arm_r=(28, 87, 68, 43)).key(3.6, arm_r=(25, 86, 64, 45)).key(4.8, arm_r="rest")
    c.keys.sort(key=lambda k: k[0])
    c.fx(shapes.flame(FIRE, HEART, 2), (0, (0, 0.0, 0), 0.10), (2.4, (0, 0, 0), 0.12, (0, 180, 0), "io"), (4.8, (0, 0, 0), 0.10, (0, 360, 0), "io"), follow=BUD, fade=[(0, 0.8), (1.6, 0.6), (2.4, 0.85), (3.4, 0.6), (4.8, 0.8)])
    return c


def entrance():
    """A bud of fire as tall as he is comes out of the ground; it opens, and he stands in it."""
    c = Clip("entrance", ("Entrance: born from the flower", "Entrée : né de la fleur"), "entrance", 4.0, active=[(1.30, 1.55)])
    c.keys = [(0, dict(grow=-1, at=(0, -0.10, 0), hips=(16, 0, 0), chest=(20, 0, 0), head=(20, 0, 0), arm_r=(40, 20, 100, -20), arm_l=(40, 20, 100, -30), grip_r=(1, -80, 0, 0), fingers_l=FIST, squash=-0.1), "io")]
    c.key(0.80, "hold").key(0.84, "lin", grow=-0.5).key(1.28, "io", grow=0)
    c.key(1.48, "over", at=(0, 0.02, 0), hips=(-4, 0, 0), chest=(-10, 0, 0), head=(-10, 0, 0), arm_l=(120, 80, 150, 60), squash=0.05, fingers_l=OPEN, **UP).key(2.3, "io", chest=(-7, 0, 0))
    c.key(3.0, "io", **STAND).key(4.0)
    at = (0, FLOOR, 0)
    c.fx(shapes.blossom(FIRE, RUBY, HEART), (0.10, at, (0.03, 0.05, 0.03)), (0.62, at, (0.20, 1.10, 0.20), (0, 160, 0)), (1.22, at, (0.24, 1.22, 0.24), (0, 240, 0), "io"), (1.50, at, (0.80, 0.62, 0.80), (0, 300, 0), "over"), (2.9, at, (0.86, 0.46, 0.86), (0, 330, 0), "lin"), (3.4, at, (0.5, 0.03, 0.5), (0, 345, 0), "in"),
         fade=[(0.10, 1), (3.0, 1), (3.4, 0)])
    pw.split(c, 0.08, at, FIRE, 0.7, 1.4, 3, 9, 0.4)
    pw.pillar(c, 0.55, 1.6, at, FIRE, 0.26, 2.4, 0.5, 0.6, -1)
    pw.impact(c, 1.34, (0, 0.55, -0.12), HEART, 0.6, 0.9, 34, 4)
    pw.shock(c, 1.36, at, FIRE, 1.6)
    for k in range(6):
        a = 2 * np.pi * (k + 0.5) / 6
        fire(c, 1.42 + 0.03 * k, (0.62 * np.sin(a), FLOOR, 0.62 * np.cos(a)), 0.34, 0.9, k)
    burst(c, 1.40, (0, 0.5, 0), RUBY, shapes.petals(RUBY, FIRE, 24, 3), 1.0, 1.7)
    candle(c, 1.5, 3.6)
    lamp(c, FIRE, 0.3, 3.2, (0, 0.9, 0.9), 0.7)
    c.dark((0, 0.75), (1.3, 0.75), (2.4, 0.45), (3.3, 0))
    return c.hit(1.36, 0.8, "flare")


def combo():
    """Sweep, sweep back, then the bud comes down like a hammer."""
    c = Clip("combo", ("Combo: three strokes of fire", "Combo : trois traits de feu"), "attack", 2.7, active=[(0.26, 0.38), (0.72, 0.84), (1.50, 1.62)])
    c.foe(0, 0.80)
    c.key(0.16, "io", at=(0, -0.03, -0.02), hips=(2, -20, 0), chest=(0, -30, 0), head=(0, 42, 0), arm_r=(70, 120, 92, 110), foot_l=(0, 0, 0.05, 0), **dict(FREE, hand_r=(50, 0, 0)))
    c.key(0.28, "snap", at=(0, -0.035, 0.06), hips=(4, 16, 0), chest=(4, 34, 0), head=(0, -42, 0), arm_r=(84, 10, 90, -20), hand_r=(78, 0, 0), foot_l=(0, 0, 0.08, 0)).key(0.38, "lin")
    c.key(0.58, "io", chest=(2, 46, 0), arm_r=(80, -10, 96, -60), at=(0, -0.045, 0.02), squash=-0.03)
    c.key(0.74, "snap", at=(0, -0.03, 0.08), hips=(4, -18, 0), chest=(4, -36, 0), head=(0, 44, 0), arm_r=(86, 50, 90, 60), foot_r=(0, 0, 0.06, 0), squash=0.02).key(0.84, "lin")
    c.key(1.12, "io", at=(0, -0.09, 0), hips=(14, 0, 0), chest=(10, 0, 0), head=(-10, 0, 0), arm_r=(120, 40, 160, 20), arm_l=(60, 60, 90, 40), squash=-0.10, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0.02, 0), hand_r=(20, 0, 0))
    c.key(1.34, "out", at=(0, 0.30, 0.03), tuck=1, hips=(-10, 0, 0), chest=(-18, 0, 0), head=(6, 0, 0), arm_r=(172, 20, 196, 0), arm_l=(150, 40, 170, 20), squash=0.08, foot_r=(0, 0.03, -0.08, 40), foot_l=(0, 0.06, -0.05, 30))
    c.key(1.50, "in", at=(0, 0.02, 0.08), hips=(22, 0, 0), chest=(24, 0, 0), arm_r=(80, 6, 76, 0), arm_l=(80, 10, 80, 0), hand_r=(66, 0, 0), squash=0.05).key(1.56, "snap", at=(0, -0.09, 0.06), tuck=0, squash=-0.13, foot_r=(0, 0, 0.02, 0), foot_l=(0, 0, 0.05, 0)).key(1.80, "out", squash=0)
    c.key(2.3, "io", **STAND).key(2.7)
    c.wake(FIRE, 0.14, 0.34, *BLADE).wake(EMBER, 0.58, 0.80, *BLADE).wake(HEART, 1.28, 1.56, *BLADE)
    candle(c, 0.05, 2.4, 0.15)
    pw.impact(c, 0.29, (0.04, 0.66, 0.72), FIRE, 0.30, 0.4, 20, 2)
    pw.impact(c, 0.75, (-0.02, 0.72, 0.72), FIRE, 0.36, 0.35, 22, 4)
    pw.impact(c, 1.54, (0, 0.22, 0.74), HEART, 0.55, 1.1, 40, 3)
    fire(c, 0.30, (0.06, 0.52, 0.76), 0.34, 0.5, 1)
    fire(c, 0.76, (-0.05, 0.56, 0.76), 0.38, 0.5, 2)
    for k in range(5):
        a = 2 * np.pi * k / 5
        fire(c, 1.55 + 0.02 * k, (0.30 * np.sin(a), FLOOR, 0.74 + 0.26 * np.cos(a)), 0.46, 0.8, k)
    pw.shock(c, 1.54, (0, FLOOR, 0.72), FIRE, 1.2)
    pw.split(c, 1.54, (0, FLOOR, 0.72), FIRE, 0.6, 2.4, 4, 9, 0.3)
    c.dark((0, 0), (0.3, 0.25), (1.4, 0.45), (1.6, 0.55), (2.3, 0))
    return c.hit(0.29, 0.4).hit(0.75, 0.5).hit(1.54, 0.95)


def throw():
    """The bud swells, he throws its fire: on the rival it becomes a flower."""
    c = Clip("power_1", ("The seed of fire: it blooms on you", "La graine de feu : elle fleurit sur toi"), "power", 3.4, active=[(1.05, 1.9)])
    c.foe(0, 1.0)
    c.key(0.35, "io", at=(0, -0.04, -0.03), hips=(0, -16, 0), chest=(-4, -26, 0), head=(0, 36, 0), arm_r=(96, 130, 130, 110), arm_l=(80, 6, 92, 0), fingers_l=OPEN, foot_l=(0, 0, 0.06, 0), **FREE)
    c.key(0.80, "io", chest=(-8, -34, 0), head=(0, 42, 0), arm_r=(104, 136, 146, 120), at=(0, -0.05, -0.05), squash=-0.03)
    c.key(1.02, "snap", at=(0, -0.03, 0.07), hips=(6, 14, 0), chest=(10, 26, 0), head=(-4, -34, 0), arm_r=(94, 6, 92, 0), hand_r=(62, 0, 0), arm_l=(40, 120, 60, 110), squash=0.03, foot_r=(0, 0, 0.05, 0)).key(1.5, "io", chest=(8, 22, 0))
    c.key(2.6, "io", **STAND).key(3.4)
    c.fx(fx.orb(FIRE), (0.30, (0, 0, 0), 0.03), (0.95, (0, 0, 0), 0.17, None, "io"), (1.02, (0, 0, 0), 0.05), follow=BUD, fade=[(0.30, 0.4), (0.9, 1), (1.02, 1)])
    c.fx(shapes.flame(FIRE, HEART, 0), (0.30, (0, 0, 0), 0.10), (0.95, (0, 0, 0), 0.34, (0, 200, 0), "io"), (1.04, (0, 0, 0), 0.1, (0, 220, 0)), follow=BUD, fade=[(0.30, 0.6), (0.95, 1), (1.04, 0)])
    pw.rise(c, 0.3, 1.1, (0, FLOOR, 0), FIRE, 0.5, 1.0, 5, 26)
    c.wake(FIRE, 0.86, 1.06, *BLADE)
    a = (-0.10, 0.78, 0.45)
    shot(c, 1.02, 1.26, a, FOE, FIRE, shapes.flame(FIRE, HEART, 3), 0.30)
    shot(c, 1.02, 1.26, a, FOE, HEART, fx.orb(HEART), 0.13, False)
    pw.impact(c, 1.26, tuple(FOE), HEART, 0.44, 0.9, 34, 6)
    flower(c, 1.30, (0, FLOOR, 1.0), 0.62, 1.25, 80, 0.7)
    burst(c, 1.42, (0, 0.45, 1.0), RUBY, shapes.petals(RUBY, FIRE, 20, 8), 0.7, 1.4)
    lamp(c, FIRE, 0.35, 1.05, (-0.3, 0.9, 0.4), 0.5)
    c.dark((0, 0), (0.4, 0.45), (1.2, 0.6), (2.2, 0.45), (2.9, 0))
    return c.hit(1.26, 0.7).hit(1.54, 0.6, "flare")


def ring():
    """The staff planted: twelve torches stand up round him, and whoever is near burns."""
    c = Clip("power_2", ("Ring of torches", "Le cercle des torches"), "power", 3.6, active=[(0.62, 2.7)])
    c.foe(0, 0.95)
    c.key(0.34, "io", at=(0, 0.02, 0), hips=(-4, 0, 0), chest=(-8, 0, 0), head=(-6, 0, 0), arm_l=(110, 90, 140, 80), squash=0.04, fingers_l=OPEN, **UP)
    c.key(0.62, "in", at=(0, -0.055, 0.01), hips=(10, 0, 0), chest=(8, 0, 0), head=(-4, 0, 0), arm_r=(50, 60, 80, 20), grip_r=(1, -90, 0, 0), arm_l=(70, 100, 80, 100), squash=-0.07, foot_l=(0.03, 0, 0.03, 0), foot_r=(-0.03, 0, -0.02, 0))
    c.key(0.9, "out", squash=0).key(1.7, "io", arm_l=(92, 95, 100, 90), at=(0, -0.045, 0)).key(2.4, "io", arm_l=(76, 98, 86, 96)).key(3.1, "over", **STAND).key(3.6)
    at = (0, FLOOR, 0)
    pw.impact(c, 0.62, (-0.24, FLOOR + 0.04, 0.12), HEART, 0.30, 0.8, 24, 3)
    pw.split(c, 0.62, at, FIRE, 0.8, 2.7, 6, 12, 0.4)
    for k in range(12):
        a = 2 * np.pi * (k + 0.5) / 12
        t = 0.66 + 0.035 * k
        x, z = 0.74 * np.sin(a), 0.74 * np.cos(a)
        s = 0.36 + 0.12 * (np.cos(a) < 0)                                               # lower in front: nothing hides him
        c.fx(shapes.flame(FIRE, HEART, k % 4), (t, (x, FLOOR, z), (0.3 * s, 0.05, 0.3 * s)), (t + 0.18, (x, FLOOR, z), (0.9 * s, 1.1 * s, 0.9 * s), None, "over"), (1.7, (x, FLOOR, z), (0.8 * s, 0.9 * s, 0.8 * s), (0, 60, 0), "io"), (2.55, (x, FLOOR, z), (0.95 * s, 1.15 * s, 0.95 * s), (0, 120, 0), "io"), (2.9, (x, FLOOR, z), (0.3 * s, 0.02, 0.3 * s), (0, 140, 0), "in"),
             fade=[(t, 0.4), (t + 0.15, 1), (2.6, 1), (2.9, 0)])
    c.fx(shapes.petals(RUBY, FIRE, 26, 12), (0.7, at, (0.3, 0.2, 0.3)), (1.3, at, (0.62, 1.0, 0.62), (0, 150, 0)), (2.6, at, (0.66, 1.15, 0.66), (0, 470, 0), "lin"), (3.1, at, (1.0, 1.0, 1.0), (0, 520, 0)), fade=[(0.7, 0), (1.0, 1), (2.6, 1), (3.1, 0)])
    c.fx(fx.swirl(FIRE, 1.5, 1.0, 0.50, 0.62, 3), (0.8, at, (1, 0.4, 1)), (2.6, at, (1.05, 1.0, 1.05), (0, 520, 0), "lin"), (2.9, at, (1.3, 1.1, 1.3), (0, 580, 0)), draw=[(0.8, -0.1, 0), (1.4, -0.1, 1.1), (2.4, 0.0, 1.1), (2.9, 1.1, 1.1)], fade=[(0.8, 0.7), (2.6, 0.7), (2.9, 0)])
    for k in range(3):
        t = 1.15 + 0.55 * k
        pw.impact(c, t, ((0.08, 0.5, 0.88), (-0.1, 0.62, 0.88), (0.02, 0.55, 0.88))[k], FIRE, 0.28 + 0.06 * k, 0.4, 20, k)
        c.hit(t, 0.35 + 0.1 * k)
    lamp(c, FIRE, 0.65, 2.9, (0, 0.8, 0.95), 0.6)
    c.dark((0, 0), (0.6, 0.55), (2.4, 0.5), (3.1, 0))
    return c.hit(0.62, 0.6, "slam")


def garden():
    """He sows the ground with one blow: flowers of fire open one after the other up to the rival, and the last one is a garden."""
    c = Clip("ultimate", ("The garden of fire", "Le jardin de feu"), "ultimate", 6.2, startup=1.98, active=[(1.98, 4.4)])
    c.foe(0, 1.35)
    c.key(0.40, "io", at=(0, -0.02, 0), hips=(4, 0, 0), chest=(6, 0, 0), head=(14, 0, 0), arm_r=(56, 20, 104, -10), grip_r=(1, -90, 0, 0), arm_l=(56, 20, 104, -40), fingers_l=FIST)            # both hands before the bud, he blows on the ember
    c.key(1.05, "io", head=(6, 0, 0), at=(0, -0.03, 0)).key(1.30, "io", at=(0, -0.09, 0), hips=(16, 0, 0), chest=(14, 0, 0), arm_r=(60, 90, 100, 60), arm_l=(60, 90, 80, 90), squash=-0.12)
    c.key(1.62, "out", at=(0, 0.58, 0), tuck=1, turn=360, hips=(-8, 0, 0), chest=(-14, 0, 0), head=(-6, 0, 0), arm_r=(165, 40, 176, 10), arm_l=(150, 60, 165, 30), squash=0.10, foot_r=(0, 0.02, -0.06, 35), foot_l=(0, 0.07, -0.02, 20), **FREE)
    c.key(1.78, "io", at=(0, 0.60, 0)).key(1.98, "in", at=(0, 0, 0.04), hips=(24, 0, 0), chest=(22, 0, 0), head=(-6, 0, 0), arm_r=(74, 8, 70, 0), arm_l=(74, 12, 70, 0), hand_r=(64, 0, 0), squash=0.08)
    c.key(2.04, "snap", at=(0, -0.09, 0.03), tuck=0, squash=-0.17, foot_r=(-0.04, 0, -0.03, 0), foot_l=(0.04, 0, 0.05, 0)).key(2.3, "out", squash=0.0)
    c.key(2.75, "io", at=(0, -0.05, 0.02), hips=(10, 0, 0), chest=(8, 0, 0), arm_l=(96, 20, 100, 10), fingers_l=OPEN).key(3.25, "over", at=(0, 0, 0), hips=(-4, 0, 0), chest=(-10, 0, 0), head=(-6, 0, 0), arm_l=(130, 70, 160, 50), **UP)
    c.key(4.6, "io", chest=(-7, 0, 0)).key(5.4, "io", turn=360, **STAND).key(6.2)
    at = (0, FLOOR, 0)
    pw.freeze(c, 0.50, (0, 0.95, -0.50), FIRE, 0.8)
    candle(c, 0.35, 1.95, 0.22)
    pw.rise(c, 0.5, 1.9, at, HEART, 0.6, 1.5, 9, 34)
    c.fx(shapes.petals(RUBY, FIRE, 30, 4), (0.7, at, (0.9, 0.5, 0.9)), (1.7, at, (0.42, 1.4, 0.42), (0, 420, 0), "io"), (2.0, at, (0.2, 0.3, 0.2), (0, 520, 0), "in"), fade=[(0.7, 0), (1.1, 1), (1.9, 1), (2.0, 0)])
    c.wake(HEART, 1.62, 2.02, *BLADE)
    pw.impact(c, 2.0, (0, FLOOR + 0.06, 0.42), HEART, 0.60, 1.4, 44, 4)
    pw.shock(c, 2.0, (0, FLOOR, 0.3), FIRE, 1.9, 0.8)
    pw.split(c, 2.0, (0, FLOOR, 0.35), FIRE, 1.0, 4.4, 2, 12, 0.4)
    for k in range(4):                                                                  # the row that runs to the rival
        x = (0.14, -0.16, 0.14, -0.10)[k]
        flower(c, 2.16 + 0.16 * k, (x, FLOOR, 0.52 + 0.20 * k), 0.24 + 0.03 * k, 2.1 - 0.16 * k, 70, 0)
        c.hit(2.38 + 0.16 * k, 0.25, "flare")
    for k in range(9):                                                                  # and the garden all round
        a = np.radians(np.linspace(58, 302, 9)[k])
        flower(c, 2.55 + 0.07 * ((k * 4) % 9), (1.15 * np.sin(a), FLOOR, 1.15 * np.cos(a)), 0.26 + 0.10 * (k % 2), 2.2, 60 * (-1) ** k, 0)
    flower(c, 3.05, (0, FLOOR, 1.35), 0.85, 1.9, 120, 1.1)
    pw.impact(c, 3.26, (0, 0.62, 1.32), HEART, 0.75, 1.0, 50, 7)
    pw.pillar(c, 3.15, 4.4, (0, FLOOR, 1.35), FIRE, 0.36, 3.0, 0.0, 0.7, -1)
    for k in range(2):
        c.fx(shapes.petals((RUBY, FIRE)[k], (FIRE, HEART)[k], 28, 20 + k), (3.1 + 0.5 * k, (0, 1.3, 0.4), (1.3, 0.8, 1.3)), (5.3 + 0.3 * k, (0, 0.0, 0.4), (1.4, 0.8, 1.4), (0, 100, 0), "lin"), fade=[(3.1 + 0.5 * k, 0), (3.5 + 0.5 * k, 1), (4.9, 1), (5.3 + 0.3 * k, 0)])
    c.view((0.9, 1), (1.7, 1.3), (4.5, 1.35), (5.4, 1))
    lamp(c, FIRE, 2.0, 4.9, (0, 1.0, 1.0), 0.7)
    c.dark((0.2, 0), (0.5, 0.9), (1.95, 0.88), (2.1, 0.5), (4.4, 0.5), (5.4, 0))
    return c.hit(0.50, 0.3, "freeze").hit(2.0, 0.85, "slam").hit(3.28, 1.0, "impact")


def victory():
    """The staff turns in his hand, the bud drops its petals on him."""
    c = Clip("victory", ("Victory: a rain of petals", "Victoire : pluie de pétales"), "victory", 3.6)
    c.key(0.25, "io", at=(0, -0.03, 0), chest=(4, -10, 0), arm_r=(60, 60, 90, 30), **FREE)
    c.key(0.55, "io", arm_r=(90, 60, 110, 30), hand_r=(0, 0, 180)).key(0.85, "lin", arm_r=(130, 60, 150, 20), hand_r=(0, 0, 360)).key(0.86, "hold", hand_r=(0, 0, 0))
    c.key(1.15, "over", at=(0, 0.03, 0), squash=0.03, hips=(0, 0, -4), chest=(-6, 6, 5), head=(-8, 0, 7), arm_l=(50, 104, 60, -70), fingers_l=FIST, foot_l=(0.02, 0, 0.03, 0), **UP)
    for k in range(3):
        c.key(1.45 + 0.4 * k, "io", at=(0, 0.0, 0), head=(-8, 0, 9)).key(1.65 + 0.4 * k, "io", at=(0, 0.018, 0), head=(-8, 0, 3))
    c.key(3.1, "io", **STAND).key(3.6)
    c.wake(FIRE, 0.40, 1.05, *BLADE)
    candle(c, 0.3, 3.2, 0.16)
    pw.impact(c, 1.12, (0, 0.05, 0), HEART, 0.34, 0.6, 24, 4, BUD)
    c.fx(shapes.petals(RUBY, FIRE, 30, 7), (1.12, (-0.1, 1.25, 0), 0.15), (1.5, (0, 1.0, 0), (0.75, 0.6, 0.6), (0, 50, 0)), (3.4, (0, 0.0, 0), (0.85, 0.7, 0.7), (0, 150, 0), "lin"), fade=[(1.12, 1), (2.9, 1), (3.4, 0)])
    lamp(c, FIRE, 0.9, 3.2, (0, 1.1, 0.8), 0.5)
    c.dark((0, 0), (0.8, 0.35), (2.8, 0.3), (3.3, 0))
    return c.hit(1.12, 0.4, "flare")


def sign(c, t):
    flower(c, t, (0, FLOOR, -0.42), 0.55, 1.4, 60, 0.6)
    burst(c, t + 0.10, (0, 0.6, -0.1), RUBY, shapes.petals(RUBY, FIRE, 18, 5), 0.9, 1.5)


LOOK = dict(colours=(FIRE, HEART), floor=FLOOR, dust=SMOKE, sign=sign, tall=1.05, pose=dict(chest=(-8, 0, 0), head=(-6, 0, 0), arm_l=(50, 104, 60, -70), fingers_l=1.0, **UP), **scout.STAFF)
MORE = common.entrances(LOOK, ("Entrance: the fuse", "Entrée : la mèche"), ("Entrance: the falling ember", "Entrée : la braise qui tombe"), ("Entrance: through the ring of fire", "Entrée : à travers le cercle de feu"))


def clips():
    return [idle(), entrance(), *MORE, combo(), throw(), ring(), garden(), common.hit(), scout.down(), victory()]
