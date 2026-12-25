"""Moves any character can wear."""
from .. import fx
from .. import powers as pw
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


def down(lift=0.0, right=None, **stance):
    """Struck for good: off the feet, on the back, still for a breath, then up again with a push of the hands.
    lift: how much higher they lie (a hat, a shield on the back). right: the right arm while they get up, when it holds something long."""
    c = Clip("down", ("Knocked down", "Mis à terre"), "down", 2.6)
    c.key(0.06, "snap", hips=(-12, 6, 0), chest=(-18, 8, 0), head=(16, 0, 0), at=(0, -0.01, -0.03), arm_r=(50, 60, 80, 40), arm_l=(50, 60, 80, 40), squash=-0.04)
    c.key(0.26, "out", at=(0, 0.13, -0.10), slide=(0, -0.10), tuck=1, hips=(-48, 0, 0), chest=(-10, 0, 0), head=(22, 0, 0), arm_r=(95, 50, 110, 40), arm_l=(95, 50, 110, 40), foot_r=(0, 0.03, 0.10, -30), foot_l=(0, 0.06, 0.14, -30), squash=0.03)
    c.key(0.48, "in", at=(0, lift - 0.135, -0.10), slide=(0, -0.22), hips=(-78, 0, 0), chest=(-2, 0, 0), head=(10, 0, 0), arm_r=(60, 95, 70, 90), arm_l=(60, 95, 70, 90), foot_r=(-0.02, 0.09, 0.20, -40), foot_l=(0.02, 0.11, 0.22, -45), squash=0)
    c.key(0.56, "out", at=(0, lift - 0.095, -0.10)).key(0.68, "in", at=(0, lift - 0.140, -0.10), foot_r=(-0.03, 0.108, 0.22, -30), foot_l=(0.03, 0.118, 0.24, -30))
    c.key(1.25, "io", head=(6, 14, 0)).key(1.40, "io", head=(12, -8, 0))
    c.key(1.58, "io", at=(0, lift - 0.112, -0.07), slide=(0, -0.17), tuck=0.85, hips=(-30, 0, 0), chest=(8, 0, 0), arm_r=right or (40, 100, 40, 80), arm_l=(40, 100, 40, 80), foot_r=(0, 0.10, 0.14, -10), foot_l=(0, 0.10, 0.15, -10))
    c.key(1.78, "io", at=(0, -0.110, -0.03), slide=(0, -0.10), tuck=0.5, hips=(10, 0, 0), chest=(16, 0, 0), head=(-4, 0, 0), arm_r=right or (25, 100, 20, 60), arm_l=(25, 100, 20, 60), foot_r=(0, 0.02, 0.02, 0), foot_l=(0, 0.02, 0.02, 0))
    c.key(2.10, "over", at=(0, -0.01, 0), slide=(0, 0), tuck=0, hips=(2, 0, 0), chest=(4, 0, 0), head=(6, 0, 0), arm_r="rest", arm_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0))
    return c.key(2.6, "io", at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), **stance).hit(0.05, 0.6).hit(0.48, 0.5, "land")


STRAIGHT = dict(at=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), arm_r="rest", arm_l="rest", hand_r="rest", hand_l="rest", grip_r="rest", grip_l="rest", foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), squash=0, tuck=0)


def worn(pose, held):
    """A pose for a figure whose arm holds something: what `held` says wins."""
    return dict(pose, **held)


def finish(c, t, end, look, power=0.6):
    """The last beat of every entrance: the figure strikes its pose at t, its own sign answers (`look["sign"]`), and it comes home."""
    c.key(t, "over", **dict(STRAIGHT, **look["pose"])).key(t + 0.75, "io").key(end - 0.4, "io", **STRAIGHT).key(end)
    look["sign"](c, t - 0.06)
    return c.hit(t, 0.35 if power < 0.5 else 0.45, "flare")


def dash(look, title, name="entrance_2"):
    """Runs in from the side faster than its own dust, brakes on both heels, turns to the public."""
    a, b = look["colours"]
    y = look["floor"]
    c = Clip(name, title, "entrance", 3.6, active=[(1.02, 1.30)])
    held = look.get("run", {})
    c.keys = [(0, worn(dict(slide=(-2.3, 0), turn=90, hips=(24, 0, 0), chest=(10, 0, 0), head=(-20, 0, 0), arm_r=(60, 170, 100, 170), arm_l=(60, 10, 120, 0)), held), "io")]
    step = 0.13
    for k in range(1, 9):                                                               # eight strides: the leg in front pulls, the other one flies behind
        s = 1 if k % 2 else -1
        way = dict(arm_r=(55 + 10 * s, 90 - 80 * s, 100, 90 - 80 * s), arm_l=(55 - 10 * s, 90 + 80 * s, 100, 90 + 80 * s))
        way.update({n: v for n, v in held.items() if n in way})
        c.key(step * k, "lin", slide=(-2.3 + 2.18 * k / 8, 0), at=(0, 0.035 if k % 2 else 0.0, 0), chest=(10, 12 * s, 0), foot_r=(0, 0.07 * (s < 0), 0.13 * s, 25 * (s < 0)), foot_l=(0, 0.07 * (s > 0), -0.13 * s, 25 * (s > 0)), **way)
    c.key(1.14, "out", slide=(-0.05, 0), at=(0, -0.055, -0.05), hips=(-16, 0, 0), chest=(-6, 0, 0), head=(12, 0, 0), foot_r=(0, 0, 0.12, -14), foot_l=(0, 0, 0.06, -14), squash=-0.05, **worn(dict(arm_l=(75, 100, 90, 80), arm_r=(75, 100, 90, 80)), held))
    c.key(1.36, "out", slide=(0.0, 0), at=(0, -0.04, -0.03)).key(1.62, "io", turn=0, at=(0, -0.03, 0), hips=(4, 0, 0), chest=(4, 0, 0), head=(0, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), squash=-0.03)
    for k in range(7):                                                                  # lines of speed, at the heights of the body
        h, z, t = y + 0.12 + 0.15 * k, 0.10 * (-1) ** k * (0.5 + 0.3 * (k % 3)), 0.02 * k
        c.fx(fx.streak((a, b)[k % 2]), (t, (-2.7, h, z), (0.4, 3, 3)), (0.55 + t, (-1.6, h, z), (1.5, 4, 4), None, "lin"), (1.04, (-0.9, h, z), (1.2, 4, 4), None, "lin"), (1.32 + t, (-0.35, h, z), (0.2, 2, 2)), fade=[(t, 0), (0.2 + t, 0.75), (1.04, 0.75), (1.32 + t, 0)])
    for k in range(4):
        pw.dust(c, 0.22 + 0.2 * k, (-2.0 + 0.55 * k, y, 0), look["dust"], 0.30, 0.6, k, 6, 0.3)
    pw.dust(c, 1.04, (0.12, y, 0), look["dust"], 0.65, 1.0, 5, 10, 0.4)
    c.fx(fx.sparks(a, 24, 2), (1.04, (0.05, y + 0.03, 0), 0.1), (1.24, (0.30, y + 0.06, 0), (0.75, 0.4, 0.4)), (1.6, (0.42, y - 0.05, 0), (0.95, 0.4, 0.5), None, "lin"), fade=[(1.04, 1), (1.3, 1), (1.6, 0)])
    c.light(a, (0.3, (-1.0, 0.8, 0.7), 0), (1.06, (0.1, 0.5, 0.7), 0.6), (1.6, (0.1, 0.5, 0.7), 0))
    c.dark((0, 0.55), (1.2, 0.5), (2.6, 0.4), (3.2, 0))
    c.hit(1.05, 0.5, "land")
    return finish(c, 1.90, 3.6, look)


def flip(look, title, name="entrance_3"):
    """Jumps over from behind the stage, once round on itself, lands on one knee and one hand."""
    a, b = look["colours"]
    y = look["floor"]
    c = Clip(name, title, "entrance", 3.6, active=[(0.86, 1.0)])
    held = look.get("fly", {})
    c.keys = [(0, worn(dict(slide=(0, -1.9), at=(0, 0.55, 0), tuck=1, hips=(-30, 0, 0), chest=(20, 0, 0), arm_r=(120, 60, 150, 40), arm_l=(120, 60, 150, 40), foot_r=(0, 0.05, 0, 20), foot_l=(0, 0.05, 0, 20)), held), "io")]
    c.key(0.42, "lin", slide=(0, -0.95), at=(0, 1.02, 0), hips=(150, 0, 0), chest=(36, 0, 0), head=(24, 0, 0), foot_r=(0, 0.16, 0.10, 0), foot_l=(0, 0.16, 0.10, 0), **worn(dict(arm_r=(60, 20, 100, -20), arm_l=(60, 20, 100, -20)), held))
    c.key(0.86, "lin", slide=(0, 0), at=(0, 0.03, 0), hips=(368, 0, 0), chest=(14, 0, 0), head=(0, 0, 0), foot_r=(0, 0.02, 0, 0), foot_l=(0, 0.02, 0, 0), **worn(dict(arm_l=(110, 80, 140, 60), arm_r=(110, 80, 140, 60)), held))
    c.key(0.92, "snap", at=(0, -0.10, 0.02), tuck=0, hips=(388, 0, 0), chest=(20, 0, 0), head=(-10, 0, 0), squash=-0.17, foot_r=(-0.02, 0, -0.07, 22), foot_l=(0.03, 0, 0.06, 0), **worn(dict(arm_l=(48, 20, 20, 0), arm_r=(70, 140, 80, 130)), held))
    c.key(1.10, "out", squash=0.02).key(1.50, "io", at=(0, -0.085, 0.02), squash=0, head=(10, 0, 0))
    c.wake(a, 0.02, 0.88, "body", (0, 0, 0), (0, 0, 0), 0.3, 0.30, 0.9, band=0.06).wake(b, 0.02, 0.88, "head", (0, 0, 0), (0, 0, 0), 0.3, 0.25, 0.7, band=0.04)
    pw.impact(c, 0.87, (0.06, y + 0.05, 0.14), a, 0.42, 1.1, 34, 5)
    pw.shock(c, 0.87, (0, y, 0), a, 1.6)
    pw.shock(c, 0.99, (0, y, 0), b, 1.2)
    pw.split(c, 0.87, (0, y, 0.05), b, 0.75, 2.2, 9, 10, 0.4)
    pw.dust(c, 0.88, (0, y, 0), look["dust"], 0.8, 1.1, 7, 11, 0.4)
    c.dark((0, 0.6), (0.87, 0.7), (2.3, 0.45), (3.1, 0))
    c.hit(0.88, 0.9, "land")
    finish(c, 1.90, 3.6, look)
    for t, p, _ in c.keys:
        if t >= 1.5 and "hips" in p:
            p["hips"] = (p["hips"][0] + 360, *p["hips"][1:])
    return c


def portal(look, title, name="entrance_4"):
    """A door of light opens behind the stage; the figure walks out of it, three calm steps."""
    a, b = look["colours"]
    y, tall = look["floor"], look.get("tall", 1.0)
    c = Clip(name, title, "entrance", 4.4)
    held = look.get("walk", {})
    far = -1.05
    c.keys = [(0, dict(grow=-1, slide=(0, far)), "io"), (0.60, dict(grow=-0.98), "hold")]
    c.key(0.95, "over", grow=0, slide=(0, far + 0.10), at=(0, 0.0, 0), chest=(4, 0, 0), head=(10, 0, 0), **worn(dict(arm_l=(14, 170, 30, 20)), held))
    for k in range(1, 6):
        s = 1 if k % 2 else -1
        last = k == 5
        way = dict(arm_r=(22, 90 + 80 * s, 34, 20), arm_l=(22, 90 - 80 * s, 34, 20))
        way.update({n: v for n, v in held.items() if n in way})
        c.key(0.95 + 0.11 * (2 * k - 1), "lin", at=(0, 0.018, 0), foot_r=(0, 0.05 * (s > 0), 0.02, 0), foot_l=(0, 0.05 * (s < 0), 0.02, 0), slide=(0, far + 0.10 + (0.95) * (k - 0.5) / 5))
        c.key(0.95 + 0.22 * k, "lin", at=(0, -0.012, 0), hips=(0, -5 * s, 2 * s), chest=(3, 9 * s, -2 * s), head=(4, -4 * s, 0), foot_r=(0, 0, 0 if last else 0.07 * s, 0), foot_l=(0, 0, 0 if last else -0.07 * s, 0), slide=(0, far + 0.10 + 0.95 * k / 5), **way)
    c.key(2.28, "io", at=(0, -0.03, 0), hips=(3, 0, 0), chest=(5, 0, 0), head=(4, 0, 0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0))
    at = (0, y + 0.62 * tall, far - 0.12)
    r = 0.78 * tall
    for k, (col, s) in enumerate(((a, 1.0), (b, 0.86), (a, 0.72))):
        t = 0.05 + 0.10 * k
        c.fx(fx.ring(col), (t, at, 0.05, (90, 0, 0)), (t + 0.45, at, (s * r, 1.0, s * r), (90, 0, 0), "over"), (2.1, at, (0.97 * s * r, 1.0, 0.97 * s * r), (90, 0, 0), "io"), (2.45, at, 0.04, (90, 0, 0), "in"), fade=[(t, 0), (t + 0.2, 1), (2.2, 1), (2.45, 0.2)])
    c.fx(fx.orb(b, False), (0.1, at, 0.05), (0.55, at, (0.80 * r, 0.80 * r, 0.05), None, "over"), (2.1, at, (0.76 * r, 0.76 * r, 0.05), None, "io"), (2.42, at, 0.03, None, "in"), fade=[(0.1, 0), (0.5, 0.9), (2.1, 0.8), (2.42, 0)])
    for k in range(2):
        c.fx(fx.swirl((a, b)[k], 1.3, 0.20, 0.55, 0.95, 3), (0.3, at, (0.4 * r, 1, 0.4 * r), (90, 0, 180 * k)), (2.1, at, (1.0 * r, 1, 1.0 * r), (90, 0, 180 * k + 420), "lin"), (2.4, at, 0.05, (90, 0, 180 * k + 520), "in"), fade=[(0.3, 0), (0.7, 0.8), (2.1, 0.7), (2.4, 0)])
    pw.rise(c, 0.3, 2.3, (0, y, far), a, 0.8, 1.5, 3, 28)
    c.fx(fx.pool(a), (0.4, (0, y, far + 0.25), 0.3), (0.9, (0, y, far + 0.35), (1.0, 1, 1.4)), (2.3, (0, y, far + 0.35), (1.0, 1, 1.4)), fade=[(0.4, 0), (0.9, 0.8), (2.0, 0.7), (2.3, 0)])
    pw.shock(c, 2.40, (0, y + 0.62 * tall, far - 0.12), b, 1.4, 0.6, (90, 0, 0))
    c.light(b, (0.3, (0, 1.2, far + 0.55), 0), (0.9, (0, 1.2, far + 0.55), 0.7), (2.1, (0, 1.2, far + 0.55), 0.6), (2.45, (0, 1.2, far + 0.55), 0))
    c.dark((0, 0.7), (2.2, 0.7), (3.3, 0.4), (4.0, 0))
    c.hit(0.95, 0.25, "flare").hit(2.42, 0.4, "land")
    return finish(c, 2.75, 4.4, look)


def entrances(look, run, over, door):
    """Three more ways in for anybody. look: colours (two), floor, dust (a colour), pose (the last one), sign (clip, time) -> its own effect; run, fly, walk: what an arm that holds a thing does.
    run, over, door: titles (English, French)."""
    return [dash(look, run), flip(look, over), portal(look, door)]
