"""Vavahady, "the doorway" (generation 13): he goes from place to place through doors he draws in the air with ten bronze rings. An original character: no gesture of a known hero.
Each ring is a joint of its own: worn on the forearms, let go with `free_ring_*`. Places in GLB units."""
import numpy as np

from .. import fx
from .. import powers as pw
from ..clip import Clip
from ..doors import blink, door, hoop, rim
from ..fx import lin
from ..hands import Hand
from . import common, scout
from .scout import FIST, FLOOR, OPEN, SOFT, lamp, stage

GOLD, VIOLET, PALE, EMBER, DEEP, DUST = lin(255, 188, 84), lin(158, 92, 255), lin(255, 240, 214), lin(255, 128, 48), lin(20, 8, 38), lin(190, 170, 150)
RINGS = [s + str(i) for i in range(5) for s in "rl"]                                    # from the elbows down, right and left in turn


def worn(n):
    """Where a ring sits on its forearm and where its axle points (as `gen13_wear.ring_at`)."""
    k = -1 if n[0] == "r" else 1
    a, b = np.array([k * 184, -7, 453], float), np.array([k * 203, -13, 393], float)
    return stage(a + (b - a) * (0.10 + 0.19 * int(n[1])) / 0.86), stage(b), k


SKELETON = dict(scout.SKELETON, stance={}, extra=[("ring_" + n, "fore_" + n[0], *worn(n)[:2]) for n in RINGS])
HANDS = dict(l=Hand((0.204, 0.442, 0.013), scout.TURN[1], 0.00114, 1), r=Hand((-0.204, 0.442, 0.013), scout.TURN[-1], 0.00114, -1))
PARTS = [("gloves_ring_" + n, "=ring_" + n) for n in RINGS] + [
    ("hand_r", "~hand_r"), ("hand_l", "~hand_l"), ("plinth", "=root"), ("head", "~neck"), ("shoes_*_r", "=foot_r"), ("shoes_*_l", "=foot_l"), ("bottom_skirt", "~arms skirt"), ("bottom_*", "~legs"),
    ("top_cloth", "~arms skirt"), ("top_trim", "on top_cloth"), ("top_pocket_*", "on top_cloth"), ("top_under", "~arms skirt"), ("top_arm_*", "~arms"), ("top_puff_*", "~arms"), ("top_collar", "=chest"), ("top_neck", "=chest"), ("top_piping", "on top_under"), ("top_belt", "on top_under"),
    ("top_tail_*", "on top_under"), ("top_knot", "with top_under"), ("top_chain_*", "=chest"), ("top_key", "=chest"), ("top_gem", "=chest"), ("top_*", "with top_cloth"), ("*", "=head")]
SPRINGS = []
FACE = dict(mouth=(0.0, 0.786, 0.075))
KEY = ("chest", stage((0, -112, 526)))
PALM = {s: ("hand_" + s, (k * 0.232, 0.385, 0.045)) for s, k in (("r", -1), ("l", 1))}
HOME = dict(common.STRAIGHT, fingers_l="rest", fingers_r="rest")
BACK = {"free_ring_" + n: "rest" for n in RINGS}
COPPER = fx.mix(GOLD, EMBER, 0.35)
HALF = 180 / np.pi
LEAN = np.degrees(np.arctan2(0.019, 0.060))                                             # a worn ring is not quite level: its forearm leans out


# --- the rings in the air ---------------------------------------------------------------------------------------------------------------------------------------------
# a free ring: (1, x, y, z, pitch, yaw, roll). roll r lays its axle at r degrees from upright, in the plane that looks to the front turned by yaw.


def ringed(at, spin=0.0, radius=0.5, yaw=0.0, some=RINGS, out=1.0):
    """The ten on a circle, strung on it like beads: the edge of a door. yaw: where the door looks."""
    p = {}
    c, s = np.cos(yaw / HALF), np.sin(yaw / HALF)
    for i, n in enumerate(some):
        a = 90 - spin - 360 * i / len(some)
        x, y = radius * np.cos(a / HALF), radius * np.sin(a / HALF)
        lean = LEAN * (1 if n[0] == "l" else -1)
        p["free_ring_" + n] = (out, at[0] + x * c, at[1] + y, at[2] - x * s, 0, yaw, spin + 360 * i / len(some) + 90 + lean)
    return p


def round_him(at, spin, radius, some=RINGS, high=0.0):
    """The same, lying: they turn round somebody."""
    p = {}
    for i, n in enumerate(some):
        a = spin + 360 * i / len(some)
        p["free_ring_" + n] = (1, at[0] + radius * np.sin(a / HALF), at[1] + high * (i % 2), at[2] + radius * np.cos(a / HALF), 0, a, 90)
    return p


def row(a, b, some, roll=0.0):
    """In a line from a to b, each showing its hole along it."""
    a, b = np.array(a, float), np.array(b, float)
    yaw = np.degrees(np.arctan2((b - a)[0], (b - a)[2]))
    return {"free_ring_" + n: (1, *(a + (b - a) * i / max(len(some) - 1, 1)), 90, yaw, roll) for i, n in enumerate(some)}


def turning(c, t0, t1, make, a, b, step=0.10, ease="lin", **pose):
    """Keys for rings that go round from angle a to b."""
    n = max(1, int(round((t1 - t0) / step)))
    for k in range(1, n + 1):
        c.key(t0 + (t1 - t0) * k / n, ease, **make(a + (b - a) * k / n), **(pose if k == n else {}))
    return c


def glow(c, t0, t1, some=RINGS, colour=GOLD, size=0.055, power=0.9):
    for n in some:
        c.fx(fx.orb(colour, False), (t0, (0, 0, 0), 0.4 * size), (t0 + 0.15, (0, 0, 0), size), (t1 - 0.15, (0, 0, 0), size), (t1, (0, 0, 0), 0.4 * size), follow=("ring_" + n, worn(n)[0]), fade=[(t0, 0), (t0 + 0.15, 0.6 * power), (t1 - 0.15, 0.6 * power), (t1, 0)])


def wakes(c, t0, t1, some=RINGS, late=0.18, keep=0.24, power=0.9):
    for i, n in enumerate(some):
        p = worn(n)[0]
        c.wake((GOLD, VIOLET)[i % 2], t0, t1, "ring_" + n, p, p, late, keep, power, band=0.022)


def clasp(c, t):
    """They are back on his arms: two small rings of light, one sound."""
    for s in "rl":
        n = s + "2"
        pw.impact(c, t, (0, 0, 0), GOLD, 0.17, 0.0, 12, 3, ("ring_" + n, worn(n)[0]))
    c.light(GOLD, (t - 0.02, (0, 0.55, 0.5), 0), (t + 0.03, (0, 0.55, 0.5), 0.45), (t + 0.4, (0, 0.55, 0.5), 0))
    return c.hit(t, 0.25, "tick")


# --- clips ------------------------------------------------------------------------------------------------------------------------------------------------------------


def idle():
    """He is tired of waiting; a ring gets bored, too."""
    c = common.idle(("Guard: ten rings asleep", "Garde : les dix anneaux dorment"))
    c.fx(fx.orb(VIOLET, False), (0, (0, 0, 0.02), 0.045), (2.4, (0, 0, 0.02), 0.065, None, "io"), (4.8, (0, 0, 0.02), 0.045, None, "io"), follow=KEY, fade=[(0, 0.5), (2.4, 0.9), (4.8, 0.5)])
    for s, at in (("r", 1.0), ("l", 3.2)):
        n = s + "4"
        c.fx(fx.sparks(GOLD, 14, 3), (at, (0, 0, 0), 0.02), (at + 0.25, (0, 0, 0), 0.10), (at + 0.7, (0, -0.05, 0), 0.13, None, "lin"), follow=("ring_" + n, worn(n)[0]), fade=[(at, 0), (at + 0.05, 0.9), (at + 0.3, 0.8), (at + 0.7, 0)])
    return c


def entrance():
    """Ten hoops of light come out of the dark one by one and string themselves into a door. He steps out of it, his collar up, and calls them back to his arms."""
    c = Clip("entrance", ("Entrance: the door of ten rings", "Entrée : la porte aux dix anneaux"), "entrance", 5.2)
    at, r = (0, FLOOR + 0.66, -0.42), 0.66
    out = 1.95
    c.keys = [(0, dict(grow=-1, slide=(0, -0.52), head=(20, 0, 0), chest=(6, 0, 0), **ringed(at, 40, r)), "io")]
    for i in range(10):
        a = (90 - 36 * i) / HALF
        t = 0.10 + 0.11 * i
        end = (at[0] + r * np.cos(a), at[1] + r * np.sin(a), at[2])
        far = (3.2 * end[0], 0.7 + 2.6 * (end[1] - 0.7), at[2] + (0.9 if i % 2 else -0.9))
        spin = lambda x: (0, 0, 36 * i + 90 + x)
        c.fx(hoop(GOLD), (t, far, 0.04, spin(-300)), (t + 0.42, end, 0.037, spin(0), "out"), (1.40, end, 0.037, spin(0)), (out, end, 0.034, spin(0)), fade=[(t, 0), (t + 0.08, 1), (out - 0.05, 1), (out, 0)])
        way = np.subtract(end, far)
        yaw = np.degrees(np.arctan2(way[0], way[2])) - 90
        c.fx(fx.star(GOLD, 7, i % 3), (t + 0.40, end, 0.03), (t + 0.45, end, 0.12), (t + 0.62, end, 0.08), fade=[(t + 0.40, 0), (t + 0.45, 0.8), (t + 0.62, 0)])
        if i % 3 == 0:
            c.fx(fx.streak(GOLD), (t, far, (0.1, 4, 4), (0, yaw, 0)), (t + 0.25, tuple(np.add(far, 0.7 * way)), (0.6, 5, 5), (0, yaw, 0), "lin"), (t + 0.45, end, (0.05, 2, 2), (0, yaw, 0)), fade=[(t, 0), (t + 0.1, 0.6), (t + 0.45, 0)])
        c.hit(t + 0.40, 0.12, "tick")
    door(c, 1.42, 3.55, at, r, VIOLET, DEEP, spin=260, quick=0.24, edge=GOLD, light=0.75)
    pw.shock(c, 1.50, at, GOLD, 1.7, 0.6, (90, 0, 0))
    c.key(out - 0.02, "hold").key(out + 0.10, "out", grow=0)
    turning(c, out + 0.10, 3.15, lambda a: ringed(at, a, r), 40 + 4, 200, 0.12)
    walk = [(2.35, dict(slide=(0, -0.36), foot_r=(0, 0, 0.08, 0), foot_l=(0, 0, -0.08, 0), hips=(0, 5, 0), chest=(5, -9, 0), arm_r=(18, 170, 24, 40), arm_l=(20, 10, 36, 10))),
            (2.62, dict(slide=(0, -0.18), foot_r=(0, 0, -0.08, 0), foot_l=(0, 0, 0.08, 0), hips=(0, -5, 0), chest=(5, 9, 0), arm_l=(18, 170, 24, 40), arm_r=(20, 10, 36, 10))),
            (2.90, dict(slide=(0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), hips=(0, 0, 0), chest=(4, 0, 0), arm_l="rest", arm_r="rest", head=(16, 0, 0)))]
    for t, p in walk:
        c.key(t - 0.14, "lin", at=(0, 0.018, 0), slide=(0, p["slide"][1] - 0.09)).key(t, "lin", at=(0, -0.010, 0), **p)
    c.key(3.15, "io", at=(0, 0, 0)).key(3.30, "io", head=(-4, 0, 0), chest=(-6, 0, 0), arm_r=(70, 70, 96, 54), arm_l=(70, 70, 96, 54), fingers_r=OPEN, fingers_l=OPEN, **ringed(at, 214, r))
    c.key(3.62, "in", **BACK).key(3.68, "snap", squash=-0.03, arm_r=(58, 70, 92, 40), arm_l=(58, 70, 92, 40), fingers_r=0.8, fingers_l=0.8).key(4.2, "io", squash=0, head=(-3, 6, 3)).key(4.8, "io", **HOME).key(5.2)
    wakes(c, 3.28, 3.62)
    glow(c, 2.1, 3.9)
    clasp(c, 3.62)
    pw.dust(c, 2.0, (0, FLOOR, -0.30), DUST, 0.9, 1.2, 4, 11, 0.35)
    c.dark((0, 0.85), (1.5, 0.8), (3.0, 0.55), (4.4, 0))
    return c.hit(1.44, 0.4, "flare").hit(out + 0.05, 0.2)


def three_doors():
    """Here, there, no: here."""
    c = Clip("entrance_2", ("Entrance: three doors", "Entrée : trois portes"), "entrance", 4.2)
    c.keys = [(0, dict(grow=-1, slide=(-0.85, -0.35), turn=60, head=(8, 0, 0)), "io")]
    door(c, 0.10, 0.62, (-0.85, FLOOR + 0.60, -0.35), (0.32, 0.60, 0.32), VIOLET, DEEP, (0, 60, 0), 0, 0.14, 1, light=0.6)
    c.key(0.30, "hold").key(0.38, "out", grow=0).key(0.62, "io", hips=(4, 0, 0), chest=(4, 20, 0), head=(4, 40, 0), foot_l=(0, 0, 0.06, 0), arm_r=(30, 150, 40, 120)).key(0.86, "io", head=(4, -30, 0), chest=(4, -14, 0), at=(0, -0.02, 0))
    blink(c, 1.02, (-0.85, -0.35), (0.80, -0.10), VIOLET, DEEP, turn=(60, -50), seed=2, light=0.4, pose=dict(turn=-50, foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0.06, 0), head=(0, 30, 0), chest=(-4, 10, 0), arm_l=(70, 60, 120, 10), arm_r=(20, 170, 30, 150)))
    c.key(1.45, "io", head=(4, 46, 0)).key(1.74, "io", head=(16, 10, 0), chest=(6, 0, 0), arm_l=(40, 40, 60, 10))
    blink(c, 1.92, (0.80, -0.10), (0, 0), VIOLET, DEEP, turn=(-50, 0), seed=4, light=0.4, pose=dict(turn=0, at=(0, 0.18, 0), tuck=1, foot_r=(0, 0.02, 0, 20), foot_l=(0, 0.05, 0.04, 10), hips=(4, 0, 0), chest=(-6, 0, 0), head=(4, 0, 0), arm_r=(110, 80, 130, 70), arm_l=(110, 80, 130, 70)))
    c.key(2.24, "in", at=(0, 0.0, 0)).key(2.30, "snap", at=(0, -0.085, 0), tuck=0, squash=-0.12, hips=(14, 0, 0), chest=(12, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), arm_r=(50, 80, 60, 70), arm_l=(50, 80, 60, 70)).key(2.55, "io", squash=0)
    pw.impact(c, 2.25, (0, FLOOR + 0.04, 0.10), GOLD, 0.34, 0.6, 26, 4)
    pw.shock(c, 2.25, (0, FLOOR, 0), VIOLET, 1.5)
    pw.dust(c, 2.26, (0, FLOOR, 0), DUST, 0.8, 1.1, 5, 11, 0.4)
    c.dark((0, 0.6), (2.0, 0.55), (3.2, 0.3), (3.9, 0))
    c.hit(0.32, 0.2).hit(1.12, 0.25).hit(2.25, 0.6, "land")
    return common.finish(c, 2.95, 4.2, LOOK)


def from_above():
    """A door opens flat in the air, over the stage. He falls out of it as if out of bed, and lands as if he had meant it."""
    c = Clip("entrance_3", ("Entrance: the door in the ceiling", "Entrée : la porte du plafond"), "entrance", 4.2)
    up = (0, 1.95, -0.05)
    c.keys = [(0, dict(grow=-1, at=(0, 1.30, 0), tuck=1, hips=(-6, 0, 0), arm_r=(150, 60, 165, 50), arm_l=(150, 60, 165, 50), foot_r=(-0.02, 0.06, 0, 20), foot_l=(0.02, 0.10, 0.05, 10), head=(10, 0, 0)), "io")]
    door(c, 0.10, 1.15, up, 0.62, VIOLET, DEEP, (90, 0, 0), 300, 0.22, 3, edge=GOLD, light=0.0)
    c.light(VIOLET, (0.1, (0, 1.7, 0.5), 0), (0.4, (0, 1.7, 0.5), 0.8), (0.95, (0, 1.7, 0.5), 0.7), (1.15, (0, 1.7, 0.5), 0))
    c.fx(fx.beam(VIOLET, 0.42, 1.0, False), (0.25, (0, FLOOR, 0), (1, 1.9, 1)), (1.05, (0, FLOOR, 0), (1, 1.9, 1)), fade=[(0.25, 0), (0.45, 0.35), (0.85, 0.35), (1.05, 0)])
    c.key(0.62, "hold").key(0.70, "lin", grow=0, at=(0, 1.16, 0)).key(1.02, "in", at=(0, 0.02, 0), hips=(6, 0, 0), arm_r=(130, 90, 150, 80), arm_l=(130, 90, 150, 80))
    c.key(1.08, "snap", at=(0, -0.11, 0.02), tuck=0, squash=-0.17, hips=(20, 0, 0), chest=(18, 0, 0), head=(-8, 0, 0), foot_r=(-0.02, 0, -0.06, 20), foot_l=(0.02, 0, 0.06, 0), arm_r=(60, 130, 80, 120), arm_l=(46, 20, 30, 0))
    c.key(1.26, "out", squash=0.02).key(1.75, "io", squash=0, at=(0, -0.09, 0.02), head=(12, 0, 0))
    c.key(2.15, "io", at=(0, 0, 0), hips=(2, 0, 0), chest=(4, 0, 0), head=(10, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), arm_r=(60, 40, 122, -40), arm_l=(60, 40, 122, -40), fingers_r=SOFT, fingers_l=SOFT)      # both hands to the collar
    c.key(2.45, "snap", chest=(-5, 0, 0), head=(-4, 0, 0), arm_r=(66, 50, 126, -22), arm_l=(66, 50, 126, -22), squash=0.02)
    c.wake(VIOLET, 0.68, 1.03, "body", (0, 0, 0), (0, 0, 0), 0.3, 0.30, 0.9, band=0.05)
    pw.impact(c, 1.03, (0.02, FLOOR + 0.05, 0.12), GOLD, 0.44, 1.0, 34, 5)
    pw.shock(c, 1.03, (0, FLOOR, 0), VIOLET, 1.7)
    pw.shock(c, 1.15, (0, FLOOR, 0), GOLD, 1.2)
    pw.split(c, 1.03, (0, FLOOR, 0.05), VIOLET, 0.75, 2.4, 9, 10, 0.4)
    pw.dust(c, 1.04, (0, FLOOR, 0), DUST, 0.9, 1.2, 7, 11, 0.4)
    c.dark((0, 0.7), (1.0, 0.75), (2.4, 0.45), (3.7, 0))
    c.hit(0.35, 0.2, "flare").hit(1.03, 0.9, "land").hit(2.45, 0.12, "tick")
    return common.finish(c, 2.90, 4.2, LOOK)


def from_the_floor():
    """The floor is a door too: a circle of sparks, a jump, and the lid shuts under his boots."""
    c = Clip("entrance_4", ("Entrance: up through the floor", "Entrée : par le plancher"), "entrance", 4.2)
    low = (0, FLOOR + 0.012, 0)
    c.keys = [(0, dict(grow=-1, at=(0, 0.05, 0), tuck=1, chest=(10, 0, 0), head=(20, 0, 0), arm_r=(20, 170, 30, 170), arm_l=(20, 170, 30, 170), foot_r=(0, 0.02, 0, 30), foot_l=(0, 0.02, 0, 30)), "io")]
    door(c, 0.12, 1.42, low, 0.50, VIOLET, DEEP, (-90, 0, 0), 300, 0.22, 5, edge=GOLD, light=0.0)
    c.light(VIOLET, (0.12, (0, 0.35, 0.3), 0), (0.45, (0, 0.35, 0.3), 1.0), (1.2, (0, 0.35, 0.3), 0.8), (1.42, (0, 0.35, 0.3), 0))
    pw.rise(c, 0.3, 1.5, (0, FLOOR, 0), GOLD, 0.45, 1.6, 6, 30)
    c.key(0.62, "hold").key(0.86, "out", grow=0, at=(0, 0.62, 0), hips=(-4, 180, 0), chest=(-10, 0, 0), head=(-14, 0, 0), arm_r=(165, 60, 175, 40), arm_l=(165, 60, 175, 40), squash=0.08)
    c.key(1.12, "out", at=(0, 0.74, 0), hips=(0, 300, 0), squash=0, foot_r=(0, 0.08, 0.02, 10), foot_l=(0, 0.12, 0.04, 0), arm_r=(120, 80, 130, 70), arm_l=(120, 80, 130, 70)).key(1.46, "in", at=(0, 0.0, 0), hips=(6, 360, 0), chest=(6, 0, 0))
    c.key(1.52, "snap", at=(0, -0.08, 0), tuck=0, squash=-0.13, hips=(14, 360, 0), chest=(12, 0, 0), head=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), arm_r=(56, 90, 66, 80), arm_l=(56, 90, 66, 80)).key(1.85, "io", squash=0, at=(0, -0.02, 0), hips=(4, 360, 0), head=(10, 0, 0))
    c.fx(fx.swirl(VIOLET, 1.6, 1.2, 0.42, 0.55, 3), (0.60, low, (0.6, 0.3, 0.6)), (0.95, low, (0.9, 1.1, 0.9), (0, 200, 0), "out"), (1.4, low, (1.2, 1.2, 1.2), (0, 320, 0)), fade=[(0.60, 0), (0.8, 0.9), (1.4, 0)])
    pw.impact(c, 1.47, (0, FLOOR + 0.04, 0.1), GOLD, 0.34, 0.7, 28, 6)
    pw.shock(c, 1.47, (0, FLOOR, 0), GOLD, 1.5)
    pw.dust(c, 1.48, (0, FLOOR, 0), DUST, 0.8, 1.1, 3, 10, 0.4)
    c.dark((0, 0.7), (1.5, 0.6), (3.0, 0.35), (3.8, 0))
    c.hit(0.34, 0.2, "flare").hit(0.66, 0.3).hit(1.47, 0.7, "land")
    common.finish(c, 2.60, 4.2, LOOK)
    for t, p, _ in c.keys:                                                              # once round on himself: from there on, every turn is counted a round further
        if t >= 1.8 and "hips" in p and p["hips"][1] < 300:
            p["hips"] = (p["hips"][0], p["hips"][1] + 360, p["hips"][2])
    return c


def combo():
    """A palm through a small door, five rings thrown like a whip, and gone: he comes down from above."""
    c = Clip("combo", ("Combo: here, there, above", "Combo : ici, là, au-dessus"), "attack", 3.0, active=[(0.26, 0.38), (0.80, 0.94), (1.60, 1.74)])
    c.foe(0, 0.78)
    c.key(0.15, "io", at=(0, -0.03, -0.02), hips=(2, 16, 0), chest=(2, 26, 0), head=(0, -38, 0), arm_l=(40, 120, 104, 20), arm_r=(50, 40, 90, 10), fingers_l=OPEN, foot_l=(0, 0, 0.05, 0))
    door(c, 0.10, 0.52, (0.06, 0.62, 0.36), 0.15, VIOLET, DEEP, (0, 0, 0), 500, 0.10, 1, light=0.0)
    door(c, 0.14, 0.56, (0.36, 0.76, 0.74), 0.17, VIOLET, DEEP, (0, -80, 0), 500, 0.10, 2, light=0.0)
    c.key(0.26, "snap", at=(0, -0.035, 0.06), hips=(6, -16, 0), chest=(6, -30, 0), head=(0, 42, 0), arm_l=(90, -4, 91, -6), hand_l=(-60, 0, 0), foot_l=(0, 0, 0.10, 0), squash=0.03).key(0.40, "lin")
    some = [n for n in RINGS if n[0] == "r"]
    c.key(0.62, "io", at=(0, -0.05, 0.0), hips=(4, -30, 0), chest=(4, -40, 0), head=(0, 50, 0), arm_l=(50, 30, 100, 0), hand_l=(0, 0, 0), arm_r=(76, 130, 90, 120), fingers_r=OPEN, squash=-0.03)
    c.key(0.74, "in", hips=(6, 0, 0), chest=(6, 10, 0), head=(0, -6, 0), arm_r=(88, 40, 92, 20), **row((-0.10, 0.62, 0.42), (0.0, 0.60, 0.70), some))
    c.key(0.82, "lin", at=(0, -0.03, 0.05), hips=(6, 22, 0), chest=(6, 38, 0), head=(0, -44, 0), arm_r=(88, -8, 90, -40), **row((0.04, 0.60, 0.72), (0.34, 0.58, 1.02), some), squash=0.02).key(0.92, "lin", **row((0.24, 0.62, 0.72), (0.46, 0.66, 0.50), some))
    c.key(1.12, "in", chest=(4, 10, 0), hips=(4, 8, 0), head=(-6, -8, 0), arm_r=(60, 60, 90, 40), at=(0, -0.04, 0), **{k: v for k, v in BACK.items() if "_r" in k[8:]})
    blink(c, 1.22, (0, 0), (0, 0.72), VIOLET, DEEP, high=0.56, gap=0.12, seed=5, arrive=False, pose=dict(at=(0, 0.74, 0), tuck=1, turn=180, hips=(-10, 0, 0), chest=(-16, 0, 0), head=(20, 0, 0), arm_r=(168, 40, 176, 20), arm_l=(168, 40, 176, 20), foot_r=(0, 0.14, -0.04, 40), foot_l=(0, 0.02, 0.08, -20), fingers_r=FIST, fingers_l=FIST, squash=0.05))
    door(c, 1.24, 1.58, (0, 1.98, 0.74), 0.50, VIOLET, DEEP, (80, 0, 0), 300, 0.10, 6, light=0.0)      # he comes out of a door over the rival
    c.view((1.05, 1), (1.30, 1.45), (1.75, 1.45), (2.3, 1))
    c.key(1.60, "in", at=(0, 0.02, 0.06), hips=(16, 0, 0), chest=(20, 0, 0), head=(-6, 0, 0), arm_r=(60, 4, 50, -4), arm_l=(60, 4, 50, -4), foot_r=(0, 0.02, 0, 0), foot_l=(0, 0.02, 0.05, 0)).key(1.66, "snap", at=(0, -0.09, 0.05), tuck=0, squash=-0.14, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0.05, 0)).key(1.92, "out", squash=0)
    blink(c, 2.12, (0, 0.72), (0, 0), VIOLET, DEEP, gap=0.10, turn=(180, 0), seed=7, pose=dict(turn=0, at=(0, -0.03, 0), hips=(4, 0, 0), chest=(6, 0, 0), head=(8, 0, 0), foot_l=(0, 0, 0, 0), arm_r=(30, 60, 50, 30), arm_l=(30, 60, 50, 30), fingers_r="rest", fingers_l="rest"))
    c.key(2.62, "io", **HOME).key(3.0)
    pw.impact(c, 0.27, (0.24, 0.76, 0.74), VIOLET, 0.28, 0.4, 18, 2)
    wakes(c, 0.66, 1.12, some)
    glow(c, 0.5, 1.3, some)
    pw.impact(c, 0.83, (0.06, 0.60, 0.74), GOLD, 0.34, 0.45, 26, 4)
    pw.impact(c, 1.63, (0, 0.30, 0.74), PALE, 0.56, 0.95, 40, 3)
    pw.shock(c, 1.64, (0, FLOOR, 0.72), VIOLET, 1.4)
    pw.split(c, 1.64, (0, FLOOR, 0.72), VIOLET, 0.7, 2.7, 4, 9, 0.0)
    pw.dust(c, 1.64, (0, FLOOR, 0.72), DUST, 0.8, 1.0, 5, 10, 0.4)
    c.dark((0, 0), (0.6, 0.3), (1.5, 0.5), (2.4, 0))
    return c.hit(0.27, 0.35).hit(0.83, 0.5).hit(1.63, 0.95)


def ten():
    """The ten leave his arms, turn before his palms like the drum of a lock, then go: ten blows, one after another, and home through a door."""
    c = Clip("power_1", ("The ten rings", "Les dix anneaux"), "power", 4.4, active=[(1.30, 2.45)])
    c.foe(0, 1.15)
    drum = (0, 0.56, 0.40)
    c.key(0.35, "io", at=(0, -0.03, -0.01), chest=(6, 0, 0), head=(16, 0, 0), arm_r=(56, 80, 80, 60), arm_l=(56, 80, 80, 60), fingers_r=OPEN, fingers_l=OPEN, foot_l=(0, 0, 0.05, 0))
    c.key(0.42, "lin", **{k: v for k, v in round_him((0, 0.62, 0.0), 0, 0.30, high=0.10).items()}, squash=-0.02)
    turning(c, 0.42, 0.72, lambda a: round_him((0, 0.62, 0), a, 0.30 + 0.0006 * a, high=0.10), 0, 160)
    c.key(0.86, "io", chest=(2, 0, 0), head=(0, 0, 0), arm_r=(84, 14, 88, -4), arm_l=(84, 14, 88, -4), hand_r=(-70, 0, 0), hand_l=(-70, 0, 0), at=(0, -0.045, -0.03), **ringed(drum, 0, 0.23))
    turning(c, 0.86, 1.26, lambda a: ringed(drum, a, 0.23 - 0.0002 * a), 0, 230)
    order = [RINGS[i] for i in (0, 5, 2, 7, 4, 9, 6, 1, 8, 3)]
    rows = {}
    for i, n in enumerate(order):
        t = 1.26 + 0.11 * i
        k = "free_ring_" + n
        x, y = 0.10 * np.sin(2.4 * i), 0.60 + 0.13 * np.cos(2.4 * i)
        beside = ringed(drum, 230 + 60 * i * 0.11, 0.185)[k]
        rows.setdefault(round(t, 3), {})[k] = beside
        rows.setdefault(round(t + 0.09, 3), {})[k] = (1, x, y, 1.10, 90, 0, 0)
        rows.setdefault(round(t + 0.17, 3), {})[k] = (1, 1.8 * x, y + 0.08, 1.75, 90, 0, 0)
        rows.setdefault(2.62, {})[k] = ringed((0, 0.95, 1.55), 36 * i, 0.30, some=[n])[k]
        pw.impact(c, t + 0.085, (x, y, 1.02), (GOLD, VIOLET)[i % 2], 0.24 + 0.012 * i, 0.16, 14, i)
        c.fx(fx.streak(GOLD), (t, (x, y, 0.45), (0.1, 4, 4), (0, -90, 0)), (t + 0.09, (x, y, 1.05), (0.6, 6, 6), (0, -90, 0), "lin"), (t + 0.22, (1.5 * x, y, 1.6), (0.3, 2, 2), (0, -90, 0)), fade=[(t, 0.2), (t + 0.06, 0.9), (t + 0.22, 0)])
        c.hit(round(t + 0.085, 3), 0.2 + 0.035 * i)
    for t in sorted(rows):
        s = 1 if round(t * 100) % 22 < 11 else -1
        c.key(t, "lin", **rows[t])
        if t < 2.4:
            c.keys[-1][1].update(chest=(2, 10 * s, 0), arm_r=(88, 10 - 6 * s, 90, -4 - 6 * s), arm_l=(88, 10 + 6 * s, 90, -4 + 6 * s))
    c.key(2.90, "io", chest=(-4, 0, 0), head=(-4, 0, 0), hand_r=(0, 0, 0), hand_l=(0, 0, 0), arm_r=(60, 80, 100, 60), arm_l=(60, 80, 100, 60), at=(0, -0.01, 0), foot_l=(0, 0, 0, 0), **ringed((0, 0.95, 1.55), 120, 0.10))
    c.key(3.20, "in", **BACK).key(3.28, "snap", squash=-0.03, fingers_r=0.8, fingers_l=0.8, arm_r=(52, 80, 92, 50), arm_l=(52, 80, 92, 50)).key(3.95, "io", **HOME).key(4.4)
    glow(c, 0.3, 3.4)
    wakes(c, 0.36, 1.26, RINGS[:6], power=0.7)
    wakes(c, 2.62, 3.20)
    c.fx(rim(GOLD, 40, 2, 0.35), (0.80, drum, 0.05), (0.95, drum, 0.23, None, "over"), (1.9, drum, 0.22, (0, 0, 420), "lin"), (2.4, drum, 0.05, (0, 0, 600)), fade=[(0.80, 0), (0.95, 0.9), (1.9, 0.8), (2.4, 0)])
    c.light(GOLD, (0.7, (0, 0.7, 0.75), 0), (0.95, (0, 0.7, 0.75), 0.55), (2.3, (0, 0.7, 0.85), 0.6), (2.6, (0, 0.7, 0.85), 0))
    clasp(c, 3.20)
    pw.dust(c, 1.4, (0, FLOOR, 1.15), DUST, 0.7, 1.5, 4, 10, 0.35)
    c.dark((0, 0), (0.7, 0.6), (2.5, 0.5), (3.3, 0))
    return c


def everywhere():
    """On the right, on the left, behind: four blows from four places before the first door has closed."""
    c = Clip("power_2", ("Everywhere at once", "Partout à la fois"), "power", 4.2, active=[(0.78, 2.76)])
    c.foe(0, 1.0)
    c.key(0.34, "io", at=(0, -0.04, 0), hips=(6, 0, 0), chest=(8, 0, 0), head=(12, 0, 0), arm_r=(50, 30, 104, -30), arm_l=(50, 30, 104, -30), fingers_r=SOFT, fingers_l=SOFT, squash=-0.04)
    z = 1.0
    spots = [((-0.44, z), 90, "r"), ((0.44, z - 0.02), -90, "l"), ((0.02, z + 0.44), 180, "r"), ((0, z - 0.46), 0, "b")]
    was, yaw, t = (0, 0), 0, 0.46
    for i, (to, w, s) in enumerate(spots):
        ready = dict(at=(0, -0.03, -0.02), hips=(2, 14 if s == "l" else -14, 0), chest=(2, 26 if s == "l" else -26, 0), head=(0, -30 if s == "l" else 30, 0), squash=0, fingers_r=OPEN, fingers_l=OPEN)
        ready["arm_" + ("l" if s == "l" else "r")] = (44, 120, 104, 20)
        ready["arm_" + ("r" if s == "l" else "l")] = (50, 40, 96, 0)
        if s == "b":
            ready.update(hips=(0, 0, 0), chest=(-8, 0, 0), head=(0, 0, 0), arm_r=(60, 100, 120, 30), arm_l=(60, 100, 120, 30))
        blink(c, t, was, to, VIOLET, DEEP, high=0.58, gap=0.10, turn=(yaw, w), seed=2 * i, pose=dict(turn=w, **ready), late=0.24)
        b = t + 0.31
        if s == "b":
            c.key(b, "snap", at=(0, -0.035, 0.07), hips=(8, 0, 0), chest=(10, 0, 0), head=(-6, 0, 0), arm_r=(88, 4, 90, -4), arm_l=(88, 4, 90, -4), hand_r=(-70, 0, 0), hand_l=(-70, 0, 0), squash=0.04).key(b + 0.34, "io", chest=(6, 0, 0))
        else:
            k = 1 if s == "r" else -1
            c.key(b, "snap", at=(0, -0.035, 0.06), hips=(6, 16 * k, 0), chest=(6, 32 * k, 0), head=(0, -44 * k, 0), squash=0.03, **{"arm_" + s: (90, -4, 91, -6), "hand_" + s: (-60, 0, 0)}).key(b + 0.12, "lin", **{"hand_" + s: (0, 0, 0)})
        f = np.array([to[0] * 0.45, 0.62 + 0.05 * (i % 2), z + (to[1] - z) * 0.45])
        pw.impact(c, b, f, (GOLD, VIOLET)[i % 2] if s != "b" else PALE, 0.30 + 0.04 * i + 0.22 * (s == "b"), 0.40 if s != "b" else 1.0, 20 + 5 * i, i)
        c.hit(b, 0.35 + 0.08 * i + 0.3 * (s == "b"))
        was, yaw = to, w
        t += 0.58
    pw.shock(c, t - 0.27, (0, 0.62, z - 0.2), GOLD, 1.3, 0.6, (90, 0, 0))
    pw.shock(c, t - 0.27, (0, FLOOR, z), VIOLET, 1.6)
    pw.dust(c, t - 0.26, (0, FLOOR, z), DUST, 0.9, 1.1, 5, 11, 0.4)
    blink(c, 3.02, was, (0, 0), VIOLET, DEEP, gap=0.10, seed=9, pose=dict(turn=0, at=(0, 0, 0), hips=(0, 0, 0), chest=(4, 0, 0), head=(10, 0, 0), hand_r=(0, 0, 0), hand_l=(0, 0, 0), arm_r=(24, 60, 60, 0), arm_l=(24, 60, 60, 0), fingers_r="rest", fingers_l="rest"))
    c.key(3.75, "io", **HOME).key(4.2)
    c.view((0.35, 1), (0.7, 1.3), (2.9, 1.3), (3.4, 1))
    lamp(c, VIOLET, 0.4, 3.2, (0, 1.2, 0.9), 0.45)
    c.dark((0, 0), (0.45, 0.6), (2.9, 0.5), (3.5, 0))
    return c


def tower():
    """He turns an invisible key. The ten rise, open ten doors in a ring over the rival, and come back out as great as wells: ten hoops fall round them, a tower with no way out. Then the floor opens."""
    c = Clip("ultimate", ("Ten rings, no way out", "Dix anneaux, aucune issue"), "ultimate", 7.4, startup=2.0, active=[(2.95, 5.35)])
    z = 1.35
    c.foe(0, z)
    c.key(0.45, "io", at=(0, -0.01, 0), chest=(4, 0, 0), head=(18, 0, 0), arm_r=(78, 12, 86, -8), fingers_r=(0.4, 1, 1, 1, 0.5), arm_l="rest").key(0.80, "io", head=(12, 0, 0))
    c.key(1.02, "snap", hand_r=(0, 0, 80), chest=(4, 6, 0), head=(-2, 0, 0), squash=-0.02)     # the key turns
    up = (0, 0.95, 0.12)
    c.key(1.10, "lin", arm_l=(40, 60, 60, 40)).key(1.45, "out", chest=(-10, 0, 0), head=(-16, 0, 0), arm_r=(150, 70, 165, 50), arm_l=(150, 70, 165, 50), hand_r=(0, 0, 0), fingers_r=OPEN, fingers_l=OPEN, squash=0.03, **round_him((0, 1.05, 0.05), 40, 0.34))
    turning(c, 1.45, 1.85, lambda a: round_him((0, 1.05 + 0.0022 * (a - 40), 0.05), a, 0.34), 40, 260)
    top = (0, 1.80, z)
    c.key(2.20, "io", **round_him(top, 330, 0.62), chest=(-8, 0, 0))
    turning(c, 2.20, 2.70, lambda a: round_him(top, a, 0.62), 330, 480)
    c.key(2.84, "in", **round_him((0, 1.86, z), 500, 0.60), at=(0, -0.03, 0.02), chest=(-12, 0, 0), arm_r=(168, 50, 176, 30), arm_l=(168, 50, 176, 30))
    door(c, 2.15, 5.15, (0, 1.90, z), 0.80, VIOLET, DEEP, (90, 0, 0), 200, 0.30, 4, edge=GOLD, light=0.0)
    c.light(VIOLET, (2.2, (0, 1.7, z + 0.2), 0), (2.6, (0, 1.7, z + 0.2), 0.7), (5.0, (0, 1.7, z + 0.2), 0.6), (5.2, (0, 1.7, z + 0.2), 0))
    away = {"free_ring_" + n: (1, *round_him((0, 1.94, z), 500, 0.10)["free_ring_" + n][1:]) for n in RINGS}
    c.key(2.92, "in", **away, at=(0, -0.05, 0.03), chest=(12, 0, 0), hips=(8, 0, 0), head=(-10, 0, 0), arm_r=(70, 14, 64, 0), arm_l=(70, 14, 64, 0), squash=-0.05)
    for i in range(10):
        t = 2.92 + 0.155 * i
        h = FLOOR + 0.05 + 0.118 * i
        r = 0.40 + 0.012 * (i % 3)
        c.fx(hoop(GOLD if i % 2 else COPPER, 0.075), (t - 0.17, (0, 1.88, z), (0.12, 0.12, 0.12), (4, 40 * i, 0)), (t - 0.10, (0, 1.74, z), (r, r, r), (3, 40 * i, 2)), (t, (0, h, z), (r, r, r), (0, 40 * i, 0), "in"), (5.02, (0, h, z), (r, r, r), (0, 40 * i + 60 * (-1) ** i, 0), "io"), (5.30, (0, h, z), (0.20, 0.5, 0.20), (0, 40 * i + 160 * (-1) ** i, 0), "in"), fade=[(t - 0.17, 0), (t - 0.12, 1), (5.2, 1), (5.30, 0)])
        c.fx(fx.sparks(GOLD, 20, i % 4), (t, (0, h, z), 0.2), (t + 0.2, (0, h, z), 0.62), (t + 0.5, (0, h - 0.12, z), 0.72, None, "lin"), fade=[(t, 1), (t + 0.2, 0.9), (t + 0.5, 0)])
        pw.shock(c, t, (0, h, z), GOLD, 0.72, 0.35)
        c.hit(round(t, 3), 0.24 + 0.03 * i)
        s = (-1) ** i
        c.key(t + 0.07, "io", chest=(8 + 2 * s, 5 * s, 0), arm_r=(74 + 6 * s, 14, 72 + 8 * s, 0), arm_l=(74 - 6 * s, 14, 72 - 8 * s, 0), at=(0, -0.05 + 0.006 * s, 0.03), squash=0)
    c.light(GOLD, (2.9, (0, 0.9, z + 0.7), 0), (3.1, (0, 0.9, z + 0.7), 0.45), (4.7, (0, 0.9, z + 0.7), 0.65), (5.0, (0, 0.9, z + 0.7), 0.2))
    c.key(4.78, "io", chest=(-8, 0, 0), hips=(-2, 0, 0), head=(-8, 0, 0), arm_r=(120, 60, 140, 40), arm_l=(120, 60, 140, 40), at=(0, 0.01, 0), squash=0.03).key(5.14, "in", arm_r=(76, 6, 84, -20), arm_l=(76, 6, 84, -20), chest=(14, 0, 0), hips=(8, 0, 0), head=(-8, 0, 0), at=(0, -0.05, 0.03), fingers_r=FIST, fingers_l=FIST, squash=-0.05)     # he closes his hands: so does the tower
    door(c, 4.80, 6.10, (0, FLOOR + 0.012, z), 0.62, VIOLET, DEEP, (-90, 0, 0), 420, 0.22, 8, edge=GOLD, light=0.0)
    pw.pillar(c, 5.16, 6.15, (0, FLOOR, z), VIOLET, 0.42, 3.0, 0.0, 1.0, 1, True)
    pw.pillar(c, 5.16, 5.95, (0, FLOOR, z), GOLD, 0.26, 3.0, 0.0, 0.8, -1)
    pw.impact(c, 5.17, (0, 0.55, z), PALE, 1.05, 1.35, 64, 9)
    for k, col in enumerate((VIOLET, GOLD)):
        pw.shock(c, 5.18 + 0.13 * k, (0, FLOOR, z), col, 2.2 - 0.3 * k, 0.8)
    pw.split(c, 5.18, (0, FLOOR, z), VIOLET, 1.05, 6.6, 6, 13, 0.35)
    pw.dust(c, 5.2, (0, FLOOR, z), DUST, 1.2, 1.3, 8, 12, 0.4)
    c.key(5.55, "io", chest=(4, 0, 0), hips=(2, 0, 0), squash=0, at=(0, -0.02, 0)).key(5.60, "lin", **round_him((0, 1.80, z), 540, 0.12)).key(5.95, "out", **round_him((0, 1.35, 0.35), 700, 0.40), arm_r=(70, 80, 104, 60), arm_l=(70, 80, 104, 60), fingers_r=OPEN, fingers_l=OPEN, chest=(-4, 0, 0), head=(-8, 0, 0), hips=(0, 0, 0), at=(0, 0, 0))
    c.key(6.25, "in", **BACK).key(6.32, "snap", arm_r=(56, 80, 94, 50), arm_l=(56, 80, 94, 50), squash=-0.03, fingers_r=0.8, fingers_l=0.8).key(6.95, "io", **HOME).key(7.4)
    pw.freeze(c, 1.02, (0, 0.95, -0.50), VIOLET, 0.7)
    lock = (-0.03, 0.70, 0.46)
    c.fx(rim(GOLD, 30, 3, 0.4), (0.60, lock, 0.02), (0.90, lock, 0.10, (0, 0, 60), "over"), (1.02, lock, 0.10, (0, 0, 80)), (1.12, lock, 0.20, (0, 0, 260), "snap"), (1.45, lock, 0.34, (0, 0, 420)), fade=[(0.60, 0), (0.9, 0.9), (1.12, 1), (1.45, 0)])
    c.fx(fx.orb(VIOLET), (0.4, (0, 0, 0.02), 0.03), (1.0, (0, 0, 0.02), 0.11), (1.6, (0, 0, 0.02), 0.04), follow=KEY, fade=[(0.4, 0), (1.0, 1), (1.6, 0)])
    glow(c, 1.05, 2.9)
    glow(c, 5.62, 6.5)
    wakes(c, 1.12, 2.90, RINGS[::2], power=0.8)
    wakes(c, 5.62, 6.25)
    clasp(c, 6.25)
    c.view((1.2, 1), (1.9, 1.65), (5.6, 1.65), (6.5, 1))
    c.dark((0.3, 0), (0.95, 0.9), (2.0, 0.8), (5.0, 0.72), (6.3, 0.2), (6.8, 0))
    return c.hit(1.02, 0.3, "freeze").hit(5.17, 1.0)


def victory():
    """The rings play over his palm. He sees that he is looked at, shuts them up in his fist, and goes home by the back door, and comes back: he forgot to bow."""
    c = Clip("victory", ("Victory: he forgot to bow", "Victoire : il a oublié de saluer"), "victory", 4.8)
    some = [n for n in RINGS if n[0] == "r"]
    mine = {k: v for k, v in BACK.items() if k[-2] == "r"}
    palm = (-0.17, 0.80, 0.30)
    c.key(0.35, "io", arm_r=(52, 30, 122, 0), chest=(0, -6, 0), head=(12, -12, 0), fingers_r=OPEN, hips=(0, 0, 2))
    c.key(0.55, "out", **ringed(palm, 0, 0.10, some=some))
    turning(c, 0.55, 1.35, lambda a: ringed(palm, a, 0.10, some=some), 0, 420)
    c.key(1.50, "io", head=(-2, 4, 0)).key(1.62, "in", **mine).key(1.68, "snap", fingers_r=FIST, squash=-0.015).key(1.95, "io", arm_r="rest", fingers_r="rest", squash=0, hips=(0, 0, 0), chest=(0, 0, 0), head=(4, 0, 0))
    blink(c, 2.15, (0, 0), (0, 0), VIOLET, DEEP, gap=0.75, seed=3, light=0.4, late=0.55, pose=dict(head=(-6, 0, 0), chest=(-6, 0, 0), arm_r=(60, 60, 100, 40), fingers_r=OPEN))
    c.key(3.25, "io", head=(20, 0, 0), chest=(16, 0, 0), hips=(16, 0, 0), arm_r=(46, 30, 100, -50), arm_l=(30, 150, 40, 150), fingers_r="rest").key(3.65, "io").key(4.25, "io", **HOME).key(4.8)
    c.look(brows=[(2.85, 0), (2.98, 0.9), (3.2, 0.7), (3.5, 0)], mouth=[(2.92, 0), (3.0, 0.6), (3.15, 0)])
    glow(c, 0.3, 1.8, some)
    wakes(c, 0.45, 1.62, some, power=0.7)
    c.fx(rim(VIOLET, 24, 1, 0.3), (0.5, palm, 0.02), (0.7, palm, 0.10), (1.4, palm, 0.10, (0, 0, 420), "lin"), (1.6, palm, 0.02, (0, 0, 480)), fade=[(0.5, 0), (0.7, 0.8), (1.4, 0.8), (1.6, 0)])
    c.dark((0, 0), (0.6, 0.4), (3.0, 0.4), (3.9, 0))
    return c.hit(1.62, 0.15, "tick").hit(2.95, 0.15, "tick")


def sign(c, t):
    """The last beat of an entrance: a door stands behind him for a breath, his key answers."""
    at = (0, FLOOR + 0.70, -0.45)
    door(c, t, t + 1.15, at, 0.66, VIOLET, DEEP, spin=260, quick=0.20, seed=6, edge=GOLD, light=0.55)
    pw.impact(c, t, (0, 0, 0.03), VIOLET, 0.24, 0.0, 14, 2, KEY)
    pw.shock(c, t, (0, FLOOR, 0), GOLD, 1.4)


LOOK = dict(colours=(VIOLET, GOLD), floor=FLOOR, dust=DUST, sign=sign, tall=1.05, pose=dict(chest=(-6, -4, 0), head=(-4, 4, 3), arm_r=(52, 84, 70, 74), arm_l=(52, 84, 70, 74), fingers_r=OPEN, fingers_l=OPEN))


def settle(c):
    """A ring that is worn has no place in the air: give it the one it comes from or goes to, so that it flies straight."""
    c.keys.sort(key=lambda k: k[0])
    for name in BACK:
        said = [(p, p[name]) for _, p, _ in c.keys if name in p]
        if not said:
            continue
        last = next(v for _, v in said if not isinstance(v, str))
        if not isinstance(said[0][1], str) and said[0][0] is not c.keys[0][1]:
            before = next(i for i, k in enumerate(c.keys) if name in k[1]) - 1
            c.keys[before][1][name] = (0, *last[1:])
        for p, v in said:
            if isinstance(v, str):
                p[name] = (0, *last[1:])
            else:
                last = v
    return c


def clips():
    return [settle(c) for c in (idle(), entrance(), three_doors(), from_above(), from_the_floor(), combo(), ten(), everywhere(), tower(), common.hit(), common.down(), victory())]
