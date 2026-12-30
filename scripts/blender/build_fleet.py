"""The vehicles that work in a town, at real size (bpy 5), after free photographs of each kind; own designs, no make.

    ~/.venvs/bpy/bin/python scripts/blender/build_fleet.py --out <scratch> [--only cab_taxi,car_police,van_delivery,van_ambulance,bus_city,bus_double,lorry_box,fire_engine]

- `cab_taxi`, `car_police`: the saloon of `build_motor.py` in their own colours, with their sign, stripes and lights
- `van_delivery` 5.6 x 2.0 x 2.55 m (its colour comes from the app), `van_ambulance`: the same body, a raised roof box, chequers
- `bus_city` 12.0 x 2.55 x 3.1 m low floor, two doors; `bus_double` 10.9 x 2.55 x 4.35 m, two decks
- `lorry_box` 8.3 m: a cab over its engine, a frame, a box; `fire_engine` 8.4 m: crew cab, lockers with shutters, a ladder

How a body is drawn (`body`): the side view, the plan and the section crossed with round edges, hollowed, then cut: windows, doors, wheel
arches, lamps, gaps. Colours are cut too (`bands`), so their borders are as sharp as paint. Nose toward +X, kerb side at -Y.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_motor import BLACK, SILVER, TRIM, both, lamp_pod, plate_number, seat, sedan  # noqa: E402
from town_kit import _letters  # noqa: E402
from sculpt_kit import Sculpt, drum, outline, prism, resample, ribbon_loop, slab_box, smax  # noqa: E402

GLASS, RUBBER = "#1b2327", "#0e0f11"


def corner(loop, rad=0.04, n=4):
    """A drawing with round corners, counter-clockwise."""
    p, out = np.asarray(loop, float), []
    for i in range(len(p)):
        a, b, q = p[i - 1], p[i], p[(i + 1) % len(p)]
        da, dq = np.linalg.norm(a - b), np.linalg.norm(q - b)
        s0, s1 = b + (a - b) * min(rad / da, 0.45), b + (q - b) * min(rad / dq, 0.45)
        out += [s0 * (1 - t) ** 2 + 2 * b * t * (1 - t) + s1 * t * t for t in np.linspace(0, 1, n)]
    p = np.array(out)
    return p if (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() > 0 else p[::-1]


def rect(a, b, c, d):
    return [(a, c), (b, c), (b, d), (a, d)]


def big_wheel(k: Sculpt, r: float, w: float, rear: bool = False) -> None:
    """The wheel of a lorry at the origin, its face toward -Y: tyre, steel dish with its holes and nuts (a rear one is hollow)."""
    h, rr = w / 2, r * 0.60
    k.lathe([(h * 0.9, rr), (h, rr + (r - rr) * 0.4), (h * 0.96, r * 0.95), (h * 0.8, r * 0.992), *[(q, r - (0.012 if i % 3 == 0 else 0)) for i, q in enumerate(np.linspace(h * 0.7, -h * 0.7, 16))], (-h * 0.8, r * 0.992), (-h * 0.96, r * 0.95), (-h, rr + (r - rr) * 0.4), (-h * 0.9, rr)], (0, 0, 0), "#18191a", "rubber", "Y", 48)
    deep = -h * 0.2 if rear else -h * 0.78
    k.lathe([(-h * 0.92, rr + 0.004), (-h * 0.94, rr - 0.014), (deep * 0.9, rr - 0.03), (deep, rr * 0.86), (deep - 0.03, rr * 0.55), (deep - 0.03, rr * 0.30)], (0, 0, 0), "#a9adb0", "steel", "Y", 48, inside=True)
    k.lathe([(deep - 0.02, rr * 0.34), (deep - (0.03 if rear else 0.07), rr * 0.30), (deep - (0.06 if rear else 0.10), rr * 0.24), (deep - (0.07 if rear else 0.11), 0.0)], (0, 0, 0), "#8d9194", "steel", "Y", 24)
    for i in range(8):
        a = (i + 0.5) * math.tau / 8
        k.lathe([(deep - 0.004, rr * 0.10), (deep - 0.012, rr * 0.10), (deep - 0.012, 0.0)], (math.cos(a) * rr * 0.70, 0, math.sin(a) * rr * 0.70), "#121314", "plain", "Y", 12)
        k.lathe([(deep - 0.02, 0.015), (deep - 0.055, 0.014), (deep - 0.057, 0.0)], (math.cos(a) * rr * 0.44, 0, math.sin(a) * rr * 0.44), "#7b7f83", "steel", "Y", 6)
    k.lathe([(h * 0.7, 0.0), (h * 0.7, rr)], (0, 0, 0), "#0f1011", "plain", "Y", 24, inside=True)


def body(k: Sculpt, c: dict):
    """One closed body: its nose at x = c["x0"], `u` counts backwards from it. Returns its field, and the function u -> x."""
    W, x0 = c["W"], c["x0"]
    h = W / 2
    X = lambda u: x0 - u
    side_f = outline([(X(u), z) for u, z in corner(c["side"], c.get("soft", 0.12), 5)])
    us = [p[0] for p in c["side"]]
    u_lo, u_hi = min(us), max(us)
    bow = c.get("bow", 0.12)
    nose = [(X(u_lo + bow * (abs(q) ** 2.4)), h * q) for q in np.linspace(-1, 1, 21)]
    plan_f = outline(corner([*nose, (X(u_hi), h), (X(u_hi), -h)], 0.10, 4))
    top, low = max(p[1] for p in c["side"]), min(p[1] for p in c["side"])
    t = c.get("tumble", 0.06)
    belt = c.get("belt", low + (top - low) * 0.45)
    sec_f = outline([(-h, low - 0.5), (h, low - 0.5), (h, belt), (h - t, top + 0.5), (-h + t, top + 0.5)])
    k_ = c.get("round", 0.10)

    def field(P):
        # The nose leans: the plan is read where the side view has its front at this height.
        return smax(smax(side_f(P[:, 0] + bow * np.abs(P[:, 1] / h) ** 2.4 * (P[:, 0] > X(u_hi) + 0.6), P[:, 2]), plan_f(P[:, 0], P[:, 1]), 0.05), sec_f(P[:, 1], P[:, 2]), k_)

    floor, roofs = c["floor"], c.get("decks", [top - 0.07])
    r0, r1 = c.get("room", (u_lo + 0.12, u_hi - 0.12))
    rooms = []
    zs = [floor, *roofs]
    for z0, z1 in zip(zs, zs[1:]):
        rooms.append(lambda P, z0=z0, z1=z1: smax(field(P) + 0.055, slab_box(P, (X(r1), -h, z0 + 0.03), (X(r0), h, z1 - 0.03), 0.04), 0.04))
    for a, b, half, z0, z1 in c.get("bays", ()):  # where the engine is: under a bonnet, under the cab of a lorry, behind a bus
        rooms.append(lambda P, a=a, b=b, half=half, z0=z0, z1=z1: smax(field(P) + 0.03 if z0 > low else np.full(len(P), -1.0), slab_box(P, (X(b), -half, z0), (X(a), half, z1), 0.02), 0.02))
    shell = (lambda P: np.maximum(field(P), -np.min([r(P) for r in rooms], axis=0))) if not c.get("closed") else field
    lo, hi = (X(u_hi) - 0.1, -h - 0.1, low - 0.1), (X(u_lo) + 0.1, h + 0.1, top + 0.1)
    s = k.solid(shell, lo, hi, c.get("step", 0.035), 0.5, lambda P: np.where(np.abs(field(P)) > 0.006, 1.0, 0.04))
    s.field = field
    side = k.thrown(field, "side", -h - 0.05, -0.2)
    front = k.thrown(field, "front", X(u_lo) + 0.05, X(u_lo) - 1.9)
    back = k.thrown(field, "back", X(u_hi) - 0.05, X(u_hi) + 0.6)
    over = k.thrown(field, "top", top + 0.05, low)
    U = lambda g, rad=0.05: resample(corner([(X(u), z) for u, z in g], rad), 0.16)
    cut, kerb, road = [], [U(g) for g in c.get("kerb", ())], [U(g) for g in c.get("road", ())]
    shared = [U(g) for g in c.get("windows", ())]
    for g in shared + kerb:
        cut.append(prism(g, "y", -h - 0.3, -0.25))
    for g in shared + road:
        cut.append(prism(g, "y", h + 0.3, 0.25))
    for loop in c.get("doors", ()):  # a door is a piece of its own: the knife goes straight through both flanks, in two halves that overlap
        p = resample(corner([(X(u), z) for u, z in loop], 0.05), 0.12)
        for part in (p[: len(p) // 2 + 2], np.vstack([p[len(p) // 2 :], p[:2]])):
            v, f = prism(ribbon_loop(part, 0.007), "y", -h - 0.3, -h + 0.42)
            cut += [(v, f), (v * (1, -1, 1), [t_[::-1] for t_ in f])]
    screens = [resample(corner(g, 0.09), 0.14) for g in c.get("screen", ())]
    backs = [resample(corner(g, 0.06), 0.14) for g in c.get("back", ())]
    cut += [k.slab(front, g, 0.08, 0.16, 0.12) for g in screens] + [k.slab(back, g, 0.08, 0.14, 0.12) for g in backs]
    r = c.get("r", 0.45)
    for u in c.get("wheels", ()):
        for s_ in (-1, 1):
            cut.append(drum((X(u), s_ * (h - 0.12), r + 0.01), r * 1.16, 0.32, "y", 60))
    pods = []
    for kind, loop, down in c.get("lamps", ()):
        loop = resample(corner(loop, 0.03), 0.05)
        surf = back if kind == "tail" else front
        pods.append((surf, loop, kind, down))
        for sgn in (1, -1):
            q = loop * (sgn, 1)
            cut.append(k.slab(surf, q if sgn > 0 else q[::-1], 0.05, down, 0.05))
    grilles = [corner(g, 0.03) for g in c.get("grilles", ())]
    cut += [k.slab(front, g, 0.05, 0.05, 0.07) for g in grilles]
    for where, path, closed in c.get("gaps", ()):
        surf = {"side": side, "front": front, "back": back, "road": side, "top": over}[where]
        path = [(X(u), z) for u, z in path] if where in ("side", "road", "top") else path
        v, f = k.gap(surf, corner(path, 0.05) if closed else path, 0.007, c.get("sheet", 0.02), 0.10, closed)
        if where != "road":
            cut.append((v, f))
        if where in ("road",) or where == "top" or (where == "side" and c.get("twin_gaps", True)):
            cut.append((v * (1, -1, 1), [t_[::-1] for t_ in f]))
    s = s.cut(*cut)
    skirt = c.get("skirt")
    if skirt:
        lower, s = s.split(slab_cut(X(u_hi) - 0.5, X(u_lo) + 0.5, h + 0.3, low - 0.5, skirt))
        k.put(lower, "#1a1b1d", "rubber", ("#121314", "rubber"), 0.003)
    for shape, colour in c.get("bands", ()):  # each colour is cut out of the body
        piece, s = s.split(prism([(X(u), z) for u, z in shape], "y", -h - 0.3, h + 0.3))
        k.put(piece, colour, "paint", (TRIM, "rubber"), 0.003)
    k.put(s, c["color"], c.get("matter", "paint"), (TRIM, "rubber"), 0.003)

    for g in shared:
        both(k, lambda: k.glaze(side, g, 0.05, 0.014, GLASS, RUBBER))
    for g in kerb:
        k.glaze(side, g, 0.05, 0.014, GLASS, RUBBER)
    for g in road:
        k.place(lambda: k.glaze(side, g, 0.05, 0.014, GLASS, RUBBER), flip_y=True)
    for g in screens:
        k.glaze(front, g, 0.06, 0.012, GLASS, RUBBER)
    for g in backs:
        k.glaze(back, g, 0.05, 0.012, GLASS, RUBBER)
    for surf, loop, kind, down in pods:
        both(k, lambda: lamp_pod(k, surf, loop, kind, down))
    for g in grilles:
        z0, z1 = g[:, 1].min(), g[:, 1].max()
        y = np.linspace(g[:, 0].min() + 0.02, g[:, 0].max() - 0.02, 15)
        k.pane(front, g, -0.045, "#0a0b0c", "plain", 0.2)
        for z in np.arange(z0 + 0.03, z1 - 0.01, 0.055):
            k.tube(front(np.column_stack([y, np.full(15, z)])) - (0.022, 0, 0), 0.010, c.get("bars", BLACK), "steel", 6)
    for i, u in enumerate(c.get("wheels", ())):
        both(k, lambda: k.place(lambda: big_wheel(k, r, c.get("tyre", 0.28), i > 0 and c.get("twin", True)), (X(u), -(h - c.get("tyre", 0.28) / 2 - 0.03), r)))
        k.bar((X(u), -h + 0.3, r), (X(u), h - 0.3, r), 0.06, "#232425", "cast", 8)
    def far():
        """The same body from afar: whole, its colours cut as sharply, its windows laid on it."""
        whole = k.solid(field, lo, hi, 0.07, 0.10)
        parts = [(None if not skirt else slab_cut(X(u_hi) - 0.5, X(u_lo) + 0.5, h + 0.3, low - 0.5, skirt), "#1a1b1d", "rubber")]
        parts += [(prism([(X(u), z) for u, z in shape], "y", -h - 0.3, h + 0.3), colour, "paint") for shape, colour in c.get("bands", ())]
        for cutter, colour, matter in parts:
            if cutter:
                piece, whole = whole.split(cutter)
                k.put(piece, colour, matter, (colour, matter), 0.02)
        k.put(whole, c["color"], c.get("matter", "paint"), (c["color"], c.get("matter", "paint")), 0.02)
        dark = lambda surf, g: k.pane(surf, g, 0.045, "#11171b", "paint", 0.4)
        for g in shared:
            both(k, lambda: dark(side, g))
        for g in kerb:
            dark(side, g)
        for g in road:
            k.place(lambda: dark(side, g), flip_y=True)
        for g in screens + grilles:
            dark(front, g)
        for g in backs:
            dark(back, g)
        for surf, loop, kind, _ in pods:
            both(k, lambda: k.pane(surf, loop, 0.03, "#8f1210" if kind == "tail" else "#dfe5ea", "paint", 0.8))
    k.far_of = [*getattr(k, "far_of", []), far]
    k.wheels_of = getattr(k, "wheels_of", [])
    k.wheels_of += [(X(u), s_ * (h - 0.16), r) for u in c.get("wheels", ()) for s_ in (-1, 1)]
    return dict(X=X, side=side, front=front, back=back, h=h, top=top, low=low)


def slab_cut(x0, x1, h, z0, z1):
    return prism(rect(x0, x1, z0, z1), "y", -h, h)


def done(k: Sculpt, name: str, more=lambda: None, reach=0.6):
    """Ends a vehicle. `more()`: what is drawn from afar besides its body and its wheels."""
    k.k = [2 if r in (None, 0, 1) else r for r in k.k]

    def far():
        for f in k.far_of:
            f()
        for x, y, r in k.wheels_of:
            s = 1 if y > 0 else -1
            k.lathe([(-s * 0.14, r), (s * 0.15, r), (s * 0.15, r * 0.6)], (x, y, r), "#17181a", "rubber", "Y", 14)
            k.lathe([(s * 0.11, r * 0.6), (s * 0.13, 0.0)], (x, y, r), "#8d9194", "steel", "Y", 10)
        more()
    k.ranked(3, far)
    return k.finish(name, 0.7, reach, 28, ground=True)


def lettering(k: Sculpt, words, x, z, high, color, y, twin=True):
    """Letters on both flanks, readable on each."""
    k.text(words, x, -y, z, high, color, "paint", 0.006)
    if twin:
        k.place(lambda: k.text(words, -x, -y, z, high, color, "paint", 0.006), turn=180)


def beacon(k: Sculpt, x, z, wide, colours=("#2f6bff", "#2f6bff")):
    """A light bar across the roof."""
    k.box((x, 0, z + 0.025), (0.20, wide, 0.05), "#1b1c1f", "rubber", 0.01)
    for s, col in ((-1, colours[0]), (1, colours[1])):
        k.box((x, s * wide * 0.29, z + 0.10), (0.24, wide * 0.38, 0.105), col, "lamp", 0.03)
        k.box((x, s * wide * 0.29, z + 0.10), (0.25, wide * 0.06, 0.09), "#e8ecf2", "chrome", 0.01)
    k.box((x, 0, z + 0.09), (0.2, wide * 0.18, 0.085), "#d9dde2", "steel", 0.02)


def arm_mirror(k: Sculpt, p, out=0.28, high=0.42, drop=0.0):
    """A tall mirror on its arm, on the -Y side: `p` where the arm leaves the body."""
    p = np.asarray(p, float)
    o = p + (0.12, -out, -high / 2 - drop)
    k.tube([p, p + (0.12, -out * 0.6, 0.05), p + (0.12, -out, 0.0 - drop)], 0.016, BLACK, "rubber", 8)
    k.box(o, (0.09, 0.20, high), "#17181a", "rubber", 0.035)
    k.box(o - (0.046, 0, 0), (0.004, 0.165, high - 0.05), "#aeb8c0", "chrome", 0.0015)


# -- cars in uniform ---------------------------------------------------------------------------------------------------
def taxi():
    def extra(k, c, X, front, back, side, top):
        z = top(np.array([[X(2.55), 0.0]]))[0][2]
        k.box((X(2.55), 0, z + 0.015), (0.16, 0.50, 0.03), "#17181a", "rubber", 0.008)
        k.box((X(2.55), 0, z + 0.105), (0.13, 0.46, 0.15), "#fff3c9", "lamp", 0.03)
        for s in (0, 180):
            k.place(lambda: k.place(lambda: k.text("TAXI", 0, -0.066, z + 0.105, 0.085, "#15161a", "paint", 0.003), turn=90), (X(2.55), 0, 0), s)
        def flank():  # the belt of chequers
            for i in range(26):
                for j in range(2):
                    if (i + j) % 2:
                        continue
                    a, zz = 1.47 + i * 0.09, 0.735 + j * 0.055  # over the arch, from one end of the doors to the other
                    if a < 3.46:
                        k.pane(side, np.array([(X(a + 0.09), zz), (X(a), zz), (X(a), zz + 0.055), (X(a + 0.09), zz + 0.055)]), 0.0022, "#141518", "paint", 0.1)
        both(k, flank)
    return sedan(name="cab_taxi", paint="#f2b10f", above=0.35, extra=extra)


def police():
    def extra(k, c, X, front, back, side, top):
        z = top(np.array([[X(2.45), 0.0]]))[0][2]
        beacon(k, X(2.45), z - 0.005, 1.16, ("#ff2a1f", "#2f6bff"))
        def flank():
            for lo, hi, col in ((0.735, 0.845, "#1f4fa8"), (0.862, 0.877, "#e0b93a")):  # over the arch; one piece for each door
                for u0, u1 in ((1.448, 2.722), (2.738, 3.545)):
                    a = np.linspace(u0, u1, 8)
                    k.pane(side, resample([(X(u), lo) for u in a[::-1]] + [(X(u), hi) for u in a], 0.05), 0.0025, col, "paint", 0.03)
        both(k, flank)
        for s in (0, 180):  # the car is not the same at both ends: the letters are laid on each flank in turn
            flip = lambda p, s=s: side(p) if s == 0 else side(np.column_stack([-p[:, 0], p[:, 1]])) * (1, -1, 1)
            v, f = _letters("POLICE")
            q = v * (0.125 / _letters("H")[0][:, 1].max())
            q = q - [(q[:, 0].min() + q[:, 0].max()) / 2 - (X(2.35) if s == 0 else -X(2.35)), 0.0625 - 0.545]
            k.add(flip(q) + (0, -0.005 if s == 0 else 0.005, 0), f, "#1f4fa8", "paint")
        p = front(np.array([[0.0, 0.45]]))[0]
        for y in (-0.33, 0.33):  # the bar ahead of the bumper
            k.box((p[0] + 0.05, y, 0.50), (0.035, 0.05, 0.42), "#1a1b1d", "rubber", 0.012)
        for zz in (0.36, 0.52, 0.68):
            k.tube([(p[0] - 0.02, -0.52, zz), (p[0] + 0.07, -0.40, zz), (p[0] + 0.07, 0.40, zz), (p[0] - 0.02, 0.52, zz)], 0.018, "#1a1b1d", "rubber", 8)
    return sedan(name="car_police", paint="#f1f2f3", above=0.35, extra=extra)


# -- vans --------------------------------------------------------------------------------------------------------------
VAN = dict(
    x0=2.8, W=2.02, side=[(0.10, 0.34), (0.0, 0.50), (0.02, 0.92), (0.14, 1.10), (1.02, 1.32), (1.62, 2.15), (1.98, 2.48), (2.5, 2.56), (5.45, 2.56), (5.60, 2.40), (5.60, 0.45), (5.50, 0.34)],
    floor=0.47, room=(1.13, 5.7), decks=[2.49], belt=1.25, tumble=0.13, bow=0.16, r=0.35, tyre=0.235, wheels=(0.93, 4.50), twin=False, skirt=0.50, step=0.03,
    windows=[[(1.62, 1.36), (2.50, 1.38), (2.50, 2.06), (1.96, 2.06), (1.60, 1.62)]],
    screen=[[(-0.80, 1.40), (0.80, 1.40), (0.70, 2.12), (-0.70, 2.12)]],
    lamps=[("head", [(0.55, 0.82), (0.86, 0.86), (0.88, 1.04), (0.72, 1.02), (0.55, 0.93)], 0.08), ("tail", rect(0.80, 0.92, 0.95, 1.55), 0.04)],
    grilles=[[(-0.48, 0.80), (0.48, 0.80), (0.46, 0.96), (-0.46, 0.96)], [(-0.62, 0.42), (0.62, 0.42), (0.56, 0.60), (-0.56, 0.60)]],
    doors=[[(1.50, 1.30), (1.50, 0.70), (2.60, 0.70), (2.60, 2.15), (1.93, 2.15), (1.52, 1.66)], [(2.70, 0.70), (3.95, 0.70), (3.95, 2.20), (2.70, 2.20)]], sheet=0.10,
    bays=[(-0.2, 1.10, 1.2, 0.46, 1.6)],
    gaps=[("back", [(0.0, 0.69), (0.0, 2.33)], False), ("back", rect(-0.86, 0.86, 0.70, 2.32), True), ("front", [(y, 1.075 - 0.035 * (abs(y) / 0.80) ** 2.4) for y in np.linspace(-0.83, 0.83, 15)], False),
          ("top", [(0.10, 0.80), (0.30, 0.815), (0.65, 0.83), (1.01, 0.84)], False), ("top", [(1.005 - 0.05 * (1 - (y / 0.84) ** 2), y) for y in np.linspace(-0.845, 0.845, 11)], False)],
)


def van_parts(k, b, seats=True):
    X, side, front, back = b["X"], b["side"], b["front"], b["back"]
    def flank():
        arm_mirror(k, side(np.array([[X(1.72), 1.42]]))[0], 0.16, 0.34, -0.22)
        for u in (2.36, 2.86):
            p = side(np.array([[X(u), 1.16]]))[0]
            k.box(p + (0, -0.018, 0), (0.17, 0.03, 0.035), BLACK, "rubber", 0.01)
        p = side(np.array([[X(3.3), 0.80]]))[0]
        k.box(p + (0, -0.006, 0), (2.7, 0.03, 0.10), "#1c1d20", "rubber", 0.012)
    both(k, flank)
    for y in (-0.42, 0.42):
        seat(k, X(2.05), y, 0.98, 0.52)
    k.box((X(1.32), 0, 1.24), (0.40, 1.72, 0.26), "#212327", "rubber", 0.06)
    k.box((X(2.62), 0, 1.5), (0.03, 1.80, 1.7), "#33363a", "steel", 0.0)
    for y in (-0.5, 0.15):
        q = front(np.column_stack([np.linspace(y, y + 0.6, 6), np.linspace(1.43, 1.46, 6)])) + (0.012, 0, 0.01)
        k.tube(q, 0.007, BLACK, "rubber", 6)
    plate_number(k, front(np.array([[0.0, 0.70]]))[0], False)
    plate_number(k, back(np.array([[0.0, 0.52]]))[0], True)


def van():
    k = Sculpt()
    b = body(k, dict(VAN, color="#ffffff", matter="livery"))
    van_parts(k, b)
    return done(k, "van_delivery")


def ambulance():
    k = Sculpt()
    b = body(k, dict(VAN, color="#f4f4f1", windows=[*VAN["windows"], rect(2.85, 3.75, 1.52, 2.05)], back=[rect(-0.80, -0.08, 1.50, 2.10), rect(0.08, 0.80, 1.50, 2.10)]))
    van_parts(k, b)
    X, side = b["X"], b["side"]
    def chequers():
        n = 13
        for i in range(n):  # yellow and green chequers
            for j in range(2):
                a, z = 1.60 + i * 0.30, 0.84 + j * 0.19
                q = [(X(a + 0.30), z), (X(a), z), (X(a), z + 0.19), (X(a + 0.30), z + 0.19)]
                k.pane(side, resample(q, 0.16), 0.006, "#d7e022" if (i + j) % 2 else "#0f8a4c", "paint", 0.3)
        a = np.linspace(2.45, 5.50, 20)
        k.pane(side, resample([(X(u), 2.30) for u in a[::-1]] + [(X(u), 2.36) for u in a], 0.3), 0.004, "#d6261e", "paint", 0.3)
    both(k, chequers)
    for s in (0, 180):
        k.place(lambda: k.text("AMBULANCE", 0, -0.995, 1.36, 0.20, "#c4241d", "paint", 0.004), (X(4.62), 0, 0), s)
    def roof(edge=0.07):
        k.box((X(3.9), 0, 2.64), (2.9, 1.55, 0.22), "#f4f4f1", "paint", edge)
        beacon(k, X(2.32), 2.545, 1.35)
        for s in (-1, 1):
            k.box((X(5.40), s * 0.62, 2.62), (0.16, 0.30, 0.12), "#2f6bff", "lamp", 0.03)
    roof()
    k.box((X(4.2), 0, 1.0), (1.95, 0.55, 0.12), "#d95d1a", "cloth", 0.04)  # the stretcher
    k.box((X(4.2), 0.72, 1.55), (1.9, 0.32, 1.2), "#d9dcdd", "paint", 0.02)
    return done(k, "van_ambulance", lambda: (both(k, chequers), roof(0.0)))


# -- buses -------------------------------------------------------------------------------------------------------------
def bench(k, x, y, z, color, w=0.86):
    k.box((x, y, z + 0.44), (0.42, w, 0.09), color, "cloth", 0.03)
    k.box((x - 0.24, y, z + 0.80), (0.08, w, 0.68), color, "cloth", 0.03, ("Y", -9))
    k.box((x, y, z + 0.2), (0.06, w * 0.6, 0.40), "#4a4d50", "steel", 0.01)
    k.tube([(x - 0.29, y - w * 0.42, z + 1.12), (x - 0.30, y - w * 0.42, z + 1.18), (x - 0.30, y + w * 0.42, z + 1.18), (x - 0.29, y + w * 0.42, z + 1.12)], 0.015, "#e2b51d", "paint", 6)


def bus_inside(k, X, z, us, cloth, high, driver=None):
    for u in us:
        for y in (-0.76, 0.76):
            if not (driver and u < 2.6):
                bench(k, X(u), y, z, cloth)
    for u in us[::2]:
        for y in (-0.30, 0.30):
            k.bar((X(u) - 0.3, y, z), (X(u) - 0.3, y, z + high), 0.017, "#e2b51d", "paint", 8)
    k.box((X(np.mean(us)), 0, z + high - 0.03), (len(us) * 0.8, 0.12, 0.03), "#f4f2ea", "lamp", 0.01)


def leaf_door(k, b, u0, u1, z0, z1):
    """A pair of glazed leaves in the opening already glazed: their frames, a rail."""
    X, side = b["X"], b["side"]
    mid = (u0 + u1) / 2
    for u in (u0 + 0.03, mid - 0.03, mid + 0.03, u1 - 0.03):
        p, q = side(np.array([[X(u), z0 + 0.04], [X(u), z1 - 0.04]]))
        k.bar(p + (0, 0.002, 0), q + (0, 0.002, 0), 0.026, "#15171a", "rubber", 6)
    for u in (mid - 0.10, mid + 0.10):
        p, q = side(np.array([[X(u), z0 + 0.75], [X(u), z0 + 1.45]]))
        k.bar(p + (0, 0.05, 0), q + (0, 0.05, 0), 0.015, "#e2b51d", "paint", 6)


def decal(k, surf, words, u, z, high, color, matter="paint", off=0.004):
    """Letters laid on a surface ("side" or "front"), centred at (u, z), following its curve."""
    v, f = _letters(words)
    scale = high / _letters("H")[0][:, 1].max()
    p = v * scale
    p = p - [(p[:, 0].min() + p[:, 0].max()) / 2 - u, high / 2 - z]
    k.add(surf(p) + k.normal_of(surf, p) * off, f, color, matter)


def destination(k, b, z, words, wide=1.5, high=0.24):
    k.pane(b["front"], corner(rect(-wide / 2, wide / 2, z - high / 2, z + high / 2), 0.03), 0.003, "#0c0d0e", "paint", 0.12)
    decal(k, b["front"], words, 0, z, high * 0.62, "#ffb02e", "lamp", 0.009)


def bus():
    k = Sculpt()
    us = [(2.05, 3.25), (3.35, 4.75), (6.35, 7.75), (7.85, 9.25), (9.35, 10.60)]
    glass = lambda a, b: rect(a, b, 1.22, 2.52)
    b = body(k, dict(
        x0=6.0, W=2.55, side=[(0.10, 0.30), (0.0, 0.55), (0.02, 1.00), (0.12, 2.35), (0.24, 2.86), (0.62, 3.06), (11.75, 3.06), (11.98, 2.85), (12.0, 0.50), (11.85, 0.30)],
        floor=0.40, room=(0.20, 11.2), decks=[2.86], belt=1.1, tumble=0.12, bow=0.22, r=0.48, tyre=0.29, wheels=(2.72, 8.62), skirt=0.42, round=0.16, soft=0.16, step=0.045, color="#f1f1ec",
        kerb=[rect(0.62, 1.86, 0.46, 2.52), rect(4.95, 6.22, 0.46, 2.52), *[glass(*u) for u in us]], road=[rect(0.55, 1.90, 1.10, 2.52), rect(4.85, 6.25, 1.22, 2.52), *[glass(*u) for u in us]],
        screen=[[(-1.10, 0.98), (1.10, 0.98), (1.04, 2.46), (-1.04, 2.46)]], back=[rect(-0.95, 0.95, 1.75, 2.50)],
        bands=[(rect(-1, 13, 2.60, 3.2), "#0f7f86"), ([(6.0, 0.3), (13, 0.3), (13, 1.12), (9.2, 1.12)], "#0f7f86"), ([(5.4, 0.3), (6.0, 0.3), (9.2, 1.12), (8.7, 1.12)], "#f0b429")],
        lamps=[("head", [(0.72, 0.66), (1.12, 0.70), (1.12, 0.86), (0.72, 0.82)], 0.08), ("tail", rect(1.00, 1.14, 0.80, 1.50), 0.04)],
        gaps=[("back", rect(-0.85, 0.85, 0.60, 1.55), True), ("road", rect(9.5, 10.6, 0.50, 1.10), True), ("front", [(-1.1, 0.56), (1.1, 0.56)], False)],
    ))
    X = b["X"]
    destination(k, b, 2.68, "24 HARBOUR")
    leaf_door(k, b, 0.62, 1.86, 0.46, 2.52)
    leaf_door(k, b, 4.95, 6.22, 0.46, 2.52)
    bus_inside(k, X, 0.42, [2.5, 3.4, 4.3, 6.9, 7.8, 8.7, 9.6, 10.5], "#28536b", 2.3, True)
    seat(k, X(1.25), 0.72, 0.92, 0.52)
    k.box((X(0.62), 0.55, 1.0), (0.35, 1.15, 0.32), "#1f2124", "rubber", 0.08)
    both(k, lambda: arm_mirror(k, b["side"](np.array([[X(0.36), 2.35]]))[0], 0.18, 0.40))
    for x, w, l in ((X(4.2), 1.6, 2.4), (X(9.4), 1.7, 1.9)):  # machines on the roof
        k.box((x, 0, 3.12), (l, w, 0.20), "#e3e4e0", "paint", 0.06)
        k.lathe([(3.20, 0.32), (3.235, 0.30), (3.235, 0.0)], (x, 0, 0), "#3b3e41", "steel", "Z", 24)
    for y in (-0.75, 0.05):
        q = b["front"](np.column_stack([np.linspace(y, y + 0.72, 6), np.linspace(1.03, 1.08, 6)])) + (0.014, 0, 0.012)
        k.tube(q, 0.009, BLACK, "rubber", 6)
    plate_number(k, b["front"](np.array([[0.0, 0.46]]))[0], False)
    plate_number(k, b["back"](np.array([[0.0, 0.52]]))[0], True)
    return done(k, "bus_city", lambda: k.box((X(6), 0, 3.12), (6, 1.6, 0.2), "#e3e4e0", "paint", 0), reach=0.9)


def double():
    k = Sculpt()
    red, low_u, up_u = "#b5161b", [(2.05, 3.25), (3.35, 4.65), (4.75, 6.05), (7.75, 9.0)], [(0.55, 1.85), (1.95, 3.25), (3.35, 4.65), (4.75, 6.05), (6.15, 7.45), (7.55, 8.85), (8.95, 10.2)]
    b = body(k, dict(
        x0=5.45, W=2.55, side=[(0.08, 0.28), (0.0, 0.5), (0.02, 1.00), (0.10, 2.4), (0.20, 3.85), (0.42, 4.24), (0.9, 4.36), (10.5, 4.36), (10.82, 4.15), (10.9, 0.5), (10.75, 0.28)],
        floor=0.38, room=(0.20, 10.5), decks=[2.36, 4.20], belt=1.1, tumble=0.15, bow=0.26, r=0.48, tyre=0.29, wheels=(2.62, 7.05), skirt=0.40, round=0.20, soft=0.18, step=0.045, color=red,
        kerb=[rect(0.55, 1.75, 0.44, 2.18), *[rect(a, c, 1.20, 2.10) for a, c in low_u], *[rect(a, c, 2.98, 3.72) for a, c in up_u]], road=[rect(0.60, 1.75, 1.10, 2.10), *[rect(a, c, 1.20, 2.10) for a, c in low_u], *[rect(a, c, 2.98, 3.72) for a, c in up_u]],
        screen=[[(-1.08, 1.00), (1.08, 1.00), (1.04, 2.22), (-1.04, 2.22)], [(-1.04, 2.98), (1.04, 2.98), (0.98, 3.86), (-0.98, 3.86)]], back=[rect(-0.90, 0.90, 2.98, 3.70)],
        bands=[(rect(-1, 12, 2.20, 2.26), "#f3ead2")],
        lamps=[("head", [(0.70, 0.62), (1.10, 0.66), (1.10, 0.84), (0.70, 0.80)], 0.08), ("tail", rect(0.98, 1.12, 0.80, 1.50), 0.04)],
        gaps=[("back", rect(-0.85, 0.85, 0.60, 1.75), True), ("road", rect(9.2, 10.3, 0.50, 1.95), True)],
    ))
    X = b["X"]
    destination(k, b, 2.60, "9 CASTLE", 1.7, 0.34)
    leaf_door(k, b, 0.55, 1.75, 0.44, 2.18)
    bus_inside(k, X, 0.40, [2.6, 3.45, 4.3, 5.15, 6.0, 8.2, 9.05], "#6b2a35", 1.9, True)
    bus_inside(k, X, 2.40, [1.6, 2.45, 3.3, 4.15, 5.0, 5.85, 6.7, 7.55, 8.4, 9.25, 10.0], "#6b2a35", 1.75)
    seat(k, X(1.2), 0.72, 0.90, 0.52)
    k.box((X(0.60), 0.55, 1.0), (0.35, 1.15, 0.32), "#1f2124", "rubber", 0.08)
    both(k, lambda: arm_mirror(k, b["side"](np.array([[X(0.36), 2.28]]))[0], 0.18, 0.40))
    def poster():  # an advert along the flank, for nothing that exists
        k.box((X(5.4), -1.262, 2.62), (6.2, 0.02, 0.52), "#f0c22c", "paint", 0.004)
        k.text("FEEL THE CITY SING", X(5.4), -1.273, 2.62, 0.27, "#1d2a5a", "paint", 0.003)
    k.place(poster)
    k.place(poster, (2 * X(5.4), 0, 0), 180)
    plate_number(k, b["front"](np.array([[0.0, 0.46]]))[0], False)
    plate_number(k, b["back"](np.array([[0.0, 0.50]]))[0], True)
    return done(k, "bus_double", lambda: (k.place(poster), k.place(poster, (2 * X(5.4), 0, 0), 180)), reach=0.9)


# -- lorries -----------------------------------------------------------------------------------------------------------
def cab(x0, W, color, matter="paint", long=2.15, high=2.95, **own):
    return dict(dict(
        x0=x0, W=W, side=[(0.10, 0.46), (0.0, 0.62), (0.0, 1.32), (0.10, 1.62), (0.26, 2.55), (0.44, high - 0.08), (0.8, high), (long - 0.1, high), (long, high - 0.12), (long, 0.80), (long - 0.35, 0.62), (long - 0.5, 0.46)],
        wheels=(1.35 if long < 3 else 1.48,), twin=False, floor=1.02, room=(0.12, long - 0.10), decks=[high - 0.10], belt=1.55, tumble=0.10, bow=0.12, r=0.49, tyre=0.30, step=0.032, color=color, matter=matter, skirt=0.60,
        windows=[[(0.55, 1.66), (1.32, 1.66), (1.32, 2.52), (0.62, 2.52)]], screen=[[(-W / 2 + 0.16, 1.62), (W / 2 - 0.16, 1.62), (W / 2 - 0.22, 2.58), (-W / 2 + 0.22, 2.58)]],
        lamps=[("head", [(W / 2 - 0.48, 0.74), (W / 2 - 0.12, 0.76), (W / 2 - 0.12, 0.94), (W / 2 - 0.48, 0.92)], 0.08)],
        grilles=[rect(-0.62, 0.62, 1.06, 1.40), rect(-0.55, 0.55, 0.66, 0.92)], bays=[(0.30, 3.2 if long > 3 else 2.4, 0.50, 0.0, 0.98), (0.45, 1.95, 0.29, 0.0, 1.20)], doors=[[(0.44, 1.62), (0.42, 1.25), (0.50, 1.10), (1.40, 1.10), (1.42, 2.62), (0.62, 2.62)]], gaps=[("front", [(-W / 2 + 0.1, 0.99), (W / 2 - 0.1, 0.99)], False)],
    ), **own)


def cab_parts(k, b, W):
    X, side, front = b["X"], b["side"], b["front"]
    def flank():
        arm_mirror(k, side(np.array([[X(0.42), 2.42]]))[0], 0.22, 0.46)
        p = side(np.array([[X(1.22), 1.42]]))[0]
        k.box(p + (0, -0.018, 0), (0.18, 0.03, 0.04), BLACK, "rubber", 0.01)
        for z in (0.52, 0.80):  # steps
            q = side(np.array([[X(0.80), 0.9]]))[0]
            k.box((X(0.70), q[1] + 0.05, z), (0.42, 0.16, 0.035), "#7c8084", "steel", 0.006)
    both(k, flank)
    for y in (-0.55, 0.55):
        seat(k, X(1.25), y, 1.38, 0.52)
    k.box((X(0.48), 0, 1.52), (0.40, W - 0.35, 0.28), "#212327", "rubber", 0.07)
    k.box((X(1.20), 0, 1.20), (1.56, 0.64, 0.34), "#2b2d31", "cloth", 0.06)  # the hump over the engine, between the seats
    for y in (-0.72, 0.05):
        q = front(np.column_stack([np.linspace(y, y + 0.66, 6), np.linspace(1.66, 1.70, 6)])) + (0.014, 0, 0.012)
        k.tube(q, 0.008, BLACK, "rubber", 6)
    plate_number(k, front(np.array([[0.0, 0.58]]))[0], False)


def frame(k, x0, x1, wheels, r=0.49, h=1.2, tyre=0.30):
    for y in (-0.40, 0.40):
        k.box(((x0 + x1) / 2, y, 0.86), (x1 - x0, 0.09, 0.24), "#26282a", "cast", 0.006)
    for i, x in enumerate(wheels):
        both(k, lambda: k.place(lambda: big_wheel(k, r, tyre * 1.5, True), (x, -(h - tyre / 2 * 1.5 - 0.02), r)))
        k.bar((x, -h + 0.3, r), (x, h - 0.3, r), 0.08, "#232425", "cast", 10)
        k.dome((x, 0, r), (0.2, 0.22, 0.2), "#232425", "cast", 12, 5)
        both(k, lambda: k.tube([(x + 0.62 * math.cos(a), -h + 0.23, r + 0.10 + 0.55 * math.sin(a)) for a in np.linspace(0.05, math.pi - 0.05, 12)], 0.02, "#1a1b1d", "rubber", 5))
    k.wheels_of += [(x, s * (h - 0.2), r) for x in wheels for s in (-1, 1)]


def lorry():
    k = Sculpt()
    b = body(k, cab(4.15, 2.42, "#ffffff", "livery"))
    cab_parts(k, b, 2.42)
    frame(k, -4.0, 3.4, (-1.95,))
    # the box: ribbed sides, corner posts, a roller shutter
    x0, x1, z0, z1, h = -4.1, 1.75, 1.12, 3.62, 1.25
    k.box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, 2 * h, z1 - z0), "#e9eae6", "paint", 0.03)
    for s in (-1, 1):  # the flanks in small faces, so that the hollow of the frame stays at the frame
        k.skin(lambda p: np.column_stack([p[:, 0] * -s, np.full(len(p), s * (h + 0.004)), p[:, 1]]), np.array(rect(*sorted((-s * x0, -s * x1)), z0, z1)), [], "#e9eae6", "paint", 0.3)
    for y in (-h, h):
        for z in (z0 + 0.05, z1 - 0.04):
            k.box(((x0 + x1) / 2, y, z), (x1 - x0 + 0.02, 0.05, 0.10), "#b7bbbe", "steel", 0.01)
    for x in (x0, x1):
        for y in (-h, h):
            k.box((x, y, (z0 + z1) / 2), (0.07, 0.07, z1 - z0), "#b7bbbe", "steel", 0.02)
    for i in range(17):
        k.box((x0 - 0.025, 0, z0 + 0.14 + i * 0.135), (0.03, 2.25, 0.128), "#c9cccd", "steel", 0.012)
    k.box((x0 - 0.06, 0, z0 + 0.2), (0.04, 0.22, 0.05), "#3a3d40", "steel", 0.01)
    def name():
        for s in (0, 180):
            k.place(lambda: (k.text("GREENMART", 0, -h - 0.012, 2.55, 0.62, "#1c7a3e", "paint", 0.004), k.text("fresh every morning", 0, -h - 0.012, 1.98, 0.22, "#444a48", "paint", 0.004)), ((x0 + x1) / 2, 0, 0), s)
    name()
    k.box((1.15, 0, 3.5), (1.1, 1.9, 0.02), "#d5d7d4", "paint", 0.0)
    both(k, lambda: (k.box((0.6, -0.98, 0.72), (0.95, 0.42, 0.46), "#8f9396", "steel", 0.05), k.box((-1.0 + 0.6, -1.19, 0.72), (0.9, 0.03, 0.30), "#c6c9cb", "steel", 0.01), k.box((-4.05, -1.0, 0.92), (0.06, 0.34, 0.14), "#b01510", "lamp", 0.02)))
    k.box((-4.0, 0, 0.62), (0.08, 2.3, 0.12), "#d9d9d4", "paint", 0.01)
    plate_number(k, (-4.1, 0, 0.92), True)
    return done(k, "lorry_box", lambda: (k.box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, 2 * h, z1 - z0), "#e9eae6", "paint", 0), k.box((-0.2, 0, 0.86), (7.4, 1.5, 0.3), "#26282a", "cast", 0), name()), 0.9)


def ladder(k, x0, x1, y, z, wide=0.46):
    for s in (-1, 1):
        k.box(((x0 + x1) / 2, y + s * wide / 2, z), (x1 - x0, 0.045, 0.09), "#c3c7ca", "steel", 0.008)
        k.box(((x0 + x1) / 2, y + s * wide / 2, z + 0.26), (x1 - x0, 0.03, 0.04), "#c3c7ca", "steel", 0.006)
        for i, x in enumerate(np.arange(x0 + 0.2, x1 - 0.2, 0.42)):
            k.bar((x, y + s * wide / 2, z + 0.03), (x + 0.2 * (1 if i % 2 else -1) + 0.2 * (0 if i % 2 else 2), y + s * wide / 2, z + 0.25), 0.011, "#c3c7ca", "steel", 6)
    for x in np.arange(x0 + 0.15, x1 - 0.1, 0.30):
        k.bar((x, y - wide / 2, z), (x, y + wide / 2, z), 0.018, "#aeb2b5", "steel", 8)


def fire():
    k = Sculpt()
    red = "#b3120f"
    b = body(k, cab(4.2, 2.45, red, long=3.15, high=2.95, windows=[[(0.55, 1.66), (1.32, 1.66), (1.32, 2.52), (0.62, 2.52)], rect(1.72, 2.62, 1.66, 2.52)], bands=[(rect(-1, 4, 1.22, 1.34), "#f2efe6"), (rect(-1, 4, 2.62, 3.2), "#f2efe6")],
        doors=[[(0.44, 1.62), (0.42, 1.25), (0.50, 1.10), (1.42, 1.10), (1.42, 2.60), (0.62, 2.60)], rect(1.60, 2.74, 1.10, 2.60)], gaps=[("front", [(-1.1, 0.99), (1.1, 0.99)], False)], bars=SILVER))
    cab_parts(k, b, 2.45)
    X = b["X"]
    for y in (-0.6, 0.0, 0.6):
        seat(k, X(2.55), y, 1.38, 0.5)
    frame(k, -4.1, 3.4, (-1.75,))
    x0, x1, z0, z1, h = -4.2, 0.98, 0.72, 2.72, 1.225
    k.box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, 2 * h - 0.06, z1 - z0), red, "paint", 0.03)
    def flank():
        for a, c, lo in ((0.12, 0.88, 0.62), (-0.86, 0.02, 0.62), (-2.60, -0.96, 1.34), (-3.52, -2.70, 0.62), (-4.12, -3.62, 0.62)):  # lockers behind shutters
            top = 2.42
            k.box(((a + c) / 2, -h + 0.005, (lo + top) / 2), (c - a, 0.03, top - lo), "#1b1c1e", "plain", 0.0)
            for z in np.arange(lo + 0.05, top - 0.02, 0.075):
                k.box(((a + c) / 2, -h - 0.015, z), (c - a - 0.05, 0.022, 0.068), "#c9cdd0", "steel", 0.010)
            k.box(((a + c) / 2, -h - 0.035, lo + 0.10), (0.34, 0.025, 0.05), "#8b8f93", "steel", 0.01)
            for x in (a, c):
                k.box((x, -h - 0.012, (lo + top) / 2), (0.05, 0.05, top - lo + 0.06), "#d9dcde", "steel", 0.01)
        k.box(((x0 + x1) / 2, -h - 0.006, 2.54), (x1 - x0, 0.02, 0.10), "#f2efe6", "paint", 0.003)
        k.box((-1.75, -h + 0.02, 1.24), (1.62, 0.10, 0.10), red, "paint", 0.02)
        k.box((-3.1, -h - 0.02, 0.58), (2.0, 0.06, 0.05), "#8b8f93", "steel", 0.01)
    both(k, flank)
    for s in (0, 180):
        k.place(lambda: k.text("FIRE & RESCUE", 0, -h - 0.02, 2.545, 0.085, "#8d0f0c", "paint", 0.003), ((x0 + x1) / 2, 0, 0), s)
        y = b["side"](np.array([[X(1.1), 1.1]]))[0][1]
        k.place(lambda: k.text("FIRE", 0, y - 0.004, 1.09, 0.17, "#f2efe6", "paint", 0.004), (X(2.17), 0, 0), s)
    beacon(k, X(0.95), 2.93, 1.9)
    k.box((-1.6, 0, z1 + 0.02), (x1 - x0 - 0.1, 2.2, 0.05), "#8a8e91", "steel", 0.0)
    k.lathe([(z1, 0.55), (z1 + 0.18, 0.55), (z1 + 0.20, 0.42), (z1 + 0.42, 0.40)], (-3.35, 0, 0), "#3a3d40", "cast", "Z", 24)
    ladder(k, -4.45, 3.3, 0.0, 3.16, 0.56)
    ladder(k, -4.1, 2.6, 0.0, 3.30, 0.42)
    for y in (-0.95, 0.95):  # hoses on their reels
        k.tube([(-3.9, y, z1 + 0.13), (0.5, y, z1 + 0.13)], 0.085, "#d8b23c", "cloth", 10)
    k.box((-4.23, 0, 1.55), (0.04, 1.9, 1.5), "#c9cdd0", "steel", 0.02)
    for z in np.arange(0.95, 2.25, 0.09):
        k.box((-4.26, 0, z), (0.02, 1.8, 0.08), "#c9cdd0", "steel", 0.01)
    for s in (-1, 1):
        k.box((-4.23, s * 1.08, 1.0), (0.05, 0.13, 0.42), "#b01510", "lamp", 0.02)
        k.box((-4.2, s * 1.0, 2.66), (0.12, 0.26, 0.12), "#2f6bff", "lamp", 0.03)
    k.box((-4.15, 0, 0.62), (0.25, 2.4, 0.10), "#d9d9d4", "steel", 0.02)
    k.box((4.18, 0, 0.60), (0.16, 2.3, 0.20), "#d9dcde", "chrome", 0.04)
    plate_number(k, (-4.25, 0, 0.80), True)
    def far():
        k.box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, 2 * h, z1 - z0), red, "paint", 0)
        for y in (-h, h):
            for a, c, lo in ((0.12, 0.88, 0.62), (-0.86, 0.02, 0.62), (-2.60, -0.96, 1.34), (-3.52, -2.70, 0.62), (-4.12, -3.62, 0.62)):
                k.box(((a + c) / 2, y, (lo + 2.42) / 2), (c - a, 0.06, 2.42 - lo), "#b9bdc0", "steel", 0)
            k.box(((x0 + x1) / 2, y, 2.54), (x1 - x0, 0.04, 0.10), "#f2efe6", "paint", 0)
        k.box((-4.23, 0, 1.55), (0.06, 1.9, 1.5), "#b9bdc0", "steel", 0)
        beacon(k, X(0.95), 2.93, 1.9)
        for y in (-0.28, 0.28):
            k.box((-0.6, y, 3.25), (7.7, 0.06, 0.3), "#c3c7ca", "steel", 0)
        for x in np.arange(-4.2, 3.2, 0.6):
            k.box((x, 0, 3.2), (0.05, 0.5, 0.05), "#aeb2b5", "steel", 0)
    return done(k, "fire_engine", far, 0.9)


MODELS = {"cab_taxi": taxi, "car_police": police, "van_delivery": van, "van_ambulance": ambulance, "bus_city": bus, "bus_double": double, "lorry_box": lorry, "fire_engine": fire}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
