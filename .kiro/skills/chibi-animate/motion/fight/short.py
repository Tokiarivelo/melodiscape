"""The short moves of a duel, written once for every figure: stance, steps, jump, guards, blows, throw. Each is a sign, a blow and a way home, in the time the rules give it (`engine/duel/sheet.ts`, 60 ticks a second).

What a figure holds stays in its right hand: these moves strike with the left arm, the legs and the body, so a lantern, a hammer or a music player never has to be put down. A cast module may say more:
DUEL = dict(right=pose of the right arm in guard). No effects here: the sparks of a blow are drawn by the stage, where it lands."""
import numpy as np

from ..clip import Clip

T = 60.0
READY = dict(at=(0, -0.035, 0), hips=(5, -16, 0), chest=(8, 6, 0), head=(-8, 10, 0), arm_l=(52, 18, 128, -12), arm_r="rest", foot_l=(0.01, 0, 0.075, 0), foot_r=(-0.01, 0, -0.065, 0), squash=0, tuck=0, turn=0, slide=(0, 0))
LOW = dict(READY, at=(0, -0.105, -0.015), hips=(18, -14, 0), chest=(16, 4, 0), head=(-24, 10, 0), arm_l=(46, 24, 118, -8), squash=-0.06)
HIGH_GUARD = dict(READY, at=(0, -0.05, -0.03), hips=(-2, -10, 0), chest=(12, -12, 0), head=(12, 10, 0), arm_l=(84, -18, 158, -34))
LOW_GUARD = dict(LOW, chest=(24, -10, 0), head=(-10, 8, 0), arm_l=(62, -10, 118, -30))
AIR = dict(READY, at=(0, 0, 0), tuck=1, hips=(10, -12, 0), chest=(6, 4, 0), arm_l=(74, 95, 96, 70), foot_l=(0, 0.075, 0.05, 18), foot_r=(0, 0.095, -0.04, 34))


def clip(name, title, ticks, first=READY, kind="attack", hurts=None, power=0.0, loop=False):
    c = Clip(name, title, kind, ticks / T, active=[(hurts[0] / T, hurts[1] / T)] if hurts else (), loop=loop, breath=1.0 if loop else 0.3)
    c.keys = [(0, dict(first), "io")]
    return c.hit(hurts[0] / T, power) if hurts else c


def k(c, tick, ease="io", base=None, **pose):
    return c.key(tick / T, ease, **(dict(base, **pose) if base else pose))


def steps(speed, period, wide, lift):
    """Both feet of a walk on the spot: on the ground a foot goes back as fast as the fighter goes forward, so on the line of the fight it does not move."""
    far = abs(speed) * 0.6 * period

    def foot(late, base):
        def rows(t):
            u = (np.sign(speed) * t / period + late) % 1.0
            s = np.clip((u - 0.6) / 0.4, 0, 1)
            z = np.where(u < 0.6, far / 2 - far * u / 0.6, -far / 2 + far * s * s * (3 - 2 * s))
            return np.c_[np.full(len(t), base[0]), lift * np.sin(np.pi * s), z + base[1], 14 * np.sin(np.pi * s)]
        return rows
    return foot(0.0, (0.01, wide)), foot(0.5, (-0.01, -wide))


def walk(name, title, speed, lean):
    c = clip(name, title, 48, dict(READY, hips=(lean, -14, 0)), "idle", loop=True)
    for n in range(1, 5):
        k(c, 12 * n, "io", at=(0, -0.035 - 0.012 * (n % 2), 0), chest=(8, 6 - 5 * (n % 2), 0))
    l, r = steps(speed, 0.4, 0.05, 0.05)
    return c.track("foot_l", l).track("foot_r", r)


def ready():
    c = clip("ready", ("Stance", "En garde"), 96, kind="idle", loop=True)
    for n in range(1, 5):
        k(c, 24 * n, "io", at=(0, -0.035 - 0.018 * (n % 2), 0.004 * (n % 2)), chest=(8 + 2 * (n % 2), 6, 0))
    return c


def dazed():
    c = clip("dazed", ("Dazed", "Étourdi"), 72, dict(READY, arm_l=(16, 55, 18, 40), head=(16, 0, 12), chest=(12, 0, 3), hips=(2, 0, -2.4), at=(-0.0168, -0.045, 0)), "idle", loop=True)
    for n, (pitch, roll) in enumerate(((2, 18), (-8, 0), (4, -16), (16, 12)), 1):
        k(c, 18 * n, "io", head=(pitch, 0, roll), chest=(12 if n % 2 == 0 else 6, 0, roll / 4), hips=(2, 0, -roll / 5), at=(-roll * 0.0014, -0.045, 0))
    return c


def moves(right="rest"):
    out = [ready(), walk("walk", ("Forward", "Avance"), 0.78, 9), walk("walk_back", ("Back", "Recule"), -0.60, -2), dazed()]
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

    c = add(clip("launcher", ("Rising fist", "Poing levant"), 46, hurts=(14, 17), power=0.7))
    k(c, 8, "io", at=(0, -0.11, 0.01), hips=(20, 22, 0), chest=(20, 26, 0), head=(-26, -34, 0), arm_l=(12, 150, 62, 20), squash=-0.07)
    k(c, 14, "snap", at=(0, 0.045, 0.05), slide=(0, 0.10), hips=(-8, -20, 0), chest=(-14, -30, 0), head=(-14, 36, 0), arm_l=(156, 8, 172, 4), foot_l=(0.01, 0.0, 0.09, 26), foot_r=(-0.01, 0.0, -0.05, 34), squash=0.09), k(c, 24, "lin", at=(0, 0.05, 0.05))
    k(c, 34, "io", LOW, slide=(0, 0.04), arm_l=(70, 60, 110, 30)), k(c, 46, "io", READY)

    c = add(clip("low", ("Low kick", "Coup bas"), 25, LOW, hurts=(9, 11), power=0.2))
    k(c, 5, "io", foot_l=(0.01, 0.04, 0.02, 10), hips=(10, -20, 0)), k(c, 9, "snap", foot_l=(0.02, 0.015, 0.25, -24), hips=(-6, -26, 0), chest=(20, 8, 0), slide=(0, 0.09)), k(c, 13, "lin"), k(c, 25, "io", LOW)
    c = add(clip("sweep", ("Sweep", "Balayage"), 48, LOW, hurts=(17, 20), power=0.5))
    k(c, 9, "io", turn=-45, hips=(20, -10, 0), chest=(18, -24, 0), head=(-20, 60, 0), foot_r=(-0.02, 0.01, 0.0, 0))
    k(c, 17, "in", turn=92, slide=(0, 0.12), foot_r=(-0.24, 0.02, 0.02, -8), hips=(12, 0, 10), chest=(18, 10, 0), head=(-16, -60, 0), arm_l=(70, 90, 90, 80)), k(c, 20, "lin", turn=140)
    k(c, 34, "out", LOW, turn=360, slide=(0, 0.05)), k(c, 48, "io", READY, turn=360)

    c = add(clip("airlight", ("Air kick", "Pied sauté"), 30, AIR, hurts=(7, 15), power=0.3))
    k(c, 7, "snap", hips=(-12, 16, 0), chest=(-4, 6, 0), head=(12, -14, 0), foot_r=(0, 0.10, 0.25, -48), foot_l=(0, 0.11, 0.0, 30)), k(c, 16, "lin"), k(c, 30, "io", AIR)
    c = add(clip("airheavy", ("Falling fist", "Poing tombant"), 40, AIR, hurts=(11, 18), power=0.55))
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
    if right != "rest":
        for c in out:
            c.keys = [(t, {n: (right if n == "arm_r" and isinstance(v, str) else v) for n, v in p.items()}, e) for t, p, e in c.keys]
    return out
