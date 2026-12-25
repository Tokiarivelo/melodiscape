"""Ondin, the lighthouse keeper (generation 9): his lantern swings on its chain by itself, he has the lighthouse's beam, the tide and what sleeps under it."""
from .. import fx
from ..clip import Clip
from ..fx import lin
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

PARTS = [("lamp_*", "=lamp"), ("chain", "=lamp"), ("hand_r", "=hand_r"), ("hand_l", "=hand_l"), ("cuff_r", "=fore_r"), ("cuff_l", "=fore_l"), ("coat", "~arms"), ("breeches", "~legs"),
         ("boot_r", "=foot_r"), ("sole_r", "=foot_r"), ("bootring_r", "=foot_r"), ("boot_l", "=foot_l"), ("sole_l", "=foot_l"), ("bootring_l", "=foot_l"), ("sock_r", "=shin_r"), ("sock_l", "=shin_l"),
         ("plinth", "=root"), ("head", "~neck"), ("collar", "on coat"), ("point_*", "with coat"), ("knob", "with coat"), ("clasp_*", "with coat"), ("cord*", "on coat"), ("loop*", "with coat"),
         ("button_*", "with coat"), ("pocket_*", "on coat"), ("toggle_*", "with coat"), ("vest", "~trunk"), ("shirt", "~trunk"), ("belt", "=body"), ("buckle", "=body"), ("fly", "=body"), ("*", "=head")]

SEA, DEEP, FOAM, LIGHT, AMBER = lin(70, 200, 225), lin(16, 84, 140), lin(214, 246, 250), lin(255, 238, 170), lin(255, 190, 80)
FLOOR = 0.042
LAMP = ("lamp", (-0.317, 0.135, 0.132))                                                # the light inside the lantern
UP = (112, 88, 126, 84)                                                                # the lantern held out and up, clear of the hat


def entrance():
    """A whirlpool opens, he is thrown out of it, lands, and lights the room."""
    c = Clip("entrance", ("Entrance: out of the waves", "Entrée : sorti des flots"), "entrance", 4.0, active=[(0.95, 1.1)])
    c.keys = [(0, dict(grow=-1, at=(0, 0.05, 0), turn=-540, tuck=1), "io")]
    c.key(0.42, "lin", grow=-0.98).key(0.72, "out", grow=0, at=(0, 0.62, 0), turn=-90, arm_r=(95, 90, 100, 85), arm_l=(95, 90, 100, 85), foot_r=(0, 0.05, -0.02, 25), foot_l=(0, 0.02, 0.03, 15), squash=0.10)
    c.key(0.95, "in", at=(0, 0.02, 0), turn=0, squash=0.08).key(1.0, "snap", at=(0, -0.08, 0), tuck=0, hips=(14, 0, 0), chest=(12, 0, 0), foot_r=(-0.02, 0, 0, 0), foot_l=(0.02, 0, 0, 0), arm_r=(60, 80, 75, 60), arm_l=(60, 80, 75, 60), squash=-0.16)
    c.key(1.18, "out", squash=0.02).key(1.5, "io", at=(0, -0.06, 0), squash=0, head=(10, 0, 0))
    c.key(1.95, "over", at=(0, 0.004, 0), hips=(-3, 0, 0), chest=(-8, -10, 0), head=(-6, 8, 0), arm_r=UP, arm_l=(35, 80, 55, 40)).key(2.4, "io", chest=(-6, 24, 0), head=(-4, 10, 0)).key(3.0, "io", chest=(-6, -24, 0), head=(-4, -10, 0))
    c.key(3.5, "io", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(4.0)
    c.fx(fx.swirl(SEA, 1.6, 1.1), (0.0, (0, FLOOR, 0), (0.7, 0.05, 0.7)), (0.55, (0, FLOOR, 0), (0.8, 1.15, 0.8), (0, 420, 0), "io"), (0.95, (0, FLOOR, 0), (1.2, 1.0, 1.2), (0, 700, 0), "lin"), (1.15, (0, FLOOR, 0), (1.5, 0.0, 1.5), (0, 760, 0)))
    c.fx(fx.wave(SEA, DEEP, 1), (0.05, (0, 0.01, 0), (0.2, 0.1, 0.2)), (0.45, (0, 0.01, 0), (0.42, 0.75, 0.42), (0, 200, 0), "io"), (0.85, (0, 0.01, 0), (0.5, 0.0, 0.5), (0, 330, 0), "in"))
    c.fx(fx.wave(SEA, DEEP, 4), (0.97, (0, 0.01, 0), (0.25, 0.1, 0.25)), (1.2, (0, 0.01, 0), (0.62, 0.62, 0.62), (0, 30, 0)), (1.6, (0, 0.01, 0), (1.05, 0.0, 1.05), (0, 50, 0), "io"))
    c.fx(fx.star(LIGHT, 12, 2), (1.88, (0, 0, 0), 0.05), (2.02, (0, 0, 0), 0.5, (0, 0, 20)), (2.9, (0, 0, 0), 0.34, (0, 0, 80), "lin"), (3.2, (0, 0, 0), 0.0, (0, 0, 110)), follow=LAMP)
    c.fx(fx.cone(LIGHT, 0.36, 1.5), (1.95, (0, 0, 0), (0.1, 0.1, 0.1), (4, -30, 0)), (2.15, (0, 0, 0), 1.0, (4, -10, 0)), (2.45, (0, 0, 0), 1.0, (4, 55, 0), "io"), (3.0, (0, 0, 0), 1.0, (4, -50, 0), "io"), (3.2, (0, 0, 0), (0, 0, 1), (4, -60, 0)), follow=LAMP)
    return c.hit(0.45, 0.4, "splash").hit(0.98, 0.7, "land").hit(1.95, 0.3, "flare")


def combo():
    """The lantern thrown round him on its chain, a boot, the lantern brought down."""
    c = Clip("combo", ("Combo: lantern, boot, anvil", "Combo : lanterne, botte, enclume"), "attack", 2.7, active=[(0.34, 0.52), (0.92, 1.02), (1.62, 1.74)])
    c.key(0.20, "io", turn=-35, hips=(4, -14, 0), chest=(4, -24, 0), head=(0, 34, 0), arm_r=(62, 140, 70, 130), at=(0, -0.03, 0), foot_l=(0.02, 0, 0.03, 0), foot_r=(-0.02, 0, -0.02, 0))
    c.key(0.52, "out", turn=325, hips=(4, 12, 0), chest=(4, 18, 0), head=(0, -10, 0), arm_r=(88, 60, 90, 40), arm_l=(80, 90, 85, 80), at=(0, -0.02, 0), foot_r=(0, 0.02, 0, 0))
    c.key(0.78, "io", turn=390, hips=(-8, 0, 6), chest=(-8, -8, 0), foot_l=(0.0, 0.10, 0.02, 10), foot_r=(0, 0, 0, 0), at=(-0.03, -0.02, -0.02), arm_r=(60, 70, 80, 60), arm_l=(60, 110, 75, 90), head=(0, 0, 0))
    c.key(0.92, "snap", hips=(-24, 10, 8), chest=(-10, -10, 0), foot_l=(0.0, 0.24, 0.24, -55), at=(-0.03, -0.01, 0.0), squash=0.03).key(1.02, "lin")
    c.key(1.40, "io", turn=378, foot_l=(0.02, 0, 0.04, 0), hips=(-8, 0, 0), chest=(-20, 0, 0), head=(-10, 0, 0), arm_r=(150, 60, 165, 40), arm_l=(70, 90, 90, 60), at=(0, 0.02, -0.02), squash=0.04)
    c.key(1.62, "in", hips=(24, 0, 0), chest=(26, 0, 0), head=(-8, 0, 0), arm_r=(62, 5, 66, 0), at=(0, -0.07, 0.06), foot_l=(0.02, 0, 0.09, 0), squash=-0.08).key(1.76, "lin")
    c.key(2.3, "io", turn=360, hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", at=(0, 0, 0), foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0), squash=0).key(2.7)
    c.fx(fx.slash(AMBER, 270, 0.22), (0.28, (0, 0.34, 0), 0.30, (90, -60, 0)), (0.50, (0, 0.34, 0), 0.62, (90, 230, 0), "lin"), (0.66, (0, 0.34, 0), (0.66, 0.66, 0.0), (90, 300, 0)))
    c.fx(fx.slash(SEA, 130, 0.35), (0.88, (0.14, 0.32, 0.20), 0.15, (0, -60, 150)), (0.98, (0.18, 0.36, 0.26), 0.36, (0, -60, 60), "lin"), (1.14, (0.18, 0.38, 0.26), (0.4, 0.4, 0.0), (0, -60, 30)))
    c.fx(fx.star(FOAM, 9, 3), (0.91, (0.24, 0.42, 0.42), 0.05), (0.97, (0.24, 0.42, 0.42), 0.26), (1.12, (0.24, 0.42, 0.42), 0.0))
    c.fx(fx.star(LIGHT, 13, 6), (1.62, (0.04, 0.12, 0.52), 0.05), (1.70, (0.04, 0.14, 0.52), 0.52), (1.92, (0.04, 0.14, 0.52), 0.0))
    c.fx(fx.wave(SEA, DEEP, 8), (1.63, (0.04, 0.0, 0.42), (0.1, 0.1, 0.1)), (1.85, (0.04, 0.0, 0.42), (0.42, 0.45, 0.42)), (2.2, (0.04, 0.0, 0.42), (0.66, 0.0, 0.66), None, "io"))
    return c.hit(0.42, 0.4).hit(0.92, 0.5).hit(1.62, 0.85, "slam")


def lighthouse():
    """The lamp opens: a beam that goes round the stage, and holds what it lights."""
    c = Clip("power_1", ("Lighthouse: the beam that holds", "Phare : le faisceau qui fige"), "power", 3.4, active=[(0.70, 2.50)])
    c.key(0.35, "io", at=(0, -0.05, 0), hips=(8, 0, 0), chest=(12, 10, 0), head=(12, 0, 0), arm_r=(40, 20, 70, -20), arm_l=(40, 40, 80, -10), squash=-0.05)
    c.key(0.66, "over", at=(0, 0.008, 0), hips=(-5, 0, 0), chest=(-10, -26, 0), head=(-4, -8, 0), arm_r=UP, arm_l=(100, -12, 118, -20), squash=0.04, foot_l=(0.02, 0, 0.03, 0), foot_r=(-0.02, 0, -0.03, 0)).key(0.95, "io", squash=0)
    c.key(1.65, "io", chest=(-8, 28, 0), head=(-2, 12, 0)).key(2.4, "io", chest=(-8, -26, 0), head=(-2, -12, 0))
    c.key(2.95, "io", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0)).key(3.4)
    at = (0, 0, 0)
    c.fx(fx.orb(LIGHT, 0.6), (0.4, at, 0.0), (0.72, at, 0.17, None, "over"), (2.4, at, 0.15, None, "io"), (2.6, at, 0.0), follow=LAMP)
    c.fx(fx.cone(LIGHT, 0.42, 1.9), (0.70, at, (0.2, 0.2, 0.02), (6, -58, 0)), (0.88, at, 1.0, (6, -50, 0)), (1.65, at, 1.0, (6, 62, 0), "io"), (2.40, at, 1.0, (6, -50, 0), "io"), (2.58, at, (0.0, 0.0, 1), (6, -58, 0)), follow=LAMP)
    c.fx(fx.cone(AMBER, 0.42, 1.9), (0.74, at, (0.2, 0.2, 0.02), (6, 122, 0)), (0.92, at, 1.0, (6, 130, 0)), (1.65, at, 1.0, (6, 242, 0), "io"), (2.40, at, 1.0, (6, 130, 0), "io"), (2.58, at, (0.0, 0.0, 1), (6, 122, 0)), follow=LAMP)
    for k in range(3):
        c.fx(fx.ring(AMBER, 0.86), (0.72 + 0.55 * k, at, 0.05, (75, 20, 0)), (1.25 + 0.55 * k, at, 0.62, (75, 20, 0)), (1.35 + 0.55 * k, at, (0.66, 0, 0.66), (75, 20, 0)), follow=LAMP)
    return c.hit(0.72, 0.6, "flare")


def tide():
    """He stamps, the sea answers twice."""
    c = Clip("power_2", ("Spring tide", "Grande marée"), "power", 3.0, active=[(0.62, 0.95), (1.32, 1.75)])
    c.key(0.34, "io", at=(-0.04, 0.0, 0), hips=(-6, 0, 8), chest=(-8, 0, -4), foot_l=(0.02, 0.15, 0.06, -10), arm_r=(80, 90, 95, 80), arm_l=(80, 90, 95, 80), squash=0.05)
    c.key(0.60, "in", at=(0, -0.06, 0), hips=(12, 0, 0), chest=(12, 0, 0), foot_l=(0.03, 0, 0.05, 0), arm_r=(40, 80, 50, 60), arm_l=(40, 80, 50, 60), squash=-0.12).key(0.78, "out", squash=0.0)
    c.key(1.08, "io", at=(0, 0.02, 0), hips=(-8, 0, 0), chest=(-16, 0, 0), head=(-8, 0, 0), arm_r=(128, 88, 145, 75), arm_l=(128, 88, 145, 75), squash=0.05)
    c.key(1.30, "in", at=(0, -0.075, 0.02), hips=(20, 0, 0), chest=(20, 0, 0), head=(-6, 0, 0), arm_r=(62, 30, 66, 20), arm_l=(62, 30, 66, 20), squash=-0.14).key(1.52, "out", squash=0).key(1.95, "io", at=(0, -0.05, 0.01))
    c.key(2.5, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", foot_l=(0, 0, 0, 0)).key(3.0)
    c.fx(fx.wave(SEA, DEEP, 2), (0.60, (0, 0, 0), (0.22, 0.1, 0.22)), (0.82, (0, 0, 0), (0.55, 0.42, 0.55), (0, 25, 0)), (1.25, (0, 0, 0), (0.95, 0.0, 0.95), (0, 45, 0), "io"))
    c.fx(fx.wave(SEA, DEEP, 7), (1.31, (0, 0, 0), (0.25, 0.1, 0.25)), (1.62, (0, 0, 0), (0.85, 1.05, 0.85), (0, -30, 0)), (2.20, (0, 0, 0), (1.55, 0.0, 1.55), (0, -60, 0), "io"))
    c.fx(fx.swirl(SEA, 0.8, 0.9, 0.35, 0.5, 4), (1.30, (0, FLOOR, 0), (0.8, 0.1, 0.8)), (1.60, (0, FLOOR, 0), (1, 1, 1), (0, 160, 0)), (1.95, (0, FLOOR, 0), (1.3, 0.0, 1.3), (0, 260, 0)))
    c.fx(fx.ring(FOAM), (1.31, (0, FLOOR, 0), 0.1), (1.95, (0, FLOOR, 0), 1.7), (2.05, (0, FLOOR, 0), (1.75, 0, 1.75)))
    return c.hit(0.60, 0.5, "slam").hit(1.31, 0.9, "slam")


def deep():
    """He holds the light over the water; what sleeps under it comes up, and falls on the stage."""
    c = Clip("ultimate", ("The deep wakes", "Le grand fond s'éveille"), "ultimate", 5.6, startup=1.10, active=[(1.10, 2.6), (3.05, 3.40)])
    c.key(0.30, "io", at=(0, -0.05, 0), hips=(8, 0, 0), chest=(14, 0, 0), head=(16, 0, 0), arm_r=(45, 30, 60, 0), arm_l=(45, 30, 60, 0), squash=-0.05)
    c.key(0.62, "over", at=(0, 0.01, 0), hips=(-5, 0, 0), chest=(-14, 0, 0), head=(-12, 0, 0), arm_r=UP, arm_l=UP, squash=0.05).key(0.95, "io", squash=0)
    c.key(1.6, "io", at=(0, 0.16, 0), tuck=1, foot_r=(0, 0.02, -0.02, 25), foot_l=(0, 0.0, 0.0, 20), chest=(-10, 8, 0)).key(2.4, "io", at=(0, 0.20, 0), chest=(-10, -8, 0)).key(2.80, "io", at=(0, 0.24, 0), chest=(-20, 0, 0), arm_r=(150, 70, 165, 50), arm_l=(150, 70, 165, 50))
    c.key(3.05, "in", at=(0, 0.0, 0), hips=(20, 0, 0), chest=(22, 0, 0), head=(-6, 0, 0), arm_r=(60, 20, 64, 10), arm_l=(60, 20, 64, 10), squash=0.08).key(3.10, "snap", at=(0, -0.08, 0), tuck=0, foot_r=(-0.02, 0, -0.02, 0), foot_l=(0.02, 0, 0.03, 0), squash=-0.16)
    c.key(3.35, "out", squash=0).key(3.9, "io", at=(0, -0.06, 0)).key(4.6, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(5.6)
    c.fx(fx.star(LIGHT, 14, 3), (0.58, (0, 1.12, 0.24), 0.05), (0.68, (0, 1.12, 0.24), 0.8), (0.98, (0, 1.12, 0.24), (1.3, 0.05, 0.9)), (1.10, (0, 1.12, 0.24), 0.0))
    c.fx(fx.beam(LIGHT, 0.36, False), (0.6, (0, FLOOR, 0), (0.2, 0.3, 0.2)), (0.85, (0, FLOOR, 0), (1, 2.6, 1)), (2.8, (0, FLOOR, 0), (0.95, 2.8, 0.95), None, "io"), (3.05, (0, FLOOR, 0), (0.0, 2.8, 0.0)))
    c.fx(fx.wave(SEA, DEEP, 5), (0.95, (0, 0, 0), (0.3, 0.05, 0.3)), (1.6, (0, 0, 0), (0.95, 0.4, 0.95), (0, 60, 0), "io"), (2.7, (0, 0, 0), (0.9, 0.5, 0.9), (0, 170, 0), "io"), (3.05, (0, 0, 0), (1.0, 0.1, 1.0), (0, 200, 0), "in"))
    for k, (x, z, h) in enumerate(((-0.55, -0.32, 1.25), (0.58, -0.30, 1.3), (-0.86, 0.12, 0.95), (0.88, 0.14, 1.0), (0.02, -0.62, 1.55))):
        a = [40, -40, 75, -75, 0][k]                                                   # they lean over the stage
        t = 1.10 + 0.12 * k
        s = (h, h, h)
        c.fx(fx.tentacle(SEA, DEEP, 0.9, k), (t, (x, -0.05, z), (0.6 * h, 0.03, 0.6 * h), (0, a - 60, 0)), (t + 0.50, (x, -0.02, z), s, (-6, a, 0), "over"), (2.2, (x, -0.02, z), s, (-10, a + 14, 6), "io"), (2.82, (x, -0.02, z), (h, 1.12 * h, h), (-18, a, 0), "io"),
             (3.07, (x, -0.02, z), (h, 0.95 * h, h), (62, a, 0), "in"), (3.30, (x, -0.02, z), (h, 0.9 * h, h), (56, a, 0)), (3.75, (x, -0.12, z), (0.5 * h, 0.0, 0.5 * h), (40, a, 0), "io"))
        c.hit(t + 0.1, 0.3, "rise")
    c.fx(fx.wave(SEA, DEEP, 9), (3.08, (0, 0, 0), (0.3, 0.1, 0.3)), (3.42, (0, 0, 0), (1.05, 1.25, 1.05), (0, -30, 0)), (4.1, (0, 0, 0), (1.9, 0.0, 1.9), (0, -60, 0), "io"))
    for k in range(3):
        c.fx(fx.ring((FOAM, SEA, AMBER)[k], 0.62), (3.08 + 0.15 * k, (0, FLOOR, 0), 0.1), (3.75 + 0.15 * k, (0, FLOOR, 0), 1.9 - 0.25 * k), (3.88 + 0.15 * k, (0, FLOOR, 0), (1.95 - 0.25 * k, 0, 1.95 - 0.25 * k)))
    return c.hit(0.62, 0.5, "freeze").hit(3.07, 1.0, "slam")


def victory():
    """A turn on one foot, the lantern held high."""
    c = Clip("victory", ("Victory", "Victoire"), "victory", 3.2)
    c.key(0.25, "io", at=(0, -0.05, 0), chest=(6, 20, 0), arm_r=(60, 100, 75, 90), arm_l=(50, 90, 70, 60), squash=-0.06)
    c.key(0.85, "io", turn=360, at=(0, 0.05, 0), arm_r=(96, 90, 98, 86), arm_l=(96, 90, 98, 86), chest=(0, 0, 0), tuck=0.6, foot_l=(0, 0.06, -0.02, 20), squash=0.04).key(1.05, "in", at=(0, -0.03, 0), tuck=0, foot_l=(0, 0, 0, 0), squash=-0.05)
    c.key(1.40, "over", at=(0, 0, 0), squash=0, arm_r=UP, arm_l=(42, 90, 88, -40), chest=(-8, 10, -4), head=(-8, 6, -4)).key(2.4, "io", chest=(-6, -6, 4), head=(-6, -4, 5)).key(2.9, "io", arm_r="rest", arm_l="rest", chest=(0, 0, 0), head=(0, 0, 0)).key(3.2)
    c.fx(fx.star(LIGHT, 11, 1), (1.30, (0, 0, 0), 0.05), (1.46, (0, 0, 0), 0.36, (0, 0, 40)), (2.4, (0, 0, 0), 0.28, (0, 0, 100), "lin"), (2.6, (0, 0, 0), 0.0, (0, 0, 120)), follow=LAMP)
    c.fx(fx.wave(SEA, DEEP, 3), (0.3, (0, 0.01, 0), (0.2, 0.05, 0.2)), (0.8, (0, 0.01, 0), (0.4, 0.35, 0.4), (0, 200, 0), "io"), (1.2, (0, 0.01, 0), (0.7, 0.0, 0.7), (0, 300, 0)))
    return c


def clips():
    return [common.idle(), entrance(), combo(), lighthouse(), tide(), deep(), common.hit(), victory()]
