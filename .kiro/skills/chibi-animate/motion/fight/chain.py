"""Punches and kicks at three heights: what the two buttons Punch and Kick give, low, level and high. The second one of each height is a blow that is there already (`sheet.ts`, `CHAIN`).
Quick and short on purpose, each leaves from the pose another one ends in: they are pressed one after the other in any order. The body turns with each, so that two of them never look the same."""
from .poses import FIST, FOOT_R, LOW, READY, k, struck


def chain():
    c = struck("jab", ("Punch", "Poing"), 28, (8, 10), 0.3, FIST, late=0.10, keep=0.10)
    k(c, 4, "io", at=(0, -0.05, -0.02), hips=(4, -2, 0), chest=(6, 14, 0), head=(-6, -14, 0), arm_l=(62, 60, 146, 0), foot_l=(0.01, 0.02, 0.07, 4), squash=-0.02)
    k(c, 8, "snap", at=(0, -0.045, 0.07), slide=(0, 0.09), hips=(8, -30, 0), chest=(8, -36, 0), head=(-12, 60, 0), arm_l=(98, 66, 98, 64), foot_l=(0.01, 0, 0.14, 0), foot_r=(-0.01, 0, -0.09, 26), squash=0.03), k(c, 12, "lin"), k(c, 28, "io", READY)
    yield c

    c = struck("uppercut", ("High punch", "Poing haut"), 34, (10, 12), 0.45, FIST, late=0.14, keep=0.14, since=6)
    k(c, 5, "io", at=(0, -0.10, 0.0), hips=(14, 8, 4), chest=(14, 18, 6), head=(-20, -22, -4), arm_l=(20, 80, 80, 10), foot_l=(0.01, 0, 0.09, 0), squash=-0.07)
    k(c, 10, "snap", at=(0, 0.02, 0.07), slide=(0, 0.09), hips=(-4, -26, -3), chest=(-8, -34, -4), head=(-8, 52, 4), arm_l=(138, 58, 152, 52), foot_l=(0.01, 0, 0.12, 20), foot_r=(-0.01, 0, -0.08, 34), squash=0.08), k(c, 14, "lin")
    k(c, 23, "io", at=(0, -0.05, 0.02), slide=(0, 0.03), hips=(6, -18, 0), chest=(8, 0, 0), head=(-8, 16, 0), arm_l=(80, 40, 132, 6), foot_l=(0.01, 0, 0.08, 0), foot_r=(-0.01, 0, -0.07, 0), squash=-0.03), k(c, 34, "io", READY)
    yield c

    c = struck("lowpunch", ("Low punch", "Poing bas"), 31, (9, 11), 0.3, FIST, late=0.10, keep=0.10)
    k(c, 4, "io", LOW, at=(0, -0.14, -0.01), hips=(24, 2, 0), chest=(20, 14, 0), head=(-26, -12, 0), arm_l=(44, 70, 118, 10), squash=-0.08)
    k(c, 9, "snap", LOW, at=(0, -0.15, 0.07), slide=(0, 0.09), hips=(28, -30, 0), chest=(24, -34, 0), head=(-34, 58, 0), arm_l=(74, 66, 72, 64), foot_l=(0.01, 0, 0.16, 0), foot_r=(-0.01, 0, -0.10, 32), squash=-0.03), k(c, 13, "lin"), k(c, 31, "io", READY)
    yield c

    c = struck("midkick", ("Kick", "Pied"), 36, (12, 14), 0.5, FOOT_R, late=0.16, keep=0.16, since=7)
    k(c, 6, "io", at=(0, -0.055, -0.01), turn=-24, hips=(4, -20, 0), chest=(8, -10, 0), head=(-6, 46, 0), arm_l=(60, 60, 116, 20), foot_r=(-0.05, 0.05, -0.10, 30), squash=-0.04)
    k(c, 12, "snap", at=(0, 0.0, 0.03), slide=(0, 0.10), turn=66, hips=(-4, 16, 20), chest=(4, -26, 10), head=(4, -52, -18), arm_l=(74, 120, 70, 110), foot_r=(-0.33, 0.27, 0.05, -8), foot_l=(0.0, 0, 0.0, 18), squash=0.04), k(c, 16, "out", turn=88)
    k(c, 25, "io", at=(0, -0.055, 0.01), turn=26, slide=(0, 0.03), hips=(6, -6, 4), chest=(8, 0, 0), head=(-8, -10, 0), arm_l=(54, 40, 112, 6), foot_r=(-0.03, 0.05, -0.02, 10), foot_l=(0.01, 0, 0.06, 0), squash=-0.02), k(c, 36, "io", READY, turn=0)
    yield c

    c = struck("highkick", ("High kick", "Pied haut"), 42, (14, 17), 0.6, FOOT_R, late=0.18, keep=0.18, since=8)
    k(c, 7, "io", at=(0, -0.085, 0), turn=-30, hips=(10, -20, 0), chest=(12, -14, 0), head=(-12, 58, 0), arm_l=(50, 40, 112, 0), foot_r=(-0.03, 0.03, -0.12, 34), squash=-0.07)
    k(c, 14, "snap", at=(0, 0.07, 0.0), slide=(0, 0.11), turn=78, hips=(-14, 6, 34), chest=(0, -14, 2), head=(8, -56, -24), arm_l=(96, 120, 90, 100), foot_r=(-0.34, 0.56, 0.02, -20), foot_l=(0.02, 0, 0.0, 34), squash=0.08), k(c, 18, "out", turn=112)
    k(c, 29, "io", at=(0, -0.075, 0), turn=40, slide=(0, 0.04), hips=(10, -8, 8), chest=(10, 0, 0), head=(-10, -20, 0), arm_l=(56, 60, 104, 20), foot_r=(-0.03, 0.04, -0.03, 10), foot_l=(0.01, 0, 0.06, 0), squash=-0.05), k(c, 42, "io", READY, turn=0)
    yield c

    c = struck("shinkick", ("Low kick", "Pied bas"), 32, (10, 12), 0.35, FOOT_R, late=0.14, keep=0.13, since=6)
    k(c, 5, "io", at=(0, -0.075, -0.01), turn=-18, hips=(8, -16, 0), chest=(12, -6, 0), head=(-10, 36, 0), arm_l=(56, 50, 116, 10), foot_r=(-0.05, 0.03, -0.11, 24), squash=-0.05)
    k(c, 10, "snap", at=(0, -0.05, 0.03), slide=(0, 0.10), turn=60, hips=(6, 16, 8), chest=(14, -20, 4), head=(-12, -50, -8), arm_l=(66, 110, 70, 96), foot_r=(-0.34, 0.07, 0.05, -6), foot_l=(0.0, 0, 0.0, 0), squash=0.0), k(c, 14, "out", turn=80)
    k(c, 22, "io", at=(0, -0.06, 0.0), turn=22, slide=(0, 0.03), hips=(8, -8, 0), chest=(10, 0, 0), head=(-8, -6, 0), arm_l=(54, 36, 114, 4), foot_r=(-0.03, 0.03, -0.03, 8), foot_l=(0.01, 0, 0.06, 0)), k(c, 32, "io", READY, turn=0)
    yield c
