"""Sakamanga, "the cat" (generation 14): a small blue elf in a cat's onesie, and the moon is her toy box. A crescent brings her, a great paw falls for her, her pom-poms are balls of wool, nine snow cats
hunt with her. Places in GLB units, read on `cast/gen14_wear.py` (x/1000, z/1000 + 0.046, -y/1000)."""
import numpy as np

from .. import cats, feline, fx, skeleton
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from . import common
from ..prowl import Prowl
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
SEW = dict(top_cloth={})                                                                # sleeves that hang against the side: unpicked (`seams`)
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
    """A ball of wool bounces in and rolls out along its own thread. She gallops after it on her four paws, brakes, flattens herself, wiggles, pounces; it squirts out from under her, a paw brings it back, she has it."""
    c = Clip("entrance_2", ("Entrance: the runaway ball", "Entrée : la pelote échappée"), "entrance", 5.8)
    P = Prowl(SKELETON)
    step = lambda x: 0.050 * float(np.clip((abs(x) - 0.40) / 0.16, 0, 1))                 # off the plinth the floor is lower
    r = 0.125
    run = lambda t: -3.0 + 2.36 * (t - 0.28) / 0.97
    c.keys = [(0, dict(slide=(-3.0, 0), turn=90, grow=-1), "io"), (0.26, dict(grow=-1), "hold")]
    c.key(0.28, "lin", grow=0)
    P.gallop(c, 0.28, 1.25, run, 0.86, step, first=0.55)
    P.act(c, [
        (1.29, "io", dict(x=-0.55, at=(0, -0.085, -0.13), pitch=74, bend=14, face=-4)),
        (1.44, "out", dict(x=-0.485, at=(0, -0.105, -0.12), pitch=80, bend=8, squash=-0.04)),               # she brakes: the weight behind, the fore paws ahead
        (1.62, "io", dict(at=(0, -0.105, -0.13), pitch=80, bend=0, face=6, squash=0)),
        (2.00, "io", dict(x=-0.43, at=(0, -0.122, -0.12), pitch=88, bend=-8, face=2)),                      # she creeps, flat, her eyes on it
        *[(2.10 + d, "io", dict(at=(0.012 * s, -0.112, -0.12), pitch=95, yaw=7 * s, roll=9 * s, face=0)) for d, s in ((0.0, 1), (0.10, -1), (0.19, 1), (0.27, -1), (0.34, 1), (0.40, -1))],   # the wiggle: both hind paws try the floor
        (2.58, "io", dict(at=(0, -0.130, -0.15), pitch=90, yaw=0, roll=0, squash=-0.04)),
        (2.72, "out", dict(x=-0.36, at=(0, 0.09, 0.00), pitch=52, bend=-14, face=6, squash=0.05)),
        (2.86, "lin", dict(x=-0.24, at=(0, 0.16, 0.03), pitch=78, bend=4, face=18, squash=0.02)),
        (3.00, "in", dict(x=-0.16, at=(0, 0.00, 0.02), pitch=98, bend=14, face=20, squash=0)),
        (3.05, "snap", dict(x=-0.15, at=(0, -0.10, -0.07), pitch=90, bend=8, squash=-0.09)),
        (3.24, "out", dict(at=(0, -0.085, -0.09), pitch=80, face=0, squash=0, look=0)),
        (3.40, "io", dict(x=-0.08, at=(0, -0.095, -0.05), pitch=84, face=6, roll=-4)),
        (3.52, "snap", dict(x=-0.05, at=(0, -0.100, -0.03), face=10, look=8, tilt=8)),
        (3.72, "io", dict(at=(0, -0.090, -0.07), pitch=74, face=12, look=-6, tilt=-8, roll=3)),
        (3.90, "io", dict(x=-0.02, at=(0, -0.095, -0.09), pitch=58, bend=4, face=16, look=0, tilt=0, roll=0))],
        dict(right=[(1.25, -0.40), (1.31, -0.24, 0.02), (1.36, -0.24), (1.64, -0.24), (1.76, -0.12), (2.58, -0.12), (2.72, 0.10, 0.34, 10), (2.88, 0.22, 0.30, -30), (3.00, 0.15), (3.26, 0.15), (3.42, 0.40, 0.17, -10), (3.52, 0.40, 0.03, -80), (3.62, 0.25, 0.02, -90), (3.78, 0.20), (3.90, 0.20, 0.10, -20)],
             left=[(1.25, -0.34), (1.33, -0.20, 0.02), (1.38, -0.20), (1.78, -0.20), (1.92, -0.09), (2.58, -0.09), (2.72, 0.13, 0.30, 10), (2.88, 0.24, 0.26, -30), (3.00, 0.17), (3.66, 0.17), (3.76, 0.24, 0.10, -10), (3.90, 0.22, 0.12, -20)],
             foot_r=[(1.25, -0.64), (1.34, -0.44, 0.01), (1.38, -0.44), (1.70, -0.44), (1.84, -0.40), (2.10, -0.40), (2.60, -0.40, 0, 6), (2.70, -0.44, 0.02, 48), (2.86, -0.40, 0.15, 74), (3.02, -0.17, 0.02, 6), (3.06, -0.17), (3.28, -0.17), (3.40, -0.05), (3.90, -0.05)],
             foot_l=[(1.25, -0.60), (1.36, -0.40, 0.01), (1.40, -0.40), (1.86, -0.40), (1.99, -0.36), (2.10, -0.36), (2.60, -0.36, 0, 6), (2.71, -0.42, 0.02, 48), (2.87, -0.36, 0.13, 74), (3.03, -0.13, 0.02, 6), (3.07, -0.13), (3.42, -0.13), (3.54, -0.01), (3.90, -0.01)]), low=step)
    # the ball: thrown, it bounces lower and lower, then only rolls; it turns by what it has rolled
    hug = (0, 0.560, 0.205)
    x0, x1 = -2.75, 0.165
    into = lambda t: x0 + (x1 - x0) * (1 - (1 - np.clip(t / 1.75, 0, 1)) ** 1.9)
    hops = [(0.0, 0.20, 0.30), (0.20, 0.50, 0.17), (0.50, 0.70, 0.075), (0.70, 0.82, 0.025), (1.10, 1.24, 0.035)]        # the last one: it climbs on the plinth
    rows, gone, last = [], 0.0, None
    for t in np.arange(0, 3.90, 1 / 30):
        x, h = into(t), sum(4 * k * (t - a) * (b - t) / (b - a) ** 2 for a, b, k in hops if a < t < b)
        if t > 3.02:                                                                    # out from under her paws, and back
            u = t - 3.02
            x = x1 + 0.27 * (1 - np.exp(-u / 0.10)) if t < 3.54 else np.interp(t, [3.54, 3.72, 3.90], [x1 + 0.268, 0.22, 0.19])
            h = 0.10 * np.sin(np.pi * u / 0.20) if u < 0.20 else 0.025 * np.sin(np.pi * (u - 0.20) / 0.11) if u < 0.31 else 0.0
        gone += 0 if last is None else x - last
        last = x
        rows.append((float(t), (float(x), FLOOR - step(x) + r + h, 0.0), r, (0, 0, float(-np.degrees(gone / r))), "lin"))
    end = rows[-1][3][2]
    lift = lambda t, p, a, e="io": (t, p, r, (0, 0, end + a), e)
    c.fx(cats.yarn(BLUE, MILK, 1, False), *rows, lift(4.02, (0.17, 0.42, 0.07), 10), lift(4.24, hug, 20), lift(4.84, hug, 20), lift(4.92, (0, 0.50, 0.22), 10), lift(5.14, (0, 1.42, 0.24), 200, "out"), (5.18, (0, 1.42, 0.24), 1.25 * r, (0, 0, end + 230)), fade=[(0, 1), (5.17, 1), (5.18, 0)])
    n = 60
    X = np.linspace(x0, x1, n)
    way = np.c_[X, [FLOOR - step(x) + 0.010 for x in X], 0.035 * np.sin(5.1 * X) + 0.020 * np.sin(12.7 * X + 1)]
    c.fx(fx.tube(way, [0.0085] * n, [fx.fade(fx.mix(BLUE, MILK, 0.45), 1)] * n, 6, (0, 0, 0.2, 1)), (0, (0, 0, 0), 1), (4.6, (0, 0, 0), 1), draw=[(float(t), -0.1, float((into(t) - x0) / (x1 - x0))) for t in np.linspace(0, 1.75, 24)] + [(4.6, -0.1, 1.0)], fade=[(0, 1), (3.9, 1), (4.6, 0)])
    c.key(4.20, "io", **dict(HOME, turn=0, slide=(0, 0), at=(0, -0.02, 0), chest=(4, 0, 0), head=(14, 0, 10), arm_r=(50, 24, 96, -48), arm_l=(50, 24, 96, -48)))          # hers: she holds it against her, her cheek on it
    c.key(4.42, "io", head=(16, 0, -8), hips=(0, 0, 3)).key(4.66, "io", head=(12, 0, 8), hips=(0, 0, -3))
    c.key(4.88, "io", at=(0, -0.06, 0), hips=(6, 0, 0), chest=(8, 0, 0), head=(4, 0, 0), arm_r=(44, 20, 80, -30), arm_l=(44, 20, 80, -30), squash=-0.05).key(5.00, "snap", at=(0, 0.01, 0), hips=(-2, 0, 0), chest=(-8, 0, 0), head=(-22, 0, 0), arm_r=(140, 40, 160, 10), arm_l=(140, 40, 160, 10), squash=0.04)
    c.key(5.30, "io", squash=0, head=(-10, 0, 6)).key(5.62, "io", **HOME).key(5.8)
    pw.impact(c, 5.16, (0, 1.42, 0.24), SNOW, 0.42, 0.0, 26, 3)
    snow(c, 5.16, (0, 1.42, 0.24), 0.7, 0.62, 2, 0.30)
    for k in range(5):                                                                  # what the hind paws throw up
        t = 0.42 + 0.17 * k
        pw.dust(c, t, (run(t) - 0.15, FLOOR - step(run(t)), 0), DUST, 0.22, 0.5, k, 5, 0.25)
    pw.dust(c, 1.32, (-0.20, FLOOR, 0), DUST, 0.45, 0.8, 5, 8, 0.35)
    pw.shock(c, 3.03, (0.08, FLOOR, 0), ICE, 1.0)
    snow(c, 3.03, (0.08, 0.10, 0), 0.55, 1.2, 5, 0.05)
    lamp(c, ICE, 0.2, 5.2, (0, 0.9, 0.8), 0.4)
    c.view((0, 1.9), (0.9, 1.75), (2.0, 1.25), (3.2, 1.2), (4.2, 1))                     # far enough to see her run
    c.look(brows=[(1.4, 0), (1.7, -0.5), (2.6, -0.6), (3.05, 0.9), (3.5, 0.3), (3.9, 0)], lids=[(4.20, 0), (4.34, 0.95), (4.70, 0.95), (4.84, 0)], mouth=[(4.94, 0), (5.02, 0.7), (5.3, 0)])
    c.dark((0, 0.45), (3.0, 0.4), (4.6, 0))
    return c.hit(1.34, 0.15, "land").hit(3.03, 0.45, "land").hit(3.52, 0.12, "tick").hit(5.16, 0.2, "flare")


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
    paw = feline.paw("great")
    top = (0, 2.5, z - 0.25)
    c.fx(paw, (0.55, top, 0.30, (-50, 0, 0)), (0.95, (0, 1.50, z - 0.15), 0.58, (-54, 0, 0), "io"), (1.22, (0, 1.62, z - 0.18), 0.62, (-60, 0, 0), "io"), (1.40, (0, FLOOR, z), 0.72, (0, 0, 0), "in"), (1.46, (0, FLOOR - 0.01, z), (0.80, 0.60, 0.80)), (1.70, (0, FLOOR, z), 0.72, (0, 0, 0), "io"), (2.30, (0, FLOOR, z), 0.72), (2.75, (0, 1.5, z - 0.1), 0.6, (-30, 0, 0), "in"),
         fade=[(0.55, 0), (0.62, 1), (2.60, 1), (2.75, 0)])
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


def hunter(c, t, k, z):
    """One of the nine, from t: out of the moon, on the floor fore paws first, two strides, a pounce on the rival with a claw, a kick off, and away. Returns when it strikes."""
    s, late = (1, -1, 0)[k % 3], k // 3
    w = s or (1 if late % 2 else -1)
    size = 0.50 + 0.03 * ((k * 5) % 3)
    floor = lambda x, d: np.array([x, FLOOR - 0.050 * (np.hypot(x, d) > 0.45), d])
    a = np.array([0.26 * s, 1.18 + 0.10 * (k % 2), -1.12])
    b = floor((0.92 + 0.10 * late) * w, -0.10) if s else floor(0.50 * w, 0.30)
    e = floor((0.66 + 0.05 * late) * w, z - 0.62) if s else floor(0.36 * w, z - 0.66)
    at = np.array([0.13 * w, 0.26 + 0.07 * (k % 3), z - 0.24])
    off = floor(-0.62 * w, z + 0.40)
    away = floor((-1.35 - 0.1 * late) * w, z + 1.25)
    yaw = lambda p, q: float(np.degrees(np.arctan2(q[0] - p[0], q[2] - p[2])))
    y0, y1, y2, y3 = yaw(a, b), yaw(b, e), yaw(e, at), yaw(off, away)
    y3 = y2 + (y3 - y2 + 180) % 360 - 180
    n = feline.Cat(t, t + 1.72, 0.5)
    down, jump, blow, land = t + 0.38, t + 0.72, t + 0.96, t + 1.22
    n.hop(t, down, a, b, 0.34 if s else 0.62, y0, size).at(t, a, y0, 0.10)
    n.run(down, jump, [b, (b + e) / 2 + [0.05 * w, 0, 0], e], size, 1.7)
    n.hop(jump, blow, e, at, 0.16, y2, size).at(blow + 0.05, at + [0, 0.02, 0.01], y2, size, "out", -14)
    n.hop(blow + 0.06, land, at + [0, 0.02, 0.01], off, 0.20, y3, size)
    n.run(land, t + 1.72, [off, (off + away) / 2 + [-0.06 * w, 0, 0], away], size, 1.8)
    n.places = [p for p in n.places if not (p[0] == t and p[1][-1] == size)]                # it comes out of the moon small
    n.pose(t, **feline.GATHER).pose(t + 0.12, "out", **feline.FLY).pose(t + 0.30, **feline.REACH).pose(down + 0.05, "out", **feline.CROUCH).pose(jump - 0.06, **feline.CROUCH)
    n.pose(jump + 0.03, "out", **feline.PUSH).pose(jump + 0.12, "io", **feline.FLY).pose(blow - 0.05, "io", **dict(feline.STRIKE, fl=(0.04, 0.60, 0.10, -90), fr=(-0.04, 0.30, 0.20, -40)))
    n.pose(blow + 0.02, "snap", **dict(feline.STRIKE, fl=(-0.10, 0.22, 0.30, 10), fr=(-0.04, 0.40, 0.18, -60), hl=(0.02, 0.10, 0.26, 0), hr=(-0.02, 0.08, 0.24, 0))).pose(blow + 0.13, "out", **feline.PUSH).pose(land - 0.06, **feline.REACH).pose(land + 0.05, "out", **feline.CROUCH)
    n.go(c, feline.skin("night" if k % 2 else "snow"), fade=[(t, 0), (t + 0.06, 1), (t + 1.50, 1), (t + 1.70, 0)])
    c.fx(fx.star(SNOW, 9, k % 3), (t, tuple(a), 0.05), (t + 0.06, tuple(a), 0.40), (t + 0.25, tuple(a), 0.2), fade=[(t, 1), (t + 0.1, 0.7), (t + 0.25, 0)])
    snow(c, down, tuple(b + [0, 0.03, 0]), 0.22, 0.6, k % 3, 0.0)
    scratch(c, blow, tuple(at + [0, 0.22, 0.20]), 0.44, 42 * w, MILK if k % 2 else ICE)
    pw.impact(c, blow, tuple(at + [0, 0.20, 0.12]), ICE, 0.20, 0.0, 14, k % 4)
    snow(c, t + 1.55, tuple(away + [0.1 * w, 0.12, -0.12]), 0.30, 0.8, k % 3, 0.04)
    c.hit(round(blow, 3), 0.26 + 0.02 * k)
    return blow


def nine():
    """The full moon rises behind her. Nine cats leap out of it and hunt as cats do: down, two strides, a claw, away. Then the tenth drops out of the moon, as tall as a house, sits down behind her, breathes in and roars winter."""
    c = Clip("ultimate", ("Night of nine cats", "La nuit des neuf chats"), "ultimate", 9.2, startup=1.96, active=[(1.96, 7.35)])
    z = 1.40
    c.foe(0, z)
    c.key(0.40, "io", at=(0, -0.02, 0), chest=(8, 0, 0), head=(20, 0, 0), arm_r=(60, 30, 140, 0), arm_l=(60, 30, 140, 0)).key(0.68, "io")
    c.key(0.82, "snap", chest=(-10, 0, 0), head=(-18, 0, 0), arm_r=(160, 60, 170, 40), arm_l=(160, 60, 170, 40), at=(0, 0.02, 0), squash=0.05).key(1.15, "io", squash=0)
    c.fx(cats.full_moon(MILK, BLUE), (0.12, (0, -0.60, -1.25), 0.72), (0.98, (0, 1.30, -1.25), 0.78, (0, 0, 0), "io"), (3.30, (0, 1.36, -1.25), 0.80, (0, 0, 4), "lin"), (4.05, (0, 2.70, -4.6), 1.80, (0, 0, 6), "io"), (7.0, (0, 2.80, -4.6), 1.85, (0, 0, 9), "lin"), (7.7, (0, 4.2, -4.6), 1.6, (0, 0, 10), "in"),
         fade=[(0.12, 0), (0.45, 1), (7.2, 1), (7.7, 0)])
    c.light(SNOW, (0.3, (0, 1.5, -0.7), 0), (0.95, (0, 1.6, -0.6), 0.8), (6.9, (0, 1.6, -0.6), 0.8), (7.5, (0, 1.6, -0.6), 0))
    for k in range(9):
        blow = hunter(c, 1.00 + 0.225 * k, k, z)
        w = 1 if k % 2 else -1                                                          # she sends each of them
        c.key(blow - 0.40, "io", chest=(4, 10 * w, 0), arm_r=(110 + 40 * w, 30, 120 + 30 * w, 0), arm_l=(110 - 40 * w, 30, 120 - 30 * w, 0), head=(-6, -8 * w, 0), at=(0, -0.03, 0.01))
    # the tenth
    big, g = 2.95, np.array([0, FLOOR - 0.05, -2.05])
    n = feline.Cat(3.92, 7.62, 0.5)
    for q in np.linspace(0, 1, 9):                                                      # out of the moon, larger as it comes
        n.at(3.92 + 0.66 * q, (0, 2.45 + (g[1] - 2.45) * q + 2.0 * q * (1 - q), -2.95 + (g[2] + 2.95) * q), 0, 0.30 + (big - 0.30) * q ** 0.8, "lin", -8 + 26 * q * (1 - q))
    n.pose(3.92, **feline.GATHER).pose(4.12, "out", **feline.FLY).pose(4.44, "io", **feline.REACH).pose(4.66, "out", **dict(feline.CROUCH, brow=(0.6,))).pose(4.86, "io", **dict(feline.STAND, head=(2, 0, 0), brow=(0.5,)))
    sit = dict(feline.SIT, brow=(0.5,), tail=(-20, 14, 22))
    n.pose(5.22, "io", **sit).pose(5.30, "io", **dict(sit, lids=(1.0,))).pose(5.40, "io", **sit)
    n.pose(5.68, "io", **dict(sit, hip=(0, -0.290, -0.03), pitch=(-60,), bend=(2,), head=(-24, 0, 0), ears=(0.7,), lids=(0.45,), jaw=(0.12,), tail=(-26, 22, -20)))         # it breathes in
    cry = dict(sit, hip=(0, -0.285, 0.05), pitch=(-42,), bend=(20,), head=(14, 0, 0), ears=(1.0,), lids=(0.12,), jaw=(1.0,), brow=(1.0,), tail=(10, 14, 24))
    n.pose(5.80, "snap", **cry)
    for k in range(7):                                                                  # a roar is not still
        n.pose(5.92 + 0.13 * k, "io", **dict(cry, head=(14 + 2.5 * (-1) ** k, 3 * (-1) ** k, 2 * (-1) ** (k // 2)), jaw=(1.0 - 0.10 * (k % 2),)))
    n.pose(7.05, "io", **dict(sit, jaw=(0.0,))).pose(7.62, "io", **dict(sit, head=(8, 0, 6), lids=(0.8,), brow=(0.0,)))
    n.go(c, feline.skin("great"), fade=[(3.92, 0), (4.00, 1), (7.20, 1), (7.62, 0)])
    pw.shock(c, 4.58, (0, FLOOR, g[2] + 0.3), ICE, 2.2, 0.7)
    pw.dust(c, 4.58, (0, FLOOR, g[2] + 0.5), DUST, 1.9, 0.9, 4, 12, 0.4)
    snow(c, 4.58, (0, 0.10, g[2] + 0.8), 2.2, 1.6, 4, 0.0)
    snow(c, 7.22, (0, 1.2, g[2] + 0.6), 2.0, 1.6, 6, 0.4)
    d = 0.98
    c.key(4.40, "io", chest=(0, 0, 0), arm_r=(60, 60, 120, 20), arm_l=(60, 60, 120, 20), head=(-4, 0, 0)).key(4.62, "snap", at=(0, -0.05, 0), squash=-0.06, head=(10, 0, 0)).key(5.05, "io", **dict(FOURS, squash=0)).key(5.62, "io", **dict(FOURS, at=(0, -0.090, -0.09), hips=(64, 0, 0), head=(-44, 0, 0)))
    c.key(5.80, "snap", **dict(FOURS, at=(0, -0.090, 0.03), hips=(52, 0, 0), head=(-66, 0, 0))).key(6.82, "io", at=(0, -0.090, 0.02))
    mouth = n.where(6.2, "jaw", (0, -0.02, 0.10))
    way = np.array([0, 0.45, z]) - mouth
    L = float(np.linalg.norm(way))
    low = float(np.degrees(np.arctan2(-way[1], np.hypot(way[0], way[2]))))
    for k, (col, w) in enumerate(((ICE, 1.0), (SNOW, 0.62))):
        c.fx(fx.cone(col, 0.44 * w, 1.0), (5.78, tuple(mouth), (0.2, 0.2, 0.1), (low, 0, 0)), (5.98, tuple(mouth), (1.2, 1.2, 1.10 * L), (low, 0, 0)), (6.80, tuple(mouth), (1.35, 1.35, 1.12 * L), (low, 0, 200), "lin"), (7.0, tuple(mouth), (1.4, 1.4, 1.15 * L), (low, 0, 240), "lin"), fade=[(5.78, 0), (5.9, 0.85), (6.75, 0.75), (7.0, 0)])
    for k in range(6):
        t = 5.84 + 0.17 * k
        a, b = mouth + 0.12 * way, mouth + 1.05 * way
        c.fx(cats.flakes(SNOW, 20, k % 3), (t, tuple(a), 0.12), (t + 0.42, tuple(b), 0.62, (0, 140, 0), "lin"), (t + 0.75, tuple(b + [0, -0.1, 0.35]), 0.9, (0, 200, 0)), fade=[(t, 0), (t + 0.08, 1), (t + 0.45, 0.9), (t + 0.75, 0)])
    ground = (0, FLOOR, z)
    c.fx(cats.ice(ICE, SNOW, 13, 5), (4.95 + d, ground, (0.6, 0.02, 0.6)), (5.55 + d, ground, (1.0, 0.95, 1.0), (0, 0, 0), "out"), (6.35 + d, ground, (1.05, 1.0, 1.05)), (6.42 + d, ground, (1.25, 0.9, 1.25)), (6.7 + d, ground, (1.7, 0.1, 1.7), None, "in"), fade=[(4.95 + d, 1), (6.38 + d, 1), (6.7 + d, 0)])
    pw.split(c, 4.98 + d, ground, ICE, 1.1, 6.9 + d, 7, 13, 0.3)
    c.light(ICE, (5.73, (0, 0.9, z - 0.4), 0), (5.98, (0, 0.9, z - 0.4), 0.9), (6.78, (0, 0.9, z - 0.4), 0.8), (7.08, (0, 0.9, z - 0.4), 0.2), (7.28, (0, 0.9, z - 0.4), 0))
    pw.impact(c, 7.36, (0, 0.50, z), SNOW, 0.8, 1.1, 60, 9)
    pw.shock(c, 7.36, ground, ICE, 2.2, 0.8)
    snow(c, 7.36, (0, 0.40, z), 1.2, 1.5, 8, 0.3)
    pw.freeze(c, 0.82, (0, 0.98, -0.50), ICE, 0.7)
    c.key(7.13, "io", at=(0, -0.10, 0)).key(7.36, "snap", squash=-0.03).key(7.95, "io", **dict(HOME, head=(-4, 0, 6), **CATCH)).key(8.65, "io", **HOME).key(9.2)
    c.look(mouth=[(0.72, 0), (0.82, 0.5), (1.2, 0), (5.66, 0), (5.80, 1.0), (6.75, 1.0), (6.95, 0)], brows=[(0.3, 0), (0.82, -0.6), (4.5, -0.3), (5.7, -1.0), (6.8, -1.0), (7.2, 0)])
    c.view((0.5, 1), (1.1, 1.8), (7.3, 1.85), (8.2, 1))
    c.dark((0.1, 0), (0.7, 0.80), (4.6, 0.72), (7.3, 0.65), (8.2, 0))
    return c.hit(0.82, 0.3, "freeze").hit(4.58, 0.7, "land").hit(5.80, 0.8, "flare").hit(6.3, 0.5).hit(7.36, 1.0)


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
