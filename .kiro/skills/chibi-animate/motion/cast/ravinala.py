"""Kapiteny Ravinala (generation 10): the zebu's charge, the traveller's palm as a wall, the baobabs. Places in GLB units, read on `cast/gen10.py`."""
from .. import fx
from ..clip import Clip
from ..fx import fade, lin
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
PARTS = [("shield*", "=shield"), ("rose*", "=shield"), ("grip", "=shield"), ("hand_r", "=hand_r"), ("hand_l", "=hand_l"), ("bracer_r", "=fore_r"), ("bracer_l", "=fore_l"), ("cuff_r", "=fore_r"), ("cuff_l", "=fore_l"),
         ("tunic", "~arms"), ("trousers", "~legs"), ("boot_r", "=foot_r"), ("sole_r", "=foot_r"), ("boot_l", "=foot_l"), ("sole_l", "=foot_l"), ("plinth", "=root"), ("head", "~neck"),
         ("collar", "=chest"), ("hem", "=body"), ("belt", "=body"), ("buckle", "=body"), ("ruby", "=body"), ("point_*", "=body"), ("sash", "on tunic"), ("strap", "on tunic"), ("trim", "on tunic"), ("sash_back", "on tunic"),
         ("epaulette_*", "with tunic"), ("braid_*", "with tunic"), ("medal_*", "with tunic"), ("stud_*", "with tunic"), ("chain", "with tunic"), ("*", "=head")]

GOLD, SUN, RED, GREEN, LEAF, DUST = lin(255, 196, 70), lin(255, 226, 130), lin(240, 48, 44), lin(40, 190, 110), lin(120, 220, 120), lin(222, 190, 150)
FLOOR = 0.034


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
    c.fx(fx.beam(SUN, 0.16), (0.12, (0, FLOOR, 0), (0.4, 3, 0.4)), (0.5, (0, FLOOR, 0), (1, 3, 1), None, "in"), (0.85, (0, FLOOR, 0), (0.02, 3, 0.02)))
    c.fx(fx.ring(GOLD), (0.5, (0, FLOOR, 0), 0.1), (1.05, (0, FLOOR, 0), 1.15), (1.2, (0, FLOOR, 0), (1.2, 0, 1.2)))
    c.fx(fx.cracks(GOLD, 11), (0.5, (0, FLOOR, 0), 0.1), (0.62, (0, FLOOR, 0), 0.75), (1.3, (0, FLOOR, 0), 0.78), (1.6, (0, FLOOR, 0), (0.78, 1, 0.01)))
    c.fx(fx.cloud(DUST, 11, 3), (0.5, (0, FLOOR, 0), 0.12), (1.0, (0, FLOOR, 0), (0.75, 0.55, 0.75)), (1.4, (0, 0.06, 0), 0.0))
    c.fx(fx.fan(GOLD, GREEN, 13, 200), (1.3, (0, 0.45, -0.22), 0.0), (1.75, (0, 0.5, -0.22), 1.02, None, "over"), (2.5, (0, 0.5, -0.22), 1.0), (2.8, (0, 0.45, -0.22), 0.0, None, "in"))
    return c.hit(0.52, 1.0, "land").hit(1.5, 0.3, "flare")


def combo():
    """Fist, shield, forehead: three blows, each one bigger, a stop on every contact."""
    c = Clip("combo", ("Combo: fist, shield, horns", "Combo : poing, bouclier, cornes"), "attack", 2.4, active=[(0.22, 0.30), (0.62, 0.72), (1.22, 1.34)])
    c.key(0.14, "io", turn=30, hips=(4, -16, 0), chest=(2, -26, 0), head=(0, 30, 0), arm_r=(42, 150, 80, 30), at=(0, -0.025, -0.02), foot_l=(0.02, 0, 0.05, 0), foot_r=(-0.02, 0, -0.04, 0))
    c.key(0.22, "snap", hips=(8, 18, 0), chest=(8, 34, 0), head=(0, -34, 0), arm_r=(88, -6, 90, -4), at=(0, -0.03, 0.05), squash=0.03).key(0.30, "lin")
    c.key(0.48, "io", hips=(4, 26, 0), chest=(4, 34, 4), arm_r=(35, 60, 75, 20), arm_l=(60, 20, 95, -20), at=(0, -0.04, 0.0), squash=-0.04, grip_l=(1, 0, -50, 10))
    c.key(0.62, "snap", hips=(6, -24, 0), chest=(6, -34, -4), head=(0, 20, 0), arm_l=(92, 45, 92, 40), grip_l=(1, 0, 20, -8), at=(0.0, -0.03, 0.07), foot_l=(0.02, 0, 0.10, 0), squash=0.03).key(0.74, "lin")
    c.key(1.06, "io", hips=(-14, 0, 0), chest=(-20, 0, 0), head=(-20, 0, 0), arm_r=(40, 120, 70, 60), arm_l=(40, 80, 60, 40), grip_l=(0.6, 0, 0, 0), at=(0, -0.045, -0.05), foot_l=(0.02, 0, 0.03, 0), squash=-0.05)
    c.key(1.22, "in", hips=(22, 0, 0), chest=(26, 0, 0), head=(26, 0, 0), at=(0, -0.03, 0.13), foot_l=(0.02, 0, 0.13, 0), foot_r=(-0.02, 0, -0.02, 25), squash=0.05).key(1.38, "lin")
    c.key(2.0, "io", turn=0, hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", grip_l=(0, 0, 0, 0), at=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), squash=0).key(2.4)
    c.fx(fx.star(SUN, 9, 2), (0.21, (0.10, 0.58, 0.40), 0.05), (0.27, (0.12, 0.58, 0.42), 0.24), (0.40, (0.13, 0.58, 0.44), 0.0))
    c.fx(fx.slash(RED, 150), (0.52, (0.12, 0.42, 0.22), 0.1, (90, 60, 0)), (0.64, (0.14, 0.42, 0.24), 0.50, (90, -20, 0), "lin"), (0.80, (0.14, 0.42, 0.24), (0.55, 0.55, 0.0), (90, -60, 0)))
    c.fx(fx.star(GOLD, 10, 4), (0.62, (0.28, 0.42, 0.42), 0.05), (0.69, (0.28, 0.42, 0.42), 0.32), (0.84, (0.28, 0.42, 0.42), 0.0))
    c.fx(fx.star(SUN, 13, 5), (1.21, (0.22, 0.72, 0.48), 0.05), (1.29, (0.22, 0.72, 0.48), 0.55), (1.50, (0.22, 0.72, 0.48), 0.0))
    c.fx(fx.ring(GOLD), (1.21, (0.20, 0.72, 0.44), 0.05, (80, 25, 0)), (1.60, (0.24, 0.72, 0.52), 0.62, (80, 25, 0)), (1.7, (0.24, 0.72, 0.52), (0.66, 0, 0.66), (80, 25, 0)))
    return c.hit(0.22, 0.35).hit(0.62, 0.5).hit(1.22, 0.85)


def savika():
    """The zebu: scrapes the ground, lowers the horns, crosses the stage and lifts everything it meets."""
    c = Clip("power_1", ("Savika: the zebu's charge", "Savika : la charge du zébu"), "power", 3.0, active=[(1.20, 1.52)])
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
        c.fx(fx.cloud(DUST, 6, int(t * 100)), (t, (-0.10, FLOOR, -0.05), 0.03), (t + 0.22, (-0.22, FLOOR, -0.10), (0.17, 0.13, 0.17)), (t + 0.40, (-0.26, 0.07, -0.12), 0.0))
    for side in (-1, 1):
        c.fx(fx.orb(RED, 0.5), (0.55, (side * 0.15, 1.13, 0.06), 0.0), (0.95, (side * 0.15, 1.13, 0.06), 0.075), (1.5, (side * 0.15, 1.13, 0.06), 0.085), (1.75, (side * 0.15, 1.13, 0.06), 0.0), parent="head")
    c.fx(fx.dome(RED, 0.6), (1.0, (0.0, 0.55, 0.05), 0.0, (90, 66, 0)), (1.18, (0.30, 0.55, 0.14), (0.42, 0.75, 0.42), (90, 66, 0)), (1.36, (0.55, 0.6, 0.2), (0.5, 0.2, 0.5), (90, 66, 0)), (1.46, (0.6, 0.6, 0.2), 0.0, (90, 66, 0)))
    for y, z in ((0.25, 0.10), (0.48, -0.10), (0.70, 0.12)):
        c.fx(fx.tube([(-1, 0, 0), (-0.5, 0, 0), (0, 0, 0)], [0.002, 0.012, 0.004], [fade(SUN, 0), fade(SUN, 0.6), fx.WHITE], 6), (1.04, (-0.1, y, z), (0.05, 1, 1)), (1.20, (0.34, y, z + 0.08), (0.75, 1, 1), (0, -14, 0), "lin"), (1.42, (0.42, y, z + 0.1), (0.0, 0.2, 0.2), (0, -14, 0)))
    c.fx(fx.star(GOLD, 12, 7), (1.21, (0.66, 0.80, 0.24), 0.05), (1.32, (0.68, 0.86, 0.24), 0.60), (1.56, (0.70, 0.95, 0.24), 0.0))
    c.fx(fx.slash(GOLD, 200, 0.4), (1.20, (0.50, 0.55, 0.16), 0.2, (0, -62, -150)), (1.40, (0.52, 0.66, 0.16), 0.62, (0, -62, -20), "lin"), (1.62, (0.52, 0.72, 0.16), (0.66, 0.66, 0.0), (0, -62, 20)))
    c.fx(fx.ring(GOLD), (1.80, (0.50, 0.006, 0.12), 0.05), (2.15, (0.50, 0.006, 0.12), 0.45), (2.25, (0.5, 0.006, 0.12), (0.47, 0, 0.47)))
    return c.hit(1.22, 0.9, "launch").hit(1.8, 0.35, "land")


def wall():
    """The shield goes into the ground, the traveller's palm opens in front of him."""
    c = Clip("power_2", ("Ravinala: the fan that shelters", "Ravinala : l'éventail qui protège"), "power", 3.2, active=[(0.62, 2.40)])
    c.key(0.42, "io", at=(0, 0.02, -0.02), hips=(-6, 0, 0), chest=(-14, 10, 0), head=(-8, -6, 0), arm_l=(120, 25, 140, 10), arm_r=(60, 100, 90, 60), grip_l=(1, -12, -12, 0), squash=0.05, foot_l=(0.02, 0.02, 0.03, -8))
    c.key(0.58, "in", at=(0, -0.075, 0.03), hips=(18, 0, 0), chest=(16, 0, 0), head=(-14, 0, 0), arm_l=(52, -4, 62, -14), arm_r=(70, 60, 88, 10), grip_l=(1, 0, -14, 0), squash=-0.11, foot_l=(0.03, 0, 0.06, 0), foot_r=(-0.03, 0, -0.05, 0))
    c.key(0.80, "out", squash=0.02).key(1.05, "io", squash=0, at=(0, -0.065, 0.02), head=(-10, 0, 0)).key(1.7, "io", chest=(18, 2, 0)).key(2.35, "io", chest=(16, 0, 0))
    c.key(2.75, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_l="rest", arm_r="rest", grip_l=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0)).key(3.2)
    at = (0, 0.03, 0.38)
    c.fx(fx.fan(GOLD, GREEN, 13, 176), (0.60, at, (0.1, 0.05, 1), (-8, 0, 0)), (0.95, at, 0.74, (-4, 0, 0), "over"), (1.6, at, 0.71, (-6, 0, 0), "io"), (2.3, at, 0.74, (-4, 0, 0), "io"), (2.55, at, (0.74, 0.0, 1), (10, 0, 0), "in"))
    c.fx(fx.fan(SUN, RED, 9, 150), (0.72, at, (0.1, 0.05, 1), (6, 0, 0)), (1.10, at, 0.46, (8, 0, 0), "over"), (2.3, at, 0.44, (10, 0, 0), "io"), (2.5, at, (0.46, 0.0, 1), (20, 0, 0), "in"))
    c.fx(fx.cracks(GOLD, 9, 5), (0.58, (0, FLOOR, 0.2), 0.05), (0.70, (0, FLOOR, 0.2), 0.62), (2.2, (0, FLOOR, 0.2), 0.64), (2.45, (0, FLOOR, 0.2), (0.64, 1, 0.0)))
    c.fx(fx.ring(LEAF), (0.58, (0, FLOOR, 0.15), 0.05), (1.10, (0, FLOOR, 0.15), 1.05), (1.22, (0, FLOOR, 0.15), (1.1, 0, 1.1)))
    for k, (x, y) in enumerate(((-0.45, 0.55), (0.40, 0.75), (0.1, 0.35))):
        t = 1.25 + 0.3 * k
        c.fx(fx.star(SUN, 7, 9 + k), (t, (x, y, 0.55), 0.02), (t + 0.06, (x, y, 0.55), 0.20), (t + 0.2, (x, y, 0.55), 0.0))
        c.hit(t, 0.2, "block")
    return c.hit(0.58, 0.7, "slam")


def renala():
    """Renala, the mother of the forest: he calls, everything holds its breath, he strikes the earth and the baobabs rise."""
    c = Clip("ultimate", ("Renala: the forest rises", "Renala : la forêt se lève"), "ultimate", 5.2, startup=1.55, active=[(1.55, 3.9)])
    c.key(0.30, "io", at=(0, -0.07, 0), hips=(12, 0, 0), chest=(20, 0, 0), head=(16, 0, 0), arm_r=(50, 10, 120, -40), arm_l=(45, 30, 80, -10), grip_l=(0.6, 0, -20, 0), squash=-0.06)
    c.key(0.52, "snap", at=(0, 0.015, 0), hips=(-8, 0, 0), chest=(-18, 0, 0), head=(-14, 0, 0), arm_r=(128, 90, 150, 80), arm_l=(118, 88, 135, 70), grip_l=(1, -20, 10, -20), squash=0.06).key(1.00, "io", chest=(-20, 0, 0))
    c.key(1.28, "out", at=(0, 0.55, 0), tuck=1, turn=0, foot_r=(0.0, 0.08, -0.04, 30), foot_l=(0, 0.04, 0.03, 10), squash=0.08, arm_l=(150, 40, 165, 20)).key(1.36, "io", at=(0, 0.57, 0))
    c.key(1.54, "in", at=(0, 0.0, 0), hips=(24, 0, 0), chest=(22, 0, 0), head=(4, 0, 0), arm_l=(72, 0, 78, -10), arm_r=(60, 60, 60, 10), grip_l=(1, -6, -14, 0), squash=0.12)
    c.key(1.60, "snap", at=(0, -0.074, 0.02), tuck=0, foot_r=(-0.03, 0, -0.06, 15), foot_l=(0.03, 0, 0.06, 0), squash=-0.11).key(1.78, "out", squash=0.02).key(2.1, "io", squash=0)
    c.key(2.9, "io", chest=(20, 0, 0), head=(-8, 0, 0)).key(3.35, "over", at=(0, 0.01, 0), hips=(-4, 0, 0), chest=(-10, 0, 0), head=(-6, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), arm_r=(138, 88, 160, 70), arm_l="rest", grip_l=(0, 0, 0, 0))
    c.key(4.3, "io", chest=(-8, 0, 0)).key(4.8, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest").key(5.2)
    c.fx(fx.beam(GOLD, 0.34, False), (0.45, (0, FLOOR, 0), (0.2, 0.2, 0.2)), (0.62, (0, FLOOR, 0), (1, 2.6, 1)), (1.25, (0, FLOOR, 0), (0.9, 2.8, 0.9)), (1.45, (0, FLOOR, 0), (0.0, 2.8, 0.0)))
    c.fx(fx.star(SUN, 14, 3), (0.48, (0, 1.05, 0.22), 0.05), (0.58, (0, 1.05, 0.22), 0.8), (0.90, (0, 1.05, 0.22), (1.3, 0.05, 0.9)), (1.02, (0, 1.05, 0.22), 0.0))
    for k, c0 in enumerate((GOLD, LEAF, RED)):
        c.fx(fx.ring(c0, 0.6), (1.56 + 0.16 * k, (0, FLOOR + 0.002 * k, 0), 0.05), (2.25 + 0.2 * k, (0, FLOOR, 0), 1.75 - 0.2 * k), (2.4 + 0.2 * k, (0, FLOOR, 0), (1.8 - 0.2 * k, 0, 1.8 - 0.2 * k)))
    c.fx(fx.cracks(GOLD, 15, 8), (1.56, (0, FLOOR, 0), 0.1), (1.80, (0, FLOOR, 0), 1.35), (3.8, (0, FLOOR, 0), 1.4), (4.2, (0, FLOOR, 0), (1.4, 1, 0.0)))
    c.fx(fx.cloud(DUST, 13, 6), (1.56, (0, FLOOR, 0), 0.1), (2.1, (0, FLOOR, 0), (1.1, 0.6, 1.1)), (2.6, (0, 0.1, 0), 0.0))
    for k, (x, z, h) in enumerate(((-0.50, -0.30, 1.15), (0.55, -0.34, 1.25), (-0.86, 0.02, 0.85), (0.90, 0.0, 0.90), (0.02, -0.65, 1.50), (-0.66, 0.46, 0.50), (0.74, 0.46, 0.54))):
        t = 1.85 + 0.11 * k
        c.fx(fx.baobab(lin(255, 178, 80), lin(96, 224, 120), k), (t, (x, 0, z), (0.3, 0.02, 0.3)), (t + 0.34, (x, 0, z), (0.92 * h, 1.12 * h, 0.92 * h), (0, 40 * k, 0), "over"), (4.05 + 0.04 * k, (x, 0, z), h, (0, 40 * k + 8, 0), "io"),
             (4.45 + 0.04 * k, (x, 0, z), (0.0, 1.3 * h, 0.0), (0, 40 * k + 60, 0), "in"))
        c.hit(t + 0.05, 0.35, "rise")
    return c.hit(0.5, 0.5, "freeze").hit(1.56, 1.0, "slam")


def victory():
    """A jump with the fist up, then the pose he was modelled in."""
    c = Clip("victory", ("Victory", "Victoire"), "victory", 3.0)
    c.key(0.22, "io", at=(0, -0.06, 0), hips=(8, 0, 0), chest=(10, 0, 0), arm_r=(30, 30, 70, -10), squash=-0.10)
    c.key(0.50, "out", at=(0, 0.28, 0), tuck=1, turn=180, arm_r=(140, 86, 162, 70), hips=(-4, 0, 0), chest=(-10, 0, 0), head=(-10, 0, 0), squash=0.10, foot_r=(0, 0.06, -0.05, 35), foot_l=(0, 0.0, 0.02, 20))
    c.key(0.78, "in", at=(0, 0.0, 0), turn=360, squash=0.06).key(0.84, "snap", at=(0, -0.05, 0), tuck=0, squash=-0.12, foot_r=(-0.02, 0, 0, 0), foot_l=(0.02, 0, 0, 0)).key(1.10, "over", at=(0, 0, 0), squash=0)
    c.key(1.70, "io", chest=(-8, 8, 3), head=(-8, 6, 4)).key(2.15, "over", arm_r="rest", chest=(0, 0, 0), head=(5, 0, 0), hips=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(2.5, "io", head=(-3, 0, 0)).key(3.0, "io", head=(0, 0, 0))
    c.fx(fx.star(SUN, 11, 1), (0.42, (-0.16, 1.02, 0.1), 0.05), (0.56, (-0.16, 1.18, 0.1), 0.36, (0, 0, 40)), (0.85, (-0.16, 1.1, 0.1), 0.0, (0, 0, 90)))
    c.fx(fx.ring(GOLD), (0.82, (0, FLOOR, 0), 0.05), (1.25, (0, FLOOR, 0), 0.7), (1.35, (0, FLOOR, 0), (0.72, 0, 0.72)))
    return c.hit(0.82, 0.3, "land")


def clips():
    return [common.idle(), entrance(), combo(), savika(), wall(), renala(), common.hit(), victory()]
