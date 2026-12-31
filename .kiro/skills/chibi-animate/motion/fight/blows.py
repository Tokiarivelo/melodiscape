"""The blows, throws and turns a direction, a dash, a jump, the floor or a parry give to everybody (`docs/combat-moves-research.md` § 3), and what a throw does to the one who is held. Written like `short.py`:
a sign, a blow, a way home, at the ticks of `engine/duel/sheet.ts`."""
from .poses import AIR, ELBOW, FIST, FLYING, FOOT_L, FOOT_R, HIGH_GUARD, LOW, LYING, READY, clip, k, struck

HEAD, KNEE, SHOE = ("head", 0.45, 1.0), ("shin_r", -0.2, 0.35), ("foot_l", -0.4, 2.0)


def standing():
    c = struck("hook", ("Hook, stepping back", "Crochet en reculant"), 35, (11, 13), 0.4, FIST)
    k(c, 5, "io", at=(0, -0.06, -0.035), hips=(4, 26, 0), chest=(6, 30, -4), head=(-4, -46, 0), arm_l=(80, 116, 100, 64), foot_r=(-0.01, 0.02, -0.13, 10), squash=-0.03)
    k(c, 11, "snap", at=(0, -0.035, 0.05), slide=(0, 0.09), hips=(6, -36, 0), chest=(6, -44, 6), head=(-8, 72, -4), arm_l=(94, 78, 92, 26), foot_l=(0.01, 0, 0.10, 22), foot_r=(-0.01, 0, -0.10, 20), squash=0.03), k(c, 15, "lin"), k(c, 35, "io", READY)
    yield c

    c = struck("backfist", ("Turned fist", "Poing retourné"), 47, (19, 22), 0.7, FIST, late=0.18, keep=0.18, since=9)
    k(c, 6, "io", at=(0, -0.075, 0), turn=46, hips=(8, 14, 0), chest=(10, 18, 0), head=(-6, -58, 0), arm_l=(58, -18, 120, -70), squash=-0.04)
    k(c, 13, "io", at=(0, -0.06, 0), turn=176, hips=(8, 6, 0), chest=(8, 10, 0), head=(-6, 62, 0), arm_l=(66, 4, 124, -54), foot_l=(0.01, 0, 0.04, 0), foot_r=(-0.01, 0.02, -0.04, 12))
    k(c, 19, "in", at=(0, -0.02, 0.02), turn=278, slide=(0, 0.10), hips=(4, 0, 4), chest=(2, 6, 6), head=(-6, 70, -4), arm_l=(94, 92, 94, 92), foot_l=(0.05, 0, 0.0, 0), foot_r=(-0.07, 0, 0.02, 0), squash=0.05), k(c, 23, "lin", turn=302)
    k(c, 35, "io", at=(0, -0.06, 0), turn=360, slide=(0, 0.03), hips=(8, -12, 0), chest=(10, 0, 0), head=(-8, 10, 0), arm_l=(60, 60, 104, 20), foot_l=(0.01, 0, 0.07, 0), foot_r=(-0.01, 0, -0.06, 0), squash=-0.03), k(c, 47, "io", READY, turn=360)
    yield c

    c = struck("knee", ("Rising knee", "Genou montant"), 36, (12, 14), 0.55, KNEE)
    k(c, 6, "io", at=(0, -0.07, -0.02), hips=(10, -24, 0), chest=(14, -14, 0), head=(-16, 28, 0), arm_l=(98, 24, 112, 4), foot_r=(-0.01, 0.02, -0.13, 32), squash=-0.05)
    k(c, 12, "snap", at=(0, 0.01, 0.07), slide=(0, 0.11), hips=(-20, 24, 0), chest=(8, 10, 0), head=(6, -24, 0), arm_l=(44, 26, 98, -14), foot_r=(0.03, 0.24, 0.13, 34), foot_l=(0.01, 0, 0.06, 26), squash=0.05), k(c, 17, "lin")
    k(c, 26, "io", at=(0, -0.05, 0.02), slide=(0, 0.04), hips=(4, -4, 0), chest=(8, 0, 0), head=(-6, 6, 0), arm_l=(52, 30, 116, 0), foot_r=(-0.01, 0.03, -0.02, 6), squash=-0.02), k(c, 36, "io", READY)
    yield c

    c = clip("weave", ("Duck", "Esquive basse"), 26, kind="idle")
    k(c, 6, "out", at=(-0.045, -0.115, 0.0), hips=(20, -12, -9), chest=(16, -2, -10), head=(-18, 10, 4), arm_l=(60, 0, 126, -30), foot_l=(0.02, 0, 0.08, 0), foot_r=(-0.03, 0, -0.07, 0), squash=-0.07)
    k(c, 13, "io", at=(0.0, -0.14, 0.03), hips=(28, -16, 0), chest=(22, 0, 0), head=(-26, 12, 0), squash=-0.09), k(c, 19, "io", at=(0.045, -0.085, 0.02), hips=(14, -20, 8), chest=(12, 10, 9), head=(-14, 8, -4), squash=-0.03), k(c, 26, "io", READY)
    yield c

    c = struck("body", ("Body blow", "Crochet au corps"), 30, (9, 11), 0.45, FIST, first=LOW)
    k(c, 4, "io", at=(0.03, -0.11, 0.0), hips=(16, 24, 7), chest=(14, 28, 8), head=(-16, -44, -8), arm_l=(34, 118, 92, 66), foot_l=(0.02, 0, 0.09, 0), squash=-0.07)
    k(c, 9, "snap", at=(0.0, -0.065, 0.075), slide=(0, 0.09), hips=(10, -32, -4), chest=(10, -42, -8), head=(-12, 68, 6), arm_l=(66, 70, 88, 34), foot_l=(0.01, 0, 0.12, 16), foot_r=(-0.01, 0, -0.10, 28), squash=0.02), k(c, 14, "lin"), k(c, 30, "io", READY)
    yield c

    c = struck("axe", ("Falling heel", "Talon tombant"), 48, (17, 20), 0.65, FOOT_R, late=0.18, keep=0.18, since=7)
    k(c, 6, "io", at=(0, -0.075, -0.01), hips=(8, -20, 0), chest=(10, -10, 0), head=(-10, 24, 0), arm_l=(60, 100, 90, 70), foot_r=(-0.01, 0.03, -0.08, 26), squash=-0.05)
    k(c, 13, "io", at=(0, 0.03, -0.01), slide=(0, 0.06), hips=(-40, 18, 0), chest=(4, 6, 0), head=(26, -20, 0), arm_l=(70, 130, 84, 115), foot_r=(0.02, 0.48, 0.22, -96), foot_l=(0, 0, 0.03, 30), squash=0.07)
    k(c, 17, "in", at=(0, 0.0, 0.05), slide=(0, 0.13), hips=(-18, 22, 0), chest=(6, 8, 0), head=(8, -24, 0), foot_r=(0.02, 0.27, 0.35, -52), foot_l=(0, 0, 0.0, 24)), k(c, 21, "in", at=(0, -0.09, 0.07), hips=(20, 14, 0), chest=(18, 4, 0), head=(-26, -14, 0), arm_l=(46, 120, 70, 90), foot_r=(0.0, 0.0, 0.24, 0), foot_l=(0, 0, -0.08, 26), squash=-0.08)
    k(c, 28, "lin"), k(c, 48, "io", READY)
    yield c


def rushing():
    c = struck("headbutt", ("Forehead", "Coup de tête"), 37, (9, 12), 0.5, HEAD)
    k(c, 4, "io", at=(0, -0.045, -0.03), hips=(-8, -8, 0), chest=(-16, 0, 0), head=(-22, 6, 0), arm_l=(34, 150, 60, 120), foot_l=(0.01, 0.03, 0.10, -8), squash=0.02)
    k(c, 9, "snap", at=(0, -0.05, 0.10), slide=(0, 0.14), hips=(30, -6, 0), chest=(20, 0, 0), head=(22, 4, 0), arm_l=(42, 165, 56, 150), foot_l=(0.01, 0, 0.17, 0), foot_r=(-0.01, 0, -0.13, 38), squash=0.03), k(c, 14, "lin")
    k(c, 22, "io", at=(0, -0.045, 0.0), slide=(0, 0.06), hips=(0, -10, 0), chest=(0, 4, 0), head=(-12, 10, 6), arm_l=(40, 80, 90, 40), foot_l=(0.01, 0, 0.09, 0), foot_r=(-0.01, 0, -0.07, 0)), k(c, 37, "io", READY)
    yield c

    c = struck("flyknee", ("Flying knee", "Genou volant"), 48, (14, 18), 0.65, KNEE, since=8)
    k(c, 5, "io", LOW, arm_l=(40, 160, 70, 130), at=(0, -0.11, 0.03))
    k(c, 10, "out", at=(0, 0.11, 0.05), tuck=1, slide=(0, 0.05), hips=(4, -14, 0), chest=(4, -8, 0), head=(-8, 16, 0), arm_l=(110, 60, 130, 40), foot_r=(0, 0.06, -0.08, 40), foot_l=(0, 0.0, -0.04, 50), squash=0.07)
    k(c, 14, "snap", at=(0, 0.17, 0.09), slide=(0, 0.13), hips=(-12, 22, 0), chest=(10, 10, 0), head=(2, -22, 0), arm_l=(50, 140, 70, 110), foot_r=(0.03, 0.22, 0.14, 34), foot_l=(0, 0.02, -0.12, 58), squash=0.03), k(c, 20, "lin", at=(0, 0.13, 0.10))
    k(c, 28, "in", LOW, slide=(0, 0.08), tuck=0, squash=-0.10), k(c, 48, "io", READY)
    yield c

    c = struck("slide", ("Slide", "Glissade"), 46, (12, 18), 0.4, FOOT_L, since=6)
    k(c, 5, "io", at=(0, -0.11, 0), hips=(-6, -14, 0), chest=(14, 0, 0), head=(-4, 10, 0), arm_l=(50, 120, 80, 100), foot_l=(0.01, 0.03, 0.17, -20), squash=-0.05)
    k(c, 12, "snap", at=(0, -0.185, 0.0), slide=(0, 0.12), hips=(-48, -10, 0), chest=(14, 4, 0), head=(26, 8, 0), arm_l=(60, 150, 40, 140), foot_l=(0.02, 0.03, 0.36, -58), foot_r=(-0.02, 0.03, 0.14, 6), squash=0), k(c, 24, "lin")
    k(c, 35, "io", LOW, slide=(0, 0.06)), k(c, 46, "io", READY)
    yield c

    c = struck("lunge", ("Lunge", "Fente"), 46, (14, 17), 0.6, FIST)
    k(c, 7, "io", at=(0, -0.075, -0.06), hips=(6, 26, 0), chest=(6, 30, 0), head=(-6, -48, 0), arm_l=(56, 156, 116, 14), foot_l=(0.01, 0.02, 0.02, 6), squash=-0.05)
    k(c, 14, "snap", at=(0, -0.095, 0.13), slide=(0, 0.17), hips=(16, -34, 0), chest=(12, -40, 0), head=(-20, 66, 0), arm_l=(92, 72, 92, 70), foot_l=(0.01, 0, 0.24, 0), foot_r=(-0.01, 0, -0.17, 38), squash=0.03), k(c, 21, "lin")
    k(c, 33, "io", at=(0, -0.07, 0.04), slide=(0, 0.07), hips=(8, -20, 0), chest=(8, -8, 0), head=(-10, 24, 0), arm_l=(66, 14, 112, -6), foot_l=(0.01, 0, 0.11, 0), foot_r=(-0.01, 0, -0.08, 8), squash=-0.02), k(c, 46, "io", READY)
    yield c


def rising():
    c = struck("riselow", ("Low kick, getting up", "Relevée basse"), 40, (11, 13), 0.25, SHOE, first=LYING)
    k(c, 6, "io", LOW, at=(0, -0.17, -0.06), slide=(0, -0.10), hips=(-18, -20, 0), chest=(10, 0, 0), head=(4, 14, 0), arm_l=(46, 140, 40, 130), foot_l=(0.01, 0.05, 0.10, 0), foot_r=(-0.02, 0, 0.03, 0))
    k(c, 11, "snap", at=(0, -0.155, 0.0), slide=(0, 0.07), hips=(-30, -28, 0), chest=(16, 4, 0), head=(16, 18, 0), foot_l=(0.02, 0.02, 0.33, -40), foot_r=(-0.02, 0, 0.0, 14)), k(c, 16, "lin"), k(c, 27, "io", LOW, slide=(0, 0.03)), k(c, 40, "io", READY)
    yield c

    c = struck("risekick", ("Turning kick, getting up", "Relevée tournante"), 46, (14, 17), 0.5, FOOT_R, first=LYING, late=0.18, keep=0.18, since=7)
    k(c, 7, "io", LOW, at=(0, -0.11, 0), slide=(0, -0.08), turn=100, hips=(44, 0, 0), chest=(34, 0, 0), head=(-30, 40, 0), arm_l=(100, 16, 96, 6), foot_l=(0.02, 0, 0.02, 0), foot_r=(-0.02, 0.03, -0.12, 30))
    k(c, 14, "snap", at=(0, -0.02, -0.02), slide=(0, 0.08), turn=186, hips=(72, 0, 0), chest=(34, 0, 0), head=(-40, 0, 0), arm_l=(106, 14, 102, 6), foot_r=(0, 0.42, -0.30, 78), foot_l=(0.02, 0, 0.0, 10), squash=0.05), k(c, 19, "lin", turn=232)
    k(c, 32, "io", LOW, turn=344, slide=(0, 0.03)), k(c, 46, "io", READY, turn=360)
    yield c


def answering():
    c = struck("riposte", ("Riposte", "Riposte"), 29, (6, 8), 0.45, FIST, first=dict(HIGH_GUARD, chest=(6, 14, 0)))
    k(c, 6, "snap", READY, at=(0, -0.07, 0.10), slide=(0, 0.13), hips=(12, -34, 0), chest=(8, -42, 0), head=(-16, 68, 0), arm_l=(96, 74, 96, 72), foot_l=(0.01, 0, 0.19, 0), foot_r=(-0.01, 0, -0.13, 34), squash=0.03), k(c, 11, "lin"), k(c, 29, "io", READY)
    yield c

    c = struck("answer", ("Turning answer", "Contre tournant"), 46, (12, 15), 0.75, FOOT_R, first=HIGH_GUARD, late=0.18, keep=0.18, since=6)
    k(c, 6, "io", READY, at=(0, -0.09, 0), turn=112, hips=(18, 0, 0), chest=(14, 0, 0), head=(-10, 62, 0), arm_l=(58, 20, 110, -10), foot_r=(-0.01, 0.03, -0.06, 20), squash=-0.07)
    k(c, 12, "snap", at=(0, 0.045, -0.02), slide=(0, 0.09), turn=192, hips=(48, 6, 0), chest=(14, 20, 0), head=(-26, 46, 0), arm_l=(70, 96, 84, 80), foot_r=(0, 0.50, -0.26, 84), foot_l=(0.01, 0, 0.0, 30), squash=0.08), k(c, 17, "lin", turn=214)
    k(c, 30, "io", LOW, turn=338, slide=(0, 0.03)), k(c, 46, "io", READY, turn=360)
    yield c


def flying():
    c = struck("dive", ("Dive", "Plongeon"), 40, (8, 24), 0.55, FOOT_R, first=AIR)
    k(c, 5, "io", hips=(16, -8, 0), chest=(16, 0, 0), head=(-20, 8, 0), arm_l=(60, 60, 110, 30), foot_l=(0, 0.14, 0.05, 20), foot_r=(0, 0.14, 0.02, 20), squash=-0.06)
    k(c, 8, "snap", hips=(-26, 14, 0), chest=(-4, 4, 0), head=(26, -10, 0), arm_l=(124, 120, 140, 100), foot_r=(0, 0.02, 0.17, -34), foot_l=(0, 0.13, 0.05, 30), squash=0.07), k(c, 25, "lin"), k(c, 33, "io", LOW, squash=-0.10), k(c, 40, "io", LOW)
    yield c

    c = clip("feint", ("Feint", "Feinte"), 9, dict(READY, at=(0, -0.06, -0.03), hips=(-2, -26, 0), chest=(6, -14, 0), head=(-4, 30, 0), foot_r=(-0.01, 0.04, -0.07, 20)), "idle")
    k(c, 9, "out", READY)
    yield c


def throwing():
    held = dict(READY, slide=(0, 0.12), arm_l=(86, 38, 88, 34), chest=(14, -16, 0))
    c = clip("throwingf", ("Throw forward", "Projection avant"), 52, held, hurts=(30, 32), power=0.7)
    k(c, 12, "io", at=(0, -0.10, -0.05), slide=(0, 0.05), hips=(10, 18, 0), chest=(12, 16, 0), head=(-14, -26, 0), arm_l=(64, 14, 116, -10), foot_l=(0.01, 0, 0.06, 0), foot_r=(-0.01, 0, -0.10, 0), squash=-0.05)
    k(c, 23, "io", at=(0, -0.12, -0.01), hips=(24, 20, 0), chest=(16, 18, 0), head=(-26, -30, 0), squash=-0.08)
    k(c, 30, "snap", at=(0, -0.04, 0.12), slide=(0, 0.16), hips=(18, -30, 0), chest=(12, -34, 0), head=(-20, 56, 0), arm_l=(94, 62, 94, 60), foot_l=(0.01, 0, 0.21, 0), foot_r=(-0.01, 0, -0.16, 40), squash=0.06), k(c, 37, "lin"), k(c, 52, "io", READY)
    yield c

    c = clip("throwingb", ("Throw back", "Projection arrière"), 60, held, hurts=(32, 34), power=0.75)
    k(c, 6, "io", at=(0, -0.05, -0.02), hips=(8, 10, 0), chest=(8, 10, 0), head=(-10, -14, 0), arm_l=(74, 10, 104, 0))
    k(c, 14, "io", at=(0, -0.13, 0.03), slide=(0, 0.10), turn=150, hips=(26, 0, 0), chest=(18, 0, 0), head=(-14, 10, 0), arm_l=(140, 30, 168, 10), foot_l=(0.02, 0, 0.03, 0), foot_r=(-0.02, 0, 0.0, 0), squash=-0.09)
    k(c, 23, "io", at=(0, -0.05, -0.02), turn=176, hips=(52, 0, 0), chest=(26, 0, 0), head=(-20, 0, 0), arm_l=(128, 16, 150, 6), squash=0.03)
    k(c, 32, "in", at=(0, -0.09, -0.02), slide=(0, 0.0), turn=180, hips=(56, 0, 0), chest=(34, 0, 0), head=(-36, 0, 0), arm_l=(70, 6, 74, 0), foot_l=(0.01, 0, 0.09, 0), foot_r=(-0.01, 0, -0.05, 10), squash=-0.06), k(c, 39, "lin"), k(c, 60, "io", READY, turn=180)
    yield c

    c = clip("takedown", ("Take-down", "Fauchage aux jambes"), 50, hurts=(16, 19), power=0.1)
    k(c, 7, "io", at=(0, -0.12, -0.02), hips=(24, -8, 0), chest=(18, 0, 0), head=(-34, 6, 0), arm_l=(40, 60, 90, 20), squash=-0.08)
    k(c, 16, "in", at=(0, -0.15, 0.10), slide=(0, 0.17), hips=(52, -8, 0), chest=(16, 0, 0), head=(-46, 6, 0), arm_l=(84, 30, 88, -10), foot_l=(0.01, 0, 0.22, 0), foot_r=(-0.01, 0.0, -0.17, 40), squash=0), k(c, 22, "lin"), k(c, 34, "io", LOW, slide=(0, 0.06)), k(c, 50, "io", READY)
    yield c
    c = clip("takingdown", ("Take-down", "Fauchage aux jambes"), 56, dict(READY, at=(0, -0.15, 0.10), slide=(0, 0.17), hips=(52, -8, 0), chest=(16, 0, 0), head=(-46, 6, 0), arm_l=(84, 30, 88, -10), foot_l=(0.01, 0, 0.22, 0), foot_r=(-0.01, 0.0, -0.17, 40)), hurts=(26, 28), power=0.6)
    k(c, 13, "io", at=(0, -0.07, 0.06), slide=(0, 0.16), hips=(26, -4, 0), chest=(8, 0, 0), head=(-26, 4, 0), arm_l=(78, 20, 116, -10), foot_r=(-0.01, 0, -0.05, 8), squash=0.04)
    k(c, 26, "in", at=(0, -0.17, 0.12), slide=(0, 0.22), hips=(54, -4, 0), chest=(20, 0, 0), head=(-44, 4, 0), arm_l=(66, 20, 70, 0), foot_l=(0.01, 0, 0.20, 0), foot_r=(-0.02, 0, -0.14, 50), squash=-0.06), k(c, 33, "lin"), k(c, 44, "io", LOW, slide=(0, 0.06)), k(c, 56, "io", READY)
    yield c

    c = clip("airthrow", ("Throw in the air", "Saisie en l'air"), 34, AIR, hurts=(5, 9), power=0.1)
    k(c, 5, "snap", hips=(8, -20, 0), chest=(14, -18, 0), head=(-16, 30, 0), arm_l=(92, 38, 92, 32), squash=0.03), k(c, 12, "lin"), k(c, 34, "io", AIR)
    yield c
    c = clip("airthrowing", ("Throw in the air", "Saisie en l'air"), 50, dict(AIR, arm_l=(92, 38, 92, 32), chest=(14, -18, 0)), hurts=(26, 28), power=0.7)
    k(c, 14, "io", hips=(-14, 10, 0), chest=(-16, 14, 0), head=(4, -16, 0), arm_l=(150, 14, 164, 6), squash=0.05), k(c, 26, "in", hips=(34, -10, 0), chest=(28, -14, 0), head=(-34, 18, 0), arm_l=(56, 4, 58, 0), squash=-0.05), k(c, 32, "lin"), k(c, 50, "io", LOW)
    yield c


def held():
    """The other side of each throw: until it is let go, then it flies like anybody (`down`)."""
    grip = dict(hips=(-6, 0, 0), chest=(8, 0, 0), head=(-14, 0, 8), arm_l=(70, 60, 100, 40), at=(0, -0.02, -0.05))
    c = clip("thrown_throwingf", ("Caught, pushed", "Attrapé, repoussé"), 34, kind="hit")
    k(c, 6, "snap", **grip), k(c, 16, "io", at=(0, -0.05, -0.05), hips=(-4, 0, 0), chest=(6, 0, 0), head=(-10, 0, -6), foot_r=(-0.01, 0.04, -0.05, 20)), k(c, 27, "io", at=(0, -0.05, -0.04), hips=(-4, 0, 0), arm_l=(60, 40, 104, 0))
    k(c, 30, "snap", at=(0, 0.03, -0.06), hips=(-22, 0, 0), chest=(16, 0, 0), head=(26, 0, 0), arm_l=(92, 20, 80, 0), foot_l=(0.01, 0.05, 0.14, -20), foot_r=(-0.01, 0.02, 0.06, -10), squash=0.05), k(c, 34, "lin")
    yield c
    c = clip("thrown_throwingb", ("Caught, thrown over", "Attrapé, passé par-dessus"), 34, kind="hit")
    k(c, 6, "snap", **grip), k(c, 14, "io", at=(0, 0.58, -0.10), tuck=1, hips=(56, 0, 0), chest=(24, 0, 0), head=(-8, 0, 0), arm_l=(110, 40, 120, 20), foot_l=(0, 0.03, -0.04, 30), foot_r=(0, 0.02, -0.08, 30))
    k(c, 23, "lin", at=(0, 1.14, 0.0), hips=(168, 0, 0), chest=(20, 0, 0), arm_l=(130, 80, 140, 60)), k(c, 28, "lin", at=(0, 0.74, 0.0), hips=(228, 0, 0)), k(c, 32, "in", at=(0, 0.10, 0.0), hips=(276, 0, 0), chest=(4, 0, 0), head=(14, 0, 0), arm_l=(95, 60, 110, 50), foot_l=(0, 0.04, 0.12, -20), foot_r=(0, 0.02, 0.08, -20)), k(c, 34, "lin")
    yield c
    c = clip("thrown_takingdown", ("Caught by the legs", "Pris aux jambes"), 34, kind="hit")
    k(c, 5, "snap", at=(0, -0.03, 0.02), hips=(30, 0, 0), chest=(26, 0, 0), head=(-6, 0, 6), arm_l=(80, 50, 60, 20), foot_l=(0.01, 0.02, 0.0, 20)), k(c, 14, "io", FLYING, at=(0, 0.12, -0.02), hips=(-8, 0, 0), chest=(14, 0, 0), head=(4, 0, 0), arm_l=(120, 80, 130, 60), foot_l=(0, 0.06, 0.12, 0), foot_r=(0, 0.05, 0.10, 0))
    k(c, 26, "in", LYING, at=(0, -0.10, -0.08), slide=(0, -0.10)), k(c, 34, "lin")
    yield c
    c = clip("thrown_airthrowing", ("Caught in the air", "Attrapé en l'air"), 34, dict(FLYING, hips=(-20, 0, 0)), "hit")
    k(c, 6, "snap", hips=(10, 0, 0), chest=(20, 0, 0), head=(14, 0, 6), at=(0, 0.02, 0)), k(c, 15, "io", at=(0, 0.20, 0), hips=(-60, 0, 0), chest=(-10, 0, 0), arm_l=(130, 70, 150, 60)), k(c, 26, "in", at=(0, 0.04, 0.02), hips=(-104, 0, 0), chest=(-14, 0, 0), head=(-10, 0, 0)), k(c, 34, "lin")
    yield c


def blows():
    return [*standing(), *rushing(), *rising(), *answering(), *flying(), *throwing(), *held()]
