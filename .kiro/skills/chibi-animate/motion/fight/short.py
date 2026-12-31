"""The short moves of a duel, written once for every figure: stance, steps, jump, guards, blows, throw. Each is a sign, a blow and a way home, in the time the rules give it (`engine/duel/sheet.ts`, 60 ticks a second).

What a figure holds stays in its right hand: these moves strike with the left arm, the legs and the body, so a lantern, a hammer or a music player never has to be put down. A cast module may say more:
DUEL = dict(right=pose of the right arm in guard). No effects here: the sparks of a blow are drawn by the stage, where it lands."""
from ..clip import Clip
from .going import BACK, FORWARD, Stride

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


def ready():
    c = clip("ready", ("Stance", "En garde"), 96, kind="idle", loop=True)
    for n in range(1, 5):
        k(c, 24 * n, "io", at=(0, -0.035 - 0.018 * (n % 2), 0.004 * (n % 2)), chest=(8 + 2 * (n % 2), 6, 0))
    return c


def own(name, title, rule):
    """A blow only one character has. `rule`: what the page reads (`engine/duel/own.ts`), in whole ticks and thousandths of a height; the clip keeps the same times."""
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


def dazed():
    c = clip("dazed", ("Dazed", "Étourdi"), 72, dict(READY, arm_l=(16, 55, 18, 40), head=(16, 0, 12), chest=(12, 0, 3), hips=(2, 0, -2.4), at=(-0.0168, -0.045, 0)), "idle", loop=True)
    for n, (pitch, roll) in enumerate(((2, 18), (-8, 0), (4, -16), (16, 12)), 1):
        k(c, 18 * n, "io", head=(pitch, 0, roll), chest=(12 if n % 2 == 0 else 6, 0, roll / 4), hips=(2, 0, -roll / 5), at=(-roll * 0.0014, -0.045, 0))
    return c


def taken():
    """How a blow is taken: where it lands says what gives way. Thrown back at once, held while both stand still, then slow to come home."""
    out = []
    add = lambda c: out.append(c) or c
    c = add(clip("hit_head", ("Struck: head", "Touché : tête"), 28, kind="hit"))
    k(c, 3, "snap", at=(0, -0.03, -0.05), hips=(-10, -22, 0), chest=(-20, 26, 4), head=(-30, 34, 14), arm_l=(34, 60, 60, 40), foot_l=(0.01, 0.03, 0.09, -14), squash=0.03)
    k(c, 8, "out", at=(0, -0.05, -0.075), chest=(-24, 32, 8), head=(-14, 40, 18), arm_l=(46, 84, 66, 70)), k(c, 18, "io", at=(0, -0.055, -0.03), hips=(8, -12, 0), chest=(16, 8, -4), head=(14, -8, -8), arm_l=(44, 30, 96, 6), foot_l=(0.01, 0, 0.075, 0)), k(c, 28, "io", READY)
    c = add(clip("hit_belly", ("Struck: belly", "Touché : ventre"), 30, kind="hit"))
    k(c, 3, "snap", at=(0, 0.01, -0.11), slide=(0, -0.07), hips=(14, -8, 0), chest=(20, 4, 0), head=(-8, 6, 0), arm_l=(76, 20, 66, 0), foot_l=(0.01, 0.0, 0.05, 22), foot_r=(-0.01, 0, -0.07, 26), squash=-0.05)
    k(c, 10, "out", at=(0, -0.08, -0.12), slide=(0, -0.13), hips=(18, -8, 0), chest=(24, 0, 0), head=(12, 4, 0), arm_l=(52, -24, 96, -58), foot_l=(0.01, 0, 0.06, 0), foot_r=(-0.01, 0, -0.08, 0), squash=-0.07), k(c, 20, "io", at=(0, -0.08, -0.08), hips=(14, -10, 0), chest=(20, 2, 0), head=(-6, 6, 0), squash=-0.03), k(c, 30, "io", READY)
    c = add(clip("hit_legs", ("Struck: legs", "Touché : jambes"), 26, kind="hit"))
    k(c, 3, "snap", at=(0.02, -0.09, -0.01), hips=(16, -18, 12), chest=(18, 0, -14), head=(10, 10, -12), arm_l=(60, 96, 74, 90), foot_l=(0.0, 0.05, -0.04, 30), squash=-0.05)
    k(c, 9, "out", at=(0.02, -0.12, 0.0), hips=(22, -18, 10), head=(-8, 10, -6)), k(c, 26, "io", READY)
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


def moves(right="rest", stance=None):
    """right: the right arm in guard. stance: the figure's own way of waiting, a clip that loops and begins on READY."""
    out = [stance or ready(), Stride("walk", ("Forward", "Avance"), 0.78, 0.5, FORWARD, READY), Stride("walk_back", ("Back", "Recule"), -0.60, 0.5, BACK, READY), dazed()]
    add = lambda c: out.append(c) or c

    c = add(clip("dash", ("Dash", "Ruée"), 14, kind="idle"))
    k(c, 4, "out", at=(0, -0.055, 0.05), hips=(24, -8, 0), chest=(10, 0, 0), head=(-26, 6, 0), arm_l=(40, 170, 60, 150), foot_l=(0.01, 0.05, 0.17, -14), foot_r=(-0.01, 0.03, -0.17, 40))
    k(c, 10, "lin"), k(c, 14, "io", READY)
    c = add(clip("backdash", ("Hop back", "Esquive arrière"), 18, kind="idle"))
    k(c, 4, "out", at=(0, 0.02, -0.03), tuck=0.6, hips=(-10, -14, 0), chest=(14, 6, 0), head=(-4, 8, 0), foot_l=(0, 0.04, 0.12, -10), foot_r=(0, 0.05, 0.02, 10))
    k(c, 11, "in", at=(0, -0.07, -0.02), tuck=0, foot_l=(0.01, 0, 0.09, 0), foot_r=(-0.01, 0, -0.08, 0), squash=-0.04), k(c, 18, "io", READY)

    c = add(clip("crouch", ("Down", "Accroupi"), 12, kind="idle"))
    k(c, 5, "out", LOW), k(c, 12, "io")
    c = add(clip("jump", ("Jump", "Saut"), 34, LOW, "idle"))
    k(c, 4, "snap", AIR, foot_l=(0, 0, 0.02, 40), foot_r=(0, 0, -0.03, 44), squash=0.09, arm_l=(120, 80, 140, 60)), k(c, 16, "io", AIR), k(c, 30, "io", foot_l=(0, 0.02, 0.05, 6), foot_r=(0, 0.02, -0.04, 10), squash=0.03), k(c, 34, "lin")
    c = add(clip("land", ("Landing", "Réception"), 10, dict(LOW, squash=-0.10), "idle"))
    k(c, 10, "out", READY)

    for name, title, pose, back in (("guard", ("Guard", "Garde"), HIGH_GUARD, -0.05), ("guard_low", ("Low guard", "Garde basse"), LOW_GUARD, -0.04)):
        c = add(clip(name, title, 12, READY if name == "guard" else LOW, "idle"))
        k(c, 4, "snap", pose), k(c, 12, "lin")
        c = add(clip(name + "ed" if name == "guard" else "guarded_low", title, 18, pose, "idle"))
        x, y, z = pose["at"]
        k(c, 2, "snap", at=(x, y - 0.012, z + back), hips=(pose["hips"][0] - 9, *pose["hips"][1:]), head=(pose["head"][0] + 8, *pose["head"][1:]), squash=pose["squash"] - 0.04)
        k(c, 18, "io", pose)
    c = add(clip("parry", ("Parry", "Parade"), 22, HIGH_GUARD))
    k(c, 3, "snap", at=(0, -0.03, 0.03), chest=(-2, 30, 0), hips=(2, 8, 0), head=(-4, -16, 0), arm_l=(98, 100, 124, 70), squash=0.03), k(c, 10, "lin"), k(c, 22, "io", READY)

    c = add(clip("heavy", ("Straight kick", "Coup de pied"), 40, hurts=(15, 18), power=0.6))
    k(c, 7, "io", at=(0, -0.055, -0.03), hips=(-2, -30, 0), chest=(6, -18, 0), head=(-4, 34, 0), foot_r=(-0.01, 0.05, -0.08, 24), arm_l=(66, 40, 120, 0))
    k(c, 12, "in", at=(0, -0.01, 0.0), hips=(-14, 12, 0), foot_r=(0.0, 0.20, 0.06, -16), chest=(0, 4, 0), head=(6, -8, 0))
    k(c, 15, "snap", at=(0, 0.0, 0.06), slide=(0, 0.14), hips=(-28, 30, 0), chest=(-12, 14, 0), head=(22, -26, 0), foot_r=(0.02, 0.24, 0.30, -62), arm_l=(64, 110, 78, 95), squash=0.04), k(c, 20, "lin")
    k(c, 29, "io", at=(0, -0.05, 0.02), slide=(0, 0.06), hips=(0, 0, 0), chest=(8, 0, 0), head=(-6, 4, 0), foot_r=(-0.01, 0.03, 0.02, 0), squash=-0.02), k(c, 40, "io", READY)

    c = add(clip("launcher", ("Rising fist", "Poing levant"), 46, hurts=(14, 17), power=0.7)).wake(WHITE, 8 / T, 19 / T, *FIST, late=0.16, keep=0.15)
    k(c, 8, "io", at=(0, -0.11, 0.01), hips=(20, 22, 0), chest=(20, 26, 0), head=(-26, -34, 0), arm_l=(12, 150, 62, 20), squash=-0.07)
    k(c, 14, "snap", at=(0, 0.045, 0.05), slide=(0, 0.10), hips=(-8, -20, 0), chest=(-14, -30, 0), head=(-14, 36, 0), arm_l=(156, 8, 172, 4), foot_l=(0.01, 0.0, 0.09, 26), foot_r=(-0.01, 0.0, -0.05, 34), squash=0.09), k(c, 24, "lin", at=(0, 0.05, 0.05))
    k(c, 34, "io", LOW, slide=(0, 0.04), arm_l=(70, 60, 110, 30)), k(c, 46, "io", READY)

    c = add(clip("elbow", ("Elbow", "Coude"), 30, hurts=(10, 12), power=0.35)).wake(WHITE, 5 / T, 12 / T, *ELBOW, late=0.10, keep=0.12)
    k(c, 5, "io", at=(0, -0.065, -0.015), hips=(4, 26, 0), chest=(6, 30, 0), head=(-4, -46, 0), arm_l=(66, 128, 140, 60), foot_l=(0.01, 0.03, 0.03, 8), squash=-0.03)
    k(c, 10, "snap", at=(0, -0.045, 0.075), slide=(0, 0.10), hips=(12, -34, 0), chest=(12, -40, -4), head=(-16, 64, 0), arm_l=(96, 26, 96, -118), foot_l=(0.01, 0, 0.15, 0), foot_r=(-0.01, 0.0, -0.10, 34), squash=0.03), k(c, 14, "lin")
    k(c, 30, "io", READY)

    c = add(clip("low", ("Low kick", "Coup bas"), 25, LOW, hurts=(9, 11), power=0.2))
    k(c, 5, "io", foot_l=(0.01, 0.04, 0.02, 10), hips=(10, -20, 0)), k(c, 9, "snap", foot_l=(0.02, 0.015, 0.25, -24), hips=(-6, -26, 0), chest=(20, 8, 0), slide=(0, 0.09)), k(c, 13, "lin"), k(c, 25, "io", LOW)
    c = add(clip("sweep", ("Sweep", "Balayage"), 48, LOW, hurts=(17, 20), power=0.5)).wake(WHITE, 10 / T, 23 / T, *FOOT_R, late=0.16, keep=0.16)
    k(c, 9, "io", turn=-45, hips=(20, -10, 0), chest=(18, -24, 0), head=(-20, 60, 0), foot_r=(-0.02, 0.01, 0.0, 0))
    k(c, 17, "in", turn=92, slide=(0, 0.12), foot_r=(-0.24, 0.02, 0.02, -8), hips=(12, 0, 10), chest=(18, 10, 0), head=(-16, -60, 0), arm_l=(70, 90, 90, 80)), k(c, 20, "lin", turn=140)
    k(c, 34, "out", LOW, turn=360, slide=(0, 0.05)), k(c, 48, "io", READY, turn=360)

    c = add(clip("airlight", ("Air kick", "Pied sauté"), 30, AIR, hurts=(7, 15), power=0.3)).wake(WHITE, 1 / T, 10 / T, *FOOT_R, late=0.12, keep=0.10)
    k(c, 7, "snap", hips=(-12, 16, 0), chest=(-4, 6, 0), head=(12, -14, 0), foot_r=(0, 0.10, 0.25, -48), foot_l=(0, 0.11, 0.0, 30)), k(c, 16, "lin"), k(c, 30, "io", AIR)
    c = add(clip("airheavy", ("Falling fist", "Poing tombant"), 40, AIR, hurts=(11, 18), power=0.55)).wake(WHITE, 6 / T, 15 / T, *FIST, late=0.16, keep=0.15)
    k(c, 7, "io", hips=(-16, 14, 0), chest=(-22, 22, 0), head=(-4, -24, 0), arm_l=(168, 30, 176, 20), squash=0.06)
    k(c, 11, "in", hips=(30, -18, 0), chest=(30, -22, 0), head=(-34, 26, 0), arm_l=(48, 4, 52, 0), squash=-0.03), k(c, 20, "lin"), k(c, 40, "io", AIR)

    c = add(clip("throw", ("Throw", "Projection"), 36, hurts=(9, 11), power=0.1))
    k(c, 4, "io", chest=(4, 20, 0), arm_l=(40, 80, 90, 40)), k(c, 9, "snap", slide=(0, 0.12), hips=(14, -20, 0), chest=(14, -16, 0), head=(-20, 24, 0), arm_l=(86, 6, 88, 0), at=(0, -0.05, 0.05)), k(c, 14, "lin"), k(c, 36, "io", READY)
    c = add(clip("throwing", ("Throw", "Projection"), 52, dict(READY, slide=(0, 0.12), arm_l=(86, 6, 88, 0), chest=(14, -16, 0)), hurts=(34, 36), power=0.7))
    k(c, 12, "io", at=(0, -0.10, -0.03), hips=(14, 14, 0), chest=(16, 14, 0), head=(-20, -20, 0), arm_l=(60, 10, 96, 0), squash=-0.06)
    k(c, 25, "io", at=(0, 0.0, -0.02), hips=(-14, 6, 0), chest=(-18, 8, 0), head=(-14, -8, 0), arm_l=(160, 16, 172, 8), squash=0.05)
    k(c, 34, "in", at=(0, -0.07, 0.06), hips=(24, -10, 0), chest=(28, -16, 0), head=(-20, 18, 0), arm_l=(58, 6, 62, 0), squash=-0.06), k(c, 38, "lin"), k(c, 52, "io", READY)
    c = add(clip("thrown", ("Caught", "Attrapé"), 34, kind="hit"))
    k(c, 6, "snap", chest=(18, 0, 0), head=(18, 0, 8), arm_l=(70, 90, 100, 60), at=(0, -0.02, 0.03)), k(c, 14, "io", at=(0, -0.05, 0.03), hips=(12, 0, 0))
    k(c, 25, "io", at=(0, 0.26, 0.06), tuck=1, hips=(-34, 0, 0), chest=(-14, 0, 0), head=(18, 0, 0), arm_l=(110, 80, 130, 60), foot_l=(0, 0.04, 0.10, -20), foot_r=(0, 0.02, 0.06, -20)), k(c, 34, "in", at=(0, 0.20, -0.06), hips=(-52, 0, 0))

    c = add(clip("strike", ("Opening of the ultimate", "Ouverture de l'ultime"), 58, hurts=(11, 15), power=0.8))
    k(c, 6, "io", at=(0, -0.07, -0.05), hips=(4, 26, 0), chest=(4, 34, 0), head=(-6, -46, 0), arm_l=(60, 160, 96, 20), squash=-0.05)
    k(c, 11, "snap", at=(0, -0.055, 0.07), slide=(0, 0.20), hips=(16, -26, 0), chest=(16, -34, 0), head=(-22, 48, 0), arm_l=(90, 4, 90, 0), foot_l=(0.01, 0, 0.13, 0), foot_r=(-0.01, 0, -0.12, 26), squash=0.02), k(c, 24, "lin"), k(c, 58, "io", READY)
    c = add(clip("burst", ("Awakening", "Éveil"), 34, hurts=(8, 12), power=0.8))
    k(c, 5, "io", LOW, arm_l=(80, -30, 130, -40), head=(16, 0, 0), squash=-0.12), k(c, 8, "snap", READY, at=(0, 0.01, 0), hips=(-8, 0, 0), chest=(-20, 0, 0), head=(-20, 0, 0), arm_l=(112, 95, 122, 90), squash=0.10), k(c, 22, "lin"), k(c, 34, "io", READY)
    c = add(clip("escape", ("Escape", "Échappée"), 20, dict(READY, grow=-1, turn=-220), "idle"))
    k(c, 4, "lin", grow=-1), k(c, 14, "out", grow=0.04, turn=0, squash=0.05), k(c, 20, "io", READY, grow=0)
    c = add(clip("stuck", ("Against the wall", "Contre le mur"), 30, kind="hit"))
    k(c, 3, "snap", at=(0, 0.02, -0.08), hips=(-16, 0, 0), chest=(-16, 0, 6), head=(-22, 0, 10), arm_l=(92, 95, 104, 90), squash=-0.05), k(c, 18, "lin", at=(0, -0.01, -0.08)), k(c, 30, "in", LOW, chest=(30, 0, 0), head=(18, 0, 0))
    out += taken()
    if right != "rest":
        for c in out:
            c.keys = [(t, {n: (right if n == "arm_r" and isinstance(v, str) else v) for n, v in p.items()}, e) for t, p, e in c.keys]
    return out
