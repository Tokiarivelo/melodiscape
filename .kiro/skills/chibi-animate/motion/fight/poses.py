"""The words the moves of a duel are written with: poses everybody shares, a clip in ticks of the rules (60 a second), a blow of one's own, a stance of one's own."""
from ..clip import Clip

T = 60.0
READY = dict(at=(0, -0.035, 0), hips=(5, -16, 0), chest=(8, 6, 0), head=(-8, 10, 0), arm_l=(52, 18, 128, -12), arm_r="rest", foot_l=(0.01, 0, 0.075, 0), foot_r=(-0.01, 0, -0.065, 0), squash=0, tuck=0, turn=0, slide=(0, 0))
LOW = dict(READY, at=(0, -0.105, -0.015), hips=(18, -14, 0), chest=(16, 4, 0), head=(-24, 10, 0), arm_l=(46, 24, 118, -8), squash=-0.06)
HIGH_GUARD = dict(READY, at=(0, -0.05, -0.03), hips=(-2, -10, 0), chest=(12, -12, 0), head=(12, 10, 0), arm_l=(84, -18, 158, -34))
LOW_GUARD = dict(LOW, chest=(24, -10, 0), head=(-10, 8, 0), arm_l=(62, -10, 118, -30))
AIR = dict(READY, at=(0, 0, 0), tuck=1, hips=(10, -12, 0), chest=(6, 4, 0), arm_l=(74, 95, 96, 70), foot_l=(0, 0.075, 0.05, 18), foot_r=(0, 0.095, -0.04, 34))
FLYING = dict(READY, at=(0, 0.06, -0.10), tuck=1, hips=(-52, 0, 0), chest=(-10, 0, 0), head=(20, 0, 0), arm_l=(95, 50, 110, 40), foot_r=(0, 0.03, 0.10, -30), foot_l=(0, 0.06, 0.14, -30))
LYING = dict(FLYING, at=(0, -0.115, -0.10), slide=(0, -0.22), hips=(-78, 0, 0), chest=(-2, 0, 0), head=(10, 0, 0), arm_l=(60, 95, 70, 90), foot_r=(-0.02, 0.09, 0.20, -40), foot_l=(0.02, 0.11, 0.22, -45))
# What draws the trail of a blow: a joint and two points along it, in shares of the way to its tip.
WHITE = (0.80, 0.90, 1.0)
ELBOW, FIST, FOOT_L, FOOT_R = ("fore_l", 0.5, -1.0), ("hand_l", -0.6, 1.8), ("foot_l", 0, 2.2), ("foot_r", 0, 2.2)


def clip(name, title, ticks, first=READY, kind="attack", hurts=None, power=0.0, loop=False):
    c = Clip(name, title, kind, ticks / T, active=[(hurts[0] / T, hurts[1] / T)] if hurts else (), loop=loop, breath=1.0 if loop else 0.3)
    c.keys = [(0, dict(first), "io")]
    return c.hit(hurts[0] / T, power) if hurts else c


def k(c, tick, ease="io", base=None, **pose):
    return c.key(tick / T, ease, **(dict(base, **pose) if base else pose))


def own(name, title, rule):
    """A blow only one character has. `rule`: what the page reads (`engine/duel/own.ts`), in whole ticks and thousandths of a height; the clip keeps the same times.
    `style`, in the rule of `own`: the way this character fights; its combos and the names of its blows are filed under it (`engine/duel/combos.ts`, `messages/*/duel.json`)."""
    c = Clip(name, title, "attack", rule["length"] / T, active=[(s["at"][0] / T, s["at"][1] / T) for s in rule["strikes"]], breath=0.3)
    c.keys = [(0, dict(READY), "io")]
    c.rule = rule
    for s in rule["strikes"]:
        c.hit(s["at"][0] / T, s["power"] / 1000)
    return c


def swaying(name, title, ticks, *poses):
    """A stance of one's own: beats of the same length, the last one is READY again."""
    c = clip(name, title, ticks, kind="idle", loop=True)
    for n, pose in enumerate(poses, 1):
        k(c, ticks * n / (len(poses) + 1), "io", **pose)
    return k(c, ticks, "io", READY)


def struck(name, title, ticks, hurts, power, limb, first=READY, late=0.12, keep=0.13, since=5):
    """A blow and the ribbon behind the limb that gives it."""
    return clip(name, title, ticks, first, hurts=hurts, power=power).wake(WHITE, max(0, hurts[0] - since) / T, (hurts[0] + 2) / T, *limb, late=late, keep=keep)
