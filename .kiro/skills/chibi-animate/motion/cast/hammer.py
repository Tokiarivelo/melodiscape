"""The hammer hero (generation 3, licensed character, fan art): lightning, a hammer that comes back, a cape that follows late."""
import numpy as np

from .. import fx
from .. import powers as pw
from ..clip import Clip
from ..fx import lin
from ..hands import hanging
from . import common

SKELETON = dict(
    floor=0.006,
    joints=dict(body=(0.004, 0.375, -0.004), spine=(0.004, 0.440, -0.006), chest=(0.006, 0.540, -0.008), head=(0.018, 0.722, -0.012),
                arm_r=(-0.136, 0.616, -0.006), fore_r=(-0.196, 0.528, -0.008), hand_r=(-0.236, 0.468, 0.024), arm_l=(0.142, 0.616, -0.006), fore_l=(0.254, 0.528, 0.002), hand_l=(0.270, 0.440, 0.036),
                thigh_l=(0.088, 0.325, -0.006), shin_l=(0.118, 0.215, -0.004), foot_l=(0.128, 0.095, -0.004)),
    tips=dict(head=(0.03, 1.2, 0), hand_r=(-0.232, 0.38, 0.085), hand_l=(0.262, 0.33, 0.075), foot_l=(0.16, 0.03, 0.09), foot_r=(-0.16, 0.03, 0.09)),
    extra=[("hammer", "hand_r", (-0.233, 0.417, 0.080), (-0.36, 0.19, 0.15)), ("cape_1", "chest", (0.03, 0.690, -0.060), (0.08, 0.50, -0.140)), ("cape_2", "cape_1", (0.08, 0.500, -0.140), (0.12, 0.28, -0.165)),
           ("cape_3", "cape_2", (0.12, 0.280, -0.165), (0.17, 0.02, -0.190))],
    trunk=[(0.262, 0.185, 0.140, -0.008), (0.350, 0.160, 0.122, -0.006), (0.440, 0.130, 0.100, -0.006), (0.540, 0.135, 0.100, -0.006), (0.620, 0.140, 0.095, -0.006), (0.680, 0.115, 0.085, -0.008), (0.735, 0.075, 0.070, -0.010)],
    limb=dict(arm=0.054, leg=0.07))
SPRINGS = [("cape_1", 1.5, 7.0, 90.0, 38), ("cape_2", 1.5, 6.0, 55.0, 30), ("cape_3", 1.5, 5.0, 34.0, 30)]              # joint, gravity, damping, stiffness, degrees it may leave its rest

SINK = dict(hammer=0.01)
HANDS = dict(l=hanging((0.254, 0.528, 0.002), (0.270, 0.440, 0.036), 1, 0.00158, new="hand_l", rest=1))
PARTS = [("hammer", "=hammer"), ("handle", "=hammer"), ("hand_r", "=hand_r"), ("hand_l", "~hand_l"), ("bracer_r", "=fore_r"), ("bracer_l", "=fore_l"), ("cape_cowl", "=chest"), ("cape", "~cape_1 cape_2 cape_3"),
         ("tunic", "~arms"), ("sleeves", "~arms"), ("straps", "on tunic"), ("discs", "with tunic"), ("trousers", "~legs"), ("skirt", "=body"), ("belt", "=body"), ("tab_*", "=body"), ("ring", "=body"), ("hip", "=body"),
         ("boot_r", "=foot_r"), ("sole_r", "=foot_r"), ("boot_l", "=foot_l"), ("sole_l", "=foot_l"), ("head", "~neck"), ("*", "=head")]

SKY, VIOLET, STEEL, DUST = lin(110, 200, 255), lin(130, 130, 255), lin(210, 235, 255), lin(170, 176, 196)
FLOOR = 0.012
UP = (140, 84, 158, 66)
SLAM, HELD = (1, -44, 24, 0), (0, 0, 0, 0)                                             # the hammer lying forward on the ground; the hammer as the wrist has it


FACE = dict(mouth=(0.038, 0.829, 0.088))                                               # painted on the head: x, y, width
HEAD = ("hammer", (-0.325, 0.255, 0.132))                                              # the middle of the hammer's head
BLADE = ("hammer", (-0.27, 0.35, 0.10), (-0.385, 0.145, 0.165))                       # what draws its trail


def entrance():
    """The sky opens, three bolts, he is there, one knee down."""
    c = Clip("entrance", ("Entrance: carried by lightning", "Entrée : porté par la foudre"), "entrance", 3.6, active=[(0.55, 0.70)])
    crouch = dict(at=(0, -0.105, 0.02), hips=(24, 0, 0), chest=(20, 12, 0), head=(12, 0, 0), arm_r=(56, 30, 54, 20), arm_l=(70, 100, 80, 90), grip_r=SLAM, foot_r=(-0.02, 0, -0.08, 25), foot_l=(0.03, 0, 0.07, 0))
    c.keys = [(0, dict(grow=-1, **crouch), "io")]
    c.key(0.54, "hold").key(0.56, "lin", grow=0, squash=-0.12).key(0.75, "out", squash=0).key(1.30, "io", head=(18, 0, 0))
    c.key(1.75, "over", at=(0, 0.004, 0), hips=(-4, 0, 0), chest=(-10, 0, 0), head=(-10, 0, 0), arm_r=UP, grip_r=HELD, arm_l=(40, 90, 60, 60), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(2.55, "io", chest=(-8, 4, 0))
    c.key(3.1, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest").key(3.6)
    for t, x, z, s, p in ((0.16, -0.55, -0.1, 1, 0.5), (0.34, 0.5, 0.1, 2, 0.6), (0.54, 0, 0.02, 3, 1.5)):
        pw.strike(c, t, x, z, SKY, 2.4, s, p, 0.42 if x == 0 else 0.26, FLOOR)
    pw.pillar(c, 0.50, 1.10, (0, FLOOR, 0), SKY, 0.30, 3, 0.8, 0.9, -1, True)
    pw.shock(c, 0.55, (0, FLOOR, 0), SKY, 1.35)
    pw.split(c, 0.55, (0, FLOOR, 0), SKY, 0.85, 1.9, 2, 12, 0.5)
    pw.dust(c, 0.56, (0, FLOOR, 0), DUST, 0.85, 1.2, 5)
    pw.cling(c, 0.62, 1.95, HEAD, SKY, 0.10, 0.4)
    c.fx(fx.bolt(SKY, 4), (1.80, (-0.40, 1.02, 0.12), (0.7, 1.4, 0.7)), (2.12, (-0.40, 1.02, 0.12), (0.7, 1.4, 0.7)), draw=[(1.80, -1, 0), (1.86, -1, 1.1)], fade=[(1.80, 0.6), (1.86, 1), (1.92, 0.4), (1.95, 0.9), (2.12, 0)])
    pw.impact(c, 1.86, (0, 0, 0), SKY, 0.42, 1.0, 26, 3, HEAD, 0.4)
    pw.cling(c, 1.95, 2.9, HEAD, SKY, 0.09, 0.45)
    c.dark((0.0, 0.85), (1.2, 0.75), (2.1, 0.55), (3.0, 0))
    return c.hit(0.17, 0.3, "thunder").hit(0.35, 0.35, "thunder").hit(0.55, 1.0, "land").hit(1.85, 0.5, "thunder")


def combo():
    """Across, back, and down."""
    c = Clip("combo", ("Combo: backhand, spin, anvil", "Combo : revers, volte, enclume"), "attack", 2.6, active=[(0.30, 0.42), (0.78, 0.94), (1.56, 1.68)])
    c.foe(10, 0.70)
    c.key(0.18, "io", turn=20, hips=(4, -22, 0), chest=(4, -34, 0), head=(0, 40, 0), arm_r=(80, 130, 88, 120), arm_l=(50, 40, 80, 0), at=(0, -0.03, 0), foot_l=(0.02, 0, 0.05, 0), foot_r=(-0.02, 0, -0.04, 0))
    c.key(0.34, "snap", hips=(6, 26, 0), chest=(8, 40, 0), head=(0, -40, 0), arm_r=(82, 0, 84, -18), arm_l=(60, 110, 70, 90), at=(0, -0.04, 0.05), squash=0.03).key(0.46, "lin")
    c.key(0.62, "io", turn=80, hips=(4, 10, 0), chest=(4, 20, 0), at=(0, -0.05, 0)).key(0.92, "out", turn=400, hips=(4, 0, 0), chest=(4, -10, 0), head=(0, 10, 0), arm_r=(90, 82, 90, 78), arm_l=(80, 100, 85, 90), at=(0, -0.02, 0.02), foot_r=(0, 0.02, 0, 0))
    c.key(1.26, "io", turn=380, hips=(-8, 0, 0), chest=(-22, 0, 0), head=(-10, 0, 0), arm_r=(150, 50, 168, 30), arm_l=(120, 40, 140, 10), at=(0, 0.16, 0), tuck=1, foot_r=(0, 0.03, -0.04, 30), foot_l=(0, 0.03, 0.02, 20), squash=0.08)
    c.key(1.55, "in", at=(0, -0.02, 0.04), hips=(22, 0, 0), chest=(26, 0, 0), arm_r=(64, 0, 60, 0), arm_l=(60, 20, 70, 0), grip_r=SLAM, squash=0.08).key(1.60, "snap", at=(0, -0.09, 0.05), tuck=0, foot_r=(-0.02, 0, -0.03, 0), foot_l=(0.02, 0, 0.08, 0), squash=-0.15).key(1.78, "out", squash=0)
    c.key(2.25, "io", turn=360, hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest", at=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(2.6)
    c.wake(SKY, 0.20, 0.42, *BLADE).wake(SKY, 0.62, 1.00, *BLADE).wake(SKY, 1.28, 1.60, *BLADE, late=0.08)
    pw.cling(c, 0.05, 1.55, HEAD, SKY, 0.085, 0.25)
    pw.impact(c, 0.34, (0.16, 0.46, 0.46), SKY, 0.30, 0.7, 18, 2)
    pw.impact(c, 0.84, (0.40, 0.44, 0.30), SKY, 0.34, 0.8, 22, 4)
    pw.strike(c, 1.58, 0.02, 0.38, SKY, 2.2, 6, 1.4, 0.36, FLOOR)
    pw.shock(c, 1.58, (0.02, FLOOR, 0.38), SKY, 0.95)
    pw.split(c, 1.58, (0.02, FLOOR, 0.36), SKY, 0.6, 2.4, 6, 8, 0.4)
    pw.dust(c, 1.59, (0.02, FLOOR, 0.36), DUST, 0.5, 0.8, 7, 8)
    c.dark((0, 0), (0.25, 0.35), (1.3, 0.45), (1.55, 0.75), (1.9, 0.6), (2.4, 0))
    return c.hit(0.34, 0.45).hit(0.84, 0.5).hit(1.58, 0.95, "slam")


def throw():
    """The hammer leaves the hand, draws a loop round the stage, and comes home."""
    c = Clip("power_1", ("Throw and recall", "Lancer et rappel"), "power", 3.0, active=[(0.52, 1.95)])
    c.foe(8, 1.05)
    c.key(0.34, "io", turn=-20, hips=(-4, -22, 0), chest=(-8, -36, 0), head=(0, 44, 0), arm_r=(100, 150, 120, 165), arm_l=(80, 20, 90, 0), at=(0, -0.03, -0.03), foot_l=(0.02, 0.02, 0.05, -8), foot_r=(-0.02, 0, -0.04, 0), free_hammer=(0, -0.3, 0.7, 0.1, 0, 0, 0))
    c.key(0.52, "in", hips=(8, 20, 0), chest=(10, 36, 0), head=(0, -30, 0), arm_r=(90, 20, 90, 14), arm_l=(60, 120, 70, 110), at=(0, -0.03, 0.05), foot_l=(0.02, 0, 0.08, 0), squash=0.05, free_hammer=(0, 0.05, 0.60, 0.40, 90, 0, 0))
    spins = [(0.56, 0.12, 0.62, 0.50, 90), (0.78, 0.85, 0.75, 0.45, 450), (1.02, 0.95, 0.95, -0.35, 900), (1.26, 0.05, 1.10, -0.75, 1350), (1.50, -0.90, 0.95, -0.35, 1800), (1.74, -0.80, 0.72, 0.30, 2160), (1.95, -0.34, 0.60, 0.20, 2520)]
    c.key(0.53, "lin", free_hammer=(1, 0.06, 0.60, 0.42, 90, 0, 0))
    from scipy.interpolate import CubicSpline                                          # a flight has no corners
    s = np.array([(0.53, 0.06, 0.60, 0.42, 90)] + spins)
    way = CubicSpline(s[:, 0], s[:, 1:])
    spins = [(round(t, 3), *way(t)) for t in np.unique(np.r_[s[1:, 0], np.arange(0.58, 1.95, 0.05)])]
    for t, x, y, z, a in spins:
        more = {0.78: dict(arm_r=(92, 10, 92, 6), squash=0), 1.26: dict(turn=0, chest=(-4, -10, 0), hips=(0, 0, 0), head=(-8, -10, 0), arm_r=(70, 40, 100, 20), arm_l=(45, 60, 60, 40)), 1.74: dict(chest=(-4, -26, 0), arm_r=(98, 74, 104, 62), head=(0, -20, 0))}.get(t, {})
        c.key(t, "lin", free_hammer=(1, x, y, z, a, 0, 0), **more)
    c.key(2.02, "snap", free_hammer=(0, -0.34, 0.60, 0.20, 2520, 0, 0), arm_r=(94, 100, 100, 95), chest=(-4, -36, -6), hips=(0, -12, -4), at=(-0.03, -0.03, -0.02), squash=-0.05)
    c.key(2.55, "over", hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest", at=(0, 0, 0), squash=0, foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0)).key(3.0)
    pw.cling(c, 0.10, 2.35, HEAD, SKY, 0.10, 0.75)
    pw.impact(c, 0.54, (0.10, 0.52, 0.46), SKY, 0.24, 0.7, 20, 2)
    c.wake(SKY, 0.54, 2.0, *BLADE, late=0.3, keep=0.6, band=0.075)
    pw.shock(c, 0.55, (0.10, 0.50, 0.42), SKY, 0.45, 0.4, (90, 0, 0))
    for t, x, y, z in ((0.80, 0.86, 0.75, 0.45), (1.27, 0.05, 1.1, -0.74), (1.72, -0.80, 0.74, 0.28)):
        pw.impact(c, t, (x, y, z), SKY, 0.32, 0.5, 22, int(t * 10))
        c.hit(t, 0.4)
    pw.impact(c, 1.99, (0, 0, 0), SKY, 0.34, 0.9, 24, 8, HEAD)
    pw.shock(c, 1.98, (-0.32, 0.58, 0.20), SKY, 0.5, 0.4, (90, -30, 0))
    c.dark((0, 0), (0.4, 0.6), (2.0, 0.6), (2.6, 0))
    return c.hit(0.53, 0.3, "throw").hit(1.98, 0.5, "catch")


def thunderclap():
    """Up with a bolt, down with all of it."""
    c = Clip("power_2", ("Thunderclap", "Coup de tonnerre"), "power", 2.8, active=[(1.02, 1.35)])
    c.foe(0, 0.78)
    c.key(0.28, "io", at=(0, -0.09, 0), hips=(12, 0, 0), chest=(14, 0, 0), arm_r=(50, 150, 40, 160), arm_l=(50, 150, 40, 160), squash=-0.10)
    c.key(0.62, "out", at=(0, 0.52, 0), tuck=1, hips=(-10, 0, 0), chest=(-22, 0, 0), head=(-10, 0, 0), arm_r=(148, 50, 166, 30), arm_l=(140, 50, 158, 30), foot_r=(0, 0.08, -0.06, 40), foot_l=(0, 0.05, -0.02, 30), squash=0.10).key(0.78, "io", at=(0, 0.55, 0))
    c.key(1.00, "in", at=(0, 0, 0.02), hips=(24, 0, 0), chest=(26, 0, 0), head=(-6, 0, 0), arm_r=(64, 0, 60, 0), arm_l=(60, 0, 66, -20), grip_r=SLAM, squash=0.14).key(1.05, "snap", at=(0, -0.105, 0.03), tuck=0, foot_r=(-0.04, 0, -0.04, 0), foot_l=(0.04, 0, 0.05, 0), squash=-0.18)
    c.key(1.28, "out", squash=0).key(1.75, "io", at=(0, -0.07, 0.03)).key(2.35, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(2.8)
    pw.cling(c, 0.10, 0.98, HEAD, VIOLET, 0.10, 0.6)
    c.fx(fx.bolt(VIOLET, 2), (0.60, (-0.24, 1.42, 0.05), (0.8, 1.5, 0.8)), (0.96, (-0.24, 1.42, 0.05), (0.8, 1.5, 0.8)), draw=[(0.60, -1, 0), (0.67, -1, 1.1)], fade=[(0.60, 0.5), (0.67, 1), (0.73, 0.3), (0.76, 0.9), (0.96, 0)])
    pw.impact(c, 0.67, (0, 0, 0), VIOLET, 0.40, 1.0, 20, 5, HEAD)
    c.wake(SKY, 0.80, 1.04, *BLADE)
    pw.strike(c, 1.03, 0.02, 0.36, SKY, 2.7, 9, 1.6, 0.45, FLOOR)
    for k, (x, z) in enumerate(((-0.62, 0.35), (0.66, 0.35), (-0.80, -0.25), (0.82, -0.25), (0.0, -0.70))):
        pw.strike(c, 1.16 + 0.08 * k, x, z, (SKY, VIOLET)[k % 2], 1.7, 20 + k, 0, 0.28, FLOOR)
    c.light(SKY, (1.10, (0, 0.6, 0.55), 0), (1.2, (0, 0.6, 0.55), 0.7), (1.55, (0, 0.6, 0.55), 0.5), (1.9, (0, 0.6, 0.55), 0))
    c.fx(fx.dome(SKY), (1.03, (0, FLOOR, 0.1), 0.15), (1.45, (0, FLOOR, 0.1), 1.05), (1.75, (0, FLOOR, 0.1), 1.2), fade=[(1.03, 1), (1.3, 0.9), (1.75, 0)])
    pw.shock(c, 1.03, (0, FLOOR, 0.1), SKY, 1.8, 0.75)
    pw.shock(c, 1.14, (0, FLOOR, 0.1), VIOLET, 1.4, 0.75)
    pw.split(c, 1.03, (0, FLOOR, 0.2), SKY, 1.0, 2.4, 4, 13, 0.4)
    pw.dust(c, 1.04, (0, FLOOR, 0.15), DUST, 0.95, 1.2, 8)
    c.dark((0, 0), (0.4, 0.7), (1.03, 0.85), (1.7, 0.7), (2.5, 0))
    return c.hit(0.66, 0.4, "thunder").hit(1.03, 1.0, "slam")


def storm():
    """He calls the storm, spins it round himself, and lets it fall in one stroke."""
    c = Clip("ultimate", ("Storm", "Tempête"), "ultimate", 5.4, startup=0.95, active=[(0.95, 2.6), (3.05, 3.5)])
    c.foe(0, 0.95)
    c.key(0.30, "io", at=(0, -0.06, 0), hips=(8, 0, 0), chest=(14, 0, 0), head=(16, 0, 0), arm_r=(66, 50, 76, 40), arm_l=(40, 60, 60, 20), squash=-0.07)
    c.key(0.55, "snap", at=(0, 0.01, 0), hips=(-6, 0, 0), chest=(-16, 0, 0), head=(-14, 0, 0), arm_r=UP, arm_l=(110, 90, 120, 80), squash=0.06).key(0.95, "io", squash=0)
    c.key(1.35, "io", at=(0, 0.22, 0), tuck=1, turn=0, arm_r=(98, 90, 100, 86), arm_l=(98, 90, 100, 86), foot_r=(0, 0.03, -0.02, 30), foot_l=(0, 0.0, 0.0, 25), chest=(-4, 0, 0), head=(0, 0, 0)).key(2.55, "io", turn=1080, at=(0, 0.34, 0))
    c.key(2.85, "out", at=(0, 0.62, 0), hips=(-10, 0, 0), chest=(-24, 0, 0), arm_r=(150, 50, 168, 30), arm_l=(140, 50, 160, 30), squash=0.08).key(3.05, "in", at=(0, 0, 0.02), hips=(24, 0, 0), chest=(28, 0, 0), head=(-6, 0, 0), arm_r=(64, 0, 60, 0), arm_l=(60, 0, 66, -20), grip_r=SLAM, squash=0.15)
    c.key(3.10, "snap", at=(0, -0.11, 0.03), tuck=0, foot_r=(-0.05, 0, -0.05, 0), foot_l=(0.05, 0, 0.06, 0), squash=-0.2).key(3.35, "out", squash=0).key(3.95, "io", at=(0, -0.065, 0.03))
    c.key(4.6, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(5.4)
    pw.freeze(c, 0.54, (0, 0.98, -0.56), SKY)
    pw.cling(c, 0.55, 3.0, HEAD, SKY, 0.11, 0.0)
    ink = lin(74, 84, 124)
    for k, (y, w, n) in enumerate(((1.74, 1.25, 13), (1.92, 0.95, 9))):
        c.fx(fx.cloud(ink, n, 9 + k, 0.85), (0.55, (0, y, 0), (0.3 * w, 0.2, 0.3 * w)), (1.15, (0, y, 0), (w, 0.62, w), (0, 40, 0)), (3.0, (0, y, 0), (1.1 * w, 0.66, 1.1 * w), (0, 150, 0), "io"), (3.7, (0, y + 0.15, 0), (1.5 * w, 0.6, 1.5 * w), (0, 190, 0)),
             fade=[(0.55, 0), (1.0, 1), (3.05, 1), (3.7, 0)])
    for k, (t, x, z) in enumerate(((1.0, -0.5, 0.3), (1.5, 0.55, 0.1), (2.0, -0.1, 0.5), (2.5, 0.4, -0.3))):                  # the cloud lights up from inside
        c.fx(fx.orb((SKY, VIOLET)[k % 2], False), (t, (x, 1.74, z), 0.3), (t + 0.45, (x, 1.74, z), 0.55), fade=[(t, 0), (t + 0.06, 0.9), (t + 0.45, 0)])
    c.fx(fx.swirl(SKY, 1.3, 1.5, 0.44, 0.78, 4), (1.10, (0, FLOOR, 0), 1.0), (1.6, (0, FLOOR, 0), 1.0, (0, 300, 0), "io"), (2.6, (0, FLOOR, 0), 1.05, (0, 1300, 0), "lin"), (3.0, (0, FLOOR, 0), (0.55, 1.3, 0.55), (0, 1650, 0), "in"),
         draw=[(1.10, -1, 0), (1.7, -1, 1.1)], fade=[(1.10, 0), (1.5, 0.85), (2.7, 0.95), (3.0, 0)])
    pw.rise(c, 0.9, 2.9, (0, FLOOR, 0), SKY, 0.75, 1.5, 4, 30)
    for k, (x, z) in enumerate(((-0.62, 0.20), (0.64, 0.05), (-0.25, -0.62), (0.52, 0.48), (-0.85, -0.20), (0.85, -0.35), (-0.55, 0.52), (0.15, -0.8))):
        pw.strike(c, 1.15 + 0.19 * k, x, z, (SKY, VIOLET)[k % 2], 1.8, 40 + k, 0, 0.30, FLOOR)
        c.hit(1.17 + 0.19 * k, 0.12, "thunder")
    c.light(SKY, (1.0, (0.3, 1.1, 0.7), 0), (1.4, (0.3, 1.1, 0.7), 0.75), (2.0, (-0.3, 1.0, 0.7), 0.95), (2.8, (0.2, 1.1, 0.7), 1.1), (3.05, (0, 1.2, 0.7), 0.7), (3.2, (0, 1.2, 0.7), 0))
    c.wake(STEEL, 2.86, 3.08, *BLADE)
    for k, (x, z) in enumerate(((0.02, 0.38), (-0.35, 0.1), (0.38, 0.1))):
        pw.strike(c, 3.07 + 0.03 * k, x, z, SKY, 2.9, 60 + k, 2.0 if k == 0 else 0, 0.55, FLOOR, True, 0.6)
    pw.pillar(c, 3.0, 3.6, (0, FLOOR, -0.05), SKY, 0.50, 3, 0, 0.75, -1)
    c.fx(fx.dome(VIOLET), (3.07, (0, FLOOR, 0.1), 0.15), (3.55, (0, FLOOR, 0.1), 1.45), (3.9, (0, FLOOR, 0.1), 1.6), fade=[(3.07, 1), (3.4, 0.9), (3.9, 0)])
    for k in range(3):
        pw.shock(c, 3.08 + 0.15 * k, (0, FLOOR, 0), (STEEL, SKY, VIOLET)[k], 2.1 - 0.25 * k, 0.8)
    pw.split(c, 3.08, (0, FLOOR, 0), SKY, 1.5, 4.7, 7, 15, 0.6)
    pw.dust(c, 3.09, (0, FLOOR, 0), DUST, 1.3, 1.5, 9, 13)
    pw.cling(c, 3.2, 4.4, HEAD, SKY, 0.10, 0.3)
    c.dark((0.3, 0), (0.55, 0.9), (3.6, 0.85), (4.9, 0))
    return c.hit(0.55, 0.5, "freeze").hit(3.07, 1.0, "slam")


def victory():
    """The hammer thrown up, caught, held to the sky."""
    c = Clip("victory", ("Victory", "Victoire"), "victory", 3.2)
    c.key(0.25, "io", at=(0, -0.05, 0), chest=(6, 10, 0), arm_r=(36, 20, 60, 0), squash=-0.06, free_hammer=(0, -0.3, 0.6, 0.15, 0, 0, 0)).key(0.38, "out", arm_r=(120, 70, 130, 60), at=(0, 0.01, 0), squash=0.03, free_hammer=(0, -0.36, 0.80, 0.12, 0, 0, 0))
    c.key(0.40, "lin", free_hammer=(1, -0.37, 0.82, 0.12, 30, 0, 0)).key(0.80, "out", free_hammer=(1, -0.38, 1.45, 0.10, 540, 0, 0), head=(-16, -10, 0)).key(1.18, "in", free_hammer=(1, -0.38, 0.86, 0.12, 1080, 0, 0), arm_r=UP)
    c.key(1.22, "snap", free_hammer=(0, -0.38, 0.86, 0.12, 1080, 0, 0), at=(0, -0.03, 0), squash=-0.04, chest=(-8, 0, 0)).key(1.5, "over", at=(0, 0, 0), squash=0, arm_l=(35, 90, 75, -50)).key(2.4, "io", chest=(-6, 6, 3), head=(-8, 4, 3))
    c.key(2.9, "io", arm_r="rest", grip_r=HELD, arm_l="rest", chest=(0, 0, 0), head=(0, 0, 0)).key(3.2)
    c.wake(SKY, 0.40, 1.18, *BLADE, keep=0.25)
    pw.strike(c, 1.22, -0.42, 0.06, SKY, 2.5, 12, 1.0, 0.36, FLOOR, False)
    pw.impact(c, 1.22, (0, 0, 0), SKY, 0.45, 1.0, 28, 1, HEAD, 0.45)
    pw.cling(c, 1.25, 2.6, HEAD, SKY, 0.10, 0.5)
    c.dark((0, 0), (0.8, 0.45), (1.2, 0.6), (2.2, 0.4), (2.9, 0))
    return c.hit(1.22, 0.6, "thunder")


def sign(c, t):
    pw.strike(c, t, 0.45, -0.25, SKY, 2.2, 31, 0.8, 0.30, FLOOR)
    pw.strike(c, t + 0.05, -0.48, -0.25, VIOLET, 2.0, 34, 0, 0.28, FLOOR)
    pw.shock(c, t, (0, FLOOR, 0), SKY, 1.3)


CARRY = (60, 85, 75, 70)
LOOK = dict(colours=(SKY, VIOLET), floor=FLOOR, dust=DUST, sign=sign, tall=1.2, run=dict(arm_r=CARRY), fly=dict(arm_r=(95, 85, 110, 75)), walk=dict(arm_r="rest"), pose=dict(chest=(-8, 0, 0), head=(-6, 0, 0), arm_r=UP, arm_l=(24, 96, 60, -30)))
MORE = common.entrances(LOOK, ("Entrance: faster than thunder", "Entrée : plus vite que le tonnerre"), ("Entrance: over the clouds", "Entrée : par-dessus les nuages"), ("Entrance: the bridge of light", "Entrée : le pont de lumière"))


def clips():
    return [common.idle(), entrance(), *MORE, combo(), throw(), thunderclap(), storm(), common.hit(), common.down(right=(75, 60, 95, 50)), victory()]
