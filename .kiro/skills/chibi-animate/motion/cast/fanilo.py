"""Fanilo, "the torch" (generation 12, second scout): the red lantern lets its lights go, the duster sweeps everything else away. Places in GLB units."""
import numpy as np

from .. import fx, shapes
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from . import common, scout
from .scout import FIST, FLOOR, HANDS, OPEN, POINT, SPRINGS, STAND, burst, held, lamp, shot

STANCE = dict(arm_l=(50, 96, 50, -56), fingers_l=0.9)
SKELETON, PARTS, FACE = scout.skeleton((-110, -10, -240), STANCE), scout.parts(True), scout.FACE

RED, AMBER, WARM, DUST, BROWN = lin(255, 62, 40), lin(255, 172, 70), lin(255, 224, 150), lin(196, 176, 150), lin(120, 74, 50)
GLASS = ("prop", held((-126, 0, -232), False))
SWING = ("prop", held((-126, 0, -130), False), held((-126, 0, -320), False))
WISP = lin(255, 96, 52)
HIGH = (118, 84, 134, 78)


def glow(c, a, b, size=0.16, power=0.45, seen=0.8):
    """The lantern is lit between a and b, and lights what is near."""
    c.fx(fx.orb(WISP, False), (a, (0, 0, 0), 0.4 * size), (a + 0.2, (0, 0, 0), size), (b - 0.2, (0, 0, 0), size), (b, (0, 0, 0), 0.4 * size), follow=GLASS, fade=[(a, 0), (a + 0.2, seen), (b - 0.2, seen), (b, 0)])
    if power:
        c.light(AMBER, (a, (0, 0.04, 0.18), 0), (a + 0.2, (0, 0.04, 0.18), power), (b - 0.2, (0, 0.04, 0.18), power), (b, (0, 0.04, 0.18), 0), follow=GLASS)


def wisp(c, t0, t1, way, colour=WISP, size=0.16):
    """A light that flies along points, a small flame with a tail."""
    n = len(way)
    ts = np.linspace(t0, t1, n)
    c.fx(shapes.flame(colour, WARM, n % 4), *[(t, p, size * (0.4 if i == 0 else 1), (0, 50 * i, 0), "lin") for i, (t, p) in enumerate(zip(ts, way))], fade=[(t0, 0), (t0 + 0.08, 1), (t1 - 0.02, 1), (t1, 0)])
    c.fx(fx.orb(colour), *[(t, tuple(np.add(p, (0, 0.05, 0))), size * 0.8, None, "lin") for t, p in zip(ts, way)], fade=[(t0, 0), (t0 + 0.08, 0.8), (t1 - 0.02, 0.8), (t1, 0)])


def idle():
    c = common.idle(("Guard: the light watches", "Garde : la lumière veille"))
    c.fx(fx.orb(WISP, False), (0, (0, 0, 0), 0.10), (2.4, (0, 0, 0), 0.12, None, "io"), (4.8, (0, 0, 0), 0.10, None, "io"), follow=GLASS, fade=[(0, 0.5), (1.1, 0.35), (2.4, 0.6), (3.5, 0.35), (4.8, 0.5)])
    return c


def entrance():
    """Night. One red light comes out of the dark, swinging; it is lifted, and there he is."""
    c = Clip("entrance", ("Entrance: a light in the night", "Entrée : une lumière dans la nuit"), "entrance", 4.4)
    c.keys = [(0, dict(slide=(0, -1.5), chest=(6, 0, 0), head=(12, 0, 0), arm_r=(50, 40, 70, 20), arm_l=(20, 90, 30, 60), fingers_l=0.6), "io")]
    for k in range(1, 7):                                                               # careful steps
        s = 1 if k % 2 else -1
        c.key(0.30 * k - 0.14, "lin", at=(0, 0.014, 0), foot_r=(0, 0.045 * (s > 0), 0.01, 0), foot_l=(0, 0.045 * (s < 0), 0.01, 0), slide=(0, -1.5 + 1.5 * (k - 0.5) / 6))
        c.key(0.30 * k, "lin", at=(0, -0.018, 0), hips=(4, -5 * s, 2 * s), chest=(6, 9 * s, -2 * s), head=(8, 10 * s, 0), foot_r=(0, 0, 0.06 * s if k < 6 else 0, 0), foot_l=(0, 0, -0.06 * s if k < 6 else 0, 0), slide=(0, -1.5 + 1.5 * k / 6), arm_r=(56 + 6 * s, 30, 80 + 6 * s, 10))
    c.key(2.25, "over", at=(0, 0, 0), hips=(-3, 0, 0), chest=(-7, -10, 0), head=(-4, 8, -4), arm_r=HIGH, arm_l="rest", fingers_l="rest").key(3.2, "io", head=(-2, -6, 0), chest=(-5, -8, 0))
    c.key(3.9, "io", **STAND).key(4.4)
    glow(c, 0.02, 4.2, 0.20, 0.8, 0.95)
    for k in range(9):                                                                  # fireflies wake as it passes
        a = 2.4 * k
        c.fx(fx.orb(AMBER), (0.5 + 0.15 * k, (0.9 * np.sin(a), 0.25 + 0.09 * k, -0.6 + 0.7 * np.cos(a)), 0.01), (1.2 + 0.15 * k, (0.8 * np.sin(a + 0.3), 0.33 + 0.09 * k, -0.4 + 0.7 * np.cos(a + 0.3)), 0.035, None, "io"), (3.9, (0.7 * np.sin(a + 1), 0.45 + 0.09 * k, -0.2 + 0.6 * np.cos(a + 1)), 0.03, None, "io"), fade=[(0.5 + 0.15 * k, 0), (1.2 + 0.15 * k, 1), (3.4, 0.9), (3.9, 0)])
    pw.shock(c, 2.22, (0, FLOOR, 0), AMBER, 1.5, 0.8)
    pw.impact(c, 2.22, (0, 0, 0), AMBER, 0.42, 0.8, 26, 3, GLASS)
    pw.rise(c, 2.2, 3.8, (0, FLOOR, 0), AMBER, 0.8, 1.4, 5, 30)
    c.dark((0, 0.92), (1.9, 0.88), (2.4, 0.5), (3.7, 0))
    return c.hit(2.22, 0.4, "flare")


def combo():
    """The duster in the face, the lantern under the chin, then all of it round."""
    c = Clip("combo", ("Combo: dust, light, dust", "Combo : poussière, lumière, poussière"), "attack", 2.6, active=[(0.26, 0.38), (0.74, 0.88), (1.36, 1.60)])
    c.foe(0, 0.72)
    c.key(0.16, "io", at=(0, -0.03, 0), chest=(2, -26, 0), hips=(0, -14, 0), head=(0, 36, 0), arm_r=(60, 130, 80, 120), foot_l=(0, 0, 0.05, 0), arm_l=(40, 60, 100, 0))
    c.key(0.28, "snap", at=(0, -0.03, 0.06), chest=(6, 30, 0), hips=(4, 14, 0), head=(0, -38, 0), arm_r=(92, 16, 104, -14), squash=0.02).key(0.38, "lin")
    c.key(0.58, "io", at=(0, -0.08, 0.03), chest=(14, 24, 0), hips=(12, 8, 0), head=(-10, -26, 0), arm_r=(24, 60, 20, 40), squash=-0.07)
    c.key(0.76, "snap", at=(0, 0.05, 0.08), chest=(-14, -10, 0), hips=(-8, -6, 0), head=(-4, 14, 0), arm_r=(136, 8, 158, 0), squash=0.07, foot_r=(0, 0.02, 0.02, 25)).key(0.88, "lin")
    c.key(1.14, "io", at=(0, -0.06, 0.02), chest=(4, -34, 0), hips=(4, -20, 0), head=(0, 20, 0), arm_r=(80, 120, 88, 120), arm_l=(80, 90, 90, 90), turn=0, squash=-0.05, foot_r=(0, 0, 0, 0))
    c.key(1.62, "lin", turn=360, at=(0, 0.02, 0.05), tuck=0.6, chest=(2, -10, 0), hips=(2, -6, 0), head=(0, 6, 0), arm_r=(90, 80, 92, 84), foot_r=(0, 0.02, 0, 15), foot_l=(0, 0.02, 0, 15), squash=0.02).key(1.76, "out", at=(0, -0.05, 0.02), tuck=0, squash=-0.05, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0))
    c.key(2.2, "io", turn=360, **STAND).key(2.6)
    glow(c, 0.05, 2.3, 0.17, 0.4)
    c.wake(DUST, 0.16, 0.34, *SWING).wake(WISP, 0.58, 0.82, *SWING).wake(AMBER, 1.14, 1.66, *SWING)
    pw.dust(c, 0.28, (0.02, 0.55, 0.66), DUST, 0.34, 0.8, 2, 9, 0.6)
    burst(c, 0.28, (0.02, 0.62, 0.66), DUST, shapes.petals(BROWN, DUST, 14, 2, "feather"), 0.42, 0.9)
    pw.impact(c, 0.78, (0.0, 0.80, 0.66), AMBER, 0.40, 0.9, 30, 3)
    pw.impact(c, 1.42, (0.05, 0.58, 0.70), WISP, 0.46, 0.5, 34, 5)
    pw.shock(c, 1.42, (0, 0.50, 0), AMBER, 1.0, 0.45)
    pw.dust(c, 1.40, (0, FLOOR, 0), DUST, 0.9, 1.0, 6, 12, 0.4)
    c.dark((0, 0), (0.6, 0.35), (1.4, 0.45), (2.2, 0))
    return c.hit(0.29, 0.35).hit(0.78, 0.6).hit(1.42, 0.8)


def wisps():
    """Three lights leave the lantern, turn round him, and go where his finger says."""
    c = Clip("power_1", ("Three wisps: they know the way", "Trois feux follets : ils connaissent le chemin"), "power", 3.8, active=[(1.55, 2.25)])
    c.foe(0, 1.05)
    c.key(0.40, "io", at=(0, -0.01, 0), chest=(-4, -8, 0), head=(-4, -8, 0), arm_r=HIGH, arm_l=(40, 90, 60, 40), fingers_l=0.5).key(1.15, "io", chest=(-6, 8, 0), head=(-6, 8, 0), arm_l=(110, 100, 140, 80), fingers_l=POINT)
    c.key(1.38, "io", at=(0, -0.03, -0.03), chest=(-6, 20, 0), arm_l=(120, 120, 150, 110)).key(1.50, "snap", at=(0, -0.03, 0.06), hips=(6, -8, 0), chest=(8, -22, 0), head=(-4, 26, 0), arm_l=(92, 2, 92, -2), fingers_l=POINT, squash=0.02, foot_l=(0, 0, 0.06, 0)).key(2.3, "io", chest=(6, -20, 0))
    c.key(3.1, "io", **STAND).key(3.8)
    glow(c, 0.1, 3.4, 0.20, 0.5)
    for k in range(3):
        a = np.radians(120 * k + np.linspace(200, 640, 13))
        t0 = 0.45 + 0.06 * k
        ring = [(0.55 * np.sin(q), 0.45 + 0.35 * i / 12 + 0.05 * np.sin(3 * q), 0.55 * np.cos(q)) for i, q in enumerate(a)]
        first = [(-0.36, 0.62, 0.05), (-0.45, 0.60, 0.1)]
        hit = ((-0.10, 0.72, 1.0), (0.12, 0.55, 1.0), (0.0, 0.66, 1.0))[k]
        t1 = 1.50 + 0.07 * k
        wisp(c, t0, t1, first + ring, (WISP, AMBER, RED)[k], 0.17)
        s = ring[-1]
        t2 = 1.75 + 0.22 * k
        arc = [tuple(np.array(s) * (1 - u) + np.array(hit) * u + [(-1) ** k * 0.35 * np.sin(np.pi * u), 0.22 * np.sin(np.pi * u), 0]) for u in np.linspace(0, 1, 8)]
        wisp(c, t1 - 0.02, t2, arc, (WISP, AMBER, RED)[k], 0.20)
        pw.impact(c, t2, hit, (WISP, AMBER, RED)[k], 0.32 + 0.09 * k, 0.6, 26, k)
        c.hit(t2, (0.4, 0.45, 0.85)[k])
    pw.shock(c, 2.20, (0, 0.66, 1.0), AMBER, 0.9, 0.5, (90, 0, 0))
    pw.rise(c, 2.2, 3.3, (0, FLOOR, 1.0), RED, 0.4, 1.0, 4, 26)
    c.dark((0, 0), (0.45, 0.7), (2.2, 0.65), (3.1, 0))
    return c


def sweep():
    """The great cleaning: he turns on himself, the duster raises a storm of dust and feathers, the rival sees nothing any more."""
    c = Clip("power_2", ("The great cleaning", "Le grand ménage"), "power", 3.4, active=[(0.70, 2.0)])
    c.foe(0, 0.95)
    c.key(0.30, "io", at=(0, -0.05, 0), hips=(6, -16, 0), chest=(6, -26, 0), head=(0, 28, 0), arm_r=(50, 130, 60, 120), arm_l=(60, 60, 90, 40), squash=-0.05)
    c.key(0.62, "in", turn=120, at=(0, 0.0, 0), hips=(2, 0, 0), chest=(2, 0, 0), head=(0, 0, 0), arm_r=(88, 86, 90, 86), arm_l=(80, 90, 86, 90), squash=0.02, foot_r=(0, 0.02, 0, 12), foot_l=(0, 0.0, 0, 8), tuck=0.4)
    c.key(1.70, "lin", turn=1080, at=(0, 0.02, 0)).key(1.95, "out", turn=1116, tuck=0, at=(0, -0.05, 0), hips=(6, 6, 0), chest=(6, 10, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), squash=-0.05, arm_r=(70, 60, 76, 60))
    c.key(2.25, "io", turn=1080, head=(4, 0, 0), at=(0, 0, 0), squash=0, hips=(0, 0, 0), chest=(4, 0, 0), arm_l=(70, 40, 140, -40), fingers_l=FIST).key(2.45, "out", chest=(14, 0, 0), head=(16, 0, 0)).key(2.62, "io", chest=(0, 0, 0), head=(-2, 0, 0))              # he coughs a little himself
    c.key(3.0, "io", turn=1080, **STAND).key(3.4)
    at = (0, FLOOR, 0)
    c.wake(DUST, 0.62, 1.30, *SWING).wake(AMBER, 1.25, 1.85, *SWING)
    c.fx(shapes.twister(DUST, lin(230, 214, 190)), (0.55, at, (0.8, 0.1, 0.8)), (1.0, at, (1.5, 0.95, 1.5), (0, 300, 0)), (1.8, at, (1.7, 1.15, 1.7), (0, 1000, 0), "lin"), (2.3, at, (2.4, 0.7, 2.4), (0, 1250, 0)), fade=[(0.55, 0), (0.9, 0.55), (1.8, 0.55), (2.3, 0)])
    for k in range(3):
        pw.dust(c, 0.70 + 0.28 * k, (0, FLOOR + 0.02, 0), DUST, 1.0 + 0.15 * k, 1.3, 10 + k, 12, 0.5)
    pw.dust(c, 1.15, (0, 0.40, 0.92), DUST, 0.55, 1.5, 17, 12, 0.7)
    c.fx(shapes.petals(BROWN, DUST, 30, 5, "feather"), (0.65, at, (0.4, 0.3, 0.4)), (1.8, at, (0.95, 1.1, 0.95), (0, 640, 0), "lin"), (3.0, (0, FLOOR - 0.05, 0), (1.35, 0.8, 1.35), (0, 760, 0)), fade=[(0.65, 0), (0.9, 1), (2.6, 1), (3.0, 0)])
    for k in range(3):
        t = 0.86 + 0.36 * k
        pw.impact(c, t, ((-0.12, 0.6, 0.86), (0.12, 0.7, 0.86), (0, 0.6, 0.86))[k], DUST, 0.30, 0.3, 18, k)
        c.hit(t, 0.35 + 0.1 * k)
    glow(c, 0.1, 3.0, 0.16, 0.35)
    c.dark((0, 0), (0.7, 0.25), (2.0, 0.25), (2.8, 0))
    return c


def feast():
    """The feast of lanterns: he lifts his light, a hundred others answer, climb, stop, and come down all together."""
    c = Clip("ultimate", ("The feast of lanterns", "La fête des lanternes"), "ultimate", 6.4, startup=1.98, active=[(1.98, 4.4)])
    c.foe(0, 1.15)
    c.key(0.45, "io", at=(0, -0.03, 0), hips=(4, 0, 0), chest=(8, -6, 0), head=(14, -14, 0), arm_r=(50, 20, 96, -10), arm_l=(60, 14, 100, -40), fingers_l=0.5)
    c.key(0.95, "io", head=(8, -10, 0)).key(1.55, "io", at=(0, 0.01, 0), hips=(-5, 0, 0), chest=(-12, 0, 0), head=(-16, 0, 0), arm_r=(150, 60, 164, 40), arm_l=(140, 70, 160, 50), fingers_l=OPEN).key(1.95, "io", chest=(-14, 0, 0))
    c.key(2.45, "io", arm_r=(160, 50, 172, 30), at=(0, 0.015, 0)).key(2.70, "in", at=(0, -0.06, 0.03), hips=(14, 0, 0), chest=(16, 0, 0), head=(-8, 0, 0), arm_r=(80, 10, 84, 0), arm_l=(84, 14, 90, 4), squash=-0.06, fingers_l=POINT, foot_l=(0, 0, 0.05, 0))
    c.key(4.2, "io", chest=(12, 0, 0), at=(0, -0.045, 0.02)).key(4.7, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(-6, 0, 0), head=(-6, 0, 0), squash=0, arm_r=HIGH, arm_l="rest", fingers_l="rest", foot_l=(0, 0, 0, 0)).key(5.7, "io", **STAND).key(6.4)
    pw.freeze(c, 0.60, (0, 0.95, -0.50), WISP, 0.8)
    glow(c, 0.2, 6.0, 0.24, 0.6, 1.0)
    r = np.random.default_rng(4)
    for k in range(16):                                                                 # the ones that watch
        a, far = 2.4 * k, r.uniform(0.85, 1.35)
        x, z, y = far * np.sin(a), far * np.cos(a) * 0.8 - 0.35, r.uniform(0.7, 1.75)
        t = 0.75 + 0.05 * k
        s = r.uniform(0.10, 0.17)
        c.fx(shapes.paper_lantern(RED if k % 3 else AMBER, WARM), (t, (0.7 * x, FLOOR, z), 0.2 * s), (t + 0.3, (0.8 * x, FLOOR + 0.12, z), s), (2.4, (x, y, z), s, (0, 60, 0), "io"), (4.6, (1.02 * x, y + 0.12, z), s, (0, 120, 0), "io"), (6.0, (1.1 * x, y + 1.0, z), 0.8 * s, (0, 160, 0), "in"), fade=[(t, 0), (t + 0.3, 1), (5.4, 1), (6.0, 0)])
    for k in range(8):                                                                  # the ones that fall on the rival
        a = 2 * np.pi * k / 8
        t0, t1 = 0.95 + 0.07 * k, 2.86 + 0.20 * k
        top = (0.55 * np.sin(a), 1.75 + 0.08 * (k % 3), 0.75 + 0.45 * np.cos(a))
        hit = (0.16 * np.sin(3 * a), 0.35 + 0.35 * (k % 3) / 2, 1.12 + 0.06 * np.cos(2 * a))
        c.fx(shapes.paper_lantern(RED, WARM), (t0, (top[0], FLOOR + 0.4, top[2] - 0.6), 0.03), (t0 + 0.4, (top[0], 0.9, top[2] - 0.4), 0.18), (2.3, top, 0.20, (0, 90, 0), "io"), (t1 - 0.26, tuple(np.add(top, (0, 0.05, 0))), 0.20, (0, 110, 0), "lin"), (t1, hit, 0.16, (120, 110, 0), "in"), fade=[(t0, 0), (t0 + 0.3, 1), (t1, 1)])
        c.fx(fx.streak(WISP), (t1 - 0.14, tuple((np.array(top) + hit) / 2), (0.2, 4, 4), (0, 0, 62 if hit[0] > top[0] else 118)), (t1, hit, (0.55, 6, 6), (0, 0, 62 if hit[0] > top[0] else 118), "lin"), (t1 + 0.12, hit, (0.1, 2, 2), (0, 0, 62 if hit[0] > top[0] else 118)), fade=[(t1 - 0.14, 0), (t1, 0.9), (t1 + 0.12, 0)])
        pw.impact(c, t1, hit, (WISP, AMBER)[k % 2], 0.36 if k < 7 else 0.8, 0 if k % 2 and k < 7 else 0.45 if k < 7 else 1.1, 24, k)
        c.fx(shapes.flame(RED, WARM, k % 4), (t1, (hit[0], FLOOR, hit[2]), 0.05), (t1 + 0.15, (hit[0], FLOOR, hit[2]), 0.42), (t1 + 0.7, (hit[0], FLOOR, hit[2]), (0.1, 0.4, 0.1), (0, 50, 0), "io"), fade=[(t1, 0.5), (t1 + 0.12, 1), (t1 + 0.5, 0.8), (t1 + 0.7, 0)])
        c.hit(t1, 0.35 if k < 7 else 1.0)
    pw.shock(c, 4.26, (0, FLOOR, 1.12), AMBER, 1.8, 0.8)
    pw.split(c, 2.90, (0, FLOOR, 1.12), RED, 0.8, 5.2, 7, 11, 0.4)
    c.view((0.9, 1), (1.9, 1.35), (4.6, 1.35), (5.6, 1))
    c.dark((0.3, 0), (0.6, 0.9), (2.6, 0.78), (4.4, 0.65), (5.7, 0))
    return c.hit(0.60, 0.3, "freeze")


def victory():
    """A flick of the duster on his shoulder, then the light high."""
    c = Clip("victory", ("Victory: spick and span", "Victoire : propre comme un sou neuf"), "victory", 3.6)
    for k in range(3):                                                                  # he dusts his shoulder with his hand
        c.key(0.35 + 0.30 * k, "io", arm_l=(74, -6, 146, -58), head=(8, -24, -6), chest=(0, -8, 0), fingers_l=0.2, hand_l=(0, 0, 0)).key(0.50 + 0.30 * k, "io", arm_l=(80, 14, 138, -30), hand_l=(-30, 0, 0))
        burst(c, 0.44 + 0.30 * k, (-0.12, 0.68, 0.08), DUST, shapes.petals(DUST, BROWN, 8, k, "feather"), 0.24, 0.8)
    c.key(1.55, "over", at=(0, 0.03, 0), squash=0.03, hips=(0, 0, -4), chest=(-6, -6, 4), head=(-6, 0, 6), arm_r=HIGH, arm_l="rest", hand_l="rest", fingers_l="rest", foot_l=(0.02, 0, 0.03, 0)).key(2.0, "io", at=(0, 0, 0), squash=0).key(2.4, "io", head=(-6, 0, -4)).key(3.0, "io", **STAND).key(3.6)
    glow(c, 0.2, 3.3, 0.2, 0.55, 0.9)
    pw.impact(c, 1.50, (0, 0, 0), AMBER, 0.36, 0.6, 24, 4, GLASS)
    pw.rise(c, 1.4, 3.2, (0, FLOOR, 0), AMBER, 0.7, 1.3, 3, 30)
    for k in range(4):
        x = (-0.62, 0.55, -0.35, 0.40)[k]
        c.fx(shapes.paper_lantern(RED if k % 2 else AMBER, WARM), (1.45 + 0.1 * k, (x, 0.25, -0.35), 0.02), (1.9 + 0.1 * k, (x, 0.6 + 0.1 * k, -0.35), 0.17), (3.5, (1.15 * x, 1.5 + 0.1 * k, -0.4), 0.15, (0, 90, 0), "in"), fade=[(1.45 + 0.1 * k, 0), (1.8 + 0.1 * k, 1), (3.0, 1), (3.5, 0)])
    c.dark((0, 0), (1.3, 0.5), (2.8, 0.45), (3.4, 0))
    return c.hit(1.50, 0.35, "flare")


def sign(c, t):
    pw.impact(c, t, (0, 0, 0), AMBER, 0.36, 0.7, 24, 4, GLASS)
    glow(c, t - 0.2, t + 1.3, 0.2, 0.0, 0.9)
    pw.shock(c, t, (0, FLOOR, 0), AMBER, 1.3)
    for k in range(5):
        x, z = (-0.66, 0.6, -0.4, 0.42, 0.75)[k], (-0.3, -0.35, -0.5, -0.5, 0.0)[k]
        c.fx(shapes.paper_lantern(RED if k % 2 else AMBER, WARM), (t + 0.05 * k, (0.8 * x, 0.15, z), 0.02), (t + 0.4 + 0.05 * k, (x, 0.5 + 0.12 * k, z), 0.17), (t + 1.5, (1.1 * x, 1.25 + 0.1 * k, z), 0.14, (0, 90, 0), "in"), fade=[(t + 0.05 * k, 0), (t + 0.3, 1), (t + 1.1, 1), (t + 1.5, 0)])


LOOK = dict(colours=(WISP, AMBER), floor=FLOOR, dust=DUST, sign=sign, tall=1.05, pose=dict(chest=(-6, -8, 0), head=(-4, 6, 0), arm_r=HIGH), **scout.HUNG)
MORE = common.entrances(LOOK, ("Entrance: the night round", "Entrée : la ronde de nuit"), ("Entrance: over the wall", "Entrée : par-dessus le mur"), ("Entrance: the red door", "Entrée : la porte rouge"))


def clips():
    return [idle(), entrance(), *MORE, combo(), wisps(), sweep(), feast(), common.hit(), common.down(), victory()]
