"""Lokanga, "the strings" (generation 12, third scout): a harp cut in a horn. What he plucks cuts, and he comes and goes in smoke. Places in GLB units."""
import numpy as np

from .. import fx, shapes
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from . import common, scout
from .scout import FIST, FLOOR, HANDS, OPEN, SPRINGS, STAND, held, lamp

STANCE = dict(fingers_l=0.45)
SKELETON, PARTS, FACE, SEW = scout.skeleton((-70, 0, -120), STANCE), scout.parts(True), scout.FACE, scout.SEW

JADE, IVORY, GOLD, HORN, MIST, NIGHT = lin(80, 235, 180), lin(236, 248, 226), lin(255, 206, 110), lin(66, 40, 34), lin(206, 214, 222), lin(120, 130, 150)
HARP = ("prop", held((-70, 0, -90), False))
EDGE = ("prop", held((-20, 0, -10), False), held((-90, 0, -190), False))
PLAY = dict(arm_r=(62, 40, 104, -14), arm_l=(58, 26, 100, -50))                        # the harp before the chest, the left hand on its strings


def smoke(c, t, at, size=0.7, long=1.2, seed=0, a=0.8):
    """A puff that swallows somebody: round, tall, then thin."""
    x, y, z = at
    for k in range(2):
        c.fx(fx.cloud(MIST if k else NIGHT, 11, seed + k, a), (t, (x, y + 0.10 + 0.32 * k, z), 0.10 * size), (t + 0.16, (x, y + 0.08 + 0.36 * k, z), (0.75 * size, 0.85 * size, 0.75 * size)), (t + long, (x, y + 0.20 + 0.45 * k, z), (1.25 * size, 1.0 * size, 1.25 * size), (0, 40, 0), "lin"), fade=[(t, 1), (t + 0.25 * long, 0.9), (t + long, 0)])


def curls(c, t0, t1, at=(0, 0, 0), n=3, high=1.2, wide=0.45, seed=0, a=1.0):
    """Threads of smoke that climb round a place."""
    for k in range(n):
        q = 2 * np.pi * k / n + seed
        p = (at[0] + wide * np.sin(q), FLOOR, at[2] + wide * np.cos(q))
        c.fx(shapes.plume(MIST, seed + k), (t0 + 0.08 * k, p, (0.35, 0.2 * high, 0.35)), (t0 + 0.5 * (t1 - t0), p, (0.55, high, 0.55), (0, 60, 0)), (t1, (p[0], p[1] + 0.15, p[2]), (0.85, 1.1 * high, 0.85), (0, 120, 0), "lin"), draw=[(t0, -0.1, 0), (t0 + 0.55 * (t1 - t0), -0.1, 1.1), (t1, 0.5, 1.1)], fade=[(t0, a), (t0 + 0.6 * (t1 - t0), a), (t1, 0)])


def blade(c, t0, t1, a, b, colour, size=0.34, lean=0.0, light=0.5):
    """A crescent of sound that flies: it was a string a moment ago."""
    a, b = np.array(a, float), np.array(b, float)
    m = fx.slash(colour, 150, 0.30)
    for k in range(2):
        late = 0.05 * k
        s = size * (1 - 0.22 * k)
        c.fx(m, (t0 + late, a, 0.4 * s, (90, 0, lean)), (t0 + late + 0.06, a + 0.15 * (b - a), s, (90, 0, lean), "lin"), (t1 + late, b, 1.15 * s, (90, 0, lean), "lin"), (t1 + late + 0.10, b + 0.2 * (b - a), 1.35 * s, (90, 0, lean)), fade=[(t0 + late, 0.4), (t0 + late + 0.05, 1 - 0.4 * k), (t1 + late, 0.9 - 0.4 * k), (t1 + late + 0.10, 0)])
    if light:
        c.light(colour, (t0, a, 0), (t0 + 0.05, a, 0.2 * light), (t1, b, light), (t1 + 0.12, b, 0))


def pluck(c, t, colour=JADE, size=0.28):
    """The strings shake and sing."""
    for k in range(2):
        c.fx(fx.ring(colour), (t + 0.06 * k, (0, 0, 0), 0.03, (90, 20, 0)), (t + 0.06 * k + 0.35, (0, 0, 0), (size, 1, size), (90, 20, 0)), follow=HARP, fade=[(t + 0.06 * k, 1), (t + 0.06 * k + 0.35, 0)])


def idle():
    c = common.idle(("Guard: the last note", "Garde : la dernière note"))
    curls(c, 0.2, 4.6, (-0.28, 0, -0.10), 1, 0.95, 0.10, 4, 0.55)
    return c


def entrance():
    """Smoke comes along the ground, climbs, takes his shape; one chord and it goes."""
    c = Clip("entrance", ("Entrance: made of smoke", "Entrée : fait de fumée"), "entrance", 4.2)
    c.keys = [(0, dict(grow=-1, at=(0, -0.02, 0), head=(18, 0, 0), chest=(8, 0, 0), arm_l=(20, 60, 40, 20), **{k: v for k, v in PLAY.items() if k == "arm_r"}), "io")]
    c.key(1.22, "hold").key(1.24, "lin", grow=0).key(1.75, "io", head=(16, 0, 0), arm_l=PLAY["arm_l"], fingers_l=0.3)
    c.key(2.0, "io", arm_l=(64, 10, 108, -64), fingers_l=0.1, head=(10, 0, 0)).key(2.12, "snap", arm_l=(70, 74, 92, 40), chest=(-6, 10, 0), head=(-6, -6, 0), at=(0, 0, 0), fingers_l=OPEN).key(2.7, "io", arm_l=(84, 86, 104, 60), chest=(-8, 12, 0))
    c.key(3.5, "io", **STAND).key(4.2)
    for k in range(5):
        a = 2 * np.pi * k / 5 + 0.4
        c.fx(fx.cloud(MIST, 9, k, 0.55), (0.05 * k, (1.5 * np.sin(a), FLOOR, 1.5 * np.cos(a)), (0.35, 0.10, 0.35)), (1.05, (0.12 * np.sin(a), FLOOR + 0.15 * k, 0.12 * np.cos(a)), (0.42, 0.30, 0.42), (0, 160, 0), "io"), (2.05, (0, FLOOR + 0.17 * k, 0), (0.44, 0.34, 0.44), (0, 260, 0), "lin"), (2.65, (0.5 * np.sin(a), FLOOR + 0.1 + 0.2 * k, 0.5 * np.cos(a)), (0.75, 0.4, 0.75), (0, 300, 0)), fade=[(0.05 * k, 0), (0.3 + 0.05 * k, 0.8), (1.5, 1), (2.08, 0.8), (2.65, 0)])
    curls(c, 0.3, 2.6, n=4, high=1.5, wide=0.40, seed=2)
    pluck(c, 2.10, GOLD, 0.5)
    pw.impact(c, 2.10, (0, 0, 0), JADE, 0.30, 0.7, 18, 2, HARP)
    pw.shock(c, 2.12, (0, 0.55, 0), JADE, 1.6, 0.8)
    pw.shock(c, 2.24, (0, FLOOR, 0), IVORY, 1.5, 0.8)
    lamp(c, JADE, 0.3, 3.2, (0.4, 1.1, 0.8), 0.55)
    c.dark((0, 0.8), (1.9, 0.75), (2.3, 0.4), (3.4, 0))
    return c.hit(2.12, 0.45, "flare")


def combo():
    """The harp cuts twice, the boot does the rest."""
    c = Clip("combo", ("Combo: bow, bow, boot", "Combo : archet, archet, botte"), "attack", 2.5, active=[(0.26, 0.38), (0.66, 0.78), (1.28, 1.42)])
    c.foe(0, 0.72)
    c.key(0.16, "io", at=(0, -0.03, 0), chest=(2, -28, 0), hips=(0, -16, 0), head=(0, 40, 0), arm_r=(80, 130, 90, 120), foot_l=(0, 0, 0.05, 0), arm_l=(50, 50, 110, 0), fingers_l=FIST)
    c.key(0.28, "snap", at=(0, -0.03, 0.06), chest=(4, 34, 0), hips=(4, 16, 0), head=(0, -42, 0), arm_r=(88, 10, 92, -30)).key(0.38, "lin").key(0.52, "io", chest=(2, 44, 0), arm_r=(96, -20, 104, -70), at=(0, -0.045, 0.02))
    c.key(0.68, "snap", at=(0, -0.03, 0.08), chest=(2, -32, 0), hips=(2, -16, 0), head=(0, 40, 0), arm_r=(92, 60, 94, 70), squash=0.02).key(0.78, "lin")
    c.key(1.04, "io", at=(0, -0.05, 0), chest=(8, 20, 0), hips=(0, 20, 0), head=(0, -20, 0), arm_r=(40, 120, 60, 110), arm_l=(60, 90, 90, 70), squash=-0.04, foot_r=(0, 0.05, -0.08, 30))
    c.key(1.30, "snap", at=(0, 0.01, 0.03), chest=(-20, -14, 0), hips=(-14, -16, 0), head=(14, 20, 0), foot_r=(0.06, 0.30, 0.36, -50), arm_r=(60, 130, 70, 130), squash=0.03).key(1.42, "lin")
    c.key(1.66, "io", foot_r=(0, 0.04, 0.10, 0), hips=(0, 0, 0), chest=(4, 0, 0), at=(0, -0.03, 0)).key(2.05, "io", **STAND).key(2.5)
    c.wake(JADE, 0.16, 0.34, *EDGE).wake(IVORY, 0.52, 0.74, *EDGE).wake(GOLD, 1.12, 1.36, "foot_r", (-0.083, 0.15, 0.02), (-0.10, 0.055, 0.10))
    pw.impact(c, 0.29, (0.04, 0.66, 0.66), JADE, 0.32, 0.4, 20, 2)
    pw.impact(c, 0.69, (-0.03, 0.70, 0.66), IVORY, 0.34, 0.35, 22, 4)
    pw.impact(c, 1.31, (0.0, 0.52, 0.62), GOLD, 0.48, 1.0, 36, 3)
    pw.shock(c, 1.31, (0, 0.52, 0.62), JADE, 0.8, 0.45, (90, 0, 0))
    pw.dust(c, 1.33, (0, 0.42, 0.66), MIST, 0.36, 0.8, 3, 9, 0.35)
    c.dark((0, 0), (0.3, 0.25), (1.2, 0.4), (2.1, 0))
    return c.hit(0.29, 0.4).hit(0.69, 0.45).hit(1.31, 0.9)


def cuts():
    """Three strings plucked, three crescents fly; the fourth is a chord."""
    c = Clip("power_1", ("The song that cuts", "Le chant qui tranche"), "power", 3.7, active=[(0.85, 2.05)])
    c.foe(0, 1.05)
    c.key(0.45, "io", at=(0, -0.03, 0), hips=(2, -8, 0), chest=(2, -12, 0), head=(12, 4, 0), fingers_l=0.35, foot_l=(0, 0, 0.05, 0), **PLAY)
    c.key(0.62, "io", arm_l=(64, 10, 112, -66), fingers_l=0.2)
    for k in range(3):
        t = 0.76 + 0.32 * k
        c.key(t, "snap", arm_l=(74, 56 + 10 * k, 90, 30), chest=(2, 6, 0), head=(4, -4, 0), fingers_l=OPEN, squash=0.012).key(t + 0.20, "io", arm_l=(64, 10, 112, -66), chest=(2, -14, 0), head=(8, 6, 0), fingers_l=0.3, squash=0)
        blade(c, t + 0.02, t + 0.24, (0.02, 0.62, 0.40), ((-0.10, 0.70, 0.98), (0.10, 0.55, 0.98), (0.0, 0.66, 0.98))[k], (JADE, IVORY, JADE)[k], 0.34, (24, -30, 8)[k])
        pw.impact(c, t + 0.24, ((-0.10, 0.70, 1.0), (0.10, 0.55, 1.0), (0.0, 0.66, 1.0))[k], JADE, 0.28 + 0.03 * k, 0.45, 20, k)
        pluck(c, t, (JADE, IVORY, GOLD)[k], 0.34)
        c.hit(t + 0.24, 0.4)
    c.key(1.72, "io", arm_l=(120, 60, 150, 20), chest=(-8, -16, 0), head=(-4, 12, 0), at=(0, 0, -0.03)).key(1.86, "snap", arm_l=(70, 80, 78, 70), chest=(10, 14, 0), head=(0, -10, 0), at=(0, -0.05, 0.05), fingers_l=OPEN, squash=-0.04).key(2.3, "io", squash=0)
    c.key(3.0, "io", **STAND).key(3.7)
    pluck(c, 1.86, GOLD, 0.6)
    for k, lean in enumerate((0, 60, -60)):
        blade(c, 1.88, 2.08, (0.0, 0.62, 0.36), (0, 0.62, 1.0), (GOLD, JADE, IVORY)[k], 0.52, lean, 0.7 if k == 0 else 0)
    pw.impact(c, 2.08, (0, 0.62, 1.02), GOLD, 0.60, 1.0, 44, 5)
    pw.shock(c, 2.08, (0, 0.62, 1.0), JADE, 1.1, 0.5, (90, 0, 0))
    c.fx(shapes.notes(JADE, GOLD, 9, 6), (2.08, (0, 0.35, 1.0), 0.1), (2.45, (0, 0.35, 1.0), (0.6, 0.7, 0.4), (0, 40, 0)), (3.1, (0, 0.55, 1.0), (0.7, 0.8, 0.5), (0, 70, 0), "lin"), fade=[(2.08, 1), (2.6, 1), (3.1, 0)])
    c.dark((0, 0), (0.6, 0.45), (2.0, 0.55), (3.0, 0))
    return c.hit(2.08, 0.9)


def double():
    """He is smoke; he is behind you; he is smoke again."""
    c = Clip("power_2", ("Smoke: now here, now there", "Fumée : ici, puis là"), "power", 3.8, active=[(1.05, 1.6)])
    c.foe(0, 0.95)
    c.key(0.30, "io", at=(0, -0.05, 0), hips=(8, 0, 0), chest=(8, 10, 0), head=(6, -8, 0), arm_r=(50, 20, 100, -30), arm_l=(60, 30, 116, -56), fingers_l=0.6, squash=-0.05)
    c.key(0.50, "in", squash=0.12, at=(0, 0.02, 0)).key(0.56, "lin", grow=-1).key(0.58, "hold", slide=(0.0, 1.80), turn=180, squash=0, at=(0, 0, 0), arm_r=(150, 90, 165, 60), chest=(-10, -24, 0), hips=(0, -14, 0), head=(0, 20, 0), arm_l=(60, 60, 90, 40))
    c.key(0.86, "hold").key(0.92, "lin", grow=0).key(1.0, "io", arm_r=(156, 100, 172, 70))
    c.key(1.10, "snap", arm_r=(76, 0, 70, -20), chest=(16, 26, 0), hips=(8, 14, 0), head=(-4, -24, 0), at=(0, -0.045, 0.07), foot_l=(0, 0, 0.08, 0), squash=-0.03).key(1.32, "io")
    c.key(1.50, "snap", arm_r=(94, 60, 96, 70), chest=(4, -30, 0), hips=(2, -16, 0), head=(0, 30, 0), at=(0, -0.03, 0.09)).key(1.86, "io", at=(0, -0.05, 0), foot_l=(0, 0, 0, 0), squash=-0.05)
    c.key(2.02, "in", squash=0.10, at=(0, 0, 0)).key(2.08, "lin", grow=-1).key(2.10, "hold", slide=(0, 0), turn=360, squash=0, hips=(0, 0, 0), chest=(6, 0, 0), head=(12, 0, 0), arm_r=(24, 100, 40, 80), arm_l=(40, 100, 50, 90))
    c.key(2.36, "hold").key(2.42, "lin", grow=0).key(2.75, "over", chest=(-4, 0, 0), head=(-2, 0, 0)).key(3.2, "io", turn=360, **STAND).key(3.8)
    smoke(c, 0.42, (0, FLOOR, 0), 0.66, 1.1, 1)
    smoke(c, 0.78, (0, FLOOR, 1.80), 0.50, 0.55, 4, 0.7)
    smoke(c, 1.94, (0, FLOOR, 1.80), 0.52, 0.6, 7, 0.7)
    smoke(c, 2.28, (0, FLOOR, 0), 0.62, 0.9, 9, 0.7)
    c.fx(fx.streak(MIST), (0.50, (0.35, 0.5, 0.2), (0.1, 8, 8), (0, -90, 0)), (0.74, (0.42, 0.5, 1.3), (0.9, 10, 10), (0, -90, 0), "lin"), (0.92, (0.30, 0.5, 1.75), (0.1, 6, 6), (0, -90, 0)), fade=[(0.50, 0), (0.6, 0.6), (0.92, 0)])
    c.wake(JADE, 0.98, 1.16, *EDGE).wake(IVORY, 1.36, 1.56, *EDGE)
    pw.impact(c, 1.10, (0.05, 0.75, 1.10), JADE, 0.42, 0.8, 30, 3)
    pw.impact(c, 1.50, (-0.04, 0.60, 1.10), GOLD, 0.48, 0.8, 34, 5)
    curls(c, 2.2, 3.7, n=3, high=1.2, wide=0.4, seed=5, a=0.7)
    c.view((0.3, 1), (0.8, 1.2), (2.0, 1.2), (2.7, 1))
    c.dark((0, 0), (0.45, 0.5), (2.0, 0.5), (3.2, 0))
    return c.hit(1.10, 0.6).hit(1.50, 0.75)


def horn():
    """The great harp: it grows out of the smoke behind the rival, and he plays it with his whole arm."""
    c = Clip("ultimate", ("The great harp", "La grande harpe"), "ultimate", 6.6, startup=2.0, active=[(2.2, 4.75)])
    c.foe(0, 1.10)
    c.key(0.45, "io", at=(0, -0.02, 0), chest=(4, -6, 0), head=(14, 0, 0), fingers_l=0.3, **PLAY).key(0.95, "io", head=(10, 0, 4), arm_l=(64, 10, 112, -66))
    c.key(1.30, "io", at=(0, -0.05, 0), hips=(8, 0, 0), chest=(10, 0, 0), arm_r=(50, 80, 80, 60), arm_l=(50, 80, 80, 60), squash=-0.06).key(1.70, "over", at=(0, 0.02, 0), hips=(-5, 0, 0), chest=(-12, 0, 0), head=(-8, 0, 0), arm_r=(140, 84, 160, 60), arm_l=(140, 84, 160, 60), squash=0.05, fingers_l=OPEN).key(2.0, "io", squash=0)
    beats = (2.20, 2.65, 3.10, 3.55)
    for k, t in enumerate(beats):                                                       # one arm, then the other, sweeps the air as if the strings were before him
        s = 1 if k % 2 else -1
        A, B = ("arm_l", "arm_r") if s > 0 else ("arm_r", "arm_l")
        c.key(t - 0.16, "io", at=(0, 0.01, 0), chest=(-6, -22 * s, 0), hips=(0, -10 * s, 0), head=(-2, 14 * s, 0), **{A: (130, 100, 150, 90), B: (50, 90, 70, 70)})
        c.key(t, "snap", at=(0, -0.03, 0.02), chest=(4, 24 * s, 0), hips=(2, 12 * s, 0), head=(0, -16 * s, 0), squash=-0.015, **{A: (84, -4, 88, -30)})
    c.key(4.05, "io", at=(0, -0.06, -0.02), hips=(6, 0, 0), chest=(-4, 0, 0), head=(-4, 0, 0), arm_r=(150, 110, 170, 90), arm_l=(150, 110, 170, 90), squash=-0.06)
    c.key(4.32, "snap", at=(0, -0.05, 0.05), hips=(12, 0, 0), chest=(18, 0, 0), head=(-10, 0, 0), arm_r=(80, 20, 80, 10), arm_l=(80, 20, 80, 10), squash=-0.03, foot_l=(0, 0, 0.05, 0)).key(4.8, "io", chest=(14, 0, 0))
    c.key(5.7, "io", **STAND).key(6.6)
    pw.freeze(c, 0.60, (0, 0.95, -0.50), JADE, 0.8)
    pluck(c, 0.95, JADE, 0.5)
    for k in range(6):
        a = 2 * np.pi * k / 6
        c.fx(fx.cloud(MIST, 10, k, 0.5), (0.7 + 0.05 * k, (1.3 * np.sin(a), FLOOR, 0.6 + 1.3 * np.cos(a)), (0.3, 0.1, 0.3)), (1.9, (0.75 * np.sin(a), FLOOR, 1.0 + 0.7 * np.cos(a)), (0.62, 0.26, 0.62), (0, 120, 0), "io"), (4.6, (0.85 * np.sin(a), FLOOR, 1.0 + 0.8 * np.cos(a)), (0.70, 0.24, 0.70), (0, 300, 0), "lin"), (5.4, (1.3 * np.sin(a), FLOOR + 0.1, 1.0 + 1.2 * np.cos(a)), (0.95, 0.3, 0.95), (0, 340, 0)), fade=[(0.7, 0), (1.2, 0.7), (4.6, 0.6), (5.4, 0)])
    for k, s in enumerate((-1, 1)):                                                    # two harps, one on each side: their strings cross on the rival
        m = shapes.great_harp(HORN, JADE if k else IVORY)
        at = (0.80 * s, FLOOR - 0.03, 1.05)
        c.fx(m, (1.45 + 0.1 * k, at, (1.3, 1.3, 1.3), (0, 180 if s > 0 else 0, 0)), (4.9, at, (1.3, 1.3, 1.3), (0, 180 if s > 0 else 0, 0)), draw=[(1.45 + 0.1 * k, -0.1, 0), (2.1 + 0.1 * k, -0.1, 1.1), (4.5, -0.1, 1.1), (4.9, 1.1, 1.1)], fade=[(1.45 + 0.1 * k, 1), (4.7, 1), (4.9, 0)])
    for k, t in enumerate(beats):
        s = 1 if k % 2 else -1
        col = (JADE, IVORY, GOLD, JADE)[k]
        for j in range(3):
            y = 0.35 + 0.24 * j + 0.05 * (k % 2)
            c.fx(fx.slash(col, 140, 0.26), (t + 0.02 * j, (0.62 * s, y, 1.05), 0.10, (90, -90 * s, 14 * (j - 1))), (t + 0.14 + 0.02 * j, (0.0, y, 1.05), 0.42, (90, -90 * s, 14 * (j - 1)), "lin"), (t + 0.34 + 0.02 * j, (-0.65 * s, y, 1.05), 0.55, (90, -90 * s, 14 * (j - 1)), "lin"), fade=[(t + 0.02 * j, 0.5), (t + 0.1, 1), (t + 0.2, 0.8), (t + 0.34 + 0.02 * j, 0)])
        pw.impact(c, t + 0.12, (0.06 * s, 0.50 + 0.08 * k, 1.05), col, 0.36 + 0.03 * k, 0.55, 26, k)
        pw.shock(c, t + 0.10, (0, FLOOR, 1.05), col, 0.9, 0.4)
        c.hit(t + 0.12, 0.45)
    for k in range(6):                                                                  # the last chord: all of them at once
        a = 60 * k
        c.fx(fx.slash((JADE, GOLD, IVORY)[k % 3], 130, 0.24), (4.30, (0, 0.62, 1.05), 1.5, (0, 0, a)), (4.46, (0, 0.62, 1.05), 0.55, (0, 0, a + 50), "in"), (4.62, (0, 0.62, 1.05), 1.7, (0, 0, a + 90)), fade=[(4.30, 0), (4.42, 1), (4.5, 1), (4.62, 0)])
    pw.impact(c, 4.46, (0, 0.62, 1.05), GOLD, 0.95, 1.5, 60, 9)
    pw.shock(c, 4.46, (0, 0.62, 1.05), JADE, 1.9, 0.7, (90, 0, 0))
    pw.shock(c, 4.48, (0, FLOOR, 1.05), IVORY, 2.0, 0.8)
    pw.split(c, 4.46, (0, FLOOR, 1.05), JADE, 1.0, 5.9, 5, 12, 0.4)
    c.fx(shapes.notes(JADE, GOLD, 16, 11), (4.46, (0, 0.3, 1.0), 0.1), (4.9, (0, 0.2, 0.9), (1.1, 1.1, 0.9), (0, 50, 0)), (6.0, (0, 0.4, 0.8), (1.25, 1.2, 1.0), (0, 110, 0), "lin"), fade=[(4.46, 1), (5.3, 1), (6.0, 0)])
    lamp(c, JADE, 1.4, 4.3, (0, 1.2, 1.0), 0.5)
    c.view((0.9, 1), (1.8, 1.35), (4.8, 1.35), (5.7, 1))
    c.dark((0.3, 0), (0.6, 0.9), (2.0, 0.8), (4.3, 0.8), (4.6, 0.5), (5.8, 0))
    return c.hit(0.60, 0.3, "freeze").hit(4.46, 1.0)


def victory():
    """He plays the end of the song, listens to it go, bows."""
    c = Clip("victory", ("Victory: the last verse", "Victoire : le dernier couplet"), "victory", 3.8)
    c.key(0.35, "io", hips=(0, 0, -3), chest=(-2, 0, 4), head=(10, -8, 8), fingers_l=0.3, **PLAY)
    for k in range(4):
        t = 0.55 + 0.30 * k
        c.key(t, "snap", arm_l=(66, 40 + 8 * k, 96, 0), fingers_l=OPEN, head=(6, -8, 10), at=(0.006, -0.008, 0)).key(t + 0.17, "io", arm_l=(64, 12, 110, -62), fingers_l=0.3, head=(10, -8, 6), at=(-0.006, 0, 0))
        pluck(c, t, (JADE, GOLD, IVORY, JADE)[k], 0.32)
        s = -1 if k % 2 else 1
        c.fx(shapes.note((JADE, GOLD, IVORY, JADE)[k], ("quaver", "pair", "crotchet", "pair")[k]), (t, (-0.05, 0.62, 0.30), 0.02), (t + 0.25, (0.30 * s, 0.88, 0.22), 0.17, (0, 0, -10 * s), "over"), (t + 1.3, (0.46 * s, 1.30, 0.10), 0.12, (0, 50, 12 * s), "io"), fade=[(t, 1), (t + 0.8, 1), (t + 1.3, 0)])
        c.hit(t, 0.12, "beat")
    c.key(2.0, "io", hips=(0, 0, 0), chest=(-4, 0, 0), head=(-6, 0, 0), arm_l=(110, 90, 130, 80), arm_r=(40, 100, 50, 90), at=(0, 0, 0), fingers_l=OPEN).key(2.45, "io", hips=(16, 0, 0), chest=(20, 0, 0), head=(14, 0, 0), arm_l=(60, 20, 100, -60), arm_r=(40, 120, 50, 120), at=(0, -0.015, -0.02)).key(2.75, "io").key(3.3, "io", **STAND).key(3.8)
    curls(c, 0.2, 3.4, n=3, high=1.3, wide=0.48, seed=3, a=0.8)
    lamp(c, JADE, 0.3, 3.2, (0.2, 1.1, 0.8), 0.4)
    c.dark((0, 0), (0.4, 0.35), (2.8, 0.3), (3.4, 0))
    return c


def sign(c, t):
    curls(c, t - 0.1, t + 1.5, n=4, high=1.3, wide=0.45, seed=6)
    pluck(c, t, GOLD, 0.45)
    pw.shock(c, t, (0, 0.55, 0), JADE, 1.3, 0.7)
    c.fx(shapes.notes(JADE, GOLD, 10, 3), (t, (0, 0.5, 0), 0.1), (t + 0.35, (0, 0.45, 0), (0.75, 0.7, 0.55), (0, 40, 0)), (t + 1.3, (0, 0.65, 0), (0.85, 0.8, 0.6), (0, 90, 0), "lin"), fade=[(t, 1), (t + 0.8, 1), (t + 1.3, 0)])


LOOK = dict(colours=(JADE, IVORY), floor=FLOOR, dust=MIST, sign=sign, tall=1.05, pose=dict(chest=(-4, 0, 0), head=(6, -6, 6), fingers_l=0.2, **PLAY), **scout.HUNG)
MORE = common.entrances(LOOK, ("Entrance: a cloud that runs", "Entrée : un nuage qui court"), ("Entrance: out of the fog", "Entrée : hors du brouillard"), ("Entrance: the door of echoes", "Entrée : la porte des échos"))


def clips():
    return [idle(), entrance(), *MORE, combo(), cuts(), double(), horn(), common.hit(), common.down(), victory()]
