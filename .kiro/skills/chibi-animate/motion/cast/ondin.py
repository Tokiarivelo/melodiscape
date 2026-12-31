"""Ondin, the lighthouse keeper (generation 9): his lantern swings on its chain by itself, he has the lighthouse's beam, the tide and what sleeps under it."""
from .. import fx
from .. import powers as pw
from ..clip import Clip
from ..fight.poses import AIR, LOW, READY, T, k, own, swaying
from ..fx import lin
from ..hands import hanging
from . import common

SKELETON = dict(
    floor=0.038,
    joints=dict(body=(0, 0.335, -0.012), spine=(0, 0.410, -0.012), chest=(0, 0.505, -0.012), head=(0.002, 0.632, -0.020),
                arm_r=(-0.088, 0.570, -0.012), fore_r=(-0.172, 0.462, 0.042), hand_r=(-0.216, 0.428, 0.084), arm_l=(0.088, 0.570, -0.012), fore_l=(0.150, 0.462, -0.002), hand_l=(0.200, 0.352, 0.012),
                thigh_l=(0.070, 0.315, -0.006), shin_l=(0.075, 0.225, -0.004), foot_l=(0.074, 0.130, -0.004)),
    tips=dict(head=(0, 1.0, 0), hand_r=(-0.262, 0.420, 0.112), hand_l=(0.216, 0.300, 0.018), foot_l=(0.088, 0.055, 0.08), foot_r=(-0.088, 0.055, 0.08)),
    extra=[("lamp", "hand_r", (-0.288, 0.418, 0.132), (-0.316, 0.10, 0.132))],
    trunk=[(0.258, 0.193, 0.150, -0.014), (0.338, 0.177, 0.142, -0.014), (0.398, 0.158, 0.132, -0.014), (0.458, 0.141, 0.122, -0.014), (0.518, 0.128, 0.112, -0.014), (0.573, 0.114, 0.100, -0.016),
           (0.613, 0.086, 0.084, -0.018), (0.638, 0.062, 0.066, -0.020)],
    limb=dict(arm=0.050, leg=0.06))
SPRINGS = [("lamp", 11.0, 2.6, 0.0)]                                                    # joint, gravity, damping, stiffness: a weight on a chain

HANDS = dict(l=hanging((0.150, 0.462, -0.002), (0.200, 0.352, 0.012), 1, 0.00108, new="hand_l", rest=1))
PARTS = [("lamp_*", "=lamp"), ("chain", "=lamp"), ("hand_r", "=hand_r"), ("hand_l", "~hand_l"), ("cuff_r", "=fore_r"), ("cuff_l", "=fore_l"), ("coat", "~arms skirt"), ("breeches", "~legs"),
         ("boot_r", "=foot_r"), ("sole_r", "=foot_r"), ("bootring_r", "=foot_r"), ("boot_l", "=foot_l"), ("sole_l", "=foot_l"), ("bootring_l", "=foot_l"), ("sock_r", "=shin_r"), ("sock_l", "=shin_l"),
         ("plinth", "=root"), ("head", "~neck"), ("collar", "on coat"), ("point_*", "with coat"), ("knob", "with coat"), ("clasp_*", "with coat"), ("cord*", "on coat"), ("loop*", "with coat"),
         ("button_*", "with coat"), ("pocket_*", "on coat"), ("toggle_*", "with coat"), ("vest", "~trunk"), ("shirt", "~trunk"), ("belt", "=body"), ("buckle", "=body"), ("fly", "=body"), ("*", "=head")]
SEW = dict(coat={})                                                                     # sleeves that hang against the side: unpicked (`seams`)

SEA, DEEP, FOAM, LIGHT, AMBER = lin(70, 200, 225), lin(16, 84, 140), lin(214, 246, 250), lin(255, 238, 170), lin(255, 190, 80)
FLOOR = 0.042
LAMP = ("lamp", (-0.317, 0.135, 0.132))                                                # the light inside the lantern
LANTERN = ("lamp", (-0.31, 0.24, 0.13), (-0.318, 0.055, 0.135))                         # what draws its trail
BOOT = ("foot_l", (0.078, 0.13, 0.0), (0.09, 0.05, 0.11))
at0 = (0, 0, 0)
UP = (112, 88, 126, 84)                                                                # the lantern held out and up, clear of the hat


def splash(c, t, at, size, high, long, seed=0, turn=30, light=0.0):
    """Water thrown up and out: it stands, opens, falls, and leaves foam on the ground."""
    x, y, z = at
    c.fx(fx.wave(SEA, DEEP, seed), (t, at, (0.28 * size, 0.12 * high, 0.28 * size)), (t + 0.30 * long, at, (0.62 * size, high, 0.62 * size), (0, 0.5 * turn, 0)), (t + long, at, (size, 0.12 * high, size), (0, turn, 0), "io"), fade=[(t, 1), (t + 0.6 * long, 1), (t + long, 0)])
    c.fx(fx.drops(FOAM, 60, seed), (t, at, (0.2 * size, 0.1 * high, 0.2 * size)), (t + 0.32 * long, at, (0.72 * size, 0.95 * high, 0.72 * size)), (t + 1.0 * long, (x, y - 0.45 * high, z), (1.10 * size, 0.85 * high, 1.10 * size), None, "in"), fade=[(t, 1), (t + 0.8 * long, 1), (t + long, 0)])
    c.fx(fx.pool(SEA), (t, (x, y + 0.012, z), 0.4 * size), (t + 0.5 * long, (x, y + 0.012, z), 1.1 * size), (t + 1.2 * long, (x, y + 0.012, z), 1.2 * size), fade=[(t, 0.6), (t + 0.5 * long, 0.5), (t + 1.2 * long, 0)])
    if light:
        c.light(SEA, (t, (x, y + 0.35, z + 0.6), 0), (t + 0.08, (x, y + 0.35, z + 0.6), light), (t + 0.5 * long, (x, y + 0.35, z + 0.6), 0.6 * light), (t + long, (x, y + 0.35, z + 0.6), 0))


def lit(c):
    """The lantern burns all the time."""
    T = c.length
    c.fx(fx.orb(LIGHT), (0, at0, 0.075), (T, at0, 0.075), follow=LAMP, fade=[(0, 0.75), (T, 0.75)])
    c.light(AMBER, (0, (-0.05, 0.02, 0.24), 0.16), (T, (-0.05, 0.02, 0.24), 0.16), follow=LAMP)
    return c


def entrance():
    """A whirlpool opens, he is thrown out of it, lands, and lights the room."""
    c = Clip("entrance", ("Entrance: out of the waves", "Entrée : sorti des flots"), "entrance", 4.0, active=[(0.95, 1.1)])
    c.keys = [(0, dict(grow=-1, at=(0, 0.05, 0), turn=-540, tuck=1), "io")]
    c.key(0.42, "lin", grow=-0.98).key(0.72, "out", grow=0, at=(0, 0.62, 0), turn=-90, arm_r=(95, 90, 100, 85), arm_l=(95, 90, 100, 85), foot_r=(0, 0.05, -0.02, 25), foot_l=(0, 0.02, 0.03, 15), squash=0.10)
    c.key(0.95, "in", at=(0, 0.02, 0), turn=0, squash=0.08).key(1.0, "snap", at=(0, -0.08, 0), tuck=0, hips=(14, 0, 0), chest=(12, 0, 0), foot_r=(-0.02, 0, 0, 0), foot_l=(0.02, 0, 0, 0), arm_r=(60, 80, 75, 60), arm_l=(60, 80, 75, 60), squash=-0.16)
    c.key(1.18, "out", squash=0.02).key(1.5, "io", at=(0, -0.06, 0), squash=0, head=(10, 0, 0))
    c.key(1.95, "over", at=(0, 0.004, 0), hips=(-3, 0, 0), chest=(-8, -10, 0), head=(-6, 8, 0), arm_r=UP, arm_l=(35, 80, 55, 40)).key(2.4, "io", chest=(-6, 24, 0), head=(-4, 10, 0)).key(3.0, "io", chest=(-6, -24, 0), head=(-4, -10, 0))
    c.key(3.5, "io", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(4.0)
    c.fx(fx.pool(SEA), (0.0, (0, FLOOR, 0), 0.2), (0.4, (0, FLOOR, 0), 1.0), (1.2, (0, FLOOR, 0), 1.3), fade=[(0, 0), (0.3, 1), (0.9, 0.8), (1.6, 0)])
    c.fx(fx.swirl(SEA, 1.6, 1.15, 0.42, 0.58, 4, True), (0.0, (0, FLOOR, 0), (0.75, 0.9, 0.75)), (0.55, (0, FLOOR, 0), (0.85, 1.12, 0.85), (0, 420, 0), "io"), (0.95, (0, FLOOR, 0), (1.15, 1.0, 1.15), (0, 700, 0), "lin"), (1.20, (0, FLOOR, 0), (1.5, 0.55, 1.5), (0, 760, 0)),
         draw=[(0, -1, 0), (0.5, -1, 1.1), (0.9, 0, 1.1), (1.2, 1.1, 1.1)])
    splash(c, 0.05, (0, 0.01, 0), 0.55, 0.85, 0.95, 1, 260)
    splash(c, 0.97, (0, 0.01, 0), 1.20, 0.60, 0.85, 4, 40, 0.6)
    pw.rise(c, 0.1, 1.3, (0, FLOOR, 0), FOAM, 0.5, 1.2, 2, 26)
    pw.shock(c, 0.98, (0, FLOOR, 0), FOAM, 1.45, 0.7)
    pw.impact(c, 2.18, (0, 0, 0), LIGHT, 0.34, 0.25, 16, 2, LAMP, 0.35)
    c.fx(fx.cone(LIGHT, 0.36, 1.6), (2.18, at0, 1.0, (4, -20, 0)), (2.28, at0, 1.0, (4, -10, 0)), (2.50, at0, 1.0, (4, 55, 0), "io"), (3.0, at0, 1.0, (4, -50, 0), "io"), (3.25, at0, 1.0, (4, -60, 0)), follow=LAMP, draw=[(2.18, -1, 0), (2.32, -1, 1.1)], fade=[(2.18, 1), (2.9, 1), (3.25, 0)])
    c.light(SEA, (0.05, (0, 0.4, 0.5), 0), (0.4, (0, 0.5, 0.5), 0.8), (1.0, (0, 0.4, 0.5), 0.8), (1.6, (0, 0.3, 0.5), 0))
    c.dark((0, 0.8), (1.2, 0.7), (2.0, 0.65), (3.0, 0.5), (3.5, 0))
    return c.hit(0.45, 0.4, "splash").hit(0.98, 0.7, "land").hit(2.19, 0.3, "flare")


def combo():
    """The lantern thrown round him on its chain, a boot, the lantern brought down."""
    c = Clip("combo", ("Combo: lantern, boot, anvil", "Combo : lanterne, botte, enclume"), "attack", 2.7, active=[(0.34, 0.52), (0.92, 1.02), (1.62, 1.74)])
    c.foe(18, 0.68)
    c.key(0.20, "io", turn=-35, hips=(4, -14, 0), chest=(4, -24, 0), head=(0, 34, 0), arm_r=(62, 140, 70, 130), at=(0, -0.03, 0), foot_l=(0.02, 0, 0.03, 0), foot_r=(-0.02, 0, -0.02, 0))
    c.key(0.52, "out", turn=325, hips=(4, 12, 0), chest=(4, 18, 0), head=(0, -10, 0), arm_r=(88, 60, 90, 40), arm_l=(80, 90, 85, 80), at=(0, -0.02, 0), foot_r=(0, 0.02, 0, 0))
    c.key(0.78, "io", turn=390, hips=(-8, 0, 6), chest=(-8, -8, 0), foot_l=(0.0, 0.10, 0.02, 10), foot_r=(0, 0, 0, 0), at=(-0.03, -0.02, -0.02), arm_r=(60, 70, 80, 60), arm_l=(60, 110, 75, 90), head=(0, 0, 0))
    c.key(0.92, "snap", hips=(-24, 10, 8), chest=(-10, -10, 0), foot_l=(0.0, 0.24, 0.24, -55), at=(-0.03, -0.01, 0.0), squash=0.03).key(1.02, "lin")
    c.key(1.40, "io", turn=378, foot_l=(0.02, 0, 0.04, 0), hips=(-8, 0, 0), chest=(-20, 0, 0), head=(-10, 0, 0), arm_r=(150, 60, 165, 40), arm_l=(70, 90, 90, 60), at=(0, 0.02, -0.02), squash=0.04)
    c.key(1.62, "in", hips=(24, 0, 0), chest=(26, 0, 0), head=(-8, 0, 0), arm_r=(62, 5, 66, 0), at=(0, -0.07, 0.06), foot_l=(0.02, 0, 0.09, 0), squash=-0.08).key(1.76, "lin")
    c.key(2.3, "io", turn=360, hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", at=(0, 0, 0), foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0), squash=0).key(2.7)
    c.wake(AMBER, 0.20, 0.72, *LANTERN, keep=0.3).wake(SEA, 0.80, 1.00, *BOOT).wake(LIGHT, 1.40, 1.66, *LANTERN)
    pw.impact(c, 0.42, (0.36, 0.34, 0.30), AMBER, 0.26, 0.6, 14, 2)
    pw.impact(c, 0.93, (0.22, 0.42, 0.42), FOAM, 0.28, 0.7, 22, 3)
    splash(c, 0.93, (0.22, 0.34, 0.40), 0.26, 0.35, 0.5, 3, 40, 0)
    pw.impact(c, 1.63, (0.04, 0.12, 0.50), LIGHT, 0.46, 1.2, 26, 6)
    splash(c, 1.63, (0.04, 0.0, 0.42), 0.68, 0.62, 0.75, 8)
    pw.shock(c, 1.63, (0.04, FLOOR, 0.42), AMBER, 0.95)
    pw.split(c, 1.63, (0.04, FLOOR, 0.42), AMBER, 0.5, 2.3, 3, 8, 0.3)
    c.dark((0, 0), (0.25, 0.3), (1.4, 0.45), (1.7, 0.65), (2.4, 0))
    return c.hit(0.42, 0.4).hit(0.92, 0.5).hit(1.62, 0.85, "slam")


def lighthouse():
    """The lamp opens: a beam that goes round the stage, and holds what it lights."""
    c = Clip("power_1", ("Lighthouse: the beam that holds", "Phare : le faisceau qui fige"), "power", 3.4, active=[(0.70, 2.50)])
    c.foe(0, 1.10)
    c.key(0.35, "io", at=(0, -0.05, 0), hips=(8, 0, 0), chest=(12, 10, 0), head=(12, 0, 0), arm_r=(40, 20, 70, -20), arm_l=(40, 40, 80, -10), squash=-0.05)
    c.key(0.66, "over", at=(0, 0.008, 0), hips=(-5, 0, 0), chest=(-10, -26, 0), head=(-4, -8, 0), arm_r=UP, arm_l=(92, 52, 96, 44), squash=0.04, foot_l=(0.02, 0, 0.03, 0), foot_r=(-0.02, 0, -0.03, 0)).key(0.95, "io", squash=0)
    c.key(1.65, "io", chest=(-8, 28, 0), head=(-2, 12, 0)).key(2.4, "io", chest=(-8, -26, 0), head=(-2, -12, 0))
    c.key(2.95, "io", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0)).key(3.4)
    c.fx(fx.orb(LIGHT), (0.4, at0, 0.06), (0.72, at0, 0.24, None, "over"), (2.4, at0, 0.20, None, "io"), (2.7, at0, 0.08), follow=LAMP, fade=[(0.4, 0.3), (0.7, 1), (2.4, 1), (2.7, 0)])
    pw.impact(c, 0.70, at0, LIGHT, 0.42, 0, 12, 2, LAMP, 0.4)
    for colour, back in ((LIGHT, 0), (AMBER, 180)):
        c.fx(fx.cone(colour, 0.42, 2.1), (0.70, at0, 1.0, (6, back - 58, 0)), (0.88, at0, 1.0, (6, back - 50, 0)), (1.65, at0, 1.0, (6, back + 62, 0), "io"), (2.40, at0, 1.0, (6, back - 50, 0), "io"), (2.65, at0, 1.0, (6, back - 58, 0)), follow=LAMP,
             draw=[(0.70, -1, 0), (0.85, -1, 1.1)], fade=[(0.70, 1), (2.35, 1), (2.65, 0)])
    for k in range(3):
        c.fx(fx.ring(AMBER, 0.2), (0.72 + 0.55 * k, at0, 0.05, (75, 20, 0)), (1.40 + 0.55 * k, at0, 0.70, (75, 20, 0)), follow=LAMP, fade=[(0.72 + 0.55 * k, 0.9), (1.0 + 0.55 * k, 0.6), (1.40 + 0.55 * k, 0)])
    pw.rise(c, 0.7, 2.7, (0, FLOOR, 0.1), LIGHT, 0.9, 1.1, 5, 34)
    c.light(LIGHT, (0.62, (0, 0.05, 0.40), 0), (0.75, (0, 0.05, 0.40), 0.7), (2.35, (0, 0.05, 0.40), 0.7), (2.7, (0, 0.05, 0.40), 0), follow=LAMP)
    c.light(LIGHT, (0.72, (-0.8, 0.25, 0.9), 0), (0.9, (-0.8, 0.25, 0.9), 0.7), (1.65, (0.8, 0.25, 0.8), 0.7), (2.4, (-0.8, 0.25, 0.9), 0.7), (2.65, (-0.8, 0.25, 0.9), 0))
    c.dark((0, 0), (0.45, 0.8), (2.4, 0.8), (3.0, 0))
    return c.hit(0.72, 0.6, "flare")


def tide():
    """He stamps, the sea answers twice."""
    c = Clip("power_2", ("Spring tide", "Grande marée"), "power", 3.0, active=[(0.62, 0.95), (1.32, 1.75)])
    c.foe(0, 1.05)
    c.key(0.34, "io", at=(-0.04, 0.0, 0), hips=(-6, 0, 8), chest=(-8, 0, -4), foot_l=(0.02, 0.15, 0.06, -10), arm_r=(80, 90, 95, 80), arm_l=(80, 90, 95, 80), squash=0.05)
    c.key(0.60, "in", at=(0, -0.06, 0), hips=(12, 0, 0), chest=(12, 0, 0), foot_l=(0.03, 0, 0.05, 0), arm_r=(40, 80, 50, 60), arm_l=(40, 80, 50, 60), squash=-0.12).key(0.78, "out", squash=0.0)
    c.key(1.08, "io", at=(0, 0.02, 0), hips=(-8, 0, 0), chest=(-16, 0, 0), head=(-8, 0, 0), arm_r=(128, 88, 145, 75), arm_l=(128, 88, 145, 75), squash=0.05)
    c.key(1.30, "in", at=(0, -0.075, 0.02), hips=(20, 0, 0), chest=(20, 0, 0), head=(-6, 0, 0), arm_r=(62, 30, 66, 20), arm_l=(62, 30, 66, 20), squash=-0.14).key(1.52, "out", squash=0).key(1.95, "io", at=(0, -0.05, 0.01))
    c.key(2.5, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", foot_l=(0, 0, 0, 0)).key(3.0)
    splash(c, 0.60, at0, 1.0, 0.62, 0.85, 2, 40)
    pw.shock(c, 0.60, (0, FLOOR, 0), FOAM, 1.2)
    pw.impact(c, 0.60, (0.10, FLOOR + 0.03, 0.10), FOAM, 0.26, 0.5, 24, 4)
    splash(c, 1.31, at0, 1.75, 0.80, 1.15, 7, -60, 1.0)
    splash(c, 1.42, at0, 1.15, 0.50, 1.0, 5, 50, 0)
    c.fx(fx.swirl(SEA, 0.8, 0.95, 0.40, 0.56, 4, True), (1.28, (0, FLOOR, 0), (0.85, 0.9, 0.85)), (1.60, (0, FLOOR, 0), 1.0, (0, 160, 0)), (2.05, (0, FLOOR, 0), (1.35, 0.7, 1.35), (0, 260, 0)), draw=[(1.28, -1, 0), (1.5, -1, 1.1), (1.7, 0, 1.1), (2.05, 1.1, 1.1)])
    pw.shock(c, 1.31, (0, FLOOR, 0), FOAM, 1.9, 0.8)
    pw.shock(c, 1.44, (0, FLOOR, 0), SEA, 1.5, 0.8)
    pw.rise(c, 1.35, 2.5, (0, FLOOR, 0), FOAM, 0.9, 0.9, 7, 34)
    c.light(SEA, (0.55, (0, 0.25, 0.7), 0), (0.66, (0, 0.25, 0.7), 0.8), (1.2, (0, 0.25, 0.7), 0.35), (1.36, (0, 0.3, 0.7), 1.1), (1.8, (0, 0.3, 0.7), 0.8), (2.4, (0, 0.3, 0.7), 0))
    c.dark((0, 0), (0.55, 0.45), (1.3, 0.65), (1.9, 0.55), (2.6, 0))
    return c.hit(0.60, 0.5, "slam").hit(1.31, 0.9, "slam")


def deep():
    """He holds the light over the water; what sleeps under it comes up, and falls on the stage."""
    c = Clip("ultimate", ("The deep wakes", "Le grand fond s'éveille"), "ultimate", 5.6, startup=1.10, active=[(1.10, 2.6), (3.05, 3.40)])
    c.foe(0, 0.85)
    c.key(0.30, "io", at=(0, -0.05, 0), hips=(8, 0, 0), chest=(14, 0, 0), head=(16, 0, 0), arm_r=(45, 30, 60, 0), arm_l=(45, 30, 60, 0), squash=-0.05)
    c.key(0.62, "over", at=(0, 0.01, 0), hips=(-5, 0, 0), chest=(-14, 0, 0), head=(-12, 0, 0), arm_r=UP, arm_l=UP, squash=0.05).key(0.95, "io", squash=0)
    c.key(1.6, "io", at=(0, 0.16, 0), tuck=1, foot_r=(0, 0.02, -0.02, 25), foot_l=(0, 0.0, 0.0, 20), chest=(-10, 8, 0)).key(2.4, "io", at=(0, 0.20, 0), chest=(-10, -8, 0)).key(2.80, "io", at=(0, 0.24, 0), chest=(-20, 0, 0), arm_r=(150, 70, 165, 50), arm_l=(150, 70, 165, 50))
    c.key(3.05, "in", at=(0, 0.0, 0), hips=(20, 0, 0), chest=(22, 0, 0), head=(-6, 0, 0), arm_r=(60, 20, 64, 10), arm_l=(60, 20, 64, 10), squash=0.08).key(3.10, "snap", at=(0, -0.08, 0), tuck=0, foot_r=(-0.02, 0, -0.02, 0), foot_l=(0.02, 0, 0.03, 0), squash=-0.16)
    c.key(3.35, "out", squash=0).key(3.9, "io", at=(0, -0.06, 0)).key(4.6, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(5.6)
    pw.freeze(c, 0.60, (0, 1.0, -0.62), LIGHT)
    pw.pillar(c, 0.62, 3.10, (0, FLOOR, 0), LIGHT, 0.42, 2.8, 0.4, 0.26)
    c.fx(fx.orb(LIGHT), (0.55, at0, 0.05), (0.75, at0, 0.22), (2.9, at0, 0.24, None, "io"), (3.2, at0, 0.05), follow=LAMP, fade=[(0.55, 0.3), (0.75, 1), (3.0, 1), (3.2, 0)])
    c.fx(fx.wave(SEA, DEEP, 5), (0.90, at0, (0.35, 0.10, 0.35)), (1.6, at0, (0.98, 0.42, 0.98), (0, 60, 0), "io"), (2.7, at0, (0.92, 0.52, 0.92), (0, 170, 0), "io"), (3.10, at0, (1.0, 0.15, 1.0), (0, 200, 0), "in"), fade=[(0.9, 0), (1.2, 1), (3.0, 1), (3.10, 0)])
    c.fx(fx.pool(DEEP * 1.6), (0.8, (0, FLOOR, 0), 0.4), (1.5, (0, FLOOR, 0), 1.7), (4.2, (0, FLOOR, 0), 1.9), fade=[(0.8, 0), (1.3, 0.45), (3.3, 0.45), (4.2, 0)])
    pw.rise(c, 0.9, 3.0, (0, FLOOR, 0), FOAM, 1.0, 1.3, 3, 40)
    for k, (x, z, h) in enumerate(((-0.62, -0.30, 1.25), (0.64, -0.28, 1.3), (-0.92, 0.14, 0.95), (0.94, 0.16, 1.0), (0.02, -0.66, 1.55))):
        a = [40, -40, 75, -75, 0][k]                                                   # they lean over the stage
        t = 1.10 + 0.12 * k
        s = (h, h, h)
        c.fx(fx.tentacle(SEA, DEEP, 0.9, k), (t, (x, -0.35 * h, z), (0.7 * h, 0.35 * h, 0.7 * h), (0, a - 60, 0)), (t + 0.50, (x, -0.02, z), s, (-6, a, 0), "over"), (2.2, (x, -0.02, z), s, (-10, a + 14, 6), "io"), (2.82, (x, -0.02, z), (h, 1.12 * h, h), (-18, a, 0), "io"),
             (3.07, (x, -0.02, z), (h, 0.95 * h, h), (62, a, 0), "in"), (3.30, (x, -0.02, z), (h, 0.9 * h, h), (56, a, 0)), (3.85, (x, -0.55, z), (0.8 * h, 0.7 * h, 0.8 * h), (30, a, 0), "io"), fade=[(t, 1), (3.4, 1), (3.85, 0)])
        splash(c, t, (x, 0, z), 0.30 * h, 0.55, 0.8, k, 40, 0)
        c.hit(t + 0.1, 0.3, "rise")
    c.light(SEA, (0.95, (0, 0.2, 0.75), 0), (1.5, (0, 0.2, 0.75), 0.9), (2.9, (0, 0.2, 0.75), 0.9), (3.08, (0, 0.3, 0.7), 1.6), (3.5, (0, 0.3, 0.7), 1.0), (4.3, (0, 0.3, 0.7), 0))
    pw.impact(c, 3.08, (0, 0.10, 0.42), FOAM, 0.55, 0, 34, 6)
    splash(c, 3.08, at0, 2.0, 1.0, 1.25, 9, -60, 1.0)
    splash(c, 3.20, at0, 1.3, 0.6, 1.1, 4, 50, 0)
    for k in range(3):
        pw.shock(c, 3.08 + 0.15 * k, (0, FLOOR, 0), (FOAM, SEA, AMBER)[k], 2.1 - 0.25 * k, 0.8)
    c.dark((0.3, 0), (0.6, 0.9), (3.6, 0.8), (4.8, 0))
    return c.hit(0.62, 0.5, "freeze").hit(3.07, 1.0, "slam")


def victory():
    """A turn on one foot, the lantern held high."""
    c = Clip("victory", ("Victory", "Victoire"), "victory", 3.2)
    c.key(0.25, "io", at=(0, -0.05, 0), chest=(6, 20, 0), arm_r=(60, 100, 75, 90), arm_l=(50, 90, 70, 60), squash=-0.06)
    c.key(0.85, "io", turn=360, at=(0, 0.05, 0), arm_r=(96, 90, 98, 86), arm_l=(96, 90, 98, 86), chest=(0, 0, 0), tuck=0.6, foot_l=(0, 0.06, -0.02, 20), squash=0.04).key(1.05, "in", at=(0, -0.03, 0), tuck=0, foot_l=(0, 0, 0, 0), squash=-0.05)
    c.key(1.40, "over", at=(0, 0, 0), squash=0, arm_r=UP, arm_l=(42, 90, 88, -40), chest=(-8, 10, -4), head=(-8, 6, -4)).key(2.4, "io", chest=(-6, -6, 4), head=(-6, -4, 5)).key(2.9, "io", arm_r="rest", arm_l="rest", chest=(0, 0, 0), head=(0, 0, 0)).key(3.2)
    c.wake(AMBER, 0.30, 1.05, *LANTERN, keep=0.4)
    pw.impact(c, 1.34, at0, LIGHT, 0.36, 0.35, 20, 1, LAMP, 0.45)
    c.fx(fx.orb(LIGHT), (1.34, at0, 0.05), (1.6, at0, 0.17), (2.5, at0, 0.16, None, "lin"), (2.9, at0, 0.06), follow=LAMP, fade=[(1.34, 0.4), (1.5, 1), (2.5, 1), (2.9, 0)])
    pw.rise(c, 1.3, 2.9, (0, FLOOR, 0), LIGHT, 0.6, 1.1, 6, 24)
    splash(c, 0.35, (0, 0.01, 0), 0.62, 0.55, 0.95, 3, 300)
    c.dark((0, 0), (0.8, 0.3), (1.4, 0.55), (2.4, 0.4), (2.95, 0))
    return c


def sign(c, t):
    pw.shock(c, t, (0, FLOOR, 0), FOAM, 1.3)
    c.fx(fx.drops(SEA, 60, 4), (t, (0, FLOOR, 0), 0.1), (t + 0.35, (0, FLOOR, 0), (0.75, 1.0, 0.75)), (t + 1.1, (0, FLOOR - 0.15, 0), (1.05, 0.6, 1.05), (0, 20, 0), "lin"), fade=[(t, 1), (t + 0.5, 1), (t + 1.1, 0)])
    pw.impact(c, t, (0, 0, 0), LIGHT, 0.34, 0.4, 16, 2, LAMP, 0.4)


CARRY = (62, 70, 88, 60)
LOOK = dict(colours=(SEA, AMBER), floor=FLOOR, dust=FOAM, sign=sign, run=dict(arm_r=CARRY), fly=dict(arm_r=CARRY), walk=dict(arm_r="rest"), pose=dict(chest=(-4, 0, 0), head=(-4, 0, 4), arm_r=(92, 60, 108, 40), arm_l=(70, 80, 100, 60), fingers_l=0))
MORE = common.entrances(LOOK, ("Entrance: running from the tide", "Entrée : la marée aux trousses"), ("Entrance: over the wave", "Entrée : par-dessus la vague"), ("Entrance: the door in the sea", "Entrée : la porte dans la mer"))


def clips():
    return [lit(common.idle()), entrance(), *(lit(c) for c in (*MORE, combo(), lighthouse(), tide(), deep(), common.hit(), common.down(lift=0.03), victory()))]


# ---- the duel: like the sea, he gives way first and comes back heavier (yielding and rooting of tai chi, its shoulder stroke; the ginga of one who stands on a deck) ----
def rolling_wave():
    """He sinks under the blow to come, the arm draws the hollow of the wave, and the whole body rises into the other one, shoulder first."""
    c = own("ownf", ("Rolling wave", "Vague roulante"), dict(length=44, strikes=[dict(at=[14, 18], height="mid", damage=80, stun=30, guard=18, push=34, reach=780, cost=130, juggle=2, power=650, mark="belly")], slides=[[3, 16, 42]], into="special"))
    k(c, 6, "io", at=(0, -0.115, -0.05), hips=(14, 34, 0), chest=(12, 34, 6), head=(-12, -62, 0), arm_l=(28, 150, 40, 120), arm_r=(48, 100, 60, 90), foot_l=(0.01, 0.0, 0.02, 0), squash=-0.09)
    k(c, 10, "in", at=(0, -0.125, 0.03), hips=(20, -10, 0), chest=(18, -16, 0), head=(-26, 20, 0), arm_l=(26, 20, 34, 0), foot_l=(0.01, 0.04, 0.16, -10))
    k(c, 14, "snap", at=(0, -0.02, 0.10), slide=(0, 0.13), hips=(6, -46, -4), chest=(4, -50, -10), head=(-6, 88, 6), arm_l=(88, 34, 132, -30), arm_r=(80, 120, 90, 110), foot_l=(0.01, 0, 0.20, 0), foot_r=(-0.02, 0.0, -0.13, 40), squash=0.07)
    k(c, 20, "out", at=(0, 0.005, 0.11)), k(c, 31, "io", at=(0, -0.07, 0.03), slide=(0, 0.05), hips=(8, -22, 0), chest=(8, -8, 0), head=(-8, 28, 0), arm_r=(50, 60, 70, 50), squash=-0.03)
    return k(c, 44, "io", READY).wake(SEA, 7 / T, 19 / T, "fore_l", 0.2, 2.6, late=0.20, keep=0.20)


def ebb_and_flow():
    """The sea draws back, then comes: the whole weight behind one open palm, the lantern beside it."""
    c = own("own", ("Ebb and flow", "Flux et reflux"), dict(style="water", length=42, strikes=[dict(at=[16, 19], height="mid", damage=88, guard=17, push=80, lift=24, reach=900, cost=150, juggle=3, power=700, mark="belly")], slides=[[2, 9, -18], [10, 16, 40]], into="special"))
    k(c, 9, "io", at=(0, -0.085, -0.085), hips=(-4, 22, 0), chest=(-2, 24, 0), head=(2, -42, 0), arm_l=(54, 60, 138, 10), arm_r=(46, 60, 96, 30), foot_l=(0.01, 0.02, 0.03, -12), foot_r=(-0.01, 0, -0.12, 0), squash=-0.06)
    k(c, 16, "snap", at=(0, -0.06, 0.13), slide=(0, 0.15), hips=(20, -22, 0), chest=(10, -26, 0), head=(-22, 46, 0), arm_l=(94, 46, 98, 42), arm_r=(84, -38, 90, -44), foot_l=(0.01, 0, 0.22, 0), foot_r=(-0.01, 0, -0.15, 38), squash=0.06), k(c, 22, "out", at=(0, -0.05, 0.14))
    k(c, 32, "io", at=(0, -0.08, 0.04), slide=(0, 0.06), hips=(8, -16, 0), chest=(8, -4, 0), head=(-10, 18, 0), arm_l=(66, 24, 108, -4), arm_r=(40, 40, 60, 30), foot_l=(0.01, 0, 0.10, 0), foot_r=(-0.01, 0, -0.07, 6), squash=-0.03)
    return k(c, 42, "io", READY).wake(SEA, 10 / T, 19 / T, "hand_l", -0.4, 2.4, late=0.20, keep=0.20)


def undertow():
    """A long low foot goes out under the wave, hooks, and the sea takes back what stood on it."""
    c = own("ownb", ("Undertow", "Ressac"), dict(length=44, strikes=[dict(at=[15, 18], height="low", damage=58, stun=30, guard=12, push=-70, reach=1120, tall=160, cost=90, power=450, mark="legs")], into="string"))
    k(c, 7, "io", at=(0, -0.11, -0.04), hips=(14, 16, 0), chest=(14, 18, 0), head=(-20, -30, 0), arm_l=(60, 100, 90, 70), arm_r=(50, 90, 70, 80), foot_l=(0.01, 0.04, 0.02, 14), squash=-0.07)
    k(c, 15, "snap", at=(0, -0.15, -0.02), slide=(0, 0.10), hips=(-22, -26, 0), chest=(16, 8, 0), head=(10, 16, 0), arm_l=(84, 20, 80, 10), arm_r=(60, 130, 70, 120), foot_l=(0.04, 0.02, 0.37, -30), foot_r=(-0.02, 0, -0.02, 8), squash=0.02), k(c, 18, "lin")
    k(c, 25, "in", at=(0, -0.13, -0.08), slide=(0, 0.0), hips=(14, 20, 0), chest=(14, 24, 0), head=(-18, -38, 0), arm_l=(40, 120, 100, 60), arm_r=(44, 70, 60, 60), foot_l=(0.01, 0.0, 0.06, -10), foot_r=(-0.02, 0, -0.10, 0), squash=-0.06)
    return k(c, 44, "io", READY).wake(SEA, 9 / T, 26 / T, "foot_l", 0.0, 2.4, late=0.20, keep=0.20)


def whirlpool():
    """Two turns close to the ground, each wider: the arms open like the rim of the water."""
    c = own("ownd", ("Whirlpool", "Tourbillon"), dict(length=50, under=[4, 34], strikes=[dict(at=[12, 14], height="low", damage=30, stun=22, guard=10, push=8, reach=900, tall=120, cost=40, power=250, mark="legs"), dict(at=[22, 25], height="low", damage=45, guard=11, push=14, lift=40, reach=960, tall=160, cost=60, juggle=2, power=450, mark="legs")], slides=[[8, 20, 14]]))
    k(c, 5, "io", at=(0, -0.13, 0), turn=-46, hips=(20, -10, 0), chest=(18, -20, 0), head=(-20, 60, 0), arm_l=(50, 20, 110, -20), arm_r=(40, 30, 60, 20), foot_r=(-0.02, 0, 0.0, 0), squash=-0.08)
    k(c, 12, "in", turn=92, slide=(0, 0.10), at=(0, -0.13, 0), hips=(12, 0, 8), chest=(16, 10, 0), head=(-16, -50, 0), foot_r=(-0.24, 0.02, 0.02, -8), arm_l=(76, 95, 86, 90), arm_r=(76, 95, 84, 90), squash=-0.05), k(c, 14, "lin", turn=126)
    k(c, 22, "lin", turn=440, slide=(0, 0.15), foot_r=(-0.27, 0.03, 0.03, -8), at=(0, -0.12, 0)), k(c, 25, "lin", turn=500)
    k(c, 37, "out", at=(0, -0.10, 0), turn=700, slide=(0, 0.05), hips=(14, -14, 0), chest=(12, 0, 0), head=(-14, 10, 0), foot_r=(-0.01, 0, -0.06, 0), foot_l=(0.01, 0, 0.07, 0), arm_l=(60, 50, 100, 20), arm_r=(40, 50, 56, 40))
    return k(c, 50, "io", READY, turn=720).wake(SEA, 7 / T, 28 / T, "foot_r", 0.0, 2.6, late=0.22, keep=0.24)


def crest():
    """A cartwheel: the wave stands up, rolls over itself, and the heels come down with it."""
    c = own("ownrun", ("Crest", "Crête"), dict(length=48, over=[6, 20], strikes=[dict(at=[16, 20], height="over", damage=76, stun=26, guard=16, push=26, reach=900, tall=700, cost=120, juggle=2, power=600, mark="head")], slides=[[2, 16, 42]], into="special"))
    k(c, 5, "io", at=(0, -0.06, 0.05), turn=60, hips=(10, 0, -20), chest=(6, 0, -14), head=(-6, -40, 0), arm_l=(150, 90, 160, 90), arm_r=(120, 90, 130, 90), foot_l=(0.03, 0, 0, 0), foot_r=(-0.10, 0, 0, 0), squash=-0.05)
    k(c, 11, "lin", at=(0, 0.36, 0), slide=(0, 0.08), tuck=1, turn=88, hips=(0, 0, -170), chest=(0, 0, -4), head=(0, -20, 0), arm_l=(150, 90, 160, 90), arm_r=(150, 90, 160, 90), foot_l=(0.16, -0.02, 0, 0), foot_r=(-0.16, -0.02, 0, 0), squash=0.05)
    k(c, 16, "lin", at=(0, 0.30, 0), slide=(0, 0.13), hips=(0, 0, -262), foot_l=(0.05, -0.03, 0, 0), foot_r=(-0.14, 0.02, 0, 0)), k(c, 21, "in", at=(0, -0.05, 0.02), hips=(8, 0, -352), chest=(12, 0, 0), foot_l=(0.05, 0, 0, 0), foot_r=(-0.10, 0, 0, 0), squash=-0.09)
    k(c, 32, "io", at=(0, -0.09, 0), tuck=0, turn=20, slide=(0, 0.05), hips=(14, -14, -360), chest=(12, 0, 0), head=(-14, 10, 0), arm_l=(60, 40, 110, 10), arm_r=(50, 60, 60, 50), foot_l=(0.01, 0, 0.08, 0), foot_r=(-0.01, 0, -0.06, 0))
    return k(c, 48, "io", READY, turn=0, hips=(5, -16, -360)).wake(SEA, 9 / T, 23 / T, "foot_l", 0.0, 2.6, late=0.20, keep=0.20)


def breaker():
    """In the air he rolls over once like the lip of a wave, and falls with everything he has."""
    c = own("ownair", ("Breaker", "Déferlante"), dict(length=40, strikes=[dict(at=[10, 22], height="over", damage=78, stun=24, guard=15, push=20, reach=760, tall=1300, cost=110, juggle=2, power=650, mark="slam")], leap=[9, 20, -40]))
    c.keys = [(0, dict(AIR), "io")]
    k(c, 5, "in", hips=(120, -8, 0), chest=(26, 0, 0), head=(10, 0, 0), at=(0, 0.06, 0), arm_l=(70, 30, 120, 0), arm_r=(60, 40, 90, 20), foot_l=(0, 0.14, 0.04, 20), foot_r=(0, 0.14, 0.02, 20), squash=-0.05)
    k(c, 10, "out", hips=(388, -16, 0), chest=(20, -16, 0), head=(-34, 26, 0), at=(0, 0, 0.02), arm_l=(96, 34, 92, 30), arm_r=(80, 90, 90, 90), foot_l=(0, 0.06, -0.10, 40), foot_r=(0, 0.10, -0.06, 44), squash=0.06), k(c, 24, "lin")
    k(c, 32, "io", LOW, hips=(378, -14, 0), arm_r="rest", squash=-0.10)
    return k(c, 40, "io", LOW, hips=(378, -14, 0)).wake(SEA, 3 / T, 14 / T, "hand_l", -0.4, 2.6, late=0.20, keep=0.20)


def own_moves():
    return [ebb_and_flow(), rolling_wave(), undertow(), whirlpool(), crest(), breaker()]


DUEL = dict(stance=swaying("ready", ("Stance", "En garde"), 132, dict(at=(0.022, -0.055, 0.004), hips=(6, -18, -5), chest=(9, 8, 3), head=(-8, 10, 3)), dict(at=(0.0, -0.030, 0.010), hips=(5, -15, 0), chest=(7, 5, 0), head=(-8, 10, 0)), dict(at=(-0.022, -0.055, -0.004), hips=(6, -14, 5), chest=(9, 4, -3), head=(-8, 10, -3))))
