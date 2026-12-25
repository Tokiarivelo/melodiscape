"""Moves any character can wear."""
from ..clip import Clip


def idle(title="Garde", **stance):
    c = Clip("idle", title, "idle", 4.8, loop=True, breath=1.6)
    c.keys = [(0, dict(stance), "io")]
    c.key(1.2, head=(1, 6, 2), chest=(0, 2, 0.8), hips=(0, 0, -0.8), at=(-0.004, 0, 0)).key(2.4, head=(0, 0, 0), chest=(0, 0, 0), hips=(0, 0, 0), at=(0, 0, 0))
    return c.key(3.6, head=(2, -6, -2), chest=(0, -2, -0.8), hips=(0, 0, 0.8), at=(0.004, 0, 0)).key(4.8, head=(0, 0, 0), chest=(0, 0, 0), hips=(0, 0, 0), at=(0, 0, 0))


def hit(**stance):
    """Struck: thrown back at once, then slow to come forward."""
    c = Clip("hit", ("Hit", "Touché"), "hit", 1.0)
    c.key(0.07, "snap", hips=(-10, 8, 4), chest=(-20, 14, 6), head=(-18, 12, 8), at=(0, -0.02, -0.05), squash=-0.05, arm_r=(48, 70, 80, 50), foot_l=(0, 0.02, 0.03, -12))
    c.key(0.17, "out", hips=(-13, 10, 5), chest=(-24, 16, 8), head=(6, 12, 8), at=(0, -0.03, -0.07), squash=0)
    c.key(0.62, "io", hips=(6, 0, 0), chest=(10, 0, 0), head=(8, 0, 0), at=(0, -0.02, 0.01), arm_r="rest", foot_l=(0, 0, 0, 0))
    return c.key(1.0, "io", hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), at=(0, 0, 0)).hit(0.05, 0.5)
