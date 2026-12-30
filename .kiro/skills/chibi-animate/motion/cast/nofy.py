"""Nofy, "dream" (generation 18): she wears the other world on her forehead and lends it. Whoever stands before her sees frames, rooms, three of her; nothing of it was ever there, and it hurts all the same.
What was looked at first is the common grammar of illusions in films and games (believe first, doubt after; copies; a room that turns; glass that breaks when it is over) and the real gestures of
somebody in a headset (swipe, pinch, push a window away) - nobody's technique, sign, eye or pose was taken. Places in GLB units, read on `cast/gen18_wear.py`; the body is the scouts'."""
import numpy as np

from .. import dream as dr
from .. import fx
from .. import powers as pw
from ..clip import Clip
from ..hands import Hand
from . import common, scout
from .scout import FIST, FLOOR, OPEN, POINT, SOFT, lamp

CYAN, VIOLET, ROSE, ICE, DEEP, WHITE = dr.CYAN, dr.VIOLET, dr.ROSE, dr.ICE, dr.DEEP, fx.lin(236, 236, 246)
SKELETON = dict(scout.SKELETON, stance={}, extra=[
    ("mane", "head", (0, 0.86, -0.18), (0, 0.67, -0.17)), ("lock_r", "head", (-0.17, 0.80, 0.03), (-0.14, 0.665, 0.05)), ("lock_l", "head", (0.17, 0.80, 0.03), (0.14, 0.665, 0.05))])
HANDS = {s: Hand((k * 0.204, 0.442, 0.013), scout.TURN[k], 0.00107, k) for s, k in (("r", -1), ("l", 1))}
SPRINGS = [("mane", 4.0, 5.0, 70.0, 12), ("lock_r", 5.0, 5.0, 70.0, 12), ("lock_l", 5.0, 5.0, 70.0, 12)]
SIDE_LOCKS = "0123456"
PARTS = [*(("hair_%s%s" % (s, i), "~head lock_" + s) for s in "rl" for i in SIDE_LOCKS), *(("hair_in_%s%s" % (s, i), "~head lock_" + s) for s in "rl" for i in "012"), ("hair_w[rl]", "=head"), ("hair_f*", "=head"), ("hair_tf*", "=head"),
         ("hair_[rl]*", "~head mane"), ("hair_in_*", "~head mane"), ("hair_t*", "~head mane"), ("hair", "~head mane"), ("hat_*", "=head"), ("hand_r", "~hand_r"), ("hand_l", "~hand_l"), ("plinth", "=root"), ("head", "~neck"),
         ("shoes_sole_r", "=foot_r"), ("shoes_sole_l", "=foot_l"), ("shoes_ray_r", "=foot_r"), ("shoes_ray_l", "=foot_l"), ("shoes_*", "~legs"), ("bottom_*", "~legs"), ("top_suit", "~trunk"),
         ("top_cloth", "~arms"), ("top_cuff_r", "=fore_r"), ("top_cuff_l", "=fore_l"), ("top_cuffray_r", "=fore_r"), ("top_cuffray_l", "=fore_l"), ("top_collar", "=chest"), ("top_hem", "on top_cloth"), ("top_*", "on top_suit"), ("*", "=head")]
FACE = dict(mouth=(0.0, 0.783, 0.036), lids=(fx.lin(112, 78, 168)[:3], fx.lin(66, 52, 140)[:3]))
SEW = dict(top_cloth={})                                                                # sleeves that hang against the side: unpicked (`seams`)
HOME = dict(common.STRAIGHT, fingers_l="rest", fingers_r="rest")
PALM_R = dict(arm_r=(86, 8, 90, 4), hand_r=(-58, 0, 0), fingers_r=OPEN)
PALMS = dict(PALM_R, arm_l=(86, 8, 90, 4), hand_l=(-58, 0, 0), fingers_l=OPEN)
TEMPLE = dict(arm_r=(66, 96, 156, 40), hand_r=(0, 0, 0), fingers_r=POINT)                # two fingers on the disc: she switches it on
WIDE = dict(arm_r=(84, 84, 96, 70), arm_l=(84, 84, 96, 70), fingers_r=OPEN, fingers_l=OPEN)
CALM = dict(arm_r=(24, 60, 40, 40), arm_l=(24, 60, 40, 40), fingers_r=SOFT, fingers_l=SOFT)
EYES = (0.0, 0.94, 0.20)                                                                 # where her band looks from
GUARD, PUSH = "nofy_guard", "nofy_push"                                                   # her copies (`dream.freeze`)
FLAT = (90, 0, 0)


def ring(c, t0, t1, y0, y1, at=(0, 0), size=0.42, colour=CYAN, ease="lin"):
    """The line of a scanner that passes over somebody."""
    x, z = at
    c.fx(dr.frame(colour, 6, 0.030, 1.0, False), (t0, (x, y0, z), size, FLAT), (t1, (x, y1, z), size, FLAT, ease), fade=[(t0, 0), (t0 + 0.05, 1), (t1 - 0.05, 1), (t1, 0)])


def switch(c, t, power=0.5):
    """The band wakes: a flash that runs out of its edge."""
    c.fx(dr.ringed(CYAN), (t, (0, 0.92, 0.02), 0.22, FLAT), (t + 0.45, (0, 0.92, 0.02), 0.62, (90, 0, 120)), fade=[(t, 1), (t + 0.2, 0.8), (t + 0.45, 0)])
    c.light(CYAN, (t, (0, 1.25, 0.8), 0), (t + 0.08, (0, 1.25, 0.8), power), (t + 0.5, (0, 1.25, 0.8), 0))


def idle():
    """She stands in this world, and looks into the other one: a window opens before her hand, she sends it away."""
    c = common.idle(("Guard: she reads the other world", "Garde : elle lit l'autre monde"))
    c.key(0.9, "io", arm_l=(46, 34, 92, 12), hand_l=(-30, 0, 0), fingers_l=POINT).key(1.55, "io", arm_l=(50, 20, 94, -4)).key(1.85, "out", arm_l=(52, 58, 90, 56), fingers_l=OPEN).key(2.3, "io").key(3.1, "io", arm_l="rest", hand_l="rest", fingers_l="rest")
    c.keys.sort(key=lambda k: k[0])
    p = (0.20, 0.60, 0.40)
    m = dr.frame(CYAN, 4, 0.045, 1.45)
    c.fx(m, (0.75, p, (0.01, 0.075, 0.075)), (0.98, p, 0.075, (0, 14, 0), "over"), (1.60, p, 0.075, (0, 14, 0)), (2.0, (0.52, 0.62, 0.34), 0.060, (0, 40, 0), "out"), fade=[(0.75, 0), (0.85, 0.9), (1.6, 0.9), (2.0, 0)])
    c.fx(dr.bars(ICE, 9, 5), (0.95, (0.20, 0.55, 0.40), (0.07, 0.10, 1), (0, 14, 0)), (1.6, (0.20, 0.55, 0.40), (0.07, 0.10, 1), (0, 14, 0)), (2.0, (0.52, 0.575, 0.34), (0.05, 0.09, 1), (0, 40, 0), "out"), fade=[(0.95, 0), (1.05, 0.75), (1.6, 0.75), (1.95, 0)])
    return c


def entrance():
    """She loads. First the ground, line by line; then a drawing of her, from the feet up; then the scanner passes, and she is there."""
    c = Clip("entrance", ("Entrance: she loads", "Entrée : elle se charge"), "entrance", 4.6)
    c.keys = [(0, dict(grow=-1, **CALM, head=(10, 0, 0)), "io")]
    dr.ground(c, 0.05, 4.0, (0, FLOOR, 0), 1.25)
    c.fx(dr.ghost(GUARD, CYAN, VIOLET), (0.45, (0, 0, 0), 1), (2.12, (0, 0, 0), 1), draw=[(0.45, -1, 0), (1.45, -1, 1.05)], fade=[(0.45, 0.9), (1.95, 1), (2.12, 0)])
    ring(c, 0.45, 1.45, 0.06, 1.22, colour=ICE)
    c.fx(dr.voxels(60, 1), (0.5, (0, 0.05, 0), (0.55, 0.9, 0.55)), (1.9, (0, 0.12, 0), (0.36, 1.1, 0.36), (0, 130, 0), "io"), (2.7, (0, 0.30, 0), (0.75, 1.2, 0.75), (0, 220, 0), "out"), fade=[(0.5, 0), (0.8, 0.9), (2.0, 1), (2.7, 0)])
    c.key(1.88, "hold", grow=-1).key(1.94, "hold", grow=0)
    ring(c, 1.55, 2.05, 1.25, 0.05, size=0.50, ease="io")
    dr.glitch(c, 1.90, (0, 0.06, 0.24), (0.42, 1.1, 1), CYAN, 2, 0.20)
    pw.shock(c, 2.02, (0, FLOOR, 0), CYAN, 1.5)
    c.key(2.35, "io", head=(4, 0, 0)).key(2.75, "over", head=(-3, 0, 5), chest=(-3, 0, 0), arm_r=(30, 80, 60, 60), arm_l=(30, 80, 60, 60), fingers_r=OPEN, fingers_l=OPEN)
    switch(c, 2.62, 0.55)
    c.key(3.4, "io").key(4.0, "io", **HOME).key(4.6)
    c.look(lids=[(0, 1), (2.45, 1), (2.66, 0)], mouth=[(2.8, 0), (3.0, 0.15), (3.5, 0)])
    lamp(c, CYAN, 0.5, 2.4, (0, 1.4, 1.0), 0.5)
    c.dark((0, 0.6), (2.2, 0.7), (3.4, 0.35), (4.2, 0))
    c.view((0, 1.1), (3.0, 1.0))
    return c.hit(0.45, 0.12, "tick").hit(1.93, 0.45, "flare").hit(2.62, 0.2, "tick")


def three():
    """Three of her walk in, from three sides. They meet where one stands; the two who were not there go into her."""
    c = Clip("entrance_2", ("Entrance: three of her", "Entrée : elles sont trois"), "entrance", 4.4)
    far, t1 = -1.25, 2.05
    c.keys = [(0, dict(slide=(0, far), **CALM), "io")]
    c.key(t1, "lin", slide=(0, 0)).go(0, t1, (0, far), (0, 0), 5, moving=True)
    for k in (-1, 1):
        a = (1.45 * k, 0.15)
        m = dr.ghost(GUARD, CYAN if k < 0 else VIOLET, VIOLET if k < 0 else ROSE)
        n = 5
        keys = []
        for i in range(2 * n + 1):                                                      # she walks as light does: a step is a rise and a fall
            u = i / (2 * n)
            keys.append((0.05 + (t1 - 0.05) * u, (a[0] * (1 - u), 0.018 * (i % 2), a[1] * (1 - u)), 1, (0, -90 * k * (1 - u) ** 0.6, 2.0 * (-1) ** (i // 2) * (i % 2)), "io"))
        c.fx(m, *keys, (t1 + 0.22, (0, 0, 0), (1.10, 1.04, 1.10), (0, 0, 0), "out"), fade=[(0.05, 0), (0.3, 1), (t1, 1), (t1 + 0.22, 0)])
    dr.ground(c, 0.0, 3.6, (0, FLOOR, 0), 1.5)
    pw.shock(c, t1 + 0.02, (0, FLOOR, 0), CYAN, 1.6)
    dr.glitch(c, t1, (0, 0.06, 0.22), (0.5, 1.1, 1), ROSE, 4, 0.20)
    c.light(ICE, (t1 - 0.02, (0, 1.2, 0.9), 0), (t1 + 0.05, (0, 1.2, 0.9), 0.8), (t1 + 0.6, (0, 1.2, 0.9), 0))
    c.key(t1 + 0.15, "out", at=(0, -0.025, 0), squash=-0.03).key(t1 + 0.55, "io", at=(0, 0, 0), squash=0, head=(0, 20, 3)).key(t1 + 0.95, "io", head=(0, -20, -3))        # and the others?
    c.key(3.45, "over", head=(-3, 0, 5), chest=(-3, 0, 0), arm_l=(30, 80, 100, 40), hand_l=(-20, 0, 0), fingers_l=OPEN).key(3.9, "io", **HOME).key(4.4)
    c.view((0, 1.4), (2.0, 1.25), (3.2, 1))
    c.dark((0, 0.6), (2.0, 0.6), (3.6, 0))
    return c.hit(t1, 0.5, "flare")


def hatch():
    """Butterflies, one after the other, then all of them; they close into somebody, and let her go."""
    c = Clip("entrance_3", ("Entrance: a thousand wings", "Entrée : mille ailes"), "entrance", 4.8)
    c.keys = [(0, dict(grow=-1, at=(0, 0.10, 0), tuck=1, head=(16, 0, 0), arm_r=(40, 0, 120, -40), arm_l=(40, 0, 120, -40), fingers_r=SOFT, fingers_l=SOFT), "io")]
    for i, (a, h) in enumerate(((-70, 1.1), (40, 0.8), (150, 1.2), (250, 0.5), (0, 0.4))):
        q = np.radians(a)
        way = [(r * np.sin(q + d), y, r * np.cos(q + d)) for r, d, y in ((1.5, 0, h), (0.95, 0.5, h + 0.15), (0.60, 1.3, 0.9 - 0.08 * i), (0.30, 2.4, 0.7), (0.05, 3.1, 0.6))]
        dr.flutter(c, 0.05 + 0.10 * i, 1.55 + 0.05 * i, way, (VIOLET, CYAN, ROSE)[i % 3], (ROSE, ICE, VIOLET)[i % 3], 0.115)
    m = dr.swarm(VIOLET, ROSE, 7, 0, 0.20), dr.swarm(CYAN, VIOLET, 7, 1, 0.20)
    for k, s in enumerate(m):
        w = (-1) ** k
        c.fx(s, (0.7, (0, 0.62, 0), (1.5, 0.9, 1.5), (0, 0, 0)), (1.72, (0, 0.62, 0), (0.34, 0.58, 0.34), (0, 260 * w, 0), "io"), (2.0, (0, 0.64, 0), (0.30, 0.60, 0.30), (0, 320 * w, 0), "lin"), (3.3, (0, 1.05, 0), (1.7, 1.2, 1.7), (0, 520 * w, 0), "out"), fade=[(0.7, 0), (1.2, 1), (2.4, 1), (3.3, 0)])
    c.fx(fx.orb(VIOLET, False), (1.3, (0, 0.62, 0), 0.1), (1.85, (0, 0.62, 0), (0.50, 0.75, 0.50)), (2.3, (0, 0.62, 0), 0.9), fade=[(1.3, 0), (1.85, 0.8), (2.3, 0)])
    c.key(1.84, "hold", grow=-1).key(1.96, "out", grow=0, at=(0, 0.13, 0)).key(2.12, "snap", arm_r=(100, 80, 116, 70), arm_l=(100, 80, 116, 70), chest=(-10, 0, 0), head=(-8, 0, 0), fingers_r=OPEN, fingers_l=OPEN)
    c.key(2.75, "io", at=(0, 0.06, 0)).key(3.05, "in", at=(0, -0.04, 0), tuck=0, chest=(2, 0, 0), head=(2, 0, 0), arm_r=(50, 80, 60, 70), arm_l=(50, 80, 60, 70), squash=-0.05).key(3.3, "out", squash=0, at=(0, 0, 0)).key(4.1, "io", **HOME).key(4.8)
    pw.shock(c, 1.98, (0, FLOOR, 0), ROSE, 1.6)
    pw.rise(c, 1.9, 3.6, (0, FLOOR, 0), VIOLET, 0.7, 1.4, 2, 26)
    c.look(lids=[(0, 1), (2.0, 1), (2.2, 0)], mouth=[(2.3, 0), (2.6, 0.2), (3.2, 0)])
    lamp(c, VIOLET, 1.2, 3.0, (0, 1.4, 1.0), 0.6)
    c.view((0, 1.25), (3.0, 1.15), (3.8, 1))
    c.dark((0, 0.55), (2.0, 0.65), (3.6, 0.2), (4.2, 0))
    return c.hit(1.97, 0.4, "flare").hit(3.06, 0.15, "land")


def corridor():
    """A corridor of frames that is longer than the stage is deep. She walks down it; each one closes behind her."""
    c = Clip("entrance_4", ("Entrance: the corridor", "Entrée : le couloir"), "entrance", 4.8)
    far, t0, t1 = -1.55, 0.55, 2.95
    c.keys = [(0, dict(grow=-1, slide=(0, far), **CALM), "io"), (t0 - 0.05, dict(grow=-0.9), "hold")]
    c.key(t0 + 0.12, "out", grow=0).key(t1, "lin", slide=(0, 0)).go(t0, t1, (0, far), (0, 0), 6)
    for k in range(6):
        z = far - 0.10 + 0.30 * k
        a, gone = 0.05 + 0.07 * k, t0 + (t1 - t0) * (z - far + 0.22) / -far
        at = (0, FLOOR + 0.66, z)
        s = 0.62
        c.fx(dr.frame((CYAN, VIOLET, ROSE)[k % 3], 4, 0.024, 0.72), (a, at, (0.02, s, s)), (a + 0.3, at, s, (0, 0, 0), "over"), (gone, at, s, (0, 0, 0)), (gone + 0.28, at, (1.25 * s, 0.02, s), (0, 0, 0), "in"), fade=[(a, 0), (a + 0.15, 1), (gone, 1), (gone + 0.28, 0)])
    c.fx(fx.orb(ICE, False), (0.1, (0, 0.7, far - 0.35), 0.1), (0.5, (0, 0.7, far - 0.35), (0.42, 0.62, 0.1)), (1.2, (0, 0.7, far - 0.35), (0.42, 0.62, 0.1)), (1.7, (0, 0.7, far - 0.35), 0.02), fade=[(0.1, 0), (0.5, 0.85), (1.2, 0.6), (1.7, 0)])
    dr.ground(c, 0.0, 4.0, (0, FLOOR, 0), 1.3)
    c.light(ICE, (0.2, (0, 1.2, far + 0.6), 0), (0.7, (0, 1.2, far + 0.6), 0.6), (2.0, (0, 1.3, -0.1), 0.5), (3.0, (0, 1.3, 0.9), 0.3), (3.6, (0, 1.3, 0.9), 0))
    c.key(3.35, "over", **dict(HOME, chest=(-3, 0, 0), head=(-3, 0, -4), **TEMPLE))
    switch(c, 3.32, 0.5)
    c.key(3.85, "io").key(4.35, "io", **HOME).key(4.8)
    c.view((0, 1.35), (2.6, 1.2), (3.6, 1))
    c.dark((0, 0.65), (2.8, 0.55), (4.2, 0))
    return c.hit(t0, 0.2, "flare").hit(3.32, 0.2, "tick")


def combo():
    """She sends a window away with the back of the hand; the blow comes from another one of her, behind; then she pulls a box out of the air and shuts it on what is in it."""
    c = Clip("combo", ("Combo: swipe, elsewhere, shut", "Combo : glisse, ailleurs, referme"), "attack", 3.4, active=[(0.44, 0.60), (1.16, 1.34), (2.18, 2.42)])
    z = 0.95
    c.foe(0, z)
    c.key(0.22, "io", hips=(0, 16, 0), chest=(0, 24, 0), head=(0, -36, 0), at=(0.0, -0.03, -0.02), arm_r=(74, -20, 92, -52), arm_l=(30, 60, 60, 40), fingers_r=OPEN, foot_l=(0.02, 0, 0.05, 0), foot_r=(-0.03, 0, -0.03, 0))
    m = dr.pane(CYAN, VIOLET, 0.0, 1)
    c.fx(m, (0.12, (0.14, 0.66, 0.36), 0.02), (0.26, (0.12, 0.66, 0.36), (0.26, 0.20, 0.2), (0, 20, 0), "over"), (0.34, (0.10, 0.66, 0.38), (0.26, 0.20, 0.2), (0, 20, 0)), (0.46, (0, 0.66, z - 0.10), (0.30, 0.24, 0.2), (0, -4, 0), "in"), fade=[(0.12, 0), (0.22, 1), (0.46, 1)])
    c.key(0.44, "snap", hips=(4, -14, 0), chest=(2, -24, 0), head=(-2, 36, 0), at=(0, -0.03, 0.04), arm_r=(88, 50, 92, 66)).key(0.58, "lin")
    dr.shatter(c, 0.455, 0.46, (0, 0.66, z - 0.10), (0.30, 0.24, 0.3), (CYAN, VIOLET), (0, 180, 0), 1, 0.001, 0.8)
    # the second one of her
    dr.copy(c, PUSH, 0.78, 1.62, (0.10, z + 0.92), (0, z + 0.50), 180, (VIOLET, ROSE), "out", build=0.16)
    dr.glitch(c, 0.76, (0.08, 0.06, z + 0.85), (0.34, 1.0, 1), ROSE, 1, 0.16)
    c.key(0.92, "io", hips=(0, 0, 0), chest=(-2, 0, 0), head=(0, 0, 6), arm_r=(40, 60, 100, 20), hand_r=(-20, 0, 0), arm_l=(24, 60, 40, 40), fingers_r=POINT, at=(0, 0, 0)).key(1.16, "snap", arm_r=(70, 20, 120, 0), fingers_r=OPEN, head=(0, 0, 9), chest=(-4, 0, 0))        # a snap of the fingers; she does not even look
    pw.impact(c, 1.20, (0, 0.64, z + 0.12), ROSE, 0.44, 0.9, 30, 2)
    pw.shock(c, 1.20, (0, 0.64, z + 0.10), VIOLET, 0.75, 0.4, FLAT)
    # the box
    c.key(1.60, "io", at=(0, -0.05, 0), hips=(4, 0, 0), chest=(6, 0, 0), head=(-6, 0, 0), arm_r=(70, 20, 90, -14), arm_l=(70, 20, 90, -14), hand_r=(0, 0, 0), hand_l=(0, 0, 0), fingers_r=OPEN, fingers_l=OPEN)
    c.key(1.84, "snap", **WIDE, chest=(-8, 0, 0), at=(0, -0.03, 0)).key(2.06, "lin")
    b = dr.box(CYAN, 0.020)
    y = 0.60
    c.fx(b, (1.60, (0, 0.62, 0.42), 0.02), (1.72, (0, 0.62, 0.5), 0.12, (0, 30, 0)), (1.92, (0, y, z), (0.52, 0.58, 0.52), (0, 90, 0), "out"), (2.10, (0, y, z), (0.52, 0.58, 0.52), (0, 90, 0)), (2.20, (0, y, z), (0.24, 0.40, 0.24), (0, 90, 0), "in"), (2.24, (0, y, z), (0.24, 0.40, 0.24), (0, 90, 0)), fade=[(1.60, 0), (1.70, 1), (2.24, 1)])
    c.key(2.18, "snap", arm_r=(84, -4, 88, -16), arm_l=(84, -4, 88, -16), chest=(12, 0, 0), hips=(6, 0, 0), head=(-14, 0, 0), at=(0, -0.09, 0.05), **dict(fingers_r=FIST, fingers_l=FIST)).key(2.5, "lin")
    for k, turn in enumerate(((0, 0, 0), (0, 90, 0), (0, 45, 0))):
        c.fx(dr.pane((CYAN, VIOLET, ROSE)[k], (VIOLET, ROSE, ICE)[k], 0.5, k), (2.22, (0, y, z), 0.24, turn), (2.45, (0, y, z), 0.72, turn), (3.0, (0, y - 0.3, z), 0.92, (12, turn[1], 8), "lin"), fade=[(2.22, 1), (2.5, 0.9), (3.0, 0)])
    pw.impact(c, 2.22, (0, y + 0.05, z), CYAN, 0.36, 1.0, 40, 5)
    pw.shock(c, 2.22, (0, FLOOR, z), CYAN, 1.5)
    c.key(2.95, "io", **HOME).key(3.4)
    c.view((0.6, 1), (1.1, 1.18), (2.4, 1.18), (3.0, 1))
    c.dark((0, 0), (0.4, 0.35), (2.3, 0.5), (3.0, 0))
    return c.hit(0.46, 0.45).hit(1.20, 0.55).hit(2.21, 1.0)


def lend():
    """Try it on. Two fingers at her temple; the light of her band leaves her brow, crosses the stage and sits down on the other one's eyes. From there on, the floor is no longer sure."""
    c = Clip("power_1", ("Try it on", "Essaie-le"), "power", 4.8, active=[(1.12, 3.35)])
    z = 1.15
    c.foe(0, z)
    c.key(0.34, "io", at=(0, -0.01, 0), chest=(-2, 0, 0), head=(6, 0, 4), arm_l=(20, 60, 30, 40), **TEMPLE).key(0.62, "lin")
    switch(c, 0.40, 0.55)
    v = dr.visor(CYAN, WHITE, DEEP)
    c.key(0.86, "snap", chest=(4, -10, 0), hips=(2, -6, 0), head=(0, 14, 0), arm_r=(88, 6, 96, 0), hand_r=(-30, 0, 0), fingers_r=OPEN, at=(0, -0.03, 0.03)).key(1.15, "lin")
    eyes = (0, 0.87, z + 0.02)
    c.fx(v, (0.62, (0, 0.93, 0.10), 0.20), (0.80, (0, 1.00, 0.40), 0.21, (8, 60, 0), "out"), (1.10, (eyes[0], eyes[1] + 0.03, eyes[2] - 0.02), 0.235, (0, 180, 0), "in"), (1.16, eyes, 0.225, (0, 180, 0)), (3.28, eyes, 0.225, (0, 180, 0)), (3.36, eyes, 0.30, (0, 180, 0), "out"), fade=[(0.62, 0), (0.70, 1), (3.30, 1), (3.36, 0)])
    pw.impact(c, 1.12, (0, 0.88, z - 0.24), CYAN, 0.26, 0.6, 18, 3)
    # what they see: they fall through frames while they stand still
    c.key(1.55, "io", hips=(0, 0, 0), chest=(-4, 0, 0), head=(-2, 0, 0), arm_r=(60, 40, 120, 10), arm_l=(60, 40, 120, 10), hand_r=(0, 0, 0), fingers_r=OPEN, fingers_l=OPEN, at=(0, 0, 0))
    dr.ground(c, 1.12, 3.7, (0, FLOOR, z), 1.15, VIOLET, 1.0, 200)
    dr.tunnel(c, 1.25, 3.15, (0, FLOOR, z), 6, 0.52)
    for k in range(3):                                                                  # her hands turn it, as one turns a dial
        t = 1.75 + 0.36 * k
        c.key(t, "io", arm_r=(60 + 14 * (-1) ** k, 40, 116, 10), arm_l=(60 - 14 * (-1) ** k, 40, 116, 10), chest=(-4, 0, 4 * (-1) ** k), head=(-2, 0, -4 * (-1) ** k))
    for k, (x, h) in enumerate(((-0.52, 0.35), (0.50, 0.75), (-0.42, 1.02))):            # small things of the stage that leave the ground
        c.fx(dr.box((ROSE, CYAN, VIOLET)[k], 0.05, 0.5), (1.45 + 0.2 * k, (x, FLOOR, z), 0.01), (1.95 + 0.2 * k, (x, h, z), 0.075, (40, 90, 20)), (3.15, (0.8 * x, h + 0.2, z), 0.085, (160, 330, 80), "lin"), (3.30, (0, 0.65, z), 0.02, (200, 400, 90), "in"), fade=[(1.45 + 0.2 * k, 0), (1.7 + 0.2 * k, 1), (3.2, 1), (3.30, 0)])
    pw.impact(c, 2.10, (0, 0.45, z - 0.12), VIOLET, 0.34, 0.5, 18, 6)
    c.key(2.98, "io", arm_r=(96, 60, 130, 50), arm_l=(96, 60, 130, 50), chest=(-8, 0, 0), head=(-2, 0, 0)).key(3.24, "snap", arm_r=(78, -4, 84, -20), arm_l=(78, -4, 84, -20), chest=(10, 0, 0), head=(-10, 0, 0), at=(0, -0.07, 0.03), fingers_r=FIST, fingers_l=FIST).key(3.5, "lin")
    dr.shatter(c, 3.27, 3.28, (0, 0.72, z - 0.16), 0.52, (VIOLET, CYAN), (0, 180, 0), 3, 0.001, 1.0, 1.6, 0.9)
    pw.shock(c, 3.30, (0, FLOOR, z), ROSE, 1.9, 0.7)
    c.key(4.15, "io", **HOME).key(4.8)
    c.look(lids=[(0.30, 0), (0.42, 0.55), (0.62, 0.55), (0.72, 0)], brows=[(0.7, 0), (0.9, -0.5), (3.3, -0.4), (3.8, 0)])
    c.view((0.7, 1), (1.4, 1.5), (3.4, 1.5), (4.1, 1))
    lamp(c, VIOLET, 1.3, 3.2, (0, 1.5, 0.7), 0.45)
    c.dark((0, 0), (0.5, 0.45), (1.5, 0.7), (3.2, 0.7), (4.0, 0))
    return c.hit(0.40, 0.15, "tick").hit(1.13, 0.35).hit(2.10, 0.35).hit(3.28, 1.0)


def room():
    """The room that is not there. Four walls stand up out of the ground round the other one, line by line; she tilts her head, and the room turns over. Then she folds it, as one folds a letter."""
    c = Clip("power_2", ("The room that isn't there", "La chambre qui n'existe pas"), "power", 5.0, active=[(1.02, 3.42)])
    z, r, h = 1.15, 0.62, 0.66
    c.foe(0, z)
    c.key(0.30, "io", at=(0, -0.05, 0), hips=(6, 0, 0), chest=(8, 0, 0), head=(-4, 0, 0), arm_r=(40, 20, 60, 0), arm_l=(40, 20, 60, 0), hand_r=(0, 0, 0), fingers_r=OPEN, fingers_l=OPEN).key(0.46, "lin")
    dr.ground(c, 0.40, 3.55, (0, FLOOR, z), 1.05, CYAN, 1.0)
    c.key(0.98, "out", at=(0, 0.0, 0), hips=(0, 0, 0), chest=(-6, 0, 0), arm_r=(118, 40, 140, 30), arm_l=(118, 40, 140, 30))
    w = dr.wall(CYAN, 5, 6, 0.009), dr.wall(VIOLET, 5, 6, 0.009)
    for k in range(4):                                                                  # hinged on the ground, they come up to stand
        a = 90 * k
        q = np.radians(a)
        o = np.array([np.sin(q), 0, np.cos(q)])
        at = lambda d, y=FLOOR: tuple(np.array([0, y, z]) + o * d)
        s = (r, h, r)
        c.fx(w[k % 2], (0.70, at(r), s, (88, a, 0)), (1.05 + 0.05 * k, at(r), s, (0, a, 0), "over"), (3.10, at(r), s, (0, a, 0)), (3.40, at(0.10), (0.5 * r, 0.75 * h, r), (0, a, 0), "in"), draw=[(0.70, -1, 0), (1.10, -1, 1.05)], fade=[(0.70, 1), (3.38, 1), (3.40, 0)])
    pw.impact(c, 1.10, (0, 0.55, z - 0.20), CYAN, 0.30, 0.5, 14, 1)
    # and it turns over
    c.key(1.45, "io", head=(0, 0, 0), arm_r=(90, 40, 100, 30), arm_l=(90, 40, 100, 30), chest=(-2, 0, 0)).key(2.0, "io", head=(0, 0, 16), chest=(0, 0, 8), arm_r=(130, 60, 150, 50), arm_l=(50, 60, 70, 50)).key(2.55, "io", head=(0, 0, -14), chest=(0, 0, -8), arm_r=(50, 60, 70, 50), arm_l=(130, 60, 150, 50))
    c.fx(dr.box(ICE, 0.012, 0.55), (1.30, (0, 0.70, z), 0.02), (1.60, (0, 0.70, z), 0.56, (0, 0, 0), "over"), (2.0, (0, 0.70, z), 0.56, (0, 0, 40), "io"), (2.65, (0, 0.70, z), 0.56, (0, 90, 180), "io"), (3.10, (0, 0.70, z), 0.56, (90, 180, 180), "io"), (3.40, (0, 0.62, z), 0.10, (140, 270, 180), "in"), fade=[(1.30, 0), (1.5, 0.9), (3.30, 1), (3.40, 0)])
    for k in range(4):                                                                  # what stands on the floor falls to the ceiling, and comes back
        q = np.radians(90 * k + 40)
        x, zz = 0.36 * np.sin(q), z + 0.36 * np.cos(q)
        c.fx(dr.box((CYAN, ROSE)[k % 2], 0.06), (1.25, (x, FLOOR + 0.06, zz), 0.02), (1.45, (x, FLOOR + 0.06, zz), 0.055), (1.70 + 0.05 * k, (x, FLOOR + 0.06, zz), 0.055), (2.25 + 0.05 * k, (x, 1.22, zz), 0.055, (180, 60, 0), "in"), (2.60 + 0.05 * k, (x, 1.22, zz), 0.055, (180, 60, 0)), (3.05, (x, 0.2, zz), 0.055, (360, 120, 0), "in"), (3.38, (0, 0.6, z), 0.02, (400, 160, 0), "in"), fade=[(1.25, 0), (1.45, 1), (3.2, 1), (3.38, 0)])
    pw.impact(c, 2.28, (0, 0.95, z - 0.10), VIOLET, 0.36, 0.6, 20, 4)
    c.key(2.95, "io", head=(0, 0, 0), chest=(-8, 0, 0), arm_r=(94, 80, 100, 76), arm_l=(94, 80, 100, 76), at=(0, -0.02, 0)).key(3.40, "in", arm_r=(82, 2, 88, -8), arm_l=(82, 2, 88, -8), hand_r=(-40, 0, 0), hand_l=(-40, 0, 0), chest=(10, 0, 0), head=(-10, 0, 0), at=(0, -0.08, 0.05)).key(3.68, "lin")       # her palms meet, and so do the walls
    pw.impact(c, 3.41, (0, 0.66, z), CYAN, 0.40, 1.0, 44, 7)
    pw.shock(c, 3.41, (0, FLOOR, z), CYAN, 2.0, 0.7)
    for k in range(2):
        c.fx(dr.pane((CYAN, VIOLET)[k], (VIOLET, ICE)[k], 0.5, k), (3.41, (0, 0.66, z), 0.24, (0, 90 * k + 45, 0)), (3.65, (0, 0.68, z), 0.85, (0, 90 * k + 45, 0)), (4.25, (0, 0.35, z), 1.05, (10, 90 * k + 45, 6), "lin"), fade=[(3.41, 1), (3.7, 0.9), (4.25, 0)])
    c.key(4.35, "io", **HOME).key(5.0)
    c.look(brows=[(0.3, 0), (0.6, -0.5), (3.4, -0.6), (3.9, 0)])
    c.view((0.5, 1), (1.2, 1.55), (3.6, 1.55), (4.3, 1))
    lamp(c, CYAN, 1.0, 3.2, (0, 1.6, 0.7), 0.45)
    c.dark((0, 0), (0.6, 0.55), (3.3, 0.7), (4.2, 0))
    return c.hit(1.10, 0.4).hit(2.28, 0.4).hit(3.41, 1.0)


def dream():
    """You never took it off. The lens opens behind her and looks; the ground is a grid; they are six round you, and each of them strikes. Then the sky breaks like a window, and there was only one, who has not moved."""
    c = Clip("ultimate", ("You never took it off", "Tu ne l'as jamais enlevé"), "ultimate", 9.4, startup=1.92, active=[(1.92, 7.2)])
    z = 1.35
    c.foe(0, z)
    c.key(0.42, "io", at=(0, -0.01, 0), chest=(2, 0, 0), head=(12, 0, 0), arm_l=(20, 60, 30, 40), **TEMPLE).key(0.95, "lin")
    pw.freeze(c, 0.98, (0, 0.95, -0.55), CYAN, 0.8)
    c.key(1.16, "snap", head=(-4, 0, 0), chest=(-5, 0, 0)).key(1.5, "io", arm_r=(60, 80, 84, 60), arm_l=(60, 80, 84, 60), hand_r=(0, 0, 0), fingers_r=OPEN, fingers_l=OPEN, at=(0, 0, 0))
    dr.ground(c, 1.0, 7.25, (0, FLOOR, 0.5), 2.6, CYAN, 1.0, 40)
    # the lens
    e, s = (0, 1.42, -0.95), 0.92
    c.fx(dr.lens(CYAN, VIOLET, 8, 0.34), (1.20, e, (1.1 * s, 0.01, s), (0, 0, 0)), (1.62, e, s, (0, 0, 20), "over"), (1.95, e, s, (0, 0, 60), "io"), (6.9, e, s, (0, 0, -260), "lin"), (7.2, e, (1.1 * s, 0.01, s), (0, 0, -260), "in"), fade=[(1.20, 0), (1.35, 1), (7.0, 1), (7.2, 0)])
    c.fx(dr.lens(VIOLET, ROSE, 8, 0.34), (1.45, (0, e[1], e[2] - 0.03), 0.30 * s), (1.95, (0, e[1], e[2] - 0.03), 0.62 * s, (0, 0, -90), "over"), (4.5, (0, e[1], e[2] - 0.03), 0.52 * s, (0, 0, 200), "io"), (6.9, (0, e[1], e[2] - 0.03), 0.66 * s, (0, 0, 420), "io"), (7.2, (0, e[1], e[2] - 0.03), 0.02, (0, 0, 460), "in"), fade=[(1.45, 0), (1.7, 0.95), (7.0, 0.95), (7.2, 0)])
    for k, (r, col) in enumerate(((1.10, ICE), (1.24, ROSE))):
        w = (-1) ** k
        c.fx(dr.ringed(col, 3 + k, k), (1.5, e, 0.2, (0, 0, 0)), (1.95, e, r * s, (0, 0, 120 * w), "over"), (6.9, e, r * s, (0, 0, 900 * w), "lin"), (7.2, e, 0.05, (0, 0, 960 * w), "in"), fade=[(1.5, 0), (1.8, 0.9), (7.0, 0.9), (7.2, 0)])
    c.fx(fx.orb(CYAN, False), (1.4, (0, e[1], e[2] + 0.04), 0.05), (1.9, (0, e[1], e[2] + 0.04), (0.30, 0.30, 0.05)), (6.9, (0, e[1], e[2] + 0.04), (0.30, 0.30, 0.05)), (7.2, (0, e[1], e[2]), 0.02), fade=[(1.4, 0), (1.9, 0.8), (6.9, 0.8), (7.2, 0)])
    pw.impact(c, 1.96, (0, 0.88, z - 0.24), CYAN, 0.30, 0.7, 20, 3)
    v = dr.visor(CYAN, WHITE, DEEP)
    c.fx(v, (1.86, (0, 1.02, z), 0.26, (0, 180, 0)), (1.95, (0, 0.87, z + 0.02), 0.225, (0, 180, 0), "in"), (7.18, (0, 0.87, z + 0.02), 0.225, (0, 180, 0)), (7.26, (0, 0.87, z + 0.02), 0.32, (0, 180, 0)), fade=[(1.86, 0), (1.92, 1), (7.2, 1), (7.26, 0)])
    # six of her
    c.key(2.35, "io", arm_r=(100, 70, 130, 50), arm_l=(100, 70, 130, 50), chest=(-6, 0, 0), head=(-4, 0, 0)).key(3.0, "io", arm_r=(70, 70, 96, 50), arm_l=(70, 70, 96, 50))
    R = 0.86
    for k in range(6):
        a = 60 * k + 30
        t0, hit_ = 2.15 + 0.10 * k, 3.35 + 0.30 * k
        q = lambda deg, d: (d * np.sin(np.radians(deg)), 0, z + d * np.cos(np.radians(deg)))
        m = dr.ghost(PUSH if k % 2 else GUARD, (CYAN, VIOLET, ROSE)[k % 3], (VIOLET, ROSE, CYAN)[k % 3])
        turn = lambda deg: (0, deg + 180, 0)
        c.fx(m, (t0, q(a, R + 0.15), 0.92, turn(a)), (3.05, q(a + 22, R), 0.92, turn(a + 22), "io"), (hit_ - 0.13, q(a + 40 + 6 * k, R + 0.06), 0.92, turn(a + 40 + 6 * k), "io"), (hit_, q(a + 48 + 6 * k, 0.40), 0.92, turn(a + 48 + 6 * k), "in"), (hit_ + 0.34, q(a + 60 + 6 * k, -0.55), 0.92, turn(a + 48 + 6 * k), "out"),
             draw=[(t0, -1, 0), (t0 + 0.45, -1, 1.05)], fade=[(t0, 1), (hit_ + 0.05, 1), (hit_ + 0.34, 0)])
        p = q(a + 48 + 6 * k, 0.14)
        pw.impact(c, hit_, (p[0], 0.48 + 0.09 * (k % 4), p[2]), (CYAN, VIOLET, ROSE)[k % 3], 0.32, 0.0, 16, k % 3)
        c.hit(hit_, 0.35, "impact")
        c.key(hit_ - 0.02, "io", **{("arm_r", "arm_l")[k % 2]: (96, 30, 120, 10)}).key(hit_ + 0.06, "snap", **{("arm_r", "arm_l")[k % 2]: (84, 50, 90, 50)}, chest=(-2, 0, 4 * (-1) ** k))
    lamp(c, VIOLET, 2.2, 5.1, (0, 1.7, z + 0.2), 0.55)
    # wings, and the room of frames
    for k, sd in enumerate((0, 1)):
        c.fx(dr.swarm((VIOLET, CYAN)[k], (ROSE, VIOLET)[k], 7, k, 0.20), (5.0, (0, 0.6, z), 0.2), (5.7, (0, 0.8, z), (1.0, 0.8, 1.0), (0, 150 * (-1) ** k, 0)), (6.75, (0, 0.75, z), (0.55, 0.7, 0.55), (0, 420 * (-1) ** k, 0), "io"), (7.2, (0, 0.7, z), 0.25, (0, 560 * (-1) ** k, 0), "in"), fade=[(5.0, 0), (5.3, 1), (7.0, 1), (7.2, 0)])
    dr.tunnel(c, 5.05, 6.95, (0, FLOOR, z), 6, 0.62, sides=6, high=2.1)
    c.key(5.35, "io", arm_r=(150, 60, 172, 30), arm_l=(150, 60, 172, 30), chest=(-10, 0, 0), head=(-8, 0, 0), at=(0, 0.0, 0)).key(6.5, "io", arm_r=(156, 50, 176, 10), arm_l=(156, 50, 176, 10))
    # a snap of the fingers: it was glass
    c.key(6.95, "io", arm_l=(20, 60, 30, 40), arm_r=(80, 40, 140, 10), chest=(0, 0, 0), head=(0, 0, 0), fingers_r=(0.2, 0.6, 1, 1, 0.7), fingers_l=SOFT).key(7.20, "snap", arm_r=(74, 40, 130, 12), fingers_r=(0, 1, 1, 1, 0.4), head=(2, 0, 4))
    for k, (x, y, d, s_, yaw) in enumerate(((0, 0.95, z + 0.05, 0.95, 0), (-0.95, 1.05, z - 0.45, 0.62, 38), (0.95, 1.05, z - 0.45, 0.62, -38))):
        dr.shatter(c, 7.05, 7.22, (x, y, d), s_, ((CYAN, VIOLET), (VIOLET, ROSE), (ROSE, ICE))[k], (0, yaw, 0), k, 0.12, 0.0, 1.5, 1.15)
    pw.impact(c, 7.22, (0, 0.72, z), CYAN, 0.50, 1.2, 60, 9)
    pw.shock(c, 7.22, (0, FLOOR, z), CYAN, 2.6, 0.8)
    pw.shock(c, 7.34, (0, FLOOR, z), VIOLET, 2.0, 0.8)
    c.key(7.75, "lin").key(8.5, "io", **dict(HOME, head=(0, 0, 0))).key(9.4)
    dr.flutter(c, 7.7, 9.2, [(0.10, 0.75, z), (0.35, 1.0, 0.8), (0.25, 1.15, 0.4), (0.05, 1.30, 0.25)], VIOLET, ROSE, 0.085)      # one of them was real?
    c.look(lids=[(0.35, 0), (0.55, 1), (1.02, 1), (1.12, 0), (7.6, 0), (7.8, 0.5), (8.3, 0)], brows=[(1.1, 0), (1.3, -0.6), (6.8, -0.5), (7.4, 0), (8.6, 0.4), (9.2, 0)], mouth=[(7.4, 0), (7.7, 0.12), (8.4, 0)])
    c.view((0.9, 1), (1.7, 2.0), (7.4, 2.0), (8.5, 1))
    c.dark((0.2, 0), (0.95, 0.85), (6.9, 0.8), (7.5, 0.4), (8.6, 0))
    return c.hit(0.98, 0.25, "freeze").hit(1.96, 0.5).hit(7.22, 1.0)


def hit():
    """Struck; for a moment the picture of her stays where she was."""
    c = common.hit()
    c.fx(dr.ghost(GUARD, CYAN, ROSE), (0.04, (0.02, 0, 0), 1), (0.45, (0.07, 0, 0.03), 1, None, "out"), fade=[(0.04, 0.8), (0.2, 0.5), (0.45, 0)])
    dr.glitch(c, 0.05, (0, 0.1, 0.22), (0.4, 1.0, 1), ROSE, 3, 0.22)
    return c


def victory():
    """A butterfly comes and sits on her finger. She breathes on it; it was made of small cubes; she laughs."""
    c = Clip("victory", ("Victory: was it real?", "Victoire : était-ce vrai ?"), "victory", 5.6)
    c.key(0.8, "io", arm_l=(48, 40, 128, 12), hand_l=(10, 0, 0), fingers_l=POINT, head=(4, 16, 4), chest=(0, 6, 0)).key(1.5, "io", head=(8, 20, 7))
    p = (0.225, 0.755, 0.245)
    dr.flutter(c, 0.1, 1.55, [(1.0, 1.25, 0.5), (0.55, 1.05, 0.55), (0.40, 0.95, 0.40), p], VIOLET, ROSE, 0.085)
    b = dr.butterfly(VIOLET, ROSE)
    beats = [(1.50 + 0.28 * i, p, ((0.075, 0.018)[i % 2], 0.085, 0.085), (-35, 200, 0), "io") for i in range(7)]
    c.fx(b, *beats, fade=[(1.50, 0), (1.56, 1), (3.12, 1), (3.18, 0)])
    c.key(2.7, "io", chest=(6, 8, 0), head=(12, 22, 6)).key(3.1, "io")
    c.fx(dr.voxels(60, 1), (3.10, (p[0], p[1] - 0.04, p[2]), 0.05), (3.6, (p[0] + 0.05, p[1] + 0.02, p[2] + 0.05), (0.22, 0.22, 0.22), (0, 60, 0)), (4.6, (p[0] + 0.08, p[1] + 0.22, p[2] + 0.05), (0.34, 0.34, 0.34), (0, 160, 0), "lin"), fade=[(3.10, 1), (3.6, 1), (4.6, 0)])
    c.light(VIOLET, (1.4, (0.3, 1.1, 0.9), 0), (1.8, (0.3, 1.1, 0.9), 0.35), (3.1, (0.3, 1.1, 0.9), 0.35), (4.2, (0.3, 1.1, 0.9), 0))
    c.key(3.6, "out", chest=(-5, 0, 0), head=(-8, 6, 5), arm_l=(40, 70, 110, 40), fingers_l=OPEN, arm_r=(30, 60, 60, 20), at=(0, 0.01, 0), squash=0.02).key(4.3, "io", squash=0, head=(-5, -4, -4)).key(5.0, "io", **HOME).key(5.6)
    c.look(lids=[(2.6, 0), (2.8, 0.45), (3.1, 0.45), (3.3, 0), (3.5, 0), (3.65, 0.8), (4.3, 0.8), (4.5, 0)], mouth=[(2.75, 0), (2.9, 0.35), (3.1, 0.1), (3.5, 0.55), (4.2, 0.4), (4.5, 0)], brows=[(1.4, 0), (1.7, 0.8), (3.0, 0.3), (3.3, 0.9), (4.4, 0.4), (4.9, 0)])
    c.dark((0, 0), (0.8, 0.3), (4.2, 0.3), (5.0, 0))
    return c.hit(3.12, 0.12, "tick")                                                    # her laugh hangs on the first event: not on the landing of a butterfly


def sign(c, t):
    switch(c, t, 0.5)
    dr.ground(c, t, t + 1.6, (0, FLOOR, 0), 1.0)


LOOK = dict(colours=(CYAN, VIOLET), floor=FLOOR, dust=ICE, sign=sign, tall=1.05, pose=dict(chest=(-3, 0, 0), head=(-2, 0, 4), arm_r=(30, 80, 60, 60), arm_l=(30, 80, 60, 60)))


def clips():
    return [idle(), entrance(), three(), hatch(), corridor(), combo(), lend(), room(), dream(), hit(), scout.down(), victory()]
