"""Kapiteny Ravinala (generation 10): the zebu's charge, the traveller's palm as a wall, the baobabs. Places in GLB units, read on `cast/gen10.py`."""
from .. import fx
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from ..hands import hanging
from . import common

SKELETON = dict(
    floor=0.030,
    joints=dict(body=(0, 0.292, -0.004), spine=(0, 0.355, -0.006), chest=(0, 0.450, -0.008), head=(0, 0.592, -0.015),
                arm_r=(-0.100, 0.540, -0.012), fore_r=(-0.184, 0.426, 0.004), hand_r=(-0.152, 0.348, 0.036), arm_l=(0.100, 0.540, -0.012), fore_l=(0.166, 0.434, 0.036), hand_l=(0.160, 0.380, 0.092),
                thigh_l=(0.068, 0.268, -0.004), shin_l=(0.074, 0.180, -0.003), foot_l=(0.073, 0.082, -0.005)),
    tips=dict(head=(0, 0.95, 0), hand_r=(-0.112, 0.335, 0.064), hand_l=(0.158, 0.366, 0.120), foot_l=(0.088, 0.045, 0.08), foot_r=(-0.088, 0.045, 0.08)),
    extra=[("shield", "hand_l", (0.158, 0.372, 0.112), (0.209, 0.36, 0.155))],
    trunk=[(0.261, 0.126, 0.100, -0.008), (0.322, 0.103, 0.086, -0.008), (0.360, 0.096, 0.082, -0.008), (0.400, 0.093, 0.080, -0.008), (0.460, 0.101, 0.084, -0.008), (0.510, 0.106, 0.084, -0.009),
           (0.552, 0.098, 0.076, -0.010), (0.582, 0.076, 0.062, -0.012), (0.604, 0.052, 0.052, -0.014)],
    limb=dict(arm=0.045, leg=0.055))

# the horns are parts of the head: what glows on them is written at their place, parent "head"
HANDS = dict(r=hanging((-0.184, 0.426, 0.004), (-0.152, 0.360, 0.036), -1, 0.00104, new="hand_r", rest=1, glove=True))
PARTS = [("shield*", "=shield"), ("rose*", "=shield"), ("grip", "=shield"), ("hand_r", "~hand_r"), ("hand_l", "=hand_l"), ("bracer_r", "=fore_r"), ("bracer_l", "=fore_l"), ("cuff_r", "=fore_r"), ("cuff_l", "=fore_l"),
         ("tunic", "~arms"), ("trousers", "~legs"), ("boot_r", "=foot_r"), ("sole_r", "=foot_r"), ("boot_l", "=foot_l"), ("sole_l", "=foot_l"), ("plinth", "=root"), ("head", "~neck"),
         ("collar", "=chest"), ("hem", "=body"), ("belt", "=body"), ("buckle", "=body"), ("ruby", "=body"), ("point_*", "=body"), ("sash", "on tunic"), ("strap", "on tunic"), ("trim", "on tunic"), ("sash_back", "on tunic"),
         ("epaulette_*", "with tunic"), ("braid_*", "with tunic"), ("medal_*", "with tunic"), ("stud_*", "with tunic"), ("chain", "with tunic"), ("*", "=head")]

GOLD, SUN, RED, GREEN, LEAF, DUST = lin(255, 196, 70), lin(255, 226, 130), lin(240, 48, 44), lin(40, 190, 110), lin(120, 220, 120), lin(222, 190, 150)
BARK, CROWN = lin(172, 116, 84), lin(74, 170, 78)
FLOOR = 0.034
FIST = ("hand_r", (-0.180, 0.41, 0.01), (-0.112, 0.325, 0.07))                         # what draws a trail: the fist, the shield's outer edge
EDGE = ("shield", (0.17, 0.37, 0.12), (0.275, 0.35, 0.13))


def palm(c, t0, t1, at, size, leaves, spread, seen=1.0, lean=0):
    """The ravinala opens: a fan of light, gold inside, green at its edge, that grows from its foot and closes again."""
    x, y, z = at
    for m, s, f, d in ((fx.fan(GOLD, GREEN, leaves, spread), size, 0.95, 0.0), (fx.fan(SUN, GOLD, leaves - 4, spread - 26), 0.58 * size, 0.8, 0.12)):
        c.fx(m, (t0 + d, at, (0.35 * s, 0.7 * s, s), (lean, 0, 0)), (t0 + d + 0.42, at, s, (lean, 0, 0), "over"), (t1 - 0.3, (x, y, z), 0.97 * s, (lean - 2, 0, 0), "io"), (t1, (x, y + 0.03, z), (1.08 * s, 1.05 * s, s), (lean, 0, 0)),
             draw=[(t0 + d, -1, 0), (t0 + d + 0.36, -1, 1.1)], fade=[(t0 + d, f * seen), (t1 - 0.35, f * seen), (t1, 0)])


def entrance():
    """Falls from the sky behind his shield, lands on one knee, stands up under the open palm."""
    c = Clip("entrance", ("Entrance: fallen from the sky", "Entrée : tombé du ciel"), "entrance", 3.4, active=[(0.5, 0.62)])
    c.keys = [(0, dict(at=(0, 2.1, 0), tuck=1, turn=-300, hips=(20, 0, 0), chest=(16, 0, 0), head=(10, 0, 0), arm_r=(60, 40, 110, 10), foot_r=(0.02, 0.07, 0.02, 25), foot_l=(-0.02, 0.09, 0.05, 15), squash=0.10), "io")]
    c.key(0.5, "in", at=(0, 0.02, 0), turn=0, squash=0.14)
    c.key(0.56, "snap", at=(0, -0.085, 0.02), tuck=0, hips=(26, 10, 0), chest=(18, 0, 0), head=(-6, 0, 0), arm_r=(18, 60, 30, 0), foot_r=(-0.03, 0, -0.06, 20), foot_l=(0.02, 0, 0.05, 0), squash=-0.17)
    c.key(0.72, "out", squash=0.03, head=(12, 0, 0)).key(1.15, "io", at=(0, -0.080, 0.02), squash=0, head=(16, 0, 0))
    c.key(1.55, "over", at=(0, 0.006, 0), hips=(-4, 0, 0), chest=(-8, -12, 0), head=(-8, 6, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), arm_r=(138, 88, 160, 70), squash=0.03)
    c.key(2.35, "io", chest=(-6, -8, 0), head=(-6, 4, 0), squash=0)
    c.key(2.85, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(4, 0, 0), arm_r="rest").key(3.4, head=(0, 0, 0))
    c.fx(fx.streak(SUN), (0.10, (0, 1.9, 0), (0.6, 2.2, 2.2), (0, 0, 90)), (0.5, (0, 1.1, 0), (1.5, 3, 3), (0, 0, 90), "in"), (0.62, (0, 0.6, 0), (1.0, 1, 1), (0, 0, 90)), fade=[(0.10, 0), (0.25, 0.8), (0.5, 1), (0.62, 0)])
    pw.pillar(c, 0.30, 0.95, (0, FLOOR, 0), SUN, 0.26, 3, 0.7, 0.8, -1, True)
    pw.impact(c, 0.51, (0, FLOOR + 0.06, 0.10), GOLD, 0.40, 1.3, 34, 3)
    pw.shock(c, 0.51, (0, FLOOR, 0), GOLD, 1.35)
    pw.split(c, 0.51, (0, FLOOR, 0), GOLD, 0.8, 1.9, 3, 11, 0.5)
    pw.dust(c, 0.52, (0, FLOOR, 0), DUST, 0.85, 1.2, 3)
    palm(c, 1.30, 2.85, (0, 0.48, -0.22), 1.02, 13, 200)
    pw.rise(c, 1.35, 2.9, (0, FLOOR, -0.1), GOLD, 0.7, 1.3, 2, 30)
    c.light(GOLD, (1.3, (0, 1.15, 0.45), 0), (1.7, (0, 1.15, 0.45), 0.7), (2.4, (0, 1.15, 0.45), 0.6), (2.9, (0, 1.15, 0.45), 0))
    c.dark((0, 0.55), (0.5, 0.7), (1.4, 0.6), (2.4, 0.6), (3.0, 0))
    return c.hit(0.52, 1.0, "land").hit(1.5, 0.3, "flare")


def combo():
    """Fist, shield, forehead: three blows, each one bigger, a stop on every contact."""
    c = Clip("combo", ("Combo: fist, shield, horns", "Combo : poing, bouclier, cornes"), "attack", 2.4, active=[(0.22, 0.30), (0.62, 0.72), (1.22, 1.34)])
    c.foe(18, 0.70)
    c.key(0.14, "io", turn=30, hips=(4, -16, 0), chest=(2, -26, 0), head=(0, 30, 0), arm_r=(42, 150, 80, 30), at=(0, -0.025, -0.02), foot_l=(0.02, 0, 0.05, 0), foot_r=(-0.02, 0, -0.04, 0))
    c.key(0.22, "snap", hips=(8, 18, 0), chest=(8, 34, 0), head=(0, -34, 0), arm_r=(88, -6, 90, -4), at=(0, -0.03, 0.05), squash=0.03).key(0.30, "lin")
    c.key(0.48, "io", hips=(4, 26, 0), chest=(4, 34, 4), arm_r=(35, 60, 75, 20), arm_l=(60, 20, 95, -20), at=(0, -0.04, 0.0), squash=-0.04, grip_l=(1, 0, -50, 10))
    c.key(0.62, "snap", hips=(6, -24, 0), chest=(6, -34, -4), head=(0, 20, 0), arm_l=(92, 45, 92, 40), grip_l=(1, 0, 20, -8), at=(0.0, -0.03, 0.07), foot_l=(0.02, 0, 0.10, 0), squash=0.03).key(0.74, "lin")
    c.key(1.06, "io", hips=(-14, 0, 0), chest=(-20, 0, 0), head=(-20, 0, 0), arm_r=(40, 120, 70, 60), arm_l=(40, 80, 60, 40), grip_l=(0.6, 0, 0, 0), at=(0, -0.045, -0.05), foot_l=(0.02, 0, 0.03, 0), squash=-0.05)
    c.key(1.22, "in", hips=(22, 0, 0), chest=(26, 0, 0), head=(26, 0, 0), at=(0, -0.03, 0.13), foot_l=(0.02, 0, 0.13, 0), foot_r=(-0.02, 0, -0.02, 25), squash=0.05).key(1.38, "lin")
    c.key(2.0, "io", turn=0, hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", grip_l=(0, 0, 0, 0), at=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), squash=0).key(2.4)
    c.wake(SUN, 0.12, 0.27, *FIST).wake(RED, 0.48, 0.68, *EDGE)
    for s in (-1, 1):
        c.wake(GOLD, 1.06, 1.30, "head", (s * 0.12, 0.98, 0.04), (s * 0.152, 1.14, 0.06))
    pw.impact(c, 0.22, (0.12, 0.52, 0.42), SUN, 0.24, 0.6, 16, 2)
    pw.impact(c, 0.63, (0.26, 0.42, 0.42), GOLD, 0.32, 0.8, 22, 4)
    pw.shock(c, 0.63, (0.26, 0.42, 0.40), RED, 0.36, 0.35, (90, 30, 0))
    pw.impact(c, 1.22, (0.24, 0.78, 0.50), SUN, 0.46, 1.4, 34, 5)
    pw.shock(c, 1.22, (0.24, 0.78, 0.46), GOLD, 0.70, 0.5, (80, 25, 0))
    pw.dust(c, 1.20, (0, FLOOR, 0.05), DUST, 0.45, 0.8, 4, 8)
    c.dark((0, 0), (0.2, 0.3), (1.1, 0.45), (1.25, 0.6), (2.0, 0))
    return c.hit(0.22, 0.35).hit(0.62, 0.5).hit(1.22, 0.85)


def savika():
    """The zebu: scrapes the ground, lowers the horns, crosses the stage and lifts everything it meets."""
    c = Clip("power_1", ("Savika: the zebu's charge", "Savika : la charge du zébu"), "power", 3.0, active=[(1.20, 1.52)])
    c.foe(70, 0.95)
    low = dict(hips=(26, 0, 0), chest=(22, 0, 0), head=(14, 0, 0))
    c.key(0.25, "io", turn=62, grip_l=(0.8, 0, 0, 0), at=(0, -0.05, -0.03), arm_r=(50, 150, 40, 170), arm_l=(40, 110, 50, 60), **low)
    c.key(0.40, "io", foot_r=(0, 0.05, 0.05, -10)).key(0.52, "out", foot_r=(0, 0.0, -0.10, 25)).key(0.64, "io", foot_r=(0, 0.05, 0.05, -10)).key(0.76, "out", foot_r=(0, 0, -0.10, 25))
    c.key(1.0, "io", at=(0, -0.06, -0.07), squash=-0.06, slide=(-0.10, -0.02), foot_r=(0, 0, -0.06, 10))
    c.key(1.20, "in", slide=(0.42, 0.10), at=(0, -0.03, 0.05), squash=0.06, foot_r=(0, 0.06, 0.08, -15), foot_l=(0, 0.02, -0.08, 30))
    c.key(1.38, "snap", hips=(-16, 0, 0), chest=(-26, 0, 0), head=(-30, 0, 0), at=(0, 0.20, 0.03), tuck=0.75, arm_r=(130, 60, 150, 40), arm_l=(70, 80, 90, 60), squash=0.12, slide=(0.50, 0.12), foot_r=(0, 0, 0, 30), foot_l=(0, 0.03, 0, 30))
    c.key(1.56, "out", at=(0, 0.24, 0.02)).key(1.80, "in", at=(0, -0.05, 0), tuck=0, hips=(8, 0, 0), chest=(8, 0, 0), head=(0, 0, 0), squash=-0.10, foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0), arm_r=(40, 80, 60, 30))
    c.key(2.02, "io", squash=0, at=(0, 0.02, 0)).key(2.30, "io", slide=(0.24, 0.05), at=(0, 0.11, 0), tuck=1, turn=40).key(2.56, "in", slide=(0, 0), at=(0, -0.03, 0), tuck=0, turn=0, squash=-0.05)
    c.key(3.0, "io", hips=(0, 0, 0), chest=(0, 0, 0), arm_r="rest", arm_l="rest", grip_l=(0, 0, 0, 0), at=(0, 0, 0), squash=0)
    for t in (0.44, 0.68):
        pw.dust(c, t, (-0.14, FLOOR, -0.07), DUST, 0.20, 0.55, int(t * 100), 6, 0.6)
        c.fx(fx.sparks(GOLD, 14, 1), (t, (-0.06, FLOOR, -0.02), 0.02), (t + 0.3, (-0.14, FLOOR, -0.06), 0.24), fade=[(t, 1), (t + 0.1, 0.9), (t + 0.3, 0)])
    for side in (-1, 1):
        tip = (side * 0.152, 1.13, 0.06)
        c.fx(fx.orb(RED), (0.50, tip, 0.02), (0.95, tip, 0.11), (1.5, tip, 0.12), (1.8, tip, 0.03), parent="head", fade=[(0.5, 0), (0.95, 1), (1.5, 1), (1.8, 0)])
        c.wake(RED, 1.02, 1.46, "head", (side * 0.11, 0.98, 0.04), (side * 0.155, 1.15, 0.06), keep=0.35)
    c.light(RED, (0.5, (0.10, 0.9, 0.5), 0), (0.95, (0.10, 0.9, 0.5), 0.7), (1.2, (0.5, 0.9, 0.6), 0.9), (1.7, (0.5, 0.9, 0.5), 0))
    c.fx(fx.dome(RED), (1.00, (0.0, 0.50, 0.03), (0.30, 0.45, 0.30), (90, 72, 0)), (1.20, (0.34, 0.50, 0.12), (0.46, 0.62, 0.46), (90, 72, 0), "in"), (1.36, (0.52, 0.52, 0.16), (0.62, 0.35, 0.62), (90, 72, 0)), fade=[(1.0, 0), (1.12, 1), (1.22, 1), (1.36, 0)])
    for y, z in ((0.20, 0.12), (0.38, -0.12), (0.58, 0.14), (0.76, -0.06)):
        c.fx(fx.streak(SUN), (1.04, (0.0, y, z), (0.2, 1, 1), (0, -14, 0)), (1.20, (0.36, y, z + 0.08), (0.95, 1.3, 1.3), (0, -14, 0), "lin"), (1.45, (0.48, y, z + 0.1), (0.5, 0.5, 0.5), (0, -14, 0)), fade=[(1.04, 0), (1.12, 1), (1.25, 0.9), (1.45, 0)])
    pw.dust(c, 1.10, (0.02, FLOOR, 0.0), DUST, 0.50, 1.0, 11, 9)
    pw.impact(c, 1.21, (0.68, 0.72, 0.24), GOLD, 0.56, 1.6, 40, 7)
    pw.shock(c, 1.21, (0.66, 0.70, 0.22), GOLD, 0.75, 0.5, (90, 72, 0))
    pw.trail(c, 1.18, 1.38, (0.50, 0.55, 0.18), 0.62, 150, 10, GOLD, 72, 0.4)
    pw.shock(c, 1.80, (0.50, FLOOR, 0.12), GOLD, 0.55, 0.45)
    pw.dust(c, 1.80, (0.50, FLOOR, 0.12), DUST, 0.40, 0.7, 8, 8)
    c.dark((0, 0), (0.5, 0.35), (1.1, 0.65), (1.6, 0.5), (2.4, 0))
    return c.hit(1.22, 0.9, "launch").hit(1.8, 0.35, "land")


def wall():
    """The shield goes into the ground, the traveller's palm opens in front of him."""
    c = Clip("power_2", ("Ravinala: the fan that shelters", "Ravinala : l'éventail qui protège"), "power", 3.2, active=[(0.62, 2.40)])
    c.foe(0, 1.05)
    c.key(0.42, "io", at=(0, 0.02, -0.02), hips=(-6, 0, 0), chest=(-14, 10, 0), head=(-8, -6, 0), arm_l=(120, 25, 140, 10), arm_r=(60, 100, 90, 60), grip_l=(1, -12, -12, 0), squash=0.05, foot_l=(0.02, 0.02, 0.03, -8))
    c.key(0.58, "in", at=(0, -0.075, 0.03), hips=(18, 0, 0), chest=(16, 0, 0), head=(-14, 0, 0), arm_l=(52, -4, 62, -14), arm_r=(70, 60, 88, 10), grip_l=(1, 0, -14, 0), squash=-0.11, foot_l=(0.03, 0, 0.06, 0), foot_r=(-0.03, 0, -0.05, 0))
    c.key(0.80, "out", squash=0.02).key(1.05, "io", squash=0, at=(0, -0.065, 0.02), head=(-10, 0, 0)).key(1.7, "io", chest=(18, 2, 0)).key(2.35, "io", chest=(16, 0, 0))
    c.key(2.75, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_l="rest", arm_r="rest", grip_l=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0)).key(3.2)
    c.wake(GOLD, 0.40, 0.60, *EDGE)
    pw.impact(c, 0.58, (0.10, FLOOR + 0.04, 0.34), GOLD, 0.36, 1.0, 28, 3)
    at = (0, 0.03, 0.34)
    palm(c, 0.60, 2.60, at, 0.62, 13, 176, 0.55, -4)
    c.fx(fx.dome(LEAF), (0.62, (0, FLOOR, 0), 0.2), (0.95, (0, FLOOR, 0), (0.80, 1.12, 0.80), None, "over"), (2.35, (0, FLOOR, 0), (0.78, 1.10, 0.78), (0, 60, 0), "io"), (2.65, (0, FLOOR, 0), (0.95, 1.2, 0.95), (0, 70, 0)), fade=[(0.62, 0), (0.9, 0.8), (2.3, 0.7), (2.65, 0)])
    pw.split(c, 0.58, (0, FLOOR, 0.2), GOLD, 0.65, 2.7, 5, 10, 0.3)
    pw.shock(c, 0.58, (0, FLOOR, 0.15), LEAF, 1.25)
    pw.dust(c, 0.59, (0, FLOOR, 0.25), DUST, 0.55, 0.9, 5, 9)
    pw.rise(c, 0.8, 2.6, (0, FLOOR, 0), LEAF, 0.75, 1.0, 3, 30)
    c.light(LEAF, (0.6, (0, 0.5, 0.85), 0), (0.95, (0, 0.5, 0.85), 0.6), (2.2, (0, 0.5, 0.85), 0.5), (2.65, (0, 0.5, 0.85), 0))
    for k, (x, y) in enumerate(((-0.52, 0.55), (0.46, 0.78), (0.12, 0.36))):
        t = 1.25 + 0.3 * k
        pw.impact(c, t, (x, y, 0.60 - 0.2 * abs(x)), SUN, 0.20, 0.4, 16, 9 + k)
        pw.shock(c, t, (x, y, 0.58 - 0.2 * abs(x)), GOLD, 0.26, 0.35, (90, 60 * x, 0))
        c.hit(t, 0.2, "block")
    c.dark((0, 0), (0.55, 0.55), (2.2, 0.5), (2.9, 0))
    return c.hit(0.58, 0.7, "slam")


def renala():
    """Renala, the mother of the forest: he calls, everything holds its breath, he strikes the earth and the baobabs rise."""
    c = Clip("ultimate", ("Renala: the forest rises", "Renala : la forêt se lève"), "ultimate", 5.2, startup=1.55, active=[(1.55, 3.9)])
    c.foe(0, 0.95)
    c.key(0.30, "io", at=(0, -0.07, 0), hips=(12, 0, 0), chest=(20, 0, 0), head=(16, 0, 0), arm_r=(50, 10, 120, -40), arm_l=(45, 30, 80, -10), grip_l=(0.6, 0, -20, 0), squash=-0.06)
    c.key(0.52, "snap", at=(0, 0.015, 0), hips=(-8, 0, 0), chest=(-18, 0, 0), head=(-14, 0, 0), arm_r=(128, 90, 150, 80), arm_l=(118, 88, 135, 70), grip_l=(1, -20, 10, -20), squash=0.06).key(1.00, "io", chest=(-20, 0, 0))
    c.key(1.28, "out", at=(0, 0.55, 0), tuck=1, turn=0, foot_r=(0.0, 0.08, -0.04, 30), foot_l=(0, 0.04, 0.03, 10), squash=0.08, arm_l=(150, 40, 165, 20)).key(1.36, "io", at=(0, 0.57, 0))
    c.key(1.54, "in", at=(0, 0.0, 0), hips=(24, 0, 0), chest=(22, 0, 0), head=(4, 0, 0), arm_l=(72, 0, 78, -10), arm_r=(60, 60, 60, 10), grip_l=(1, -6, -14, 0), squash=0.12)
    c.key(1.60, "snap", at=(0, -0.074, 0.02), tuck=0, foot_r=(-0.03, 0, -0.06, 15), foot_l=(0.03, 0, 0.06, 0), squash=-0.11).key(1.78, "out", squash=0.02).key(2.1, "io", squash=0)
    c.key(2.9, "io", chest=(20, 0, 0), head=(-8, 0, 0)).key(3.35, "over", at=(0, 0.01, 0), hips=(-4, 0, 0), chest=(-10, 0, 0), head=(-6, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), arm_r=(138, 88, 160, 70), arm_l="rest", grip_l=(0, 0, 0, 0))
    c.key(4.3, "io", chest=(-8, 0, 0)).key(4.8, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest").key(5.2)
    pw.freeze(c, 0.50, (0, 1.0, -0.56), SUN)
    pw.pillar(c, 0.52, 1.50, (0, FLOOR, 0), GOLD, 0.36, 2.8, 0.6, 0.55)
    pw.rise(c, 0.5, 1.6, (0, FLOOR, 0), SUN, 0.5, 1.4, 8, 26)
    c.wake(GOLD, 1.38, 1.58, *EDGE)
    pw.impact(c, 1.57, (0.10, FLOOR + 0.05, 0.30), SUN, 0.55, 1.6, 40, 4)
    for k, colour in enumerate((GOLD, LEAF, RED)):
        pw.shock(c, 1.57 + 0.16 * k, (0, FLOOR, 0), colour, 2.0 - 0.2 * k, 0.8)
    pw.split(c, 1.57, (0, FLOOR, 0), GOLD, 1.45, 4.5, 8, 15, 0.5)
    pw.dust(c, 1.58, (0, FLOOR, 0), DUST, 1.25, 1.5, 6, 13)
    for k, (x, z, h) in enumerate(((-0.55, -0.32, 1.15), (0.60, -0.36, 1.25), (-0.95, 0.02, 0.88), (0.98, 0.0, 0.92), (0.03, -0.72, 1.50), (-0.74, 0.48, 0.52), (0.82, 0.48, 0.56))):
        t = 1.85 + 0.11 * k
        c.fx(fx.baobab(BARK, CROWN, k), (t, (x, -0.55 * h, z), (0.5 * h, 0.55 * h, 0.5 * h), (0, 40 * k - 50, 0)), (t + 0.42, (x, 0, z), (0.94 * h, 1.10 * h, 0.94 * h), (0, 40 * k, 0), "over"), (4.05 + 0.04 * k, (x, 0, z), h, (0, 40 * k + 8, 0), "io"),
             (4.60 + 0.04 * k, (x, -1.05 * h, z), (0.9 * h, h, 0.9 * h), (0, 40 * k + 30, 0), "in"), fade=[(t, 1), (4.55 + 0.04 * k, 1), (4.60 + 0.04 * k, 0)])
        c.fx(fx.pool(GOLD), (t - 0.05, (x, FLOOR, z), 0.1 * h), (t + 0.3, (x, FLOOR, z), 0.55 * h), (4.6, (x, FLOOR, z), 0.5 * h), fade=[(t - 0.05, 0), (t + 0.1, 1), (4.0, 0.6), (4.6, 0)])
        pw.dust(c, t, (x, FLOOR, z), DUST, 0.34 * h, 0.8, 20 + k, 7)
        c.hit(t + 0.05, 0.3, "rise")
    pw.rise(c, 2.2, 4.6, (0, FLOOR, 0), LEAF, 1.2, 1.5, 9, 44)
    c.light(SUN, (1.7, (0, 0.9, 1.0), 0), (2.4, (0, 0.9, 1.0), 1.1), (4.0, (0, 0.9, 1.0), 1.0), (4.8, (0, 0.9, 1.0), 0))
    c.dark((0.25, 0), (0.5, 0.9), (1.6, 0.85), (2.4, 0.5), (4.0, 0.45), (4.8, 0))
    return c.hit(0.5, 0.5, "freeze").hit(1.56, 1.0, "slam")


def victory():
    """A jump with the fist up, then the pose he was modelled in."""
    c = Clip("victory", ("Victory", "Victoire"), "victory", 3.0)
    c.key(0.22, "io", at=(0, -0.06, 0), hips=(8, 0, 0), chest=(10, 0, 0), arm_r=(30, 30, 70, -10), squash=-0.10)
    c.key(0.50, "out", at=(0, 0.28, 0), tuck=1, turn=180, arm_r=(140, 86, 162, 70), hips=(-4, 0, 0), chest=(-10, 0, 0), head=(-10, 0, 0), squash=0.10, foot_r=(0, 0.06, -0.05, 35), foot_l=(0, 0.0, 0.02, 20))
    c.key(0.78, "in", at=(0, 0.0, 0), turn=360, squash=0.06).key(0.84, "snap", at=(0, -0.05, 0), tuck=0, squash=-0.12, foot_r=(-0.02, 0, 0, 0), foot_l=(0.02, 0, 0, 0)).key(1.10, "over", at=(0, 0, 0), squash=0)
    c.key(1.70, "io", chest=(-8, 8, 3), head=(-8, 6, 4)).key(2.15, "over", arm_r="rest", chest=(0, 0, 0), head=(5, 0, 0), hips=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(2.5, "io", head=(-3, 0, 0)).key(3.0, "io", head=(0, 0, 0))
    c.wake(SUN, 0.24, 0.80, *FIST)
    pw.impact(c, 0.48, (-0.22, 1.18, 0.05), SUN, 0.36, 0.8, 26, 1)
    pw.shock(c, 0.82, (0, FLOOR, 0), GOLD, 0.85)
    pw.dust(c, 0.82, (0, FLOOR, 0), DUST, 0.45, 0.8, 2, 8)
    palm(c, 1.00, 2.50, (0, 0.46, -0.22), 0.85, 11, 190)
    pw.rise(c, 1.0, 2.6, (0, FLOOR, -0.1), GOLD, 0.6, 1.2, 4, 24)
    c.light(GOLD, (1.0, (0, 1.1, 0.5), 0), (1.3, (0, 1.1, 0.5), 0.5), (2.0, (0, 1.1, 0.5), 0.5), (2.5, (0, 1.1, 0.5), 0))
    c.dark((0, 0), (0.4, 0.4), (2.0, 0.4), (2.6, 0))
    return c.hit(0.82, 0.3, "land")


def sign(c, t):
    palm(c, t, t + 1.35, (0, 0.48, -0.22), 0.95, 11, 180)
    pw.shock(c, t, (0, FLOOR, 0), GOLD, 1.2)
    c.light(GOLD, (t, (0, 1.15, 0.5), 0), (t + 0.3, (0, 1.15, 0.5), 0.6), (t + 1.3, (0, 1.15, 0.5), 0))


LOOK = dict(colours=(GOLD, GREEN), floor=FLOOR, dust=DUST, sign=sign, run=dict(arm_l=(60, 20, 80, -10)), fly=dict(arm_l=(70, 40, 90, 10)), walk=dict(arm_l="rest"), pose=dict(chest=(-6, -8, 0), head=(-6, 6, 0), arm_r=(138, 88, 160, 70), fingers_r=0))
MORE = common.entrances(LOOK, ("Entrance: the relay runner", "Entrée : le coureur du roi"), ("Entrance: over the ramparts", "Entrée : par-dessus les remparts"), ("Entrance: the gate of the sun", "Entrée : la porte du soleil"))


def clips():
    return [common.idle(), entrance(), *MORE, combo(), savika(), wall(), renala(), common.hit(), common.down(), victory()]
