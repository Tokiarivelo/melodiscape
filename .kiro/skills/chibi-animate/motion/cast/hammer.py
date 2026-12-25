"""The hammer hero (generation 3, licensed character, fan art): lightning, a hammer that comes back, a cape that follows late."""
from .. import fx
from ..clip import Clip
from ..fx import lin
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

PARTS = [("hammer", "=hammer"), ("handle", "=hammer"), ("hand_r", "=hand_r"), ("hand_l", "=hand_l"), ("bracer_r", "=fore_r"), ("bracer_l", "=fore_l"), ("cape_cowl", "=chest"), ("cape", "~cape_1 cape_2 cape_3"),
         ("tunic", "~arms"), ("sleeves", "~arms"), ("straps", "on tunic"), ("discs", "with tunic"), ("trousers", "~legs"), ("skirt", "=body"), ("belt", "=body"), ("tab_*", "=body"), ("ring", "=body"), ("hip", "=body"),
         ("boot_r", "=foot_r"), ("sole_r", "=foot_r"), ("boot_l", "=foot_l"), ("sole_l", "=foot_l"), ("head", "~neck"), ("*", "=head")]

SKY, VIOLET, STEEL, DUST = lin(110, 200, 255), lin(130, 130, 255), lin(210, 235, 255), lin(170, 176, 196)
FLOOR = 0.012
UP = (140, 84, 158, 66)
SLAM, HELD = (1, -44, 24, 0), (0, 0, 0, 0)                                             # the hammer lying forward on the ground; the hammer as the wrist has it


def strike(c, t, x, z, high=2.2, seed=0, colour=SKY, stay=0.20):
    """One bolt: there at once, a second flicker, gone; the ground answers."""
    c.fx(fx.bolt(colour, seed, 3), (t, (x, FLOOR, z), (high * 0.9, high, high * 0.9)), (t + 0.06, (x, FLOOR, z), (high * 0.9, high, high * 0.9), (0, 0, 0), "hold"), (t + 0.07, (x, FLOOR, z), (0.5 * high, high, 0.5 * high), (0, 140, 0), "hold"),
         (t + stay, (x, FLOOR, z), (0.02, high, 0.02), (0, 140, 0), "in"))
    c.fx(fx.star(STEEL, 10, seed), (t, (x, FLOOR + 0.05, z + 0.02), 0.05), (t + 0.07, (x, FLOOR + 0.05, z + 0.02), 0.34), (t + 0.22, (x, FLOOR + 0.05, z + 0.02), 0.0))


def entrance():
    """The sky opens, three bolts, he is there, one knee down."""
    c = Clip("entrance", ("Entrance: carried by lightning", "Entrée : porté par la foudre"), "entrance", 3.6, active=[(0.55, 0.70)])
    crouch = dict(at=(0, -0.105, 0.02), hips=(24, 0, 0), chest=(20, 12, 0), head=(12, 0, 0), arm_r=(56, 30, 54, 20), arm_l=(70, 100, 80, 90), grip_r=SLAM, foot_r=(-0.02, 0, -0.08, 25), foot_l=(0.03, 0, 0.07, 0))
    c.keys = [(0, dict(grow=-1, **crouch), "io")]
    c.key(0.54, "hold").key(0.56, "lin", grow=0, squash=-0.12).key(0.75, "out", squash=0).key(1.30, "io", head=(18, 0, 0))
    c.key(1.75, "over", at=(0, 0.004, 0), hips=(-4, 0, 0), chest=(-10, 0, 0), head=(-10, 0, 0), arm_r=UP, grip_r=HELD, arm_l=(40, 90, 60, 60), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(2.55, "io", chest=(-8, 4, 0))
    c.key(3.1, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest").key(3.6)
    for t, x, z, s in ((0.10, -0.55, -0.1, 1), (0.28, 0.5, 0.1, 2), (0.54, 0, 0.02, 3), (1.84, -0.40, 0.05, 4)):
        strike(c, t, x, z, 2.4, s, SKY, 0.30 if x == 0 else 0.2)
    c.fx(fx.beam(SKY, 0.22), (0.50, (0, FLOOR, 0), (0.3, 3, 0.3)), (0.58, (0, FLOOR, 0), (1.3, 3, 1.3)), (0.95, (0, FLOOR, 0), (0.0, 3, 0.0), None, "io"))
    c.fx(fx.ring(SKY), (0.55, (0, FLOOR, 0), 0.1), (1.10, (0, FLOOR, 0), 1.3), (1.22, (0, FLOOR, 0), (1.35, 0, 1.35)))
    c.fx(fx.cracks(SKY, 12, 2), (0.55, (0, FLOOR, 0), 0.1), (0.68, (0, FLOOR, 0), 0.85), (1.4, (0, FLOOR, 0), 0.88), (1.7, (0, FLOOR, 0), (0.88, 1, 0.0)))
    c.fx(fx.cloud(DUST, 11, 5), (0.55, (0, FLOOR, 0), 0.1), (1.05, (0, FLOOR, 0), (0.85, 0.5, 0.85)), (1.45, (0, 0.05, 0), 0.0))
    c.fx(fx.star(STEEL, 12, 3), (1.84, (-0.42, 1.05, 0.12), 0.05), (1.95, (-0.42, 1.05, 0.12), 0.55), (2.30, (-0.42, 1.05, 0.12), 0.0, (0, 0, 40)))
    return c.hit(0.12, 0.3, "thunder").hit(0.30, 0.35, "thunder").hit(0.55, 1.0, "land").hit(1.85, 0.5, "thunder")


def combo():
    """Across, back, and down."""
    c = Clip("combo", ("Combo: backhand, spin, anvil", "Combo : revers, volte, enclume"), "attack", 2.6, active=[(0.30, 0.42), (0.78, 0.94), (1.56, 1.68)])
    c.key(0.18, "io", turn=20, hips=(4, -22, 0), chest=(4, -34, 0), head=(0, 40, 0), arm_r=(80, 130, 88, 120), arm_l=(50, 40, 80, 0), at=(0, -0.03, 0), foot_l=(0.02, 0, 0.05, 0), foot_r=(-0.02, 0, -0.04, 0))
    c.key(0.34, "snap", hips=(6, 26, 0), chest=(8, 40, 0), head=(0, -40, 0), arm_r=(82, 0, 84, -18), arm_l=(60, 110, 70, 90), at=(0, -0.04, 0.05), squash=0.03).key(0.46, "lin")
    c.key(0.62, "io", turn=80, hips=(4, 10, 0), chest=(4, 20, 0), at=(0, -0.05, 0)).key(0.92, "out", turn=400, hips=(4, 0, 0), chest=(4, -10, 0), head=(0, 10, 0), arm_r=(90, 82, 90, 78), arm_l=(80, 100, 85, 90), at=(0, -0.02, 0.02), foot_r=(0, 0.02, 0, 0))
    c.key(1.26, "io", turn=380, hips=(-8, 0, 0), chest=(-22, 0, 0), head=(-10, 0, 0), arm_r=(150, 50, 168, 30), arm_l=(120, 40, 140, 10), at=(0, 0.16, 0), tuck=1, foot_r=(0, 0.03, -0.04, 30), foot_l=(0, 0.03, 0.02, 20), squash=0.08)
    c.key(1.55, "in", at=(0, -0.02, 0.04), hips=(22, 0, 0), chest=(26, 0, 0), arm_r=(64, 0, 60, 0), arm_l=(60, 20, 70, 0), grip_r=SLAM, squash=0.08).key(1.60, "snap", at=(0, -0.09, 0.05), tuck=0, foot_r=(-0.02, 0, -0.03, 0), foot_l=(0.02, 0, 0.08, 0), squash=-0.15).key(1.78, "out", squash=0)
    c.key(2.25, "io", turn=360, hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest", at=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(2.6)
    c.fx(fx.slash(STEEL, 170, 0.3), (0.26, (0, 0.46, 0.08), 0.25, (80, -70, 0)), (0.36, (0, 0.46, 0.10), 0.60, (80, 40, 0), "lin"), (0.54, (0, 0.46, 0.10), (0.64, 0.64, 0.0), (80, 80, 0)))
    c.fx(fx.slash(SKY, 300, 0.25), (0.66, (0, 0.42, 0), 0.35, (90, 0, 0)), (0.92, (0, 0.42, 0), 0.72, (90, 330, 0), "lin"), (1.10, (0, 0.42, 0), (0.76, 0.76, 0.0), (90, 400, 0)))
    c.fx(fx.star(STEEL, 10, 2), (0.33, (0.20, 0.46, 0.50), 0.05), (0.40, (0.20, 0.46, 0.50), 0.32), (0.55, (0.20, 0.46, 0.50), 0.0))
    strike(c, 1.58, 0.02, 0.38, 2.0, 6)
    c.fx(fx.ring(SKY), (1.58, (0.02, FLOOR, 0.38), 0.05), (2.05, (0.02, FLOOR, 0.38), 0.85), (2.15, (0.02, FLOOR, 0.38), (0.9, 0, 0.9)))
    return c.hit(0.34, 0.45).hit(0.84, 0.5).hit(1.58, 0.95, "slam")


def throw():
    """The hammer leaves the hand, draws a loop round the stage, and comes home."""
    c = Clip("power_1", ("Throw and recall", "Lancer et rappel"), "power", 3.0, active=[(0.52, 1.95)])
    c.key(0.34, "io", turn=-20, hips=(-4, -22, 0), chest=(-8, -36, 0), head=(0, 44, 0), arm_r=(100, 150, 120, 165), arm_l=(80, 20, 90, 0), at=(0, -0.03, -0.03), foot_l=(0.02, 0.02, 0.05, -8), foot_r=(-0.02, 0, -0.04, 0), free_hammer=(0, -0.3, 0.7, 0.1, 0, 0, 0))
    c.key(0.52, "in", hips=(8, 20, 0), chest=(10, 36, 0), head=(0, -30, 0), arm_r=(90, 20, 90, 14), arm_l=(60, 120, 70, 110), at=(0, -0.03, 0.05), foot_l=(0.02, 0, 0.08, 0), squash=0.05, free_hammer=(0, 0.05, 0.60, 0.40, 90, 0, 0))
    spins = [(0.56, 0.12, 0.62, 0.50, 90), (0.78, 0.85, 0.75, 0.45, 450), (1.02, 0.95, 0.95, -0.35, 900), (1.26, 0.05, 1.10, -0.75, 1350), (1.50, -0.90, 0.95, -0.35, 1800), (1.74, -0.80, 0.72, 0.30, 2160), (1.95, -0.34, 0.60, 0.20, 2520)]
    c.key(0.53, "lin", free_hammer=(1, 0.06, 0.60, 0.42, 90, 0, 0))
    for t, x, y, z, a in spins:
        more = {0.78: dict(arm_r=(92, 10, 92, 6), squash=0), 1.26: dict(turn=0, chest=(-4, -10, 0), hips=(0, 0, 0), head=(-8, -10, 0), arm_r=(70, 40, 100, 20), arm_l=(45, 60, 60, 40)), 1.74: dict(chest=(-4, -26, 0), arm_r=(98, 74, 104, 62), head=(0, -20, 0))}.get(t, {})
        c.key(t, "lin", free_hammer=(1, x, y, z, a, 0, 0), **more)
    c.key(2.02, "snap", free_hammer=(0, -0.34, 0.60, 0.20, 2520, 0, 0), arm_r=(94, 100, 100, 95), chest=(-4, -36, -6), hips=(0, -12, -4), at=(-0.03, -0.03, -0.02), squash=-0.05)
    c.key(2.55, "over", hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest", at=(0, 0, 0), squash=0, foot_l=(0, 0, 0, 0), foot_r=(0, 0, 0, 0)).key(3.0)
    c.fx(fx.star(SKY, 9, 2), (0.50, (0.06, 0.60, 0.45), 0.05), (0.57, (0.06, 0.60, 0.45), 0.34), (0.72, (0.06, 0.60, 0.45), 0.0))
    c.fx(fx.slash(SKY, 300, 0.10), (0.62, (0.02, 0.85, -0.12), (0.92, 0.72, 0.4), (76, 60, 0)), (1.26, (0.02, 0.88, -0.12), (0.98, 0.78, 1), (76, 210, 0), "lin"), (1.92, (0.02, 0.80, -0.10), (0.92, 0.74, 1), (76, 390, 0), "lin"), (2.08, (0.0, 0.75, -0.1), (0.9, 0.7, 0.0), (76, 420, 0)))
    for t, x, y, z in ((0.80, 0.86, 0.75, 0.45), (1.27, 0.05, 1.1, -0.74), (1.72, -0.80, 0.74, 0.28)):
        c.fx(fx.star(STEEL, 8, int(t * 10)), (t - 0.02, (x, y, z), 0.05), (t + 0.05, (x, y, z), 0.30), (t + 0.22, (x, y, z), 0.0))
        c.hit(t, 0.4)
    c.fx(fx.ring(SKY), (1.97, (-0.30, 0.60, 0.18), 0.05, (70, 0, 0)), (2.30, (-0.30, 0.60, 0.18), 0.42, (70, 0, 0)), (2.38, (-0.3, 0.6, 0.18), (0.45, 0, 0.45), (70, 0, 0)))
    return c.hit(0.53, 0.3, "throw").hit(1.98, 0.5, "catch")


def thunderclap():
    """Up with a bolt, down with all of it."""
    c = Clip("power_2", ("Thunderclap", "Coup de tonnerre"), "power", 2.8, active=[(1.02, 1.35)])
    c.key(0.28, "io", at=(0, -0.09, 0), hips=(12, 0, 0), chest=(14, 0, 0), arm_r=(50, 150, 40, 160), arm_l=(50, 150, 40, 160), squash=-0.10)
    c.key(0.62, "out", at=(0, 0.52, 0), tuck=1, hips=(-10, 0, 0), chest=(-22, 0, 0), head=(-10, 0, 0), arm_r=(148, 50, 166, 30), arm_l=(140, 50, 158, 30), foot_r=(0, 0.08, -0.06, 40), foot_l=(0, 0.05, -0.02, 30), squash=0.10).key(0.78, "io", at=(0, 0.55, 0))
    c.key(1.00, "in", at=(0, 0, 0.02), hips=(24, 0, 0), chest=(26, 0, 0), head=(-6, 0, 0), arm_r=(64, 0, 60, 0), arm_l=(60, 0, 66, -20), grip_r=SLAM, squash=0.14).key(1.05, "snap", at=(0, -0.105, 0.03), tuck=0, foot_r=(-0.04, 0, -0.04, 0), foot_l=(0.04, 0, 0.05, 0), squash=-0.18)
    c.key(1.28, "out", squash=0).key(1.75, "io", at=(0, -0.07, 0.03)).key(2.35, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(2.8)
    strike(c, 0.66, -0.12, 0.05, 2.6, 8, VIOLET, 0.24)
    strike(c, 1.03, 0.02, 0.36, 2.6, 9, SKY, 0.34)
    for k, (x, z) in enumerate(((-0.62, 0.35), (0.66, 0.35), (-0.80, -0.25), (0.82, -0.25), (0.0, -0.70))):
        strike(c, 1.14 + 0.07 * k, x, z, 1.5, 20 + k, (SKY, VIOLET)[k % 2], 0.22)
    c.fx(fx.dome(SKY, 0.5), (1.03, (0, FLOOR, 0.1), 0.1), (1.32, (0, FLOOR, 0.1), 0.95), (1.55, (0, FLOOR, 0.1), (1.15, 0.0, 1.15), None, "io"))
    c.fx(fx.ring(SKY), (1.03, (0, FLOOR, 0.1), 0.1), (1.65, (0, FLOOR, 0.1), 1.7), (1.76, (0, FLOOR, 0.1), (1.75, 0, 1.75)))
    c.fx(fx.cracks(SKY, 14, 4), (1.03, (0, FLOOR, 0.2), 0.1), (1.18, (0, FLOOR, 0.2), 1.0), (2.0, (0, FLOOR, 0.2), 1.02), (2.3, (0, FLOOR, 0.2), (1.02, 1, 0.0)))
    return c.hit(0.66, 0.4, "thunder").hit(1.03, 1.0, "slam")


def storm():
    """He calls the storm, spins it round himself, and lets it fall in one stroke."""
    c = Clip("ultimate", ("Storm", "Tempête"), "ultimate", 5.4, startup=0.95, active=[(0.95, 2.6), (3.05, 3.5)])
    c.key(0.30, "io", at=(0, -0.06, 0), hips=(8, 0, 0), chest=(14, 0, 0), head=(16, 0, 0), arm_r=(66, 50, 76, 40), arm_l=(40, 60, 60, 20), squash=-0.07)
    c.key(0.55, "snap", at=(0, 0.01, 0), hips=(-6, 0, 0), chest=(-16, 0, 0), head=(-14, 0, 0), arm_r=UP, arm_l=(110, 90, 120, 80), squash=0.06).key(0.95, "io", squash=0)
    c.key(1.35, "io", at=(0, 0.22, 0), tuck=1, turn=0, arm_r=(98, 90, 100, 86), arm_l=(98, 90, 100, 86), foot_r=(0, 0.03, -0.02, 30), foot_l=(0, 0.0, 0.0, 25), chest=(-4, 0, 0), head=(0, 0, 0)).key(2.55, "io", turn=1080, at=(0, 0.34, 0))
    c.key(2.85, "out", at=(0, 0.62, 0), hips=(-10, 0, 0), chest=(-24, 0, 0), arm_r=(150, 50, 168, 30), arm_l=(140, 50, 160, 30), squash=0.08).key(3.05, "in", at=(0, 0, 0.02), hips=(24, 0, 0), chest=(28, 0, 0), head=(-6, 0, 0), arm_r=(64, 0, 60, 0), arm_l=(60, 0, 66, -20), grip_r=SLAM, squash=0.15)
    c.key(3.10, "snap", at=(0, -0.11, 0.03), tuck=0, foot_r=(-0.05, 0, -0.05, 0), foot_l=(0.05, 0, 0.06, 0), squash=-0.2).key(3.35, "out", squash=0).key(3.95, "io", at=(0, -0.065, 0.03))
    c.key(4.6, "over", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", grip_r=HELD, arm_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0)).key(5.4)
    c.fx(fx.star(STEEL, 14, 3), (0.52, (0, 1.2, 0.3), 0.05), (0.62, (0, 1.2, 0.3), 0.8), (0.90, (0, 1.2, 0.3), (1.3, 0.05, 0.9)), (1.0, (0, 1.2, 0.3), 0.0))
    c.fx(fx.cloud(lin(70, 80, 120), 12, 9, 0.8), (0.55, (0, 1.75, 0), 0.05), (1.10, (0, 1.72, 0), (1.15, 0.7, 1.15), (0, 40, 0)), (3.0, (0, 1.72, 0), (1.25, 0.75, 1.25), (0, 150, 0), "io"), (3.4, (0, 1.9, 0), (1.6, 0.0, 1.6), (0, 190, 0)))
    c.fx(fx.swirl(SKY, 1.3, 1.5, 0.40, 0.75, 4), (1.15, (0, FLOOR, 0), (0.7, 0.05, 0.7)), (1.6, (0, FLOOR, 0), (0.95, 0.9, 0.95), (0, 300, 0), "io"), (2.6, (0, FLOOR, 0), (1.05, 1.05, 1.05), (0, 1300, 0), "lin"), (2.9, (0, FLOOR, 0), (0.3, 1.3, 0.3), (0, 1600, 0), "in"))
    for k, (x, z) in enumerate(((-0.62, 0.20), (0.64, 0.05), (-0.25, -0.62), (0.45, 0.50), (-0.85, -0.20), (0.85, -0.35), (-0.45, 0.55), (0.15, -0.8))):
        strike(c, 1.10 + 0.18 * k, x, z, 1.8, 40 + k, (SKY, VIOLET)[k % 2], 0.24)
        c.hit(1.12 + 0.18 * k, 0.35, "thunder")
    for k, (x, z) in enumerate(((0.02, 0.38), (-0.35, 0.1), (0.38, 0.1))):
        strike(c, 3.07 + 0.03 * k, x, z, 2.8, 60 + k, SKY, 0.5)
    c.fx(fx.beam(SKY, 0.5), (3.05, (0, FLOOR, 0.1), (0.2, 3, 0.2)), (3.14, (0, FLOOR, 0.1), (1.1, 3, 1.1)), (3.65, (0, FLOOR, 0.1), (0.0, 3, 0.0), None, "io"))
    c.fx(fx.dome(VIOLET, 0.55), (3.07, (0, FLOOR, 0.1), 0.1), (3.45, (0, FLOOR, 0.1), 1.35), (3.75, (0, FLOOR, 0.1), (1.6, 0.0, 1.6), None, "io"))
    for k in range(3):
        c.fx(fx.ring((STEEL, SKY, VIOLET)[k], 0.62), (3.08 + 0.15 * k, (0, FLOOR, 0), 0.1), (3.8 + 0.15 * k, (0, FLOOR, 0), 2.0 - 0.25 * k), (3.92 + 0.15 * k, (0, FLOOR, 0), (2.05 - 0.25 * k, 0, 2.05 - 0.25 * k)))
    c.fx(fx.cracks(SKY, 16, 7), (3.08, (0, FLOOR, 0), 0.1), (3.25, (0, FLOOR, 0), 1.5), (4.2, (0, FLOOR, 0), 1.52), (4.6, (0, FLOOR, 0), (1.52, 1, 0.0)))
    return c.hit(0.55, 0.5, "freeze").hit(3.07, 1.0, "slam")


def victory():
    """The hammer thrown up, caught, held to the sky."""
    c = Clip("victory", ("Victory", "Victoire"), "victory", 3.2)
    c.key(0.25, "io", at=(0, -0.05, 0), chest=(6, 10, 0), arm_r=(36, 20, 60, 0), squash=-0.06, free_hammer=(0, -0.3, 0.6, 0.15, 0, 0, 0)).key(0.38, "out", arm_r=(120, 70, 130, 60), at=(0, 0.01, 0), squash=0.03, free_hammer=(0, -0.36, 0.80, 0.12, 0, 0, 0))
    c.key(0.40, "lin", free_hammer=(1, -0.37, 0.82, 0.12, 30, 0, 0)).key(0.80, "out", free_hammer=(1, -0.38, 1.45, 0.10, 540, 0, 0), head=(-16, -10, 0)).key(1.18, "in", free_hammer=(1, -0.38, 0.86, 0.12, 1080, 0, 0), arm_r=UP)
    c.key(1.22, "snap", free_hammer=(0, -0.38, 0.86, 0.12, 1080, 0, 0), at=(0, -0.03, 0), squash=-0.04, chest=(-8, 0, 0)).key(1.5, "over", at=(0, 0, 0), squash=0, arm_l=(35, 90, 75, -50)).key(2.4, "io", chest=(-6, 6, 3), head=(-8, 4, 3))
    c.key(2.9, "io", arm_r="rest", grip_r=HELD, arm_l="rest", chest=(0, 0, 0), head=(0, 0, 0)).key(3.2)
    strike(c, 1.22, -0.42, 0.06, 2.4, 12, SKY, 0.3)
    c.fx(fx.star(STEEL, 12, 1), (1.20, (-0.42, 1.0, 0.16), 0.05), (1.32, (-0.42, 1.0, 0.16), 0.42), (1.7, (-0.42, 1.0, 0.16), 0.0, (0, 0, 60)))
    return c.hit(1.22, 0.6, "thunder")


def clips():
    return [common.idle(), entrance(), combo(), throw(), thunderclap(), storm(), common.hit(), victory()]
