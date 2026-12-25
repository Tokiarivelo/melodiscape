"""Sakamanga, "the cat" (generation 14): a small blue elf in a cat's onesie, and the moon is her toy box. A crescent brings her, a great paw falls for her, her pom-poms are balls of wool, nine snow cats
hunt with her. Places in GLB units, read on `cast/gen14_wear.py` (x/1000, z/1000 + 0.046, -y/1000)."""
import numpy as np

from .. import cats, fx, skeleton
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from . import common
from .scout import lamp

ICE, SNOW, BLUE, DEEP, GOLD, PINK, DUST = lin(110, 176, 255), lin(222, 240, 255), lin(64, 120, 255), lin(16, 30, 92), lin(255, 214, 130), lin(255, 176, 200), lin(190, 214, 240)
MILK = lin(150, 190, 238)                                                                # white fur by moonlight: a body as white as SNOW burns out on a dark stage
KRAFT, BROWN = lin(196, 148, 98), lin(112, 74, 44)
FLOOR = 0.052
POMS = {"r0": (-0.179, 1.200, -0.006), "r1": (-0.207, 1.134, -0.004), "l0": (0.178, 1.202, -0.006), "l1": (0.207, 1.137, -0.004)}
TAIL = [(0.226, 1.110, -0.040), (0.300, 0.900, -0.110), (0.316, 0.680, -0.138), (0.312, 0.500, -0.140)]
_m = lambda p, s: (p[0] * s, p[1], p[2])
SKELETON = dict(
    floor=0.046,
    joints=dict(body=(0, 0.392, 0.000), spine=(0, 0.480, -0.002), chest=(0, 0.572, -0.004), head=(0, 0.700, -0.010), arm_l=(0.092, 0.644, -0.003), fore_l=(0.198, 0.510, 0.003), hand_l=(0.256, 0.436, 0.010),
                thigh_l=(0.080, 0.352, 0.002), shin_l=(0.086, 0.252, 0.004), foot_l=(0.082, 0.158, 0.000)),
    tips=dict(head=(0, 1.2, 0), hand_l=(0.310, 0.362, 0.018), hand_r=(-0.310, 0.362, 0.018), foot_l=(0.080, 0.058, 0.10), foot_r=(-0.080, 0.058, 0.10)),
    extra=[("tail_%s%d" % (n, k + 1), "head" if k == 0 else "tail_%s%d" % (n, k), _m(TAIL[k], s), _m(TAIL[k + 1], s)) for n, s in (("r", -1), ("l", 1)) for k in range(3)]
    + [("pom_" + n, "head", p, (p[0], p[1] - 0.05, p[2])) for n, p in POMS.items()],
    trunk=[(0.284, 0.164, 0.122, 0.004), (0.346, 0.177, 0.132, 0.006), (0.396, 0.173, 0.128, 0.005), (0.460, 0.162, 0.118, 0.002), (0.516, 0.149, 0.106, -0.001), (0.562, 0.138, 0.096, -0.004), (0.606, 0.121, 0.084, -0.005),
           (0.646, 0.098, 0.068, -0.006), (0.676, 0.072, 0.056, -0.008), (0.708, 0.048, 0.046, -0.010)],
    limb=dict(arm=0.066, leg=0.085))
SPRINGS = [("tail_%s%d" % (s, k), g, d, stiff, lim) for s in "rl" for k, g, d, stiff, lim in ((1, 4.0, 5.0, 60.0, 50), (2, 4.0, 4.4, 40.0, 40), (3, 4.0, 4.0, 30.0, 40))]     # light, springy: they fly behind her and come back
PARTS = [("hat_pom_" + n, "=pom_" + n) for n in POMS] + [
    ("hat_*", "=head"), ("hair_tail_r*", "~tail_r1 tail_r2 tail_r3"), ("hair_tail_l*", "~tail_l1 tail_l2 tail_l3"), ("head", "~neck"), ("hand_r", "=hand_r"), ("hand_l", "=hand_l"), ("gloves_*_r", "=hand_r"), ("gloves_*_l", "=hand_l"),
    ("shoes_*_r", "=foot_r"), ("shoes_*_l", "=foot_l"), ("top_rib_*", "~legs"), ("top_cloth", "~arms legs"), ("bottom_cloth", "~arms legs"), ("top_collar", "=chest"), ("top_badge", "=chest"), ("top_pom", "=chest"), ("top_*", "on top_cloth"), ("plinth", "=root"), ("*", "=head")]
CUT = dict(top_cloth=("bottom_cloth", 0.385, 0.20))                                       # the onesie, a top and trousers for the wardrobe
FACE = dict(mouth=(0.0, 0.809, 0.050))
PAW = {s: ("hand_" + s, (k * 0.300, 0.374, 0.030)) for s, k in (("r", -1), ("l", 1))}
CLAWS = {s: ("hand_" + s, (k * 0.262, 0.410, 0.020), (k * 0.345, 0.330, 0.030)) for s, k in (("r", -1), ("l", 1))}
HOME = dict(common.STRAIGHT)
FOURS = dict(hips=(58, 0, 0), chest=(10, 0, 0), head=(-54, 0, 0), at=(0, -0.090, -0.04), arm_r=(58, 6, 64, 0), arm_l=(58, 6, 64, 0), foot_r=(-0.02, 0, -0.07, 0), foot_l=(0.02, 0, -0.07, 0))         # as a cat stands, the head up
CATCH = dict(arm_r=(66, 40, 128, 10), arm_l=(66, 40, 128, 10))                          # both paws before the chest


def snow(c, t, at, size=0.8, long=1.6, seed=0, drop=0.35):
    """Snowflakes thrown out, that hang, turn and come down."""
    x, y, z = at
    c.fx(cats.flakes(SNOW, 20, seed % 3), (t, at, 0.12 * size), (t + 0.25 * long, (x, y + 0.05, z), (size, 0.9 * size, size), (0, 60, 0)), (t + long, (x, y - drop, z), (1.25 * size, size, 1.25 * size), (0, 130, 0), "lin"),
         fade=[(t, 1), (t + 0.65 * long, 0.9), (t + long, 0)])


def swipe(c, t0, t1, s, colour=ICE):
    """Three claws of light behind a paw."""
    j, a, b = CLAWS[s]
    a, b = np.array(a), np.array(b)
    for k, d in enumerate((-0.045, 0.0, 0.045)):
        p = a + (b - a) * 0.75 + [0, 0, d]
        c.wake((colour, MILK, colour)[k], t0, t1, j, tuple(p), tuple(p + (b - a) * 0.10), 0.18, 0.14, 0.32)


def scratch(c, t, at, size=0.4, turn=0, colour=ICE):
    """Three cuts in the air, where a paw went through."""
    for k in (-1, 0, 1):
        a = np.radians(turn)
        d = np.array([np.cos(a), np.sin(a), 0]) * 0.20 * size * k
        c.fx(fx.streak(colour), (t, tuple(np.array(at) + d), (0.2 * size, 3, 3), (0, 0, turn + 90)), (t + 0.05, tuple(np.array(at) + d), ((1.0 - 0.18 * abs(k)) * size, 5, 5), (0, 0, turn + 90)), (t + 0.32, tuple(np.array(at) + d), (1.05 * size, 2, 2), (0, 0, turn + 90)),
             fade=[(t, 1), (t + 0.14, 1), (t + 0.32, 0)])


def ears(c, t0, t1):
    """The tails stand up on end, like a frightened cat's, from t0 to t1. Each is let go exactly where the head has it at that moment, only its turn changes: hung a little off it, it came away from the hair."""
    rig = skeleton.build(SKELETON)
    X = c.poses(rig, ())[1]
    for s, k in (("r", -1), ("l", 1)):
        at = X[:, rig["tail_%s1" % s]].copy()

        def rows(t, at=at, k=k):
            w = 0.9 * np.clip((t - t0) / 0.07, 0, 1) * np.clip((t1 + 0.2 - t) / 0.2, 0, 1)
            return np.c_[w, at, np.tile([0, 0, -100.0 * k], (len(t), 1))]
        c.track("free_tail_%s1" % s, rows)
    return c


def idle():
    c = common.idle(("Guard: listens to the snow", "Garde : elle écoute la neige"))
    c.key(1.6, "io", arm_r="rest").key(2.0, "io", arm_r=(44, 30, 120, 10), hand_r=(30, 0, 0)).key(2.2, "io", hand_r=(-10, 0, 0)).key(2.4, "io", hand_r=(30, 0, 0)).key(2.9, "io", arm_r="rest", hand_r=(0, 0, 0))
    for k, (x, z, t) in enumerate(((-0.42, 0.10, 0.0), (0.46, -0.08, 1.5), (0.10, 0.34, 2.6))):
        c.fx(cats.flake(SNOW, k), (t, (x, 1.25, z), 0.022, (0, 0, 0)), (t + 2.1, (x + 0.06, 0.12, z + 0.04), 0.022, (50, 160, 90), "lin"), fade=[(t, 0), (t + 0.3, 0.9), (t + 1.7, 0.8), (t + 2.1, 0)])
    return c


def entrance():
    """A crescent moon swings down like a cradle, she sits in it. It bursts into snow under her: she lands on her four paws, of course, shakes her head, and gets up."""
    c = Clip("entrance", ("Entrance: the crescent brings her", "Entrée : le croissant la dépose"), "entrance", 5.6)
    r = 0.80
    sit = dict(tuck=1, foot_r=(0.01, 0.10, 0.17, -26), foot_l=(-0.01, 0.10, 0.17, -26), arm_r=(70, 88, 96, 76), arm_l=(70, 88, 96, 76), hips=(-10, 0, 0), chest=(6, 0, 0))
    seat = lambda h: (0, h + 0.22 + 0.48, -0.03)                                        # the middle of the moon when she is lifted by h
    c.keys = [(0, dict(sit, grow=0, at=(0, 2.20, 0), head=(16, 0, 0)), "io")]
    way = [(0, 2.20, 0, 0), (0.7, 1.35, 0.10, 7), (1.25, 0.86, -0.07, -5), (1.75, 0.62, 0.045, 3), (2.2, 0.55, 0.0, 0)]
    for i, (t, h, x, a) in enumerate(way[1:]):
        s = 1 if i % 2 else -1
        c.key(t, "io", at=(x, h, 0), hips=(-10, 0, -a), head=(12 - 4 * i, 14 * s, -a), foot_r=(0.01, 0.10 + 0.03 * s, 0.17, -26 - 12 * s), foot_l=(-0.01, 0.10 - 0.03 * s, 0.17, -26 + 12 * s))
    moon = cats.crescent(BLUE, MILK)
    c.fx(moon, *[(t, tuple(np.array(seat(h)) + [x, 0, 0]), r, (0, 0, -a), "io") for t, h, x, a in way], (2.62, tuple(np.array(seat(0.55)) + [0, -0.03, 0]), r, (0, 0, 0), "io"), fade=[(0, 1), (2.60, 1), (2.62, 0)])
    c.light(SNOW, (0, (0, 1.9, 0.6), 0.2), (1.0, (0, 1.3, 0.8), 0.6), (2.55, (0, 1.0, 0.8), 0.7), (2.7, (0, 1.0, 0.8), 0.2), (3.3, (0, 1.0, 0.8), 0))
    c.fx(fx.motes(SNOW, 26, 2), (0.2, (0, 1.4, 0), 0.9), (2.6, (0, 0.55, 0), 1.0, (0, 60, 0), "lin"), fade=[(0.2, 0), (0.8, 0.9), (2.4, 0.9), (2.6, 0)])
    c.key(2.45, "io", at=(0, 0.52, 0), hips=(6, 0, 0), chest=(10, 0, 0), head=(18, 0, 0), arm_r=(60, 50, 80, 20), arm_l=(60, 50, 80, 20))                    # she looks down, she gathers herself
    c.key(2.62, "out", at=(0, 0.72, 0.02), hips=(24, 0, 0), chest=(0, 0, 0), head=(-20, 0, 0), arm_r=(140, 40, 150, 20), arm_l=(140, 40, 150, 20), foot_r=(0, 0.02, -0.10, 40), foot_l=(0, 0.06, -0.14, 40), squash=0.05)
    pw.impact(c, 2.62, (0, 0.80, -0.03), SNOW, 0.9, 0.0, 44, 3)
    pw.shock(c, 2.62, (0, 0.90, -0.05), ICE, 1.7, 0.6, (90, 0, 0))
    snow(c, 2.62, (0, 0.35, 0), 1.0, 2.4, 1, 0.30)
    snow(c, 2.66, (0, 0.80, 0), 0.8, 2.0, 2, 0.6)
    c.key(3.00, "in", **dict(FOURS, at=(0, -0.06, -0.02))).key(3.06, "snap", tuck=0, squash=-0.13, **dict(FOURS, at=(0, -0.105, -0.04))).key(3.34, "out", squash=0, **FOURS)
    pw.shock(c, 3.03, (0, FLOOR, 0.06), ICE, 1.5)
    pw.dust(c, 3.04, (0, FLOOR, 0.04), DUST, 0.8, 1.0, 4, 10, 0.4)
    c.fx(cats.paw_print(ICE), (3.03, (0, FLOOR + 0.004, 0.16), 0.2), (3.12, (0, FLOOR + 0.004, 0.16), 0.62), (4.4, (0, FLOOR + 0.004, 0.16), 0.66), fade=[(3.03, 1), (3.5, 0.8), (4.4, 0)])
    for k in range(5):                                                                  # she shakes the snow off
        s = 1 if k % 2 else -1
        c.key(3.50 + 0.09 * k, "lin", head=(-46, 26 * s, 12 * s), hips=(58, 4 * s, 0))
    c.key(4.02, "io", head=(-50, 0, 0), hips=(56, 0, 0)).key(4.50, "io", **dict(HOME, chest=(-4, 0, 0), head=(-4, 8, 6), arm_r=(60, 30, 150, 6), hand_r=(40, 0, 0))).key(4.66, "io", hand_r=(-14, 0, 0)).key(4.82, "io", hand_r=(40, 0, 0)).key(5.25, "io", **HOME).key(5.6)
    c.view((0, 1.3), (2.4, 1.15), (3.2, 1))
    c.look(mouth=[(4.40, 0), (4.50, 0.6), (4.72, 0)], lids=[(3.48, 0), (3.52, 1), (3.95, 1), (4.05, 0)])
    c.dark((0, 0.85), (2.5, 0.75), (3.4, 0.45), (4.6, 0))
    return c.hit(2.62, 0.5, "flare").hit(3.03, 0.55, "land")


def chase():
    """A ball of wool rolls in, she is after it on all fours, pounces, misses, and pretends she meant it."""
    c = Clip("entrance_2", ("Entrance: the runaway ball", "Entrée : la pelote échappée"), "entrance", 4.4)
    y = FLOOR + 0.13
    c.keys = [(0, dict(FOURS, slide=(-2.6, 0), turn=90, grow=0), "io")]
    for k in range(1, 7):                                                               # a gallop: gathered, stretched
        far = k % 2
        c.key(0.17 * k + 0.05, "lin", slide=(-2.6 + 1.95 * k / 6, 0), at=(0, -0.05 if far else -0.13, -0.02), hips=(52 if far else 66, 0, 0), chest=(0 if far else 26, 0, 0), head=(-46 if far else -66, 0, 0),
              arm_r=(104, 6, 112, 0) if far else (30, 170, 30, 170), arm_l=(98, 6, 106, 0) if far else (24, 170, 24, 170), foot_r=(-0.01, 0.05, -0.20, 50) if far else (0, 0.01, 0.08, -8), foot_l=(0.01, 0.06, -0.17, 50) if far else (0, 0.01, 0.05, -8))
    c.key(1.28, "io", slide=(-0.60, 0), **dict(FOURS, at=(0, -0.085, -0.05), hips=(64, 0, 0))).key(1.42, "lin", hips=(64, 9, 0)).key(1.52, "lin", hips=(64, -9, 0)).key(1.62, "lin", hips=(64, 6, 0))          # the wiggle before the jump
    c.key(1.86, "out", slide=(-0.25, 0), at=(0, 0.34, 0), tuck=1, hips=(74, 0, 0), chest=(-10, 0, 0), head=(-50, 0, 0), arm_r=(150, 10, 150, 0), arm_l=(150, 10, 150, 0), foot_r=(0, 0.04, -0.22, 60), foot_l=(0, 0.08, -0.26, 60))
    c.key(2.08, "in", slide=(0, 0), **dict(FOURS, at=(0, -0.08, 0))).key(2.13, "snap", tuck=0, squash=-0.14, **dict(FOURS, at=(0, -0.105, 0))).key(2.36, "out", squash=0, **FOURS)
    ball = cats.yarn(BLUE, MILK, 1)
    c.fx(ball, (0, (-1.95, y, 0.02), 0.13, (0, 0, 0)), (1.25, (-0.02, y, 0.02), 0.13, (0, 0, -860), "lin"), (1.70, (0.10, y, 0.02), 0.13, (0, 0, -900)), (2.10, (0.12, y, 0.02), 0.13, (0, 0, -905)), (2.24, (0.30, y + 0.30, 0.10), 0.13, (0, 30, -1010)), (2.46, (0.56, y, 0.16), 0.13, (0, 30, -1160), "in"),
         (2.60, (0.70, y + 0.10, 0.20), 0.13, (0, 30, -1260)), (2.76, (0.84, y, 0.24), 0.13, (0, 30, -1350), "in"), (3.7, (1.9, y, 0.40), 0.13, (0, 30, -1800), "lin"), fade=[(0, 1), (3.4, 1), (3.7, 0)])
    c.key(2.60, "io", head=(-50, 34, 0)).key(3.00, "io", head=(-48, -4, 0)).key(3.38, "over", turn=0, **dict(HOME, head=(-2, -14, 6), arm_r=(50, 40, 140, 20), hand_r=(20, 0, 0))).key(3.95, "io", **HOME).key(4.4)
    for k in range(4):
        snow(c, 0.2 + 0.22 * k, (-2.2 + 0.52 * k, FLOOR + 0.05, 0), 0.25, 0.8, k, 0.02)
    pw.shock(c, 2.10, (0, FLOOR, 0), ICE, 1.3)
    snow(c, 2.10, (0, 0.10, 0), 0.7, 1.4, 5, 0.05)
    c.fx(cats.paw_print(ICE), (2.10, (0.14, FLOOR + 0.004, 0), 0.2, (0, 90, 0)), (2.18, (0.14, FLOOR + 0.004, 0), 0.55, (0, 90, 0)), (3.3, (0.14, FLOOR + 0.004, 0), 0.58, (0, 90, 0)), fade=[(2.10, 1), (2.5, 0.8), (3.3, 0)])
    lamp(c, ICE, 0.2, 3.0, (0, 0.9, 0.8), 0.4)
    c.look(brows=[(2.2, 0), (2.4, 0.8), (2.9, 0.6), (3.1, 0)])
    c.dark((0, 0.5), (2.0, 0.4), (3.4, 0))
    return c.hit(2.10, 0.5, "land").hit(2.46, 0.1, "tick").hit(2.76, 0.08, "tick")


def tumble():
    """She falls out of the night upside down, arms everywhere, turns over a hand above the floor, and lands as cats do."""
    c = Clip("entrance_3", ("Entrance: cats land on their feet", "Entrée : les chats retombent sur leurs pattes"), "entrance", 4.0)
    c.keys = [(0, dict(at=(0, 2.4, 0), tuck=1, hips=(190, 0, 0), chest=(-10, 0, 0), head=(-10, 0, 0), arm_r=(120, 90, 150, 60), arm_l=(70, 90, 50, 120), foot_r=(0, 0.10, 0.10, 20), foot_l=(0, 0.04, -0.06, -20)), "io")]
    c.key(0.25, "lin", at=(0, 1.75, 0), arm_r=(70, 90, 50, 120), arm_l=(120, 90, 150, 60), hips=(176, 14, 0), foot_r=(0, 0.04, -0.06, -20), foot_l=(0, 0.10, 0.10, 20)).key(0.50, "lin", at=(0, 1.12, 0), arm_r=(120, 90, 150, 60), arm_l=(70, 90, 50, 120), hips=(182, -14, 0))
    c.key(0.62, "lin", at=(0, 0.86, 0), hips=(170, 0, 0)).key(0.86, "io", at=(0, 0.42, 0), hips=(60, 0, 0), chest=(0, 0, 0), head=(-40, 0, 0), arm_r=(80, 30, 90, 10), arm_l=(80, 30, 90, 10), foot_r=(0, 0.02, -0.06, 20), foot_l=(0, 0.04, -0.06, 20))
    c.key(1.02, "in", **dict(FOURS, at=(0, -0.08, -0.03))).key(1.07, "snap", tuck=0, squash=-0.16, **dict(FOURS, at=(0, -0.105, -0.04))).key(1.32, "out", squash=0.02, **FOURS).key(1.6, "io", squash=0)
    c.key(1.9, "io", head=(-50, 26, 10)).key(2.2, "io", head=(-50, -20, -8))
    c.fx(cats.full_moon(MILK, BLUE), (0, (0.55, 2.0, -1.5), 0.30), (3.2, (0.55, 2.0, -1.5), 0.32), (3.7, (0.55, 2.1, -1.5), 0.28), fade=[(0, 0), (0.25, 1), (3.0, 1), (3.7, 0)])
    pw.impact(c, 1.04, (0, FLOOR + 0.04, 0.16), SNOW, 0.42, 0.8, 30, 4)
    pw.shock(c, 1.04, (0, FLOOR, 0.05), ICE, 1.7)
    pw.shock(c, 1.16, (0, FLOOR, 0.05), SNOW, 1.2)
    snow(c, 1.05, (0, 0.10, 0), 0.95, 2.0, 3, 0.05)
    pw.dust(c, 1.05, (0, FLOOR, 0), DUST, 0.9, 1.1, 5, 11, 0.4)
    c.fx(cats.ice(ICE, SNOW, 9, 2), (1.04, (0, FLOOR, 0.05), (0.55, 0.02, 0.55)), (1.14, (0, FLOOR, 0.05), (0.62, 0.30, 0.62)), (2.0, (0, FLOOR, 0.05), (0.62, 0.30, 0.62)), (2.4, (0, FLOOR, 0.05), (0.62, 0.01, 0.62), None, "in"), fade=[(1.04, 1), (2.0, 1), (2.4, 0)])
    c.look(mouth=[(0, 0.8), (0.55, 0.9), (0.8, 0.2), (1.0, 0)], brows=[(0, 0.9), (0.8, 0.6), (1.1, 0)])
    c.dark((0, 0.7), (1.0, 0.7), (2.4, 0.4), (3.5, 0))
    c.hit(1.04, 0.8, "land")
    return common.finish(c, 2.62, 4.0, LOOK)


def box():
    """A cardboard box slides in, by itself. It shakes. Two pom-poms look out. If it fits, she sits."""
    c = Clip("entrance_4", ("Entrance: what is in the box?", "Entrée : qu'y a-t-il dans la boîte ?"), "entrance", 5.0)
    small = -0.62
    c.keys = [(0, dict(slide=(-1.9, 0), at=(0, -0.10, 0), grow=small, hips=(20, 0, 0), chest=(20, 0, 0), head=(26, 0, 0), arm_r=(30, 20, 120, 0), arm_l=(30, 20, 120, 0)), "io")]
    c.key(0.75, "out", slide=(0, 0))
    rows = [(0, (-1.9, FLOOR, 0), 0.62, (0, 0, 0)), (0.75, (0, FLOOR, 0), 0.62, (0, 0, 0), "out")]
    for k, (t, a) in enumerate(((1.05, 5), (1.13, -5), (1.21, 4), (1.29, -3), (1.37, 0), (1.70, -6), (1.78, 6), (1.86, -5), (1.94, 0))):
        rows.append((t, (0, FLOOR + 0.02 * (k % 2), 0), 0.62, (0, 3 * a, a), "io"))
    rows.append((2.10, (0, FLOOR, 0), 0.62, (0, 0, 0), "io"))
    shut, wide = cats.carton(KRAFT, BROWN, 0.0), cats.carton(KRAFT, BROWN, 1.0)
    c.fx(shut, *rows, (2.12, (0, FLOOR, 0), 0.62), fade=[(0, 1), (2.10, 1), (2.12, 0)])
    c.fx(wide, (2.10, (0, FLOOR, 0), (0.62, 0.55, 0.62)), (2.18, (0, FLOOR, 0), (0.62, 0.68, 0.62)), (2.34, (0, FLOOR, 0), 0.62), (3.30, (0, FLOOR, 0), 0.62), (3.42, (0, FLOOR, 0), (0.80, 0.10, 0.80), None, "in"), (4.1, (0, FLOOR, 0), (0.80, 0.02, 0.80)), fade=[(2.10, 1), (3.5, 1), (4.1, 0)])
    pw.impact(c, 2.11, (0, 0.55, 0), SNOW, 0.35, 0.5, 20, 2)
    c.key(2.08, "hold").key(2.34, "over", grow=-0.36, at=(0, 0.12, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(-4, 0, 0), arm_r=(70, 30, 120, 0), arm_l=(70, 30, 120, 0))      # only the head looks over the edge
    c.key(2.62, "io", head=(0, 34, 0)).key(2.95, "io", head=(0, -34, 0)).key(3.12, "io", head=(6, 0, 0), at=(0, 0.02, 0), squash=-0.08)
    c.key(3.34, "out", grow=0, at=(0, 0.62, 0), tuck=1, hips=(-6, 0, 0), chest=(-10, 0, 0), head=(-8, 0, 0), arm_r=(150, 60, 165, 40), arm_l=(150, 60, 165, 40), foot_r=(0, 0.06, 0, 20), foot_l=(0, 0.10, 0.04, 10), squash=0.06)
    c.key(3.60, "in", at=(0, 0.02, 0)).key(3.66, "snap", tuck=0, at=(0, -0.08, 0), squash=-0.13, hips=(12, 0, 0), chest=(8, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), arm_r=(60, 90, 80, 60), arm_l=(60, 90, 80, 60))
    snow(c, 3.20, (0, 0.55, 0), 0.8, 1.7, 4, 0.35)
    pw.shock(c, 3.62, (0, FLOOR, 0), ICE, 1.4)
    pw.dust(c, 3.62, (0, FLOOR, 0), DUST, 0.7, 1.0, 3, 10, 0.4)
    c.key(3.95, "over", **dict(HOME, chest=(-6, 0, 0), head=(-6, 0, 5), **CATCH)).key(4.35, "io").key(4.7, "io", **HOME).key(5.0)
    lamp(c, SNOW, 2.1, 4.2, (0, 1.2, 0.9), 0.4)
    c.look(mouth=[(3.2, 0), (3.34, 0.8), (3.6, 0.7), (4.2, 0)])
    c.dark((0, 0.3), (2.0, 0.4), (3.6, 0.35), (4.5, 0))
    return c.hit(1.05, 0.12, "tick").hit(1.70, 0.15, "tick").hit(2.11, 0.3, "flare").hit(3.62, 0.45, "land")


def combo():
    """Right paw, left paw, then both, falling: a cat that has found a curtain."""
    c = Clip("combo", ("Combo: paw, paw, curtain", "Combo : patte, patte, rideau"), "attack", 2.8, active=[(0.26, 0.38), (0.66, 0.78), (1.42, 1.56)])
    c.foe(0, 0.74)
    c.key(0.16, "io", at=(0, -0.05, -0.02), hips=(8, -14, 0), chest=(4, -28, 0), head=(-4, 40, 0), arm_r=(130, 100, 160, 70), arm_l=(40, 30, 110, 0), foot_l=(0, 0, 0.05, 0), squash=-0.03)
    c.key(0.27, "snap", at=(0, -0.05, 0.06), hips=(10, 14, 0), chest=(6, 32, 0), head=(-6, -44, 0), arm_r=(84, -18, 72, -50), hand_r=(30, 0, 0), foot_l=(0, 0, 0.08, 0), squash=0.02).key(0.40, "lin")
    c.key(0.55, "io", chest=(4, 36, 0), hips=(8, 16, 0), arm_l=(130, 100, 160, 70), arm_r=(40, 30, 110, 0), hand_r=(0, 0, 0))
    c.key(0.67, "snap", hips=(10, -14, 0), chest=(6, -34, 0), head=(-6, 44, 0), arm_l=(84, -18, 72, -50), hand_l=(30, 0, 0), at=(0, -0.05, 0.09), foot_r=(0, 0, 0.05, 0)).key(0.80, "lin")
    c.key(1.04, "io", at=(0, -0.10, -0.02), hips=(16, 0, 0), chest=(14, 0, 0), head=(-20, 0, 0), arm_r=(30, 120, 60, 60), arm_l=(30, 120, 60, 60), hand_l=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), squash=-0.10)
    c.key(1.26, "out", at=(0, 0.42, 0.10), tuck=1, hips=(-14, 0, 0), chest=(-20, 0, 0), head=(14, 0, 0), arm_r=(168, 30, 178, 10), arm_l=(168, 30, 178, 10), foot_r=(0, 0.06, -0.10, 40), foot_l=(0, 0.10, -0.12, 40), squash=0.08)
    c.key(1.44, "in", at=(0, 0.02, 0.10), hips=(24, 0, 0), chest=(20, 0, 0), head=(-20, 0, 0), arm_r=(56, -8, 40, -10), arm_l=(56, -8, 40, -10)).key(1.50, "snap", tuck=0, at=(0, -0.10, 0.08), squash=-0.14, foot_r=(-0.02, 0, 0, 0), foot_l=(0.02, 0, 0.04, 0)).key(1.80, "out", squash=0)
    c.key(2.35, "io", **HOME).key(2.8)
    swipe(c, 0.16, 0.34, "r")
    swipe(c, 0.56, 0.74, "l", BLUE)
    swipe(c, 1.24, 1.48, "r")
    swipe(c, 1.24, 1.48, "l")
    scratch(c, 0.28, (0.02, 0.62, 0.72), 0.42, 35)
    scratch(c, 0.68, (-0.02, 0.60, 0.72), 0.46, -35)
    scratch(c, 1.46, (0, 0.55, 0.76), 0.75, 0)
    pw.impact(c, 0.28, (0.02, 0.62, 0.70), BLUE, 0.20, 0.35, 18, 2)
    pw.impact(c, 0.68, (-0.02, 0.60, 0.70), BLUE, 0.22, 0.35, 20, 4)
    pw.impact(c, 1.47, (0, 0.34, 0.74), ICE, 0.40, 0.95, 36, 3)
    pw.shock(c, 1.49, (0, FLOOR, 0.70), ICE, 1.3)
    snow(c, 1.48, (0, 0.15, 0.70), 0.7, 1.2, 6, 0.08)
    c.look(mouth=[(1.0, 0), (1.26, 0.8), (1.5, 0.4), (1.7, 0)])
    c.dark((0, 0), (0.3, 0.25), (1.4, 0.45), (2.2, 0))
    return c.hit(0.28, 0.35).hit(0.68, 0.4).hit(1.47, 0.85)


def moon_paw():
    """She lifts one paw and lets it fall. Far above, something with the same paw does the same."""
    c = Clip("power_1", ("Moon paw", "Patte de lune"), "power", 3.8, active=[(1.40, 1.75)])
    z = 1.05
    c.foe(0, z)
    c.key(0.35, "io", at=(0, -0.02, 0), chest=(-8, -10, 0), hips=(0, -6, 0), head=(-10, 14, 0), arm_r=(168, 40, 178, 10), arm_l=(30, 60, 60, 30), squash=0.02)
    c.key(0.55, "io", hand_r=(-26, 0, 0)).key(0.75, "io", hand_r=(26, 0, 0)).key(0.95, "io", hand_r=(-26, 0, 0), at=(0, 0.02, 0), squash=0.04).key(1.22, "lin", chest=(-12, -12, 0))
    c.key(1.40, "in", at=(0, -0.08, 0.05), hips=(16, 6, 0), chest=(18, 10, 0), head=(-16, -10, 0), arm_r=(66, 4, 58, 0), hand_r=(20, 0, 0), arm_l=(40, 130, 50, 120), foot_l=(0, 0, 0.06, 0), squash=-0.08).key(1.75, "out", squash=0, at=(0, -0.07, 0.05)).key(2.35, "io")
    c.key(2.9, "io", **HOME).key(3.25, "io", head=(0, 0, 6)).key(3.8, "io", head=(0, 0, 0))
    c.fx(fx.orb(ICE), (0.30, (0, 0, 0), 0.03), (1.10, (0, 0, 0), 0.13, None, "io"), (1.40, (0, 0, 0), 0.05), follow=PAW["r"], fade=[(0.30, 0), (0.6, 0.9), (1.25, 1), (1.40, 0)])
    paw = cats.great_paw(BLUE, MILK, PINK)
    top = (0, 2.5, z - 0.25)
    c.fx(paw, (0.55, top, 0.30, (-50, 0, 0)), (0.95, (0, 1.50, z - 0.15), 0.58, (-54, 0, 0), "io"), (1.22, (0, 1.62, z - 0.18), 0.62, (-60, 0, 0), "io"), (1.40, (0, FLOOR, z), 0.72, (0, 0, 0), "in"), (1.46, (0, FLOOR - 0.01, z), (0.80, 0.60, 0.80)), (1.70, (0, FLOOR, z), 0.72, (0, 0, 0), "io"), (2.30, (0, FLOOR, z), 0.72), (2.75, (0, 1.5, z - 0.1), 0.6, (-30, 0, 0), "in"),
         fade=[(0.55, 0), (0.85, 0.85), (1.35, 1), (2.25, 1), (2.75, 0)])
    c.fx(cats.full_moon(MILK, BLUE), (0.35, (0, 2.45, z - 1.9), 0.05), (0.85, (0, 2.45, z - 1.9), 0.34, None, "over"), (2.6, (0, 2.45, z - 1.9), 0.36), (3.0, (0, 2.45, z - 1.9), 0.1, None, "in"), fade=[(0.35, 0), (0.7, 1), (2.6, 1), (3.0, 0)])
    pw.impact(c, 1.41, (0, 0.03, z - 0.1), BLUE, 0.34, 1.25, 54, 5, None, 0.16)
    pw.shock(c, 1.41, (0, FLOOR, z), ICE, 2.1, 0.8)
    pw.shock(c, 1.54, (0, FLOOR, z), SNOW, 1.6, 0.7)
    pw.split(c, 1.41, (0, FLOOR, z), BLUE, 1.0, 3.2, 5, 12, 0.35)
    pw.dust(c, 1.42, (0, FLOOR, z), DUST, 1.2, 1.2, 6, 12, 0.45)
    snow(c, 1.44, (0, 0.15, z), 1.2, 1.9, 7, 0.05)
    at = (0, FLOOR + 0.006, z)
    c.fx(cats.paw_print(ICE), (2.2, at, 0.9), (2.4, at, 0.95), (3.4, at, 0.95), fade=[(2.2, 0), (2.4, 1), (3.4, 0)])
    c.fx(cats.ice(ICE, SNOW, 11, 4), (2.24, at, (0.7, 0.02, 0.7)), (2.42, at, (0.95, 0.46, 0.95)), (2.95, at, (0.95, 0.46, 0.95)), (3.3, at, (0.95, 0.01, 0.95), None, "in"), fade=[(2.24, 1), (2.95, 1), (3.3, 0)])
    lamp(c, ICE, 0.45, 1.40, (0, 1.5, z - 0.2), 0.6)
    c.view((0.3, 1), (0.9, 1.45), (2.4, 1.45), (3.1, 1))
    c.look(mouth=[(1.2, 0), (1.38, 0.7), (1.6, 0)], brows=[(0.3, 0), (0.6, 0.5), (1.3, -0.7), (2.0, 0)])
    c.dark((0, 0), (0.5, 0.65), (1.3, 0.75), (2.4, 0.5), (3.1, 0))
    return c.hit(1.41, 1.0).hit(1.46, 0.3, "freeze")


def wool():
    """Her four pom-poms let go of her hair and become balls of wool: they bounce on the rival, wind their thread round them, she pulls it tight, and they come home."""
    c = Clip("power_2", ("Runaway wool", "Pelotes filantes"), "power", 4.4, active=[(0.92, 2.65)])
    z = 1.05
    c.foe(0, z)
    c.key(0.22, "io", at=(0, -0.05, 0), head=(10, 0, 0), chest=(8, 0, 0), arm_r=(50, 70, 150, 40), arm_l=(50, 70, 150, 40), squash=-0.05)
    c.key(0.42, "snap", at=(0, 0.0, 0), head=(-14, 0, 0), chest=(-8, 0, 0), arm_r=(150, 70, 160, 60), arm_l=(150, 70, 160, 60), squash=0.05).key(0.7, "io", squash=0)
    colours = dict(r0=ICE, l0=MILK, r1=BLUE, l1=ICE)
    r = 0.115
    for i, n in enumerate(("r0", "l0", "r1", "l1")):
        s = -1 if n[0] == "r" else 1
        p = np.array(POMS[n])
        t = 0.36
        go = 0.72 + 0.17 * i
        hit = go + 0.22
        up = np.array([0.30 * s * (1 + 0.5 * (i > 1)), 1.52 - 0.16 * (i > 1), 0.10])
        foe = np.array([0.06 * s, 0.78 - 0.16 * i, z - 0.20])
        off = np.array([0.55 * s, 0.95 - 0.10 * i, z - 0.05])
        ring = lambda a, h, d=0.46: np.array([d * np.sin(a), h, z + d * np.cos(a)])
        a0 = np.pi / 2 * s
        way = [(t, p, 0.02, "out"), (t + 0.18, up, r, "over"), (go, up + [0, 0.04, -0.08], r, "io"), (hit, foe, r, "in"), (hit + 0.16, off, r, "out")]
        way.append((1.72, ring(a0, 0.22 + 0.20 * i), r, "io"))
        for k in range(1, 7):                                                            # round and round
            way.append((1.72 + 0.12 * k, ring(a0 + s * np.pi / 2 * 1.0 * k, 0.22 + 0.20 * i + 0.02 * np.sin(k)), r, "lin"))
        way += [(2.62, ring(a0 + s * np.pi * 3.2, 0.5, 0.55), r, "lin"), (3.02, np.array([0.45 * s, 1.35, 0.5]), r, "io"), (3.40, p, 0.03, "in")]
        spin = lambda x: (360 * x, 200 * x * s, 0)
        c.fx(cats.yarn(colours[n], MILK, i % 3, False), *[(a, tuple(q), size, spin(k * 0.6), e) for k, (a, q, size, e) in enumerate(way)], fade=[(t, 1), (3.36, 1), (3.40, 0)])
        c.carry("pom_" + n, *[(a, tuple(q), 1, None, e) for a, q, _, e in way])               # the pom-pom itself travels in the middle of its ball
        pw.impact(c, hit, tuple(foe), colours[n], 0.28 + 0.03 * i, 0.30 if i < 3 else 0.6, 16, i)
        c.hit(round(hit, 3), 0.35 + 0.06 * i)
        c.fx(fx.star(SNOW, 7, i), (t, tuple(p), 0.03), (t + 0.06, tuple(p), 0.14), (t + 0.2, tuple(p), 0.1), fade=[(t, 1), (t + 0.08, 0.8), (t + 0.2, 0)])
    for k, (a, col) in enumerate(((1.76, ICE), (1.90, MILK))):
        at = (0, 0.20 + 0.06 * k, z)
        c.fx(cats.coil(col, 7, 1.0, k), (a, at, (0.44, 0.62, 0.44), (0, 90 * k, 0)), (2.52, at, (0.42, 0.62, 0.42), (0, 90 * k, 0)), (2.64, at, (0.25, 0.58, 0.25), (0, 90 * k + 30, 0), "in"), (3.05, at, (0.26, 0.58, 0.26), (0, 90 * k + 34, 0)), (3.3, at, (0.6, 0.7, 0.6), (0, 90 * k + 90, 0)),
             draw=[(a, -0.1, 0), (2.50, -0.1, 1.05), (3.3, -0.1, 1.05)], fade=[(a, 1), (3.05, 1), (3.3, 0)])
    for k in range(4):                                                                  # one paw after the other, she bats them on
        t = 0.76 + 0.17 * k
        s, o = ("r", "l") if k % 2 == 0 else ("l", "r")
        c.key(t, "io", **{"arm_" + s: (120, 40, 150, 10)}).key(t + 0.13, "snap", chest=(4, 16 if s == "r" else -16, 0), head=(-2, -14 if s == "r" else 14, 0), **{"arm_" + s: (84, -4, 80, -14)})
    c.key(1.72, "io", chest=(0, 0, 0), head=(0, 0, 0), arm_r=(80, 20, 100, 0), arm_l=(80, 20, 100, 0)).key(2.02, "lin", arm_r=(96, 10, 116, 0), arm_l=(66, 10, 86, 0)).key(2.28, "lin", arm_r=(66, 10, 86, 0), arm_l=(96, 10, 116, 0))
    c.key(2.48, "io", at=(0, -0.03, 0.03), arm_r=(88, 6, 92, 0), arm_l=(88, 6, 92, 0), chest=(8, 0, 0)).key(2.62, "snap", at=(0, -0.05, -0.05), hips=(-8, 0, 0), chest=(-14, 0, 0), head=(6, 0, 0), arm_r=(40, 120, 100, 20), arm_l=(40, 120, 100, 20), squash=-0.03).key(3.0, "io", squash=0)
    c.key(3.42, "io", **dict(HOME, head=(-6, 0, 0))).key(3.50, "snap", squash=-0.03, head=(8, 0, 0)).key(3.9, "io", **HOME).key(4.4)
    pw.impact(c, 2.63, (0, 0.55, z), ICE, 0.42, 0.9, 40, 7)
    pw.shock(c, 2.63, (0, 0.55, z), ICE, 1.3, 0.6)
    snow(c, 2.64, (0, 0.40, z), 0.8, 1.4, 3, 0.25)
    c.view((0.3, 1), (0.8, 1.25), (3.0, 1.25), (3.6, 1))
    c.look(mouth=[(0.36, 0), (0.44, 0.6), (0.8, 0.2), (1.6, 0)], brows=[(0.3, 0), (0.42, 0.8), (1.0, 0)])
    lamp(c, ICE, 0.4, 3.3, (0, 1.2, 0.8), 0.4)
    c.dark((0, 0), (0.5, 0.45), (2.6, 0.5), (3.5, 0))
    return c.hit(0.36, 0.2, "flare").hit(2.63, 0.75).hit(3.44, 0.12, "tick")


def nine():
    """The full moon rises behind her. Nine cats of snow leap out of it, one by one; then the tenth, that is as tall as a house, sits down behind her and roars winter."""
    c = Clip("ultimate", ("Night of nine cats", "La nuit des neuf chats"), "ultimate", 8.0, startup=1.9, active=[(1.95, 6.0)])
    z = 1.40
    c.foe(0, z)
    moon = np.array([0, 1.30, -1.15])
    c.key(0.5, "io", at=(0, -0.02, 0), chest=(8, 0, 0), head=(20, 0, 0), arm_r=(60, 30, 140, 0), arm_l=(60, 30, 140, 0)).key(0.95, "io")
    c.key(1.10, "snap", chest=(-10, 0, 0), head=(-18, 0, 0), arm_r=(160, 60, 170, 40), arm_l=(160, 60, 170, 40), at=(0, 0.02, 0), squash=0.05).key(1.55, "io", squash=0)
    c.fx(cats.full_moon(MILK, BLUE), (0.25, (0, -0.60, -1.25), 0.72), (1.35, (0, 1.30, -1.25), 0.78, (0, 0, 0), "io"), (5.9, (0, 1.42, -1.25), 0.82, (0, 0, 8), "lin"), (6.7, (0, 2.6, -1.25), 0.70, (0, 0, 10), "in"), fade=[(0.25, 0), (0.7, 1), (6.2, 1), (6.7, 0)])
    c.light(SNOW, (0.5, (0, 1.5, -0.7), 0), (1.3, (0, 1.6, -0.6), 0.8), (5.9, (0, 1.6, -0.6), 0.8), (6.6, (0, 1.6, -0.6), 0))
    for k in range(9):
        s = (1, -1, 0)[k % 3]
        t = 1.42 + 0.21 * k
        a = moon + [0.30 * s, 0.05 * (k % 2), 0]
        side = np.array([0.95 * s + 0.12 * (k // 3 - 1), 0.0, 0.10])
        mid = side + [0, 1.35 + 0.18 * (k % 2) + 0.35 * (s == 0), 0]
        b = np.array([0.14 * s, 0.40 + 0.10 * (k % 3), z - 0.10])
        run = np.array([-0.75 * s + 0.25 * (s == 0), FLOOR + 0.02, z + 0.95])
        yaw = lambda p, q: float(np.degrees(np.arctan2(q[0] - p[0], q[2] - p[2])))
        y1, y2, y3 = yaw(a, mid), yaw(mid, b), yaw(b, run)
        n = cats.cat(ICE if k % 2 else BLUE, MILK, "leap")
        c.fx(n, (t, tuple(a), 0.06, (-30, y1, 0)), (t + 0.26, tuple(mid), 0.36, (0, (y1 + y2) / 2, 0), "out"), (t + 0.50, tuple(b), 0.38, (34, y2, 0), "in"), (t + 0.62, tuple(b + [0.1 * s, 0.22, 0.25]), 0.36, (-24, y3, 0), "out"), (t + 0.90, tuple(run), 0.34, (10, y3, 0), "in"), (t + 1.0, tuple(run + [0, 0, 0.1]), 0.05, (0, y3, 0)),
             fade=[(t, 0), (t + 0.08, 1), (t + 0.84, 1), (t + 1.0, 0)])
        c.fx(fx.star(SNOW, 9, k % 3), (t, tuple(a + [0, 0, 0.1]), 0.05), (t + 0.06, tuple(a + [0, 0, 0.1]), 0.36), (t + 0.25, tuple(a + [0, 0, 0.1]), 0.2), fade=[(t, 1), (t + 0.1, 0.7), (t + 0.25, 0)])
        scratch(c, t + 0.50, tuple(b + [0, 0.10, 0.05]), 0.42, 40 * (s or 0.4), MILK if k % 2 else ICE)
        pw.impact(c, t + 0.50, tuple(b), ICE, 0.26, 0.0, 14, k % 4)
        snow(c, t + 0.92, tuple(run + [0, 0.02, 0]), 0.24, 0.7, k % 3, 0.02)
        c.hit(round(t + 0.50, 3), 0.26 + 0.02 * k)
        w = 1 if k % 2 else -1
        c.key(t + 0.30, "io", chest=(4, 10 * w, 0), arm_r=(110 + 40 * w, 30, 120 + 30 * w, 0), arm_l=(110 - 40 * w, 30, 120 - 30 * w, 0), head=(-6, -8 * w, 0), at=(0, -0.03, 0.01))
    giant, roar = cats.cat(BLUE, MILK, "sit", 0.0, True), cats.cat(BLUE, MILK, "sit", 1.0, True)
    g = (0, FLOOR, -0.72)
    c.fx(giant, (3.55, g, (1.3, 0.05, 1.3)), (4.10, g, 1.62, None, "over"), (4.62, g, (1.68, 1.54, 1.68), None, "io"), (4.70, g, 1.62), fade=[(3.55, 0), (3.85, 0.9), (4.68, 1), (4.70, 0)])
    c.fx(roar, (4.68, g, 1.62, (0, 0, 0)), (4.80, g, (1.62, 1.76, 1.62), (10, 0, 0), "out"), (5.85, g, (1.66, 1.72, 1.66), (12, 0, 0), "io"), (6.45, (0, FLOOR + 0.35, -0.8), 1.9, (0, 0, 0), "in"), fade=[(4.68, 0), (4.70, 1), (5.85, 1), (6.45, 0)])
    c.key(3.70, "io", chest=(0, 0, 0), arm_r=(60, 60, 120, 20), arm_l=(60, 60, 120, 20), head=(-4, 0, 0)).key(4.10, "io", **dict(FOURS, squash=0)).key(4.60, "io", **dict(FOURS, at=(0, -0.090, -0.09), hips=(64, 0, 0), head=(-44, 0, 0)))
    c.key(4.78, "snap", **dict(FOURS, at=(0, -0.090, 0.03), hips=(52, 0, 0), head=(-66, 0, 0))).key(5.80, "io", at=(0, -0.090, 0.02))
    mouth = np.array([0, FLOOR + 1.62 * 0.98, -0.15])
    way = np.array([0, 0.45, z]) - mouth
    L = float(np.linalg.norm(way))
    low = float(np.degrees(np.arctan2(-way[1], np.hypot(way[0], way[2]))))
    for k, (col, w) in enumerate(((ICE, 1.0), (SNOW, 0.62))):
        c.fx(fx.cone(col, 0.42 * w, 1.0), (4.78, tuple(mouth), (0.2, 0.2, 0.1), (low, 0, 0)), (5.00, tuple(mouth), (1.0, 1.0, 1.12 * L), (low, 0, 0)), (5.80, tuple(mouth), (1.15, 1.15, 1.15 * L), (low, 0, 200), "lin"), (6.0, tuple(mouth), (1.2, 1.2, 1.2 * L), (low, 0, 240), "lin"), fade=[(4.78, 0), (4.9, 0.95), (5.75, 0.85), (6.0, 0)])
    for k in range(5):
        t = 4.86 + 0.18 * k
        a, b = mouth + 0.15 * way, mouth + 1.05 * way
        c.fx(cats.flakes(SNOW, 20, k % 3), (t, tuple(a), 0.10), (t + 0.42, tuple(b), 0.62, (0, 140, 0), "lin"), (t + 0.75, tuple(b + [0, -0.1, 0.35]), 0.9, (0, 200, 0)), fade=[(t, 0), (t + 0.08, 1), (t + 0.45, 0.9), (t + 0.75, 0)])
        pw.shock(c, 4.84 + 0.2 * k, tuple(mouth + 0.10 * way), SNOW, 0.9 + 0.1 * k, 0.45, (90 + low, 0, 0))
    ground = (0, FLOOR, z)
    c.fx(cats.ice(ICE, SNOW, 13, 5), (4.95, ground, (0.6, 0.02, 0.6)), (5.55, ground, (1.0, 0.95, 1.0), (0, 0, 0), "out"), (6.35, ground, (1.05, 1.0, 1.05)), (6.42, ground, (1.25, 0.9, 1.25)), (6.7, ground, (1.7, 0.1, 1.7), None, "in"), fade=[(4.95, 1), (6.38, 1), (6.7, 0)])
    pw.split(c, 4.98, ground, ICE, 1.1, 6.9, 7, 13, 0.3)
    c.light(ICE, (4.75, (0, 0.9, z - 0.4), 0), (5.0, (0, 0.9, z - 0.4), 0.9), (5.8, (0, 0.9, z - 0.4), 0.8), (6.1, (0, 0.9, z - 0.4), 0.2), (6.3, (0, 0.9, z - 0.4), 0))
    pw.impact(c, 6.38, (0, 0.50, z), SNOW, 1.0, 1.1, 60, 9)
    pw.shock(c, 6.38, ground, ICE, 2.2, 0.8)
    snow(c, 6.38, (0, 0.40, z), 1.2, 1.5, 8, 0.3)
    pw.freeze(c, 1.10, (0, 0.98, -0.50), ICE, 0.7)
    c.key(6.15, "io", at=(0, -0.10, 0)).key(6.38, "snap", squash=-0.03).key(6.95, "io", **dict(HOME, head=(-4, 0, 6), **CATCH)).key(7.55, "io", **HOME).key(8.0)
    c.look(mouth=[(1.0, 0), (1.10, 0.5), (1.5, 0), (4.66, 0), (4.78, 1.0), (5.75, 1.0), (5.95, 0)], brows=[(0.4, 0), (1.1, -0.6), (3.6, -0.3), (4.7, -1.0), (5.8, -1.0), (6.2, 0)])
    c.view((0.9, 1), (1.6, 1.75), (6.2, 1.75), (7.0, 1))
    c.dark((0.2, 0), (0.95, 0.88), (4.6, 0.8), (6.3, 0.7), (7.2, 0))
    return c.hit(1.10, 0.3, "freeze").hit(4.80, 0.8, "flare").hit(5.3, 0.5).hit(6.38, 1.0)


def hit():
    """Struck: she arches her back and both tails stand on end."""
    c = common.hit()
    ears(c, 0.04, 0.50)
    c.look(brows=[(0.02, 0), (0.08, 1.0), (0.4, 0.8), (0.7, 0)])
    c.fx(fx.star(ICE, 15, 2), (0.06, (0, 0.95, -0.30), 0.2), (0.12, (0, 0.95, -0.30), 0.55), (0.40, (0, 0.95, -0.30), 0.6), fade=[(0.06, 0.35), (0.14, 0.3), (0.40, 0)])
    return c


def victory():
    """She licks a paw, washes behind her ear, sees that everybody is looking, and calls luck with the other paw, three times."""
    c = Clip("victory", ("Victory: the paw that calls luck", "Victoire : la patte qui appelle la chance"), "victory", 5.2)
    c.key(0.45, "io", arm_r=(62, 14, 146, -20), head=(14, -10, 0), hips=(0, 0, 2), chest=(4, -4, 0))
    for k in range(3):
        c.key(0.65 + 0.24 * k, "io", head=(20, -12, 0), hand_r=(-14, 0, 0)).key(0.77 + 0.24 * k, "io", head=(8, -10, 0), hand_r=(10, 0, 0))
    for k in range(2):
        c.key(1.52 + 0.36 * k, "io", arm_r=(118, 62, 166, -20), head=(10, -14, -14), hand_r=(0, 0, 0)).key(1.70 + 0.36 * k, "io", arm_r=(94, 40, 156, -30), head=(16, -8, -8))
    c.key(2.42, "io", head=(-4, 16, 0), chest=(0, 0, 0)).key(2.72, "io", arm_r="rest", arm_l=(74, 44, 166, 4), head=(-4, 0, 6), hips=(0, 0, -3))
    for k in range(3):
        t = 2.95 + 0.42 * k
        c.key(t, "io", hand_l=(52, 0, 0), arm_l=(70, 44, 150, 4)).key(t + 0.21, "io", hand_l=(-16, 0, 0), arm_l=(76, 44, 170, 4))
        at = (0.30, 1.28, 0.16)
        c.fx(fx.star(GOLD, 7, k), (t, at, 0.03), (t + 0.08, at, 0.17), (t + 0.32, at, 0.10), fade=[(t, 1), (t + 0.1, 0.9), (t + 0.32, 0)])
        c.fx(cats.paw_print(PINK if k == 1 else ICE), (t, at, 0.03, (90, 0, 0)), (t + 0.7, (0.30 + 0.16 * (k - 1), 1.72, 0.10), 0.13, (90, 0, 20 * (k - 1)), "out"), (t + 1.1, (0.30 + 0.20 * (k - 1), 1.86, 0.10), 0.14, (90, 0, 24 * (k - 1)), "lin"), fade=[(t, 0), (t + 0.15, 1), (t + 0.75, 0.9), (t + 1.1, 0)])
        c.hit(round(t, 3), 0.1, "tick")
    c.key(4.6, "io", **HOME).key(5.2)
    c.look(lids=[(0.6, 0), (0.75, 0.8), (1.35, 0.8), (1.55, 0.6), (2.2, 0.7), (2.36, 0), (2.9, 0), (3.0, 1), (4.0, 1), (4.15, 0)], brows=[(2.36, 0), (2.44, 0.9), (2.7, 0)], mouth=[(2.9, 0), (3.0, 0.4), (4.0, 0.4), (4.2, 0)])
    c.dark((0, 0), (0.6, 0.3), (3.9, 0.3), (4.7, 0))
    return c


def sign(c, t):
    """The last beat of an entrance: a crescent lights up behind her head."""
    at = (0, 1.02, -0.32)
    c.fx(cats.crescent(BLUE, MILK), (t, at, 0.10, (0, 0, -60)), (t + 0.20, at, 0.66, (0, 0, 0), "over"), (t + 0.75, at, 0.66, (0, 0, 6), "io"), (t + 1.05, at, 0.10, (0, 0, 60), "in"), fade=[(t, 0), (t + 0.08, 1), (t + 0.9, 1), (t + 1.05, 0)])
    pw.shock(c, t, (0, FLOOR, 0), ICE, 1.4)
    snow(c, t + 0.05, (0, 0.9, -0.1), 0.6, 1.2, 1, 0.35)


LOOK = dict(colours=(ICE, SNOW), floor=FLOOR, dust=DUST, sign=sign, tall=1.15, pose=dict(chest=(-6, -4, 0), head=(-4, 6, 6), arm_r=(66, 40, 150, 6), arm_l=(66, 40, 150, 6), hand_r=(36, 0, 0), hand_l=(36, 0, 0)))


def clips():
    return [idle(), entrance(), chase(), tumble(), box(), combo(), moon_paw(), wool(), nine(), hit(), common.down(), victory()]
