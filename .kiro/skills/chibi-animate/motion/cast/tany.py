"""Tany, "the listener" (generation 16): her knitted muffs shut out the noise of the world so that she can hear the ground through her feet. She asks it things, softly or with her heel, and it answers:
stones, needles of red rock, basalt pipes, crystals, and a mountain asleep under the stage that gets up for her.
What was looked at first is the common grammar of earth powers in films and animation (a low, rooted stance; a stamp that wakes a stone, a second blow that sends it; walls, spikes, a giant of rock;
debris that weighs) - nobody's move, name or pose was taken. Places in GLB units, read on `cast/gen16_wear.py`; the body is the scouts'."""
import numpy as np

from .. import earth as ea
from .. import fx
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from ..hands import Hand
from . import common, scout
from .scout import FIST, FLOOR, OPEN, SOFT, lamp

LATERITE, RUST, PALE, BASALT, TOP, MOSS, ROSE, QUARTZ, GOLD, DUST = ea.LATERITE, ea.RUST, ea.PALE, ea.BASALT, ea.TOP, ea.MOSS, ea.ROSE, ea.QUARTZ, ea.GOLD, ea.DUST
IVORY = lin(255, 240, 220)
STONE = lin(168, 142, 128)                                                              # the mountain's: lighter than the columns, for it stands in the dark
SKELETON = dict(scout.SKELETON, stance={}, extra=[
    ("mane1", "head", (0, 0.655, -0.130), (0, 0.565, -0.135)), ("mane2", "mane1", (0, 0.565, -0.135), (0, 0.465, -0.115)),
    ("lock_r", "head", (-0.130, 0.668, 0.095), (-0.128, 0.470, 0.090)), ("lock_l", "head", (0.130, 0.668, 0.095), (0.128, 0.470, 0.090)), ("tail", "chest", (0.050, 0.610, -0.100), (0.060, 0.372, -0.125))])
HANDS = {s: Hand((k * 0.204, 0.442, 0.013), scout.TURN[k], 0.00107, k) for s, k in (("r", -1), ("l", 1))}
SPRINGS = [("mane1", 3.0, 5.0, 60.0, 18), ("mane2", 4.0, 4.5, 45.0, 26), ("lock_r", 5.0, 5.0, 60.0, 16), ("lock_l", 5.0, 5.0, 60.0, 16), ("tail", 6.0, 4.0, 30.0, 40)]
PARTS = [("hair_top_*", "=head"), ("hair_[rl]", "~head lock_%s"), ("hair_[rl][0-9]", "~head mane1 mane2"), ("hair_t[0-9]", "~head mane1 mane2"), ("hair", "~head mane1 mane2"), ("hair_*", "=head"), ("hat_*", "=head"),
         ("hand_r", "~hand_r"), ("hand_l", "~hand_l"), ("plinth", "=root"), ("head", "~neck"), ("shoes_sock_*", "~legs"), ("shoes_*_r", "=foot_r"), ("shoes_*_l", "=foot_l"), ("bottom_cloth", "~arms skirt"), ("bottom_*", "~legs"),
         ("top_tail", ">chest tail"), ("top_tail_fringe", "=tail"), ("top_scarf_*", "=chest"), ("top_shirt", "~trunk"), ("top_collar_*", "on top_shirt"), ("top_tie", "on top_shirt"), ("top_knot", "on top_shirt"),
         ("top_cloth", "~arms skirt"), ("top_button_*", "with top_cloth"), ("top_stud_*", "with top_cloth"), ("top_*", "on top_cloth"), ("*", "=head")]
PARTS = [r for p, w in PARTS for r in ([("hair_" + s, w % s) for s in "rl"] if "%s" in w else [(p, w)])]
FACE = dict(mouth=(0.0, 0.767, 0.040))
HOME = dict(common.STRAIGHT, fingers_l="rest", fingers_r="rest")
ROOTED = dict(at=(0, -0.085, 0), foot_r=(-0.055, 0, -0.03, 0), foot_l=(0.055, 0, 0.03, 0))              # low, both feet wide: nothing moves her
EAR = dict(arm_r=(74, 84, 158, 56), hand_r=(0, 0, 0))                                                  # her hand on the right muff
EARS = dict(EAR, arm_l=(74, 84, 158, 56), hand_l=(0, 0, 0), fingers_r=SOFT, fingers_l=SOFT)
FISTS = dict(fingers_r=FIST, fingers_l=FIST)
SIDES = dict(arm_r=(28, 150, 100, 20), arm_l=(28, 150, 100, 20))                                        # fists at her hips
R_FOOT, L_FOOT = (-0.10, FLOOR, 0.05), (0.10, FLOOR, 0.05)


def stomp(c, t, side="r", high=0.13, wide=0.055, at=(0, -0.085, 0), **more):
    """Knee up, then the heel: everything she says to the ground begins so."""
    k, f = (-1 if side == "r" else 1), "foot_" + side
    c.key(t - 0.16, "out", at=(-0.02 * k, -0.01, 0), squash=0.03, **{f: (k * 0.02, high, 0.07, -8)})
    return c.key(t, "in", at=at, squash=-0.07, **dict(more, **{f: (k * wide, 0, 0.05, 0)})).key(t + 0.14, "out", squash=0)


def boulder(c, t0, t1, a, b, size=0.17, seed=0, top=1.0):
    """A stone that flies from a to b, heavy: dust behind it, a turn on itself."""
    a, b = np.array(a, float), np.array(b, float)
    c.fx(ea.rock(LATERITE, PALE, seed), (t0, tuple(a), size, (0, 0, 0)), (t1, tuple(b), size * top, (300, 40, 0), "lin"), (t1 + 0.02, tuple(b), 0.01, (300, 40, 0)))
    for i in range(3):
        p = a + (b - a) * (0.2 + 0.27 * i)
        pw.dust(c, t0 + (0.2 + 0.27 * i) * (t1 - t0), tuple(p), DUST, 0.28, 0.5, i, 6, 0.30)


def idle():
    """She stands and listens; now and then her toe asks, and three pebbles hop."""
    c = common.idle(("Guard: she listens to the ground", "Garde : elle écoute le sol"))
    for t in (1.50, 1.86):
        c.key(t - 0.14, "io", foot_l=(0, 0, 0, -13)).key(t, "in", foot_l=(0, 0, 0, 0))
        ea.listen(c, t, (0.10, FLOOR, 0.09), GOLD, 0.62, 1, 0.1, 0.7)
    c.keys.sort(key=lambda k: k[0])
    for i, (x, z, s, d) in enumerate(((0.34, 0.16, 0.032, 0.10), (-0.30, 0.22, 0.026, 0.16), (0.24, 0.30, 0.022, 0.13))):
        y = FLOOR + 0.6 * s
        for k, t in enumerate((1.56 + 0.05 * i, 1.92 + 0.05 * i)):
            h = (0.05, 0.09)[k]
            c.fx(ea.rock(LATERITE, PALE, i % 2), (t if k else 0.25, (x, y, z), s if k else 0.001, (0, 90 * k, 0)), (t if not k else t + 0.001, (x, y, z), s, (0, 90 * k, 0)), (t + 0.13, (x, y + h, z), s, (0, 90 * k + 50, 30)), (t + 0.27, (x, y, z), s, (0, 90 * k + 90, 0), "in"), (1.90 + 0.05 * i if not k else 4.2, (x, y, z), s, (0, 90 * k + 90, 0)), *(() if not k else ((4.55, (x, y - 0.08, z), s, (0, 180, 0), "in"),)))
    return c


def entrance():
    """The stage swells, cracks, and six-sided columns carry her up out of it like an organ being played. It bows, and puts her down."""
    c = Clip("entrance", ("Entrance: the ground brings her", "Entrée : la terre l'apporte"), "entrance", 5.0)
    high = 0.62
    c.keys = [(0, dict(ROOTED, grow=-1, at=(0, -0.12, 0), tuck=1, foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), head=(22, 0, 0)) | EARS, "io")]
    c.key(0.92, "hold", at=(0, -0.12, 0)).key(1.42, "out", at=(0, high + 0.05, 0), grow=0).key(1.60, "io", at=(0, high, 0))
    c.key(2.10, "io", head=(4, 0, 0)).key(2.36, "io", head=(-4, 0, 0), chest=(-4, 0, 0), arm_r=(60, 90, 70, 80), arm_l=(60, 90, 70, 80), fingers_r=OPEN, fingers_l=OPEN)
    c.key(2.85, "io").key(3.45, "io", at=(0, 0.0, 0), chest=(0, 0, 0), head=(4, 0, 0)).key(3.60, "out", at=(0, -0.05, 0), tuck=0, squash=-0.04, arm_r=(40, 80, 50, 70), arm_l=(40, 80, 50, 70)).key(3.85, "io", squash=0)
    c.key(4.40, "io", **HOME).key(5.0)
    for t in (0.18, 0.50):
        ea.listen(c, t, (0, FLOOR, 0), GOLD, 1.5, 2, 0.12, 0.6)
        ea.burst(c, t, (0, FLOOR, 0), 0.35, 0.22, 0.6, int(10 * t), 10, 0.09)
    ea.crater(c, 0.92, (0, FLOOR, 0), 0.92, 4.3, 0)
    m = ea.causeway(BASALT, TOP, 1, 2, 0.165, 0.50)
    s = (1.3, high + FLOOR - 0.03, 1.3)
    c.fx(m, (0.92, (0, -s[1] * 1.2, 0), s), (1.42, (0, 0.05, 0), s, None, "out"), (1.60, (0, 0, 0), s, None, "io"), (2.85, (0, 0, 0), s), (3.45, (0, -high, 0), s, None, "io"), (3.7, (0, -high * 1.4, 0), s))
    ea.burst(c, 1.0, (0, FLOOR, 0), 0.95, 0.9, 1.2, 3, 20)
    pw.dust(c, 3.44, (0, FLOOR, 0), DUST, 1.0, 1.1, 2, 11, 0.4)
    pw.rise(c, 1.1, 2.7, (0, FLOOR, 0), GOLD, 0.7, 1.4, 1, 24)
    c.look(lids=[(0, 1), (2.15, 1), (2.36, 0)])
    lamp(c, GOLD, 0.9, 3.3, (0, 1.6, 1.0), 0.6)
    c.view((0, 1.1), (1.3, 1.35), (3.0, 1.35), (3.8, 1))
    c.dark((0, 0.6), (2.6, 0.55), (4.2, 0))
    return c.hit(0.18, 0.15, "tick").hit(0.50, 0.2, "tick").hit(0.93, 0.7).hit(3.46, 0.3, "land")


def rider():
    """She rides in on a slab, as one stands on a tram; the ground rolls it under her feet, and stops when she stops."""
    c = Clip("entrance_2", ("Entrance: the stone tram", "Entrée : le tramway de pierre"), "entrance", 4.2)
    y0 = 0.15
    ride = dict(tuck=0, turn=68, at=(0, y0 - 0.05, 0), foot_r=(-0.03, y0, -0.08, 0), foot_l=(0.03, y0, 0.08, 0), hips=(6, 0, 0), chest=(4, 10, 0), head=(-6, 14, 0), arm_r=(64, 110, 74, 110), arm_l=(70, 70, 78, 60), fingers_r=OPEN, fingers_l=OPEN)
    c.keys = [(0, dict(ride, slide=(-2.7, -0.10)), "io")]
    way = [(0.0, -2.7), (0.5, -1.7), (1.0, -0.72), (1.35, -0.18), (1.55, -0.05)]
    for i, (t, x) in enumerate(way[1:]):
        c.key(t, "lin" if t < 1.3 else "out", slide=(x, -0.10), hips=(6 + 4 * (-1) ** i, 0, 3 * (-1) ** i), at=(0, y0 - 0.05 + 0.02 * (-1) ** i, 0))
    slab = ea.plates(LATERITE, RUST, 1)
    c.fx(ea.rock(LATERITE, RUST, 2), *[(t, (x, FLOOR + y0 - 0.112, -0.10), (0.34, 0.125, 0.24), (0, 0, 3 * (-1) ** i), "lin" if t < 1.3 else "out") for i, (t, x) in enumerate(way)], (2.05, (-0.05, FLOOR + y0 - 0.112, -0.10), (0.34, 0.125, 0.24)), (2.45, (-0.05, -0.16, -0.10), (0.34, 0.125, 0.24), None, "in"))
    for i in range(9):                                                                   # the furrow it leaves
        t, x = 0.08 + 0.14 * i, np.interp(0.08 + 0.14 * i, *np.array(way).T)
        s = 0.17 + 0.05 * (i % 3)
        c.fx(slab, (t, (x - 0.1, FLOOR - 0.12, -0.10), (0.5 * s, 0.05, 0.5 * s), (0, 77 * i, 0)), (t + 0.10, (x - 0.1, FLOOR - 0.01, -0.10), (s, 1.3 * s, s), (0, 77 * i, 0)), (t + 0.95, (x - 0.1, FLOOR - 0.01, -0.10), (s, 1.2 * s, s), (0, 77 * i, 0)), (t + 1.25, (x - 0.1, FLOOR - 0.16, -0.10), (s, 0.4 * s, s), (0, 77 * i, 0), "in"))
        if i % 2 == 0:
            pw.dust(c, t, (x - 0.15, FLOOR, -0.10), DUST, 0.55, 0.9, i % 4, 8, 0.36)
    ea.burst(c, 1.36, (0.30, FLOOR, -0.05), 0.55, 0.45, 0.9, 4, 14)
    c.key(1.72, "out", at=(0, y0 - 0.08, -0.03), hips=(-8, 0, 0), chest=(-6, 0, 0), arm_r=(80, 90, 90, 80), arm_l=(80, 90, 90, 80)).key(2.02, "io", hips=(0, 0, 0), chest=(0, 0, 0), at=(0, y0 - 0.02, 0))
    c.key(2.45, "io", at=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), turn=0, slide=(0, 0), head=(0, 0, 0)).key(2.85, "over", **dict(HOME, head=(8, 0, 0), arm_l=(20, 30, 40, 10)))
    c.key(3.02, "io", foot_r=(0, 0, 0, -16)).key(3.12, "in", foot_r=(0, 0, 0, 0)).key(3.6, "io", **HOME).key(4.2)
    ea.listen(c, 3.12, R_FOOT, GOLD, 1.1, 2, 0.14, 0.7)
    c.view((0, 1.3), (1.4, 1.15), (2.4, 1))
    c.dark((0, 0.45), (2.0, 0.4), (3.2, 0))
    return c.hit(1.36, 0.45, "land").hit(3.12, 0.12, "tick")


def geode():
    """A grey stone, taller than a door, ugly. It listens too. It opens in two, and inside everything is rose."""
    c = Clip("entrance_3", ("Entrance: inside the stone", "Entrée : au cœur de la pierre"), "entrance", 5.0)
    c.keys = [(0, dict(grow=-1, at=(0, -0.04, 0), head=(18, 0, 0), **EARS), "io")]
    c.key(1.20, "hold", grow=0)
    m = ea.shell(TOP, ROSE, QUARTZ, 0)
    at, s = (0, 0.66, 0), (0.60, 0.76, 0.60)
    for k in (-1, 1):                                                                    # two halves: their flat sides meet in the plane that looks at us
        a = 90 * k
        c.fx(m, (0.0, (0, at[1] - 1.7, 0), s, (0, a, 0)), (0.42, (0, at[1] + 0.04, 0), s, (0, a, 0)), (0.55, at, s, (0, a, 0), "io"), (0.80, (0.012, at[1], 0), s, (0, a, 1.5)), (0.90, (-0.012, at[1], 0), s, (0, a, -1.5), "lin"), (1.00, (0.010, at[1], 0), s, (0, a, 1), "lin"), (1.25, at, s, (0, a, 0)),
             (1.75, (-0.70 * k, at[1] - 0.10, -0.26), s, (0, a - 60 * k, -10 * k), "over"), (3.2, (-0.72 * k, at[1] - 0.10, -0.26), s, (0, a - 60 * k, -10 * k)), (3.8, (-0.72 * k, at[1] - 1.75, -0.26), s, (0, a - 60 * k, -20 * k), "in"))
        g = [(0.45, (0, at[1], -0.10), 0.35), (1.25, (0, at[1], 0), 0.40), (1.75, (-0.62 * k, at[1] - 0.05, -0.14), 0.62), (3.2, (-0.64 * k, at[1] - 0.05, -0.14), 0.62), (3.7, (-0.64 * k, 0.1, -0.14), 0.3)]
        c.fx(fx.orb(ROSE, False), *g, fade=[(0.45, 0), (0.9, 0.35), (1.3, 0.8), (3.1, 0.7), (3.7, 0)])
    ea.burst(c, 0.05, (0, FLOOR, 0), 0.9, 0.5, 1.0, 1, 16)
    pw.split(c, 0.36, (0, FLOOR, 0), GOLD, 0.8, 1.6, 4, 9, 0.3)
    c.fx(fx.star(QUARTZ, 11, 2), (1.24, (0, 0.75, 0.05), 0.1), (1.34, (0, 0.75, 0.05), 1.2), (1.75, (0, 0.75, 0.0), (1.9, 0.06, 0.5)), fade=[(1.24, 1), (1.4, 0.85), (1.75, 0)])
    ea.burst(c, 1.26, (0, 0.55, 0.05), 0.9, 0.7, 1.1, 5, 18, 0.07, (ROSE, QUARTZ))
    pw.shock(c, 1.26, (0, FLOOR, 0), QUARTZ, 1.9)
    pw.rise(c, 1.3, 3.3, (0, FLOOR, 0), ROSE, 0.8, 1.4, 2, 30)
    c.key(1.7, "io").key(2.15, "io", head=(6, 0, 0)).key(2.45, "io", head=(-3, 0, 4), chest=(-3, 0, 0), arm_r=(20, 90, 26, 80), arm_l=(20, 90, 26, 80), fingers_r=OPEN, fingers_l=OPEN, at=(0, 0, 0))
    c.key(3.1, "io", head=(0, 22, 4)).key(3.7, "io", **dict(HOME, head=(-2, 0, 0))).key(4.4, "io", **HOME).key(5.0)
    c.look(lids=[(0, 1), (2.15, 1), (2.42, 0)], mouth=[(2.5, 0), (2.8, 0.18), (3.4, 0)])
    lamp(c, ROSE, 1.2, 3.5, (0, 1.3, 0.95), 0.7)
    c.view((0, 1.3), (1.6, 1.4), (3.2, 1.35), (4.0, 1))
    c.dark((0, 0.6), (1.2, 0.8), (3.0, 0.6), (4.2, 0))
    return c.hit(0.42, 0.6, "land").hit(1.26, 0.6, "flare")


def stairs():
    """She walks down a staircase that is not there yet: each column comes up just in time for her foot."""
    c = Clip("entrance_4", ("Entrance: a stair for each step", "Entrée : une marche pour chaque pas"), "entrance", 4.4)
    H = (0.78, 0.52, 0.26)
    P = ((-0.52, -0.95), (-0.10, -0.68), (-0.30, -0.34))
    T = (0.45, 1.05, 1.65, 2.25)                                                         # she lands
    hop = dict(tuck=1, arm_r=(70, 90, 80, 80), arm_l=(70, 90, 80, 80), fingers_r=OPEN, fingers_l=OPEN)
    c.keys = [(0, dict(hop, grow=-1, slide=P[0], at=(0, 1.5, 0), foot_r=(0, 0.05, 0, 20), foot_l=(0, 0.02, 0, 20)), "io"), (0.06, dict(grow=-1), "hold")]
    c.key(0.16, "out", grow=0, at=(0, 1.30, 0)).key(T[0], "in", at=(0, H[0], 0))
    for i in range(3):
        t0, t1 = T[i], T[i + 1]
        a, h0 = P[i], H[i]
        b, h1 = (P[i + 1], H[i + 1]) if i < 2 else ((0, 0), 0.0)
        yaw = float(np.degrees(np.arctan2(b[0] - a[0], b[1] - a[1])))
        c.key(t0 + 0.08, "out", at=(0, h0 - 0.05, 0), squash=-0.06, foot_r=(0, 0.0, 0, 0), foot_l=(0, 0.0, 0, 0)).key(t0 + 0.20, "io", at=(0, h0, 0), squash=0.02, turn=0.6 * yaw)
        c.key(t0 + 0.38, "out", at=(0, h0 + 0.13, 0), slide=tuple(np.add(a, b) / 2), **{("foot_r", "foot_l")[i % 2]: (0, 0.07, -0.05, 26), ("foot_l", "foot_r")[i % 2]: (0, 0.02, 0.05, 6)})
        c.key(t1, "in", at=(0, h1, 0), slide=b, turn=0.0 if i == 2 else 0.6 * yaw)
        x, z = a
        s = (1.35, h0 + FLOOR - 0.045, 1.35)
        c.fx(ea.column(BASALT, TOP, i), (t0 - 0.30, (x, -1.1 * s[1], z), s, (0, 40 * i, 0)), (t0 - 0.06, (x, 0.03, z), s, (0, 40 * i, 0)), (t0 + 0.06, (x, -0.03, z), s, (0, 40 * i, 0), "in"), (t0 + 0.2, (x, 0, z), s, (0, 40 * i, 0)), (t1 + 0.25, (x, 0, z), s, (0, 40 * i, 0)), (t1 + 0.75, (x, -1.1 * s[1], z), s, (0, 40 * i, 0), "in"))
        for k in range(3):                                                               # three smaller ones, for company
            q = 2.1 * k + i
            w = (0.9, s[1] * (0.35 + 0.18 * k), 0.9)
            p = (x + 0.30 * np.sin(q), z + 0.30 * np.cos(q) - 0.05)
            c.fx(ea.column(BASALT, TOP, k), (t0 - 0.22, (p[0], -1.1 * w[1], p[1]), w), (t0, (p[0], 0, p[1]), w, None, "over"), (t1 + 0.2, (p[0], 0, p[1]), w), (t1 + 0.6, (p[0], -1.1 * w[1], p[1]), w, None, "in"))
        ea.burst(c, t0 - 0.28, (x, FLOOR, z), 0.45, 0.30, 0.8, i, 10, 0.09)
        c.hit(t0, 0.22, "land")
    t = T[3]
    c.key(t + 0.07, "snap", tuck=0, at=(0, -0.07, 0), squash=-0.09, turn=0, foot_r=(-0.03, 0, 0, 0), foot_l=(0.03, 0, 0, 0)).key(t + 0.35, "out", squash=0, at=(0, -0.02, 0))
    ea.crater(c, t, (0, FLOOR, 0), 0.55, t + 1.4, 2)
    c.key(2.95, "over", **dict(HOME, head=(-4, 0, 5), chest=(-3, 0, 0), arm_r=(24, 60, 60, 20), arm_l=(24, 60, 60, 20))).key(3.5, "io").key(4.0, "io", **HOME).key(4.4)
    c.view((0, 1.5), (1.6, 1.3), (2.5, 1))
    c.dark((0, 0.45), (2.2, 0.4), (3.4, 0))
    return c.hit(t, 0.5, "land")


def combo():
    """Wake the stone, send it; sweep, and the ground bites; both fists, and it punches."""
    c = Clip("combo", ("Combo: wake, sweep, rise", "Combo : réveille, fauche, soulève"), "attack", 3.3, active=[(0.50, 0.66), (1.10, 1.30), (1.96, 2.20)])
    z = 0.92
    c.foe(0, z)
    c.key(0.04, "io", **FISTS)
    stomp(c, 0.24, "r", chest=(6, 0, 0), foot_l=(0.055, 0, -0.03, 0), **SIDES)
    c.fx(ea.rock(LATERITE, PALE, 0), (0.24, (0, -0.16, 0.36), 0.155), (0.40, (0, 0.62, 0.36), 0.155, (60, 30, 0)), (0.48, (0, 0.62, 0.37), 0.155, (80, 36, 0), "lin"), (0.49, (0, 0.62, 0.37), 0.01))
    ea.burst(c, 0.24, (0, FLOOR, 0.36), 0.35, 0.35, 0.7, 1, 10, 0.09)
    pw.shock(c, 0.24, R_FOOT, GOLD, 0.9, 0.45)
    c.key(0.48, "snap", at=(0, -0.09, 0.06), hips=(4, 14, 0), chest=(4, 26, 0), head=(0, -36, 0), arm_r=(86, 4, 88, 0), arm_l=(28, 160, 80, 40), fingers_r=OPEN).key(0.62, "lin")
    boulder(c, 0.48, 0.56, (0, 0.62, 0.40), (0, 0.62, z - 0.12), 0.155, 0)
    pw.impact(c, 0.56, (0, 0.62, z - 0.08), GOLD, 0.34, 0.6, 20, 2)
    ea.burst(c, 0.56, (0, 0.45, z - 0.06), 0.45, 0.35, 0.7, 6, 12, 0.10)
    # the heel draws an arc on the floor; needles come up along it
    c.key(0.86, "io", at=(0, -0.12, -0.02), hips=(6, -34, 0), chest=(8, -24, 0), head=(-4, 50, 0), arm_r=(60, 130, 80, 120), arm_l=(66, 40, 96, 0), foot_r=(-0.10, 0.01, -0.10, 0), foot_l=(0.02, 0, 0, 0), fingers_l=OPEN)
    c.key(1.10, "snap", hips=(6, 40, 0), chest=(6, 24, 0), head=(-4, -50, 0), foot_r=(0.0, 0.015, 0.21, -14), arm_r=(60, 40, 70, 10), arm_l=(60, 120, 70, 130)).key(1.24, "lin")
    for i, a in enumerate(np.radians((-52, -30, -10, 10, 32))):
        d, t = 0.62 + 0.10 * (i % 2), 1.02 + 0.035 * i
        ea.raise_(c, ea.needle(i % 3), t, (d * np.sin(a) * 1.0, FLOOR - 0.03, 0.18 + d * np.cos(a)), (0.62, 0.40 + 0.10 * (i % 3), 0.62), t + 0.95, (16, float(np.degrees(a)), 0))
    pw.dust(c, 1.06, (0, FLOOR, 0.62), DUST, 0.8, 0.8, 4, 10, 0.36)
    pw.impact(c, 1.13, (0, 0.40, z - 0.10), RUST, 0.30, 0.5, 18, 4)
    c.key(1.52, "io", at=(0, -0.13, 0), hips=(10, 0, 0), chest=(10, 0, 0), head=(-8, 0, 0), foot_r=(-0.055, 0, 0, 0), foot_l=(0.055, 0, 0, 0), arm_r=(130, 50, 165, 20), arm_l=(130, 50, 165, 20), squash=-0.08, **FISTS)
    c.key(1.74, "out", at=(0, 0.26, 0.02), tuck=1, chest=(-14, 0, 0), arm_r=(166, 20, 178, 0), arm_l=(166, 20, 178, 0), squash=0.08, foot_r=(0, 0.05, -0.05, 30), foot_l=(0, 0.05, -0.05, 30))
    c.key(1.94, "in", at=(0, -0.06, 0.06), chest=(24, 0, 0), hips=(14, 0, 0), head=(-18, 0, 0), arm_r=(56, 6, 40, 0), arm_l=(56, 6, 40, 0)).key(2.00, "snap", tuck=0, at=(0, -0.13, 0.06), squash=-0.12, foot_r=(-0.055, 0, 0, 0), foot_l=(0.055, 0, 0, 0)).key(2.35, "out", squash=0)
    ea.crater(c, 1.97, (0, FLOOR, 0.36), 0.42, 2.9, 1)
    ea.raise_(c, ea.causeway(BASALT, TOP, 2, 1, 0.17, 0.45), 2.00, (0, 0, z), (0.72, 0.92, 0.72), 3.0, (-10, 0, 0), quick=0.09)
    pw.impact(c, 2.06, (0, 0.80, z), GOLD, 0.48, 0.9, 36, 3)
    ea.burst(c, 2.02, (0, FLOOR, z), 0.75, 1.1, 1.1, 2, 18)
    c.key(2.85, "io", **HOME).key(3.3)
    c.view((1.4, 1), (2.0, 1.15), (2.8, 1))
    c.dark((0, 0), (0.4, 0.3), (1.9, 0.45), (2.7, 0))
    return c.hit(0.24, 0.2, "land").hit(0.56, 0.45).hit(1.13, 0.45).hit(1.98, 0.3, "land").hit(2.07, 1.0)


def forest():
    """Forest of needles. A hand on her ear, eyes shut: she finds where the other one stands by the sound of their feet. One heel. The red forest grows in that place."""
    c = Clip("power_1", ("The forest of needles", "La forêt d'aiguilles"), "power", 4.2, active=[(1.50, 2.75)])
    z = 1.15
    c.foe(0, z)
    c.key(0.30, "io", at=(0, -0.02, 0), head=(12, 0, 6), chest=(4, 0, 0), arm_l=(30, 50, 50, 30), fingers_r=SOFT, fingers_l=OPEN, **EAR).key(0.95, "io", head=(14, 0, 9))
    ea.listen(c, 0.36, L_FOOT, GOLD, 2.7, 3, 0.20, 1.0)
    c.fx(fx.ring(ROSE, 0.2), (0.86, (0, FLOOR, z), 0.05), (1.22, (0, FLOOR, z), (0.42, 0.4, 0.42)), (1.45, (0, FLOOR, z), (0.40, 0.4, 0.40)), fade=[(0.86, 0), (0.95, 1), (1.3, 1), (1.45, 0)])
    stomp(c, 1.36, "r", 0.17, chest=(10, 0, 0), head=(-8, 0, 0), foot_l=(0.055, 0, -0.03, 0), arm_r=(40, 100, 30, 60), arm_l=(40, 100, 30, 60), **FISTS)
    pw.shock(c, 1.36, R_FOOT, GOLD, 1.5, 0.5)
    ea.burst(c, 1.36, R_FOOT, 0.35, 0.25, 0.7, 3, 10, 0.08)
    for i in range(6):                                                                   # the line that runs to them, left and right by turns
        t, d = 1.42 + 0.045 * i, 0.30 + 0.115 * i
        ea.raise_(c, ea.needle(i % 3), t, (0.085 * (-1) ** i, FLOOR - 0.03, d), (0.55 + 0.08 * i, 0.20 + 0.075 * i, 0.55 + 0.08 * i), t + 1.5, (14, 24 * (-1) ** i, 0))
    c.key(1.62, "snap", arm_r=(120, 40, 140, 30), arm_l=(120, 40, 140, 30), at=(0, -0.05, 0), chest=(-8, 0, 0), fingers_r=OPEN, fingers_l=OPEN)
    ea.raise_(c, ea.needles(0, 7), 1.70, (0, FLOOR - 0.03, z), (0.95, 1.05, 0.95), 3.35, quick=0.09)
    pw.impact(c, 1.74, (0, 0.35, z), GOLD, 0.42, 0.8, 34, 3)
    ea.burst(c, 1.70, (0, FLOOR, z), 0.95, 0.9, 1.1, 0, 20)
    c.key(2.15, "io", arm_r=(130, 60, 150, 50), arm_l=(130, 60, 150, 50)).key(2.38, "snap", arm_r=(70, -6, 100, -30), arm_l=(70, -6, 100, -30), chest=(8, 0, 0), at=(0, -0.08, 0.02), **FISTS).key(2.7, "io")      # she closes her hands, and it closes
    ea.raise_(c, ea.needles(1, 8, True), 2.40, (0, FLOOR - 0.03, z), (1.05, 1.35, 1.05), 3.45, (0, 22, 0), quick=0.08)
    pw.impact(c, 2.46, (0, 0.62, z), RUST, 0.62, 1.0, 46, 6)
    pw.shock(c, 2.44, (0, FLOOR, z), PALE, 2.0, 0.7)
    ea.burst(c, 2.44, (0, FLOOR, z), 1.0, 1.25, 1.2, 4, 20)
    pw.dust(c, 3.2, (0, FLOOR, z), DUST, 1.0, 0.9, 3, 10, 0.4)
    c.key(3.5, "io", **HOME).key(4.2)
    c.look(lids=[(0.12, 0), (0.28, 1), (1.18, 1), (1.26, 0)], brows=[(1.2, 0), (1.36, -0.7), (2.8, -0.5), (3.2, 0)])
    c.view((0.9, 1), (1.7, 1.45), (3.1, 1.45), (3.7, 1))
    lamp(c, GOLD, 1.4, 3.2, (0, 1.6, 0.7), 0.4)
    c.dark((0, 0), (0.4, 0.6), (1.3, 0.6), (3.0, 0.45), (3.6, 0))
    return c.hit(1.36, 0.35, "land").hit(1.74, 0.8).hit(2.46, 0.95)


def organ():
    """The organ. A wall of basalt pipes stands up before her and takes the blow meant for her; then she plays it: it walks, bends round the other one, and shuts."""
    c = Clip("power_2", ("The basalt organ", "Les grandes orgues"), "power", 4.6, active=[(1.55, 3.05)])
    z = 1.15
    c.foe(0, z)
    c.key(0.26, "io", chest=(6, 0, 0), at=(0, -0.06, -0.02), arm_r=(20, 20, 20, 0), arm_l=(20, 20, 20, 0), fingers_r=OPEN, fingers_l=OPEN)
    c.key(0.50, "snap", **dict(ROOTED, chest=(-6, 0, 0), head=(-2, 0, 0), arm_r=(104, 30, 128, 20), arm_l=(104, 30, 128, 20)))
    m = ea.organ(BASALT, TOP, 0)
    s = (0.60, 0.72, 0.42)
    c.fx(m, (0.42, (0, -0.85, 0.02), s), (0.56, (0, 0.05, 0.02), s), (0.68, (0, 0, 0.02), s, None, "io"), (1.30, (0, 0, 0.02), s), (1.55, (0, 0, z - 0.72), (0.66, 0.80, 0.50), None, "in"), (1.66, (0, 0.02, z - 0.70), (0.66, 0.80, 0.50)), (2.05, (0, 0, z - 0.70), (0.66, 0.80, 0.50)), (2.35, (0, -0.95, z - 0.70), (0.66, 0.80, 0.50), None, "in"))
    ea.burst(c, 0.44, (0, FLOOR, 0.42), 0.8, 0.45, 0.9, 1, 16)
    c.fx(fx.star(IVORY, 9, 4), (0.86, (0.06, 0.52, 0.62), 0.05), (0.92, (0.06, 0.52, 0.62), 0.34), (1.15, (0.06, 0.52, 0.62), 0.2, (0, 0, 20)), fade=[(0.86, 1), (0.95, 0.9), (1.15, 0)])       # the blow it takes for her
    c.fx(fx.sparks(IVORY, 24, 1), (0.88, (0.06, 0.52, 0.62), 0.05), (1.08, (0.06, 0.50, 0.70), 0.5), (1.4, (0.06, 0.25, 0.75), 0.65, None, "lin"), fade=[(0.88, 1), (1.1, 1), (1.4, 0)])
    c.key(0.90, "snap", at=(0, -0.095, -0.03), chest=(-8, 0, 0)).key(1.12, "io", at=(0, -0.08, -0.03), chest=(-4, 0, 0), arm_r=(60, 60, 130, -10), arm_l=(60, 60, 130, -10), hips=(-2, 0, 0))
    c.key(1.40, "snap", at=(0, -0.10, 0.08), chest=(14, 0, 0), hips=(8, 0, 0), head=(-14, 0, 0), arm_r=(88, 10, 90, 4), arm_l=(88, 10, 90, 4), foot_r=(-0.055, 0, -0.10, 0), foot_l=(0.055, 0, 0.12, 0)).key(1.8, "io")
    for i in range(4):
        pw.dust(c, 1.30 + 0.06 * i, (0.2 * (-1) ** i, FLOOR, 0.35 + 0.14 * i), DUST, 0.6, 0.8, i, 8, 0.36)
    pw.impact(c, 1.57, (0, 0.50, z - 0.12), GOLD, 0.42, 0.8, 30, 3)
    pw.shock(c, 1.57, (0, FLOOR, z - 0.2), PALE, 1.5)
    c.key(2.05, "io", arm_r=(100, 100, 120, 100), arm_l=(100, 100, 120, 100), chest=(-8, 0, 0), hips=(0, 0, 0), head=(-4, 0, 0), at=(0, -0.05, 0.02), foot_r=(-0.055, 0, 0, 0), foot_l=(0.055, 0, 0, 0))
    for i in range(6):                                                                   # she plays: six pipes, six notes, round them
        a, t = np.radians(60 * i + 30), 2.02 + 0.075 * i
        w = (1.35, 0.62 + 0.13 * i, 1.35)
        x, zz = 0.52 * np.sin(a), z + 0.52 * np.cos(a)
        c.fx(ea.column(BASALT, TOP, i % 3), (t, (x, -1.1 * w[1], zz), w, (0, 30 * i, 0)), (t + 0.10, (x, 0.05, zz), w, (0, 30 * i, 0)), (t + 0.20, (x, 0, zz), w, (0, 30 * i, 0)), (2.72, (x, 0, zz), w, (0, 30 * i, 0)),
             (2.84, (0.27 * np.sin(a), 0, z + 0.27 * np.cos(a)), w, (0, 30 * i, 0), "in"), (3.45, (0.27 * np.sin(a), 0, z + 0.27 * np.cos(a)), w, (0, 30 * i, 0)), (3.8, (0.27 * np.sin(a), -1.15 * w[1], z + 0.27 * np.cos(a)), w, (0, 30 * i, 0), "in"))
        c.fx(fx.ring(GOLD, 0.2), (t + 0.06, (x, w[1] + 0.03, zz), 0.05), (t + 0.45, (x, w[1] + 0.12, zz), 0.34), fade=[(t + 0.06, 1), (t + 0.2, 0.7), (t + 0.45, 0)])
        c.key(t + 0.02, "io", **{("arm_r", "arm_l")[i % 2]: (112, 80, 140, 70)}).key(t + 0.07, "in", **{("arm_r", "arm_l")[i % 2]: (92, 80, 100, 70)})
    c.key(2.66, "io", arm_r=(96, 96, 100, 96), arm_l=(96, 96, 100, 96)).key(2.84, "snap", arm_r=(82, 0, 84, -8), arm_l=(82, 0, 84, -8), chest=(10, 0, 0), head=(-10, 0, 0), at=(0, -0.09, 0.05), **FISTS).key(3.2, "io")
    pw.impact(c, 2.85, (0, 0.95, z), GOLD, 0.66, 1.0, 48, 5)
    pw.shock(c, 2.85, (0, FLOOR, z), GOLD, 2.1, 0.7)
    ea.burst(c, 2.85, (0, FLOOR, z), 0.95, 1.2, 1.1, 5, 20)
    c.key(3.9, "io", **HOME).key(4.6)
    c.look(brows=[(0.3, 0), (0.5, -0.7), (3.0, -0.5), (3.4, 0)])
    c.view((1.0, 1), (1.7, 1.45), (3.4, 1.45), (4.0, 1))
    lamp(c, GOLD, 1.9, 3.4, (0, 1.6, 0.8), 0.4)
    c.dark((0, 0), (0.5, 0.45), (2.0, 0.55), (3.3, 0.45), (3.9, 0))
    return c.hit(0.52, 0.3, "land").hit(1.57, 0.6).hit(2.40, 0.2, "tick").hit(2.85, 1.0)


def mountain():
    """She takes off nothing, says nothing: she knocks. Three times, as one knocks at a neighbour's. What sleeps under the stage gets up, with muffs on its ears too, and does what she does."""
    c = Clip("ultimate", ("The mountain gets up", "La montagne se lève"), "ultimate", 8.6, startup=1.98, active=[(1.98, 6.2)])
    z = 1.40
    c.foe(0, z)
    c.key(0.35, "io", at=(0, -0.02, 0), head=(12, 0, 0), chest=(3, 0, 0), **EARS).key(0.80, "io", head=(15, 0, 0))
    pw.freeze(c, 0.95, (0, 0.92, -0.50), GOLD, 0.7)
    c.key(1.05, "io", arm_r=(30, 90, 30, 80), arm_l=(30, 90, 30, 80), head=(-2, 0, 0))
    for i, t in enumerate((1.22, 1.58, 1.94)):                                           # she knocks
        side = "rlr"[i]
        stomp(c, t, side, 0.12 + 0.03 * i, chest=(6, 0, 0), arm_r=(40, 100, 34, 70), arm_l=(40, 100, 34, 70), **FISTS)
        ea.listen(c, t, R_FOOT if side == "r" else L_FOOT, GOLD, 1.4 + 0.7 * i, 2, 0.10, 0.8)
        ea.burst(c, t, (0, FLOOR, -0.35), 0.5 + 0.25 * i, 0.25 + 0.12 * i, 0.8, i, 12, 0.10)
        c.hit(t, 0.25 + 0.12 * i, "land")
    for i in range(7):                                                                   # the third knock holds the rival: nobody leaves before it is awake
        a = np.radians(360 / 7 * i + 12)
        ea.raise_(c, ea.column(BASALT, TOP, i % 3), 1.98 + 0.025 * i, (0.36 * np.sin(a), 0, z + 0.36 * np.cos(a)), (0.95, 0.30 + 0.07 * (i % 3), 0.95), 4.70, (0, 50 * i, 0))
    ea.burst(c, 1.98, (0, FLOOR, z), 0.7, 0.45, 0.9, 6, 12, 0.10)
    pw.impact(c, 2.04, (0, 0.30, z), GOLD, 0.30, 0.5, 18, 5)
    B, S = np.array([0, -0.05, -1.08]), 2.35                                             # where it stands, how high it is
    body, arms = ea.giant(STONE, MOSS), {k: ea.giant_arm(STONE, MOSS, 7, k) for k in (-1, 1)}

    def shoulder(low, pitch, k):
        a, h = np.radians(pitch), 0.47 * S
        return tuple(B + [k * 0.285 * S, low + h * np.cos(a), h * np.sin(a)])
    #        time, how far under, body's pitch, arms' pitch, arms' inwards roll, ease
    way = [(2.25, -2.55, 14, -12, 6, "io"), (3.30, -0.35, 10, -18, 8, "out"), (3.60, 0.0, -2, -30, 10, "io"), (4.12, 0.05, -10, -168, 14, "io"), (4.36, 0.06, -13, -182, 14, "io"), (4.56, -0.04, 30, -64, -13, "in"), (4.66, -0.06, 32, -61, -14, "out"), (5.35, -0.05, 31, -61, -14, "io"),
           (5.95, 0.0, 4, -22, 6, "io"), (6.45, 0.0, 12, -16, 6, "io"), (7.60, -2.6, 16, -10, 4, "in")]
    c.fx(body, *[(t, tuple(B + [0, y, 0]), S, (p, 0, 0), e) for t, y, p, _, _, e in way])
    for k in (-1, 1):
        c.fx(arms[k], *[(t, shoulder(y, p, k), S, (a, 0, k * r), e) for t, y, p, a, r, e in way])
    ea.crater(c, 2.28, (0, FLOOR, -1.05), 1.05, 7.4, 1)
    for i in range(5):
        t = 2.35 + 0.22 * i
        ea.burst(c, t, (0.55 * np.sin(2.4 * i), FLOOR, -0.95 + 0.25 * np.cos(2.4 * i)), 0.7, 0.8 + 0.1 * i, 1.0, i, 14, 0.12)
        pw.dust(c, t, (0.6 * (-1) ** i, FLOOR, -0.9), DUST, 0.9, 1.2, i % 4, 10, 0.4)
    c.key(2.5, "io", at=(0, -0.04, 0), arm_r=(34, 80, 40, 60), arm_l=(34, 80, 40, 60), chest=(-4, 0, 0), head=(-8, 0, 0)).key(3.35, "io", fingers_r=OPEN, fingers_l=OPEN)
    c.key(4.05, "io", at=(0, 0.0, 0), chest=(-12, 0, 0), head=(-12, 0, 0), arm_r=(158, 40, 176, 10), arm_l=(158, 40, 176, 10), squash=0.04).key(4.36, "io", chest=(-15, 0, 0), **FISTS)
    c.key(4.56, "in", at=(0, -0.13, 0.03), chest=(26, 0, 0), hips=(16, 0, 0), head=(-26, 0, 0), arm_r=(50, 8, 36, 0), arm_l=(50, 8, 36, 0), squash=-0.08, foot_r=(-0.06, 0, -0.02, 0), foot_l=(0.06, 0, 0.02, 0)).key(4.8, "out", squash=0).key(5.25, "io")
    at = (0, FLOOR, z)
    ea.crater(c, 4.57, at, 1.25, 7.0, 2, GOLD, 0.6)
    pw.impact(c, 4.57, (0, 0.40, z), GOLD, 0.85, 1.2, 60, 9)
    pw.shock(c, 4.64, at, GOLD, 2.6, 0.8)
    ea.burst(c, 4.60, at, 1.3, 1.6, 1.4, 1, 20, 0.14)
    pw.dust(c, 4.60, at, DUST, 1.5, 1.6, 5, 11, 0.42)
    # what the blow woke: crystals, all at once
    c.key(5.50, "io", at=(0, -0.05, 0), chest=(0, 0, 0), hips=(0, 0, 0), head=(-4, 0, 0), arm_r=(40, 20, 120, -10), arm_l=(20, 60, 30, 40)).key(5.72, "snap", arm_r=(96, 10, 150, 0), fingers_r=OPEN, chest=(-6, 0, 0), squash=0.03).key(6.1, "io", squash=0)
    ea.raise_(c, ea.druse(ROSE, QUARTZ, 0), 5.70, (0, FLOOR, z), (1.15, 1.45, 1.15), 7.0, deep=1.1, quick=0.09)
    for i in range(6):
        a = np.radians(60 * i + 15)
        ea.raise_(c, ea.crystal(ROSE, QUARTZ, i % 3), 5.78 + 0.03 * i, (0.85 * np.sin(a), FLOOR - 0.02, z + 0.75 * np.cos(a)), (0.9, 0.42 + 0.10 * (i % 3), 0.9), 6.9 + 0.05 * i, (24 * np.cos(a), 0, -24 * np.sin(a)))
    c.fx(fx.orb(ROSE, False), (5.70, (0, 0.5, z), 0.2), (5.85, (0, 0.6, z), 1.25), (7.0, (0, 0.4, z), 1.0), fade=[(5.70, 0), (5.80, 0.35), (6.6, 0.22), (7.0, 0)])
    pw.impact(c, 5.76, (0, 0.72, z), ROSE, 0.95, 1.1, 60, 11)
    pw.shock(c, 5.76, at, QUARTZ, 2.3, 0.8)
    ea.burst(c, 5.76, (0, 0.5, z), 1.1, 1.0, 1.3, 7, 20, 0.07, (ROSE, QUARTZ))
    pw.rise(c, 5.8, 7.4, at, ROSE, 0.9, 1.6, 4, 34)
    c.key(6.55, "io", **dict(HOME, turn=0, head=(-16, 26, 0), chest=(-4, 8, 0), arm_l=(40, 90, 60, 80), fingers_l=OPEN)).key(7.2, "io", head=(6, 0, 0), arm_l=(20, 60, 30, 40)).key(7.9, "io", **HOME).key(8.6)       # she thanks it over her shoulder
    ea.burst(c, 7.1, (0, FLOOR, -1.0), 0.9, 0.4, 1.0, 2, 16)
    c.view((0.9, 1), (2.6, 1.9), (3.6, 2.15), (6.4, 2.1), (7.6, 1))
    c.look(lids=[(0.15, 0), (0.30, 1), (0.92, 1), (1.02, 0), (6.6, 0), (6.8, 0.6), (7.2, 0)], brows=[(1.0, 0), (1.3, -0.6), (4.8, -0.8), (5.5, -0.3), (6.2, 0)], mouth=[(4.5, 0), (4.58, 0.6), (5.0, 0), (6.6, 0), (6.8, 0.25), (7.3, 0)])
    lamp(c, GOLD, 2.6, 5.2, (0, 2.0, 1.0), 0.5)
    c.dark((0.2, 0), (0.9, 0.8), (3.6, 0.6), (5.4, 0.65), (6.6, 0.45), (7.8, 0))
    return c.hit(0.95, 0.25, "freeze").hit(2.04, 0.45).hit(3.35, 0.4, "land").hit(4.57, 1.0).hit(5.76, 0.95)


def hit():
    c = common.hit()
    ea.burst(c, 0.06, (0, FLOOR, 0), 0.5, 0.25, 0.8, 2, 10, 0.08)
    return c


def victory():
    """Somebody small has come up to see. It wears muffs. It would like to be patted."""
    c = Clip("victory", ("Victory: the little one", "Victoire : le petit caillou"), "victory", 5.6)
    x, zz = 0.40, 0.20
    m, s = ea.pebble(BASALT, MOSS), 0.30
    y = FLOOR - 0.004
    ea.burst(c, 0.50, (x, FLOOR, zz), 0.32, 0.25, 0.7, 1, 10, 0.08)
    hop = lambda t, h, yaw: [(t, (x, y, zz), s, (0, yaw, 0), "io"), (t + 0.10, (x, y - 0.0, zz), (1.12 * s, 0.84 * s, 1.12 * s), (0, yaw, 0), "io"), (t + 0.26, (x, y + h, zz), (0.94 * s, 1.08 * s, 0.94 * s), (0, yaw, 0), "out"), (t + 0.42, (x, y, zz), s, (0, yaw, 0), "in"), (t + 0.50, (x, y, zz), (1.10 * s, 0.88 * s, 1.10 * s), (0, yaw, 0), "out"), (t + 0.62, (x, y, zz), s, (0, yaw, 0), "io")]
    c.fx(m, (0.50, (x, y - 0.40, zz), s, (0, 0, 0)), (0.78, (x, y + 0.07, zz), (0.92 * s, 1.12 * s, 0.92 * s), (0, 0, 0)), (0.95, (x, y, zz), s, (0, 0, 0), "in"), (1.30, (x, y, zz), s, (0, -42, 0), "io"), *hop(1.60, 0.10, -42), *hop(2.30, 0.13, -42),
         (3.05, (x, y, zz), (1.06 * s, 0.90 * s, 1.06 * s), (0, -42, 6)), (3.35, (x, y, zz), (1.06 * s, 0.92 * s, 1.06 * s), (0, -42, -6), "io"), (3.65, (x, y, zz), (1.06 * s, 0.90 * s, 1.06 * s), (0, -42, 6), "io"), (4.0, (x, y, zz), s, (0, 0, 0), "io"), (4.85, (x, y, zz), s, (0, 0, 0)), (5.15, (x, y - 0.42, zz), s, (0, 0, 0), "in"))
    c.key(0.75, "io", head=(12, 30, 0), chest=(0, 10, 0)).key(1.5, "io", head=(16, 32, 6), chest=(4, 14, 0), arm_l=(20, 60, 40, 40))
    c.key(2.75, "io", at=(0.02, -0.075, 0.03), hips=(12, 10, 0), chest=(14, 14, -6), head=(8, 26, 8), arm_l=(52, 46, 62, 40), hand_l=(-14, 0, 0), fingers_l=OPEN, foot_r=(-0.02, 0, -0.03, 0))
    c.key(3.05, "io", arm_l=(56, 38, 64, 30)).key(3.35, "io", arm_l=(54, 52, 64, 48)).key(3.65, "io", arm_l=(56, 38, 64, 30))
    c.key(4.15, "io", **dict(HOME, head=(-2, 10, 7), chest=(-3, 0, 0), arm_l=(30, 60, 70, 20), arm_r=(20, 60, 40, 30))).key(4.8, "io", head=(4, 16, 6)).key(5.2, "io", **HOME).key(5.6)
    for t in (2.02, 2.72):
        ea.listen(c, t, (x, FLOOR, zz), GOLD, 0.7, 1, 0.1, 0.6)
    pw.rise(c, 3.0, 4.6, (x, FLOOR + 0.2, zz), ROSE, 0.16, 0.45, 3, 22)
    c.look(brows=[(0.5, 0), (0.7, 0.9), (1.4, 0.3), (4.6, 0)], lids=[(2.9, 0), (3.1, 0.7), (4.4, 0.7), (4.6, 0)], mouth=[(0.55, 0), (0.7, 0.35), (1.1, 0), (3.0, 0), (3.2, 0.25), (4.3, 0)])
    c.dark((0, 0), (0.6, 0.3), (4.5, 0.3), (5.2, 0))
    return c.hit(0.52, 0.15, "tick").hit(2.02, 0.08, "tick").hit(2.72, 0.1, "tick")


def sign(c, t):
    ea.listen(c, t, (0, FLOOR, 0), GOLD, 1.6, 2, 0.14, 0.8)
    ea.burst(c, t, (0, FLOOR, 0), 0.7, 0.45, 1.0, 1, 14)


LOOK = dict(colours=(GOLD, ROSE), floor=FLOOR, dust=DUST, sign=sign, tall=1.05, pose=dict(ROOTED, chest=(-4, 0, 0), **SIDES))


def clips():
    return [idle(), entrance(), rider(), geode(), stairs(), combo(), forest(), organ(), mountain(), hit(), scout.down(), victory()]
