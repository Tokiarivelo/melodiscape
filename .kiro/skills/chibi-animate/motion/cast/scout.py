"""What the five scouts of generation 12 share: one boy, five outfits (`morpho.cast.gen12`). Skeleton, parts, hands, the last poses. Each scout has his own module with his own moves:
voninafo (1, the staff whose bud burns), fanilo (2, the red lantern and the duster), lokanga (3, the harp of horn, smoke), jiro (4, the bronze lamp), rivotra (5, the wheel of wind)."""
import numpy as np

from .. import fx, shapes
from .. import powers as pw
from ..fx import lin
from ..hands import Hand
from . import common

FLOOR = 0.052
SKELETON = dict(
    floor=0.046,
    joints=dict(body=(0, 0.392, -0.002), spine=(0, 0.480, -0.002), chest=(0, 0.572, -0.003), head=(0, 0.692, -0.016),
                arm_l=(0.098, 0.638, -0.003), fore_l=(0.163, 0.552, 0.002), hand_l=(0.204, 0.442, 0.013),
                thigh_l=(0.062, 0.362, -0.002), shin_l=(0.076, 0.262, 0.000), foot_l=(0.083, 0.150, -0.004)),
    tips=dict(head=(0, 1.2, 0), hand_l=(0.235, 0.335, 0.03), hand_r=(-0.235, 0.335, 0.03), foot_l=(0.095, 0.055, 0.09), foot_r=(-0.095, 0.055, 0.09)),
    trunk=[(0.262, 0.180, 0.130, 0), (0.300, 0.177, 0.127, 0), (0.350, 0.160, 0.115, 0), (0.400, 0.145, 0.106, 0), (0.450, 0.128, 0.098, 0), (0.500, 0.122, 0.092, 0), (0.560, 0.114, 0.088, 0), (0.610, 0.108, 0.084, 0),
           (0.650, 0.095, 0.075, -0.004), (0.700, 0.062, 0.054, -0.010)],
    limb=dict(arm=0.042, leg=0.062))
GRIP = (-0.2387, 0.3594, 0.0243)                                                       # the middle of the closed right hand


def _turn(k):
    up = np.array([-k * 18, 5, 52], float)                                              # as `gen12_wear._hand_frame`
    up /= np.linalg.norm(up)
    x = np.array([1, -0.35 * k, 0.0])
    x -= up * (x @ up)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(up, x), up], 1)


TURN = {k: _turn(k) for k in (-1, 1)}
HANDS = dict(l=Hand((0.204, 0.442, 0.013), TURN[1], 0.00114, 1, glove=True))


def stage(p):
    """A place of the model (figure frame, 1/1000) in the file's frame."""
    return (p[0] / 1000, p[2] / 1000 + 0.046, -p[1] / 1000)


def held(q, up=True):
    """A place in the right hand's own frame (grip at the origin; `up`: along the handle, else hanging) in the file's frame."""
    z = -TURN[-1][:, 1]
    y = TURN[-1][:, 2]
    R = np.stack([np.cross(y, z), np.cross(z, np.cross(y, z)), z], 1) if up else np.eye(3)
    g = np.array([-204, -13, 396]) + TURN[-1] @ (np.array([-3, 0, -77]) * 1.14)
    return stage(g + R @ np.asarray(q, float))


def skeleton(prop=None, stance=None, wheel=None):
    """prop: where a hanging thing ends, in the hand's frame: it gets its own joint, so that it swings. wheel: the axle of a wheel on the staff."""
    s = dict(SKELETON, stance=stance or {})
    if prop:
        s["extra"] = [("prop", "hand_r", held((0, 0, 0), False), held(prop, False))]
    if wheel:
        s["extra"] = [("wheel", "hand_r", held(wheel), held(np.array(wheel) + [0, 0, 90]))]
        s["axles"] = dict(wheel=np.subtract(held(np.array(wheel) + [0, -100, 0]), held(wheel)))
    return s


def parts(swings=False):
    return [("prop_wheel", "=wheel"), ("prop_leaves", "=wheel"), ("prop_*", "=prop" if swings else "=hand_r"), ("hand_r", "=hand_r"), ("hand_l", "~hand_l"), ("gloves_*_r", "=fore_r"), ("gloves_*_l", "=fore_l"), ("plinth", "=root"), ("head", "~neck"),
            ("shoes_*_r", "=foot_r"), ("shoes_*_l", "=foot_l"), ("bottom_*", "~legs"), ("top_cloth", "~arms skirt"), ("top_arm_*", "~arms"), ("top_vest", "~trunk"), ("top_shirt", "~trunk"), ("top_under", "~trunk"),
            ("top_belt", "on top_cloth"), ("top_strap*", "on top_cloth"), ("top_sling*", "on top_cloth"), ("top_stripe*", "on top_cloth"), ("top_cord*", "on top_cloth"), ("top_tab", "=body"), ("top_flask", "with top_cloth"),
            ("top_shirt_*", "with top_shirt"), ("top_*", "with top_cloth"), ("*", "=head")]


SEW = dict(top_cloth={})                                                                # sleeves that hang against the side: unpicked (`seams`)
SPRINGS = [("prop", 11.0, 2.8, 0.0)]                                                    # a weight on a handle
FACE = dict(mouth=(0.0, 0.79, 0.075))
OPEN, FIST, SOFT, POINT = (-0.12,) * 5, 1.0, 0.45, (-0.1, 1, 1, 1, 0.9)
FREE = dict(grip_r=(0, 0, 0, 0), hand_r=(0, 0, 0))                                      # the hand follows the forearm again
STAND = dict(common.STRAIGHT, fingers_l="rest")
STAFF = dict(run=dict(arm_r=(34, 70, 96, 30), grip_r=(1, -58, 0, 0)), fly=dict(arm_r=(70, 70, 112, 40), **FREE), walk=dict(arm_r=(32, 86, 84, 50), grip_r=(1, -86, 16, -4)))      # a long thing kept clear of the floor
HUNG = dict(run=dict(arm_r=(40, 60, 70, 40)), fly=dict(arm_r=(80, 80, 110, 60)), walk=dict(arm_r="rest"))


def down(**more):
    """The common fall; the staff follows the arm, lies flat beside him, then stands again."""
    c = common.down(**more)
    flat = {0.06: FREE, 0.48: dict(grip_r=(1, -4, 50, 0)), 1.58: dict(grip_r=(1, -40, 10, 0)), 2.10: dict(grip_r="rest", hand_r="rest")}
    c.keys = [(t, dict(p, **flat.get(t, {})), e) for t, p, e in c.keys]
    return c


def burst(c, t, at, colour, thing, size=0.8, long=1.1, turn=80):
    """A cloud of petals, leaves or feathers thrown out, that falls."""
    x, y, z = at
    c.fx(thing, (t, at, 0.1 * size), (t + 0.30 * long, at, (size, 0.8 * size, size), (0, 0.5 * turn, 0)), (t + long, (x, y - 0.25 * size, z), (1.2 * size, 0.8 * size, 1.2 * size), (0, turn, 0), "lin"), fade=[(t, 1), (t + 0.7 * long, 1), (t + long, 0)])


def lamp(c, colour, a, b, at, power, rise=0.25):
    """A light that comes and goes between a and b."""
    c.light(colour, (a, at, 0), (a + rise, at, power), (b - rise, at, power), (b, at, 0))


def shot(c, t0, t1, a, b, colour, thing, size, tail=True, turn=(0, 360, 0)):
    """A thing thrown from a to b, with its thread of light and its lamp."""
    a, b = np.array(a, float), np.array(b, float)
    way = b - a
    yaw = np.degrees(np.arctan2(way[0], way[2]))
    c.fx(thing, (t0, a, 0.3 * size), (t0 + 0.05, a + 0.1 * way, size, None, "lin"), (t1, b, size, turn, "lin"), (t1 + 0.03, b, 0.2 * size, turn))
    if tail:
        n, mid = np.linalg.norm(way), (a + b) / 2
        c.fx(fx.streak(colour), (t0, a, (0.05, 3, 3), (0, yaw - 90, 0)), (t0 + 0.5 * (t1 - t0), mid, (0.5 * n, 6, 6), (0, yaw - 90, 0), "lin"), (t1, b, (0.7 * n, 5, 5), (0, yaw - 90, 0), "lin"), (t1 + 0.12, b, (0.1, 2, 2), (0, yaw - 90, 0)),
             fade=[(t0, 0.3), (t0 + 0.05, 0.9), (t1, 0.8), (t1 + 0.12, 0)])
