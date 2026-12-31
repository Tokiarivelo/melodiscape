"""How a blow is taken. Nobody stands still when struck: what is hit goes first, the rest is dragged behind it, the feet look for the ground, then the body comes back, too far, and settles.
Written in the time of a blow (`engine/duel/fight-view.ts` stretches the end to the stun). The page adds the shaking of loose limbs by itself (`xr/fight/fight-jolt.ts`): here is only where the body goes."""
from .poses import FLYING, LOW, LYING, READY, clip, k


def head(name, title, way):
    """Thrown back, head first; two steps to stay up, the head hangs, then guard again. way: the side it is turned to."""
    c = clip(name, title, 28, kind="hit")
    k(c, 2, "snap", at=(0, -0.02, -0.045), hips=(-10, -16, 3 * way), chest=(-22, 20 * way, 5 * way), head=(-38, 34 * way, 18 * way), arm_l=(66, 30, 40, 14), foot_l=(0.01, 0.03, 0.12, -24), foot_r=(-0.02, 0.03, -0.10, 16), squash=0.04)
    k(c, 7, "out", at=(0, -0.045, -0.085), hips=(-14, -20, -3 * way), chest=(-20, 30 * way, 9 * way), head=(-20, 46 * way, 26 * way), arm_l=(92, 70, 70, 96), foot_r=(-0.03, 0, -0.17, 0), foot_l=(0.01, 0.045, 0.09, -26), squash=0)
    k(c, 13, "io", at=(0.01 * way, -0.075, -0.075), hips=(8, -12, 4 * way), chest=(18, 4 * way, -6 * way), head=(22, 6 * way, -14 * way), arm_l=(30, 40, 46, 20), foot_l=(0.02, 0, 0.0, 0), foot_r=(-0.03, 0.02, -0.14, 24), squash=-0.05)
    k(c, 20, "io", at=(-0.01 * way, -0.055, -0.03), hips=(10, -18, -2 * way), chest=(14, 10, 4 * way), head=(6, 2, 12 * way), arm_l=(44, 6, 104, -16), foot_r=(-0.01, 0, -0.08, 0), foot_l=(0.01, 0.02, 0.05, 6), squash=-0.02)
    return k(c, 28, "io", READY)


def belly(name, title, lift):
    """The breath goes out: hips thrown back, arms and head left in front; both feet leave the ground when `lift`. It holds its belly before it stands again."""
    c = clip(name, title, 30, kind="hit")
    k(c, 2, "snap", at=(0, 0.02 + lift, -0.12), hips=(24, -6, 0), chest=(30, 4, 0), head=(4, 4, 0), arm_l=(96, 24, 84, 8), foot_l=(0.01, 0.02 + lift, 0.13, -24), foot_r=(-0.01, 0.03 + lift, 0.03, 30), squash=-0.06)
    k(c, 7, "out", at=(0, -0.03 + lift, -0.15), hips=(24, -8, 0), chest=(28, 0, 0), head=(12, 0, 6), arm_l=(104, 10, 96, 0), foot_l=(0.01, 0.01 + lift, 0.10, -10), foot_r=(-0.02, lift, -0.06, 10), squash=-0.02)
    k(c, 13, "in", at=(0, -0.125, -0.10), hips=(20, -14, 0), chest=(27, -8, 0), head=(-8, 6, -8), arm_l=(48, -34, 100, -66), foot_l=(0.02, 0, 0.03, 0), foot_r=(-0.02, 0, -0.12, 14), squash=-0.12)
    k(c, 21, "io", at=(0, -0.085, -0.05), hips=(18, -12, 0), chest=(20, -4, 0), head=(-20, 10, 6), arm_l=(42, -26, 106, -60), foot_l=(0.01, 0.015, 0.05, 0), foot_r=(-0.01, 0, -0.09, 6), squash=-0.03)
    return k(c, 30, "io", READY)


def legs():
    """The front leg is taken away: it falls on it, an arm turns to keep the balance, a hop puts the foot back."""
    c = clip("hit_legs", ("Struck: legs", "Touché : jambes"), 26, kind="hit")
    k(c, 2, "snap", at=(0.02, -0.05, 0.02), hips=(14, -26, 14), chest=(12, 10, -18), head=(6, 16, -20), arm_l=(96, 110, 120, 100), foot_l=(-0.02, 0.09, -0.08, 46), squash=-0.03)
    k(c, 7, "out", at=(0.03, -0.12, 0.03), hips=(26, -20, 10), chest=(24, 4, -14), head=(8, 10, -4), arm_l=(150, 80, 160, 60), foot_l=(-0.01, 0.10, -0.12, 58), squash=-0.08)
    k(c, 13, "io", at=(-0.01, -0.09, 0.0), hips=(18, -10, -8), chest=(18, 6, 10), head=(-6, 8, 14), arm_l=(70, 96, 60, 90), foot_l=(0.02, 0.05, 0.03, 10), squash=0)
    k(c, 19, "io", at=(0, -0.08, -0.01), hips=(12, -16, 2), chest=(12, 6, -2), head=(-10, 10, -4), arm_l=(50, 30, 110, 0), foot_l=(0.01, 0, 0.09, 0), squash=-0.05)
    return k(c, 26, "io", READY)


def flung():
    """Off its feet: folded round the blow, arms and legs left behind, then it opens and falls on its back, legs last."""
    c = clip("flung", ("Thrown", "Projeté"), 32, dict(READY, at=(0, 0, -0.03), tuck=0.4, hips=(6, -8, 0), chest=(20, 0, 0)), "hit")
    k(c, 3, "snap", at=(0, 0.04, -0.12), tuck=1, hips=(-4, -6, 0), chest=(32, 0, 0), head=(16, 0, 4), arm_l=(100, 24, 90, 6), foot_l=(0, 0.05, 0.16, -20), foot_r=(0, 0.03, 0.11, -6), squash=-0.05)
    k(c, 10, "out", FLYING, at=(0, 0.08, -0.12), hips=(-34, 0, 5), chest=(8, -8, 0), head=(26, 8, 8), arm_l=(122, 60, 96, 30), foot_l=(0, 0.10, 0.14, -30), foot_r=(0, 0.0, 0.05, 10), squash=0.05)
    k(c, 18, "io", at=(0, 0.06, -0.10), hips=(-58, 0, -5), chest=(-20, 8, 0), head=(-6, -8, -8), arm_l=(150, 84, 166, 70), foot_l=(0, 0.01, 0.08, 4), foot_r=(0, 0.11, 0.13, -34), squash=0.03)
    k(c, 26, "io", at=(0, 0.0, -0.10), hips=(-76, 0, 0), chest=(-14, 0, 0), head=(-14, 0, 4), arm_l=(120, 96, 140, 96), foot_l=(0, 0.13, 0.16, -34), foot_r=(0, 0.05, 0.10, -14))
    return k(c, 32, "in", LYING, at=(0, -0.10, -0.10), foot_l=(0.02, 0.20, 0.16, -40), foot_r=(-0.02, 0.17, 0.14, -30))


def floored():
    """The ground: the back first, then the head, the arms, the heels; one small bounce, and it breathes. It ends as the figure's own `down` lies, a knee already drawn up."""
    c = clip("floored", ("On the floor", "Au sol"), 44, dict(LYING, at=(0, -0.14, -0.10), foot_l=(0.02, 0.24, 0.14, -30), foot_r=(-0.02, 0.21, 0.12, -20), arm_l=(80, 100, 60, 100), squash=-0.16), "hit")
    k(c, 5, "out", at=(0, -0.055, -0.10), hips=(-68, 0, 3), chest=(-14, 0, 0), head=(-16, 0, 6), foot_l=(0.02, 0.10, 0.20, -40), foot_r=(-0.02, 0.07, 0.18, -30), arm_l=(110, 90, 130, 84), squash=0.05)
    k(c, 10, "in", LYING, at=(0, -0.13, -0.10), hips=(-80, 0, -2), head=(16, 0, -8), foot_l=(0.03, 0.09, 0.24, -40), foot_r=(-0.03, 0.08, 0.21, -36), arm_l=(74, 100, 84, 100), squash=-0.08)
    k(c, 15, "out", LYING, at=(0, -0.112, -0.10), chest=(3, 0, 2), head=(4, 0, 4)), k(c, 26, "io", LYING, at=(0, -0.118, -0.10), chest=(-3, 0, -2), head=(12, 0, -10), arm_l=(50, 70, 90, 30), foot_r=(-0.02, 0.13, 0.13, -10))
    return k(c, 44, "io", LYING, chest=(10, 0, 0), head=(22, 0, 0), arm_l=(40, 50, 70, 30), foot_r=(-0.02, 0.17, 0.08, 0), foot_l=(0.02, 0.12, 0.18, -30))


def taken():
    out = [head("hit_head", ("Struck: head", "Touché : tête"), 1), head("hit_head2", ("Struck: head, other side", "Touché : tête, de l'autre côté"), -1), belly("hit_belly", ("Struck: belly", "Touché : ventre"), 0.0),
           belly("hit_belly2", ("Struck: belly, lifted", "Touché : ventre, soulevé"), 0.05), legs(), flung(), floored()]
    add = lambda c: out.append(c) or c
    c = add(clip("hit_spin", ("Struck: spun round", "Touché : en vrille"), 34, kind="hit"))
    k(c, 3, "snap", turn=-60, at=(0, -0.02, -0.04), hips=(0, -20, 6), chest=(-8, -34, 8), head=(-6, -44, 16), arm_l=(74, 110, 80, 110), arm_r="rest", foot_l=(0, 0.04, 0.02, 20), squash=0.04)
    k(c, 16, "out", turn=-318, at=(0, -0.05, -0.02), hips=(8, -10, -6), chest=(12, -20, -8), head=(10, -16, -12), arm_l=(62, 100, 70, 90), foot_l=(0.02, 0, 0.05, 0), foot_r=(-0.02, 0.03, -0.03, 20), squash=-0.03)
    k(c, 25, "io", turn=-360, at=(0, -0.07, 0.01), hips=(14, -14, 4), chest=(16, 4, 4), head=(8, 8, 8), foot_r=(-0.01, 0, -0.065, 0), arm_l=(46, 50, 80, 20)), k(c, 34, "io", READY, turn=-360)

    c = add(clip("slam", ("Struck down", "Écrasé"), 16, dict(FLYING, hips=(-30, 0, 0), head=(-20, 0, 0)), "hit"))
    k(c, 5, "snap", FLYING, hips=(-84, 0, 0), chest=(-14, 0, 0), head=(-24, 0, 0), arm_l=(150, 60, 160, 50), foot_l=(0.02, 0.16, 0.20, -30), foot_r=(-0.02, 0.13, 0.22, -40), squash=0.06), k(c, 16, "lin")
    c = add(clip("bounce", ("Up from the floor", "Rebond"), 28, dict(LYING, at=(0, -0.15, -0.10), squash=-0.16), "hit"))
    k(c, 6, "out", at=(0, 0.02, -0.10), hips=(-62, 0, 0), chest=(-30, 0, 0), head=(-34, 0, 0), arm_l=(30, 60, 24, 50), foot_l=(0.02, 0.0, 0.10, -20), foot_r=(-0.02, -0.02, 0.06, -10), squash=0.07)
    k(c, 16, "io", LYING, at=(0, 0.0, -0.10), hips=(-82, 0, 0), squash=0), k(c, 24, "in", LYING), k(c, 28, "lin")
    c = add(clip("spun", ("Thrown spinning", "Projeté en vrille"), 34, dict(FLYING, hips=(-20, 0, 0)), "hit"))
    k(c, 16, "lin", FLYING, hips=(-52, 0, 40), chest=(-10, -30, 0), turn=-200), k(c, 32, "lin", LYING, turn=-360), k(c, 34, "lin")
    return out
