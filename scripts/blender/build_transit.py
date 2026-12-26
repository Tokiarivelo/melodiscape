"""Build the transit rolling stock headlessly with Blender (bpy 5): a metro cab car, a metro middle car and a gondola cabin.

    ~/.venvs/bpy/bin/python scripts/blender/build_transit.py [--out apps/web/public/models] [--only metro_head]

Second generation (realism first, the triangle count is not a constraint): real metres, real openings (`real_kit.py`).
Read for proportions, parts and colours, never traced (all CC BY 2.0, Open Images; credits in docs/improvements/i51-realistic-objects.md):
the stainless cars of Chicago's elevated line (corrugated lower panels, dark windows in black rubber, busy bogies), a JR commuter
train (black glass mask in a steel rim, end door, two lamp blocks, coupler and snow plough), the Madrid light rail (panes set
back, accordion between the cars), the cabins of Ngong Ping, Gulmarg and Tianmu (aluminium frame, faces leaning in from the
waist, bent hanger, grip with its wheels on the rope).

Metro car: 12.00 m over the couplers, 2.92 wide, 3.80 high; floor 1.36 above the rails, windows 2.04 to 2.82 (the seat of the ride
view, `engine/ride.ts`, looks through them). Cabin: 2.40 m long, 2.06 high, 3.04 with its carriage; the top of the carriage is on the rope.
`livery` faces are white: the app paints them in the colour of the line.
"""

from __future__ import annotations

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import build_models as bm  # noqa: E402
import numpy as np  # noqa: E402
from real_kit import Kit, grown, rrect, smooth_path  # noqa: E402

INOX, INOX_LOW, ROOF, FRAME, BLACK, RUBBER = "#c3c8cc", "#b4babf", "#9aa0a5", "#3a3e43", "#17191c", "#1b1c1f"
WALL, CEIL, FLOOR, SEAT, POLE = "#dcd8cd", "#ece9e1", "#3b424b", "#2f5f93", "#d8dcdf"
GLASS, WARM = "#22303a", "#ffe9c2"
W, FLOOR_Z, TOP_Z = 1.46, 1.36, 3.10
RAIL_Y = 0.80  # half the gauge of the track in `engine/city.ts` DEFAULT_RAIL, at the scale of the car
DOORS = (-4.0, 0.0, 4.0)
DOOR_W = 1.34


def half(z):
    """Half width of the body at height z: upright, then leaning in towards the roof."""
    z = np.asarray(z, float)
    return W - 0.10 * np.clip((z - 2.55) / 0.55, 0, 1) ** 1.8


def flank(ribbed: bool = False, inset: float = 0.0):
    """The right-hand flank (y < 0) as a surface of (x, z). `ribbed`: the corrugation of the stainless panels."""

    def f(p):
        y = half(p[:, 1]) - inset
        if ribbed:
            z = p[:, 1]
            on = (z > 1.17) & (z < 1.93)
            y = y + np.where(on, 0.011 * np.abs(np.sin((z - 1.17) / 0.76 * math.pi * 7)) ** 0.7, 0)
        return np.column_stack([p[:, 0], -y, p[:, 1]])

    return f


RIBS = [1.17 + 0.76 * k / 28 for k in range(29)]


def windows_of(x0: float, x1: float, doors) -> list[tuple[float, float]]:
    """(centre, width) of the side windows: two between the doors, one at a free end."""
    out = []
    edges = [x0, *[e for d in doors for e in (d - DOOR_W / 2, d + DOOR_W / 2)], x1]
    for a, b in zip(edges[::2], edges[1::2]):
        if b - a > 2.0:
            w = (b - a - 0.62) / 2
            out += [((a + b) / 2 - w / 2 - 0.09, w), ((a + b) / 2 + w / 2 + 0.09, w)]
        elif b - a > 0.75:
            out.append(((a + b) / 2, b - a - 0.42))
    return out


def side(k: Kit, x0: float, x1: float, doors) -> None:
    """One flank, outside and inside, with its doors and windows (y < 0; mirrored for the other)."""
    f, fi = flank(True), flank()
    wins = [rrect(c, 2.43, w, 0.78, 0.09) for c, w in windows_of(x0, x1, doors)]
    gates = [rrect(d, 2.17, DOOR_W, 1.70, 0.07) for d in doors]
    lines = [((x0, z), (x1, z)) for z in (*RIBS, 2.55, 2.7, 2.85, 2.98)]
    box = [(x0, 1.04), (x1, 1.04), (x1, TOP_Z), (x0, TOP_Z)]
    k.skin(f, box, wins + gates, INOX, "steel", 0.5, lines, depth=0.075, reveal=(INOX_LOW, "steel"))
    for w in wins:
        k.window(fi, w, 0.05, 0.022, GLASS)
        k.sleeve(fi, grown(w, -0.02), -0.03, -0.10, WALL, "plain")
    # inside: cream panels, the same holes
    k.skin(fi, [(x0 + 0.02, FLOOR_Z), (x1 - 0.02, FLOOR_Z), (x1 - 0.02, 3.06), (x0 + 0.02, 3.06)], [grown(w, -0.02) for w in wins] + gates, WALL, "plain", 0.5, [((x0, z), (x1, z)) for z in (2.55, 2.75, 2.9)], inward=True, push=-0.10)
    # the band of the line over the windows and the waist rail
    marks = sorted([x0 + 0.03, x1 - 0.03, *[e for d in doors for e in (d - DOOR_W / 2 - 0.03, d + DOOR_W / 2 + 0.03)]])
    for a, b in zip(marks[::2], marks[1::2]):
        k.pane(fi, [(a, 1.95), (b, 1.95), (b, 2.005), (a, 2.005)], 0.006, "#ffffff", "livery", 0.5)
        k.pane(fi, [(a, 2.885), (b, 2.885), (b, 2.995), (a, 2.995)], 0.006, "#ffffff", "livery", 0.5)
    for u in np.arange(x0 + 0.06, x1, 0.115):  # rivets of the sill
        if all(abs(u - d) > DOOR_W / 2 for d in doors):
            k.dome((u, -W - 0.001, 1.105), (0.011, 0.011, 0.006), INOX_LOW, "steel", 6, 3, normal=(0, -1, 0))
    for d in doors:
        door(k, d)
    k.box(((x0 + x1) / 2, -W + 0.02, 1.02), (x1 - x0, 0.10, 0.09), FRAME, "cast", 0.012)
    k.tube([(x0 + 0.02, -1.372, 3.115), (x1 - 0.02, -1.372, 3.115)], 0.024, INOX_LOW, "steel", 8)  # the rain gutter
    for d in (x0 + 0.05, x1 - 0.05):
        k.tube([(d, -1.385, 3.10), (d, -W - 0.012, 2.55), (d, -W - 0.012, 1.08)], 0.013, INOX_LOW, "steel", 6)  # its down pipe


def door(k: Kit, x: float) -> None:
    """A pair of sliding leaves, 5 cm behind the flank, with their panes, rubber edges, tread plate and lamp."""
    f = flank()
    for s in (-1, 1):
        c = x + s * DOOR_W / 4
        leaf = rrect(c, 2.17, DOOR_W / 2 - 0.012, 1.68, 0.03, 3)
        pane = rrect(c, 2.41, DOOR_W / 2 - 0.19, 0.82, 0.08)
        k.skin(f, leaf, [pane], INOX, "steel", 0.4, depth=0.03, push=-0.05)
        k.skin(f, leaf, [pane], WALL, "plain", 0.4, inward=True, push=-0.082)
        inner = flank(inset=0.05)
        k.window(inner, pane, 0.045, 0.014, GLASS)
        k.box((x + s * 0.017, -W + 0.045, 2.17), (0.03, 0.05, 1.66), RUBBER, "rubber", 0.012)
        k.box((c, -W + 0.044, 1.70), (0.30, 0.012, 0.05), INOX_LOW, "steel", 0.005)
    k.box((x, -W + 0.02, 1.325), (DOOR_W + 0.08, 0.16, 0.03), "#8d9296", "cast", 0.006)
    for i in range(7):
        k.box((x, -W - 0.045 + i * 0.018, 1.343), (DOOR_W + 0.02, 0.006, 0.006), "#a9adb0", "steel", 0.002)
    k.box((x, -W + 0.005, 3.045), (0.20, 0.045, 0.045), FRAME, "rubber", 0.01)
    k.dome((x, -W - 0.014, 3.045), (0.05, 0.016, 0.02), "#ff9a2e", "lamp", 12, 5, normal=(0, -1, 0))


def roof(k: Kit, x0: float, x1: float) -> None:
    def f(p):
        a = p[:, 1] * math.pi
        return np.column_stack([p[:, 0], -1.36 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.75, 3.10 + 0.40 * np.abs(np.sin(a)) ** 0.8])

    k.skin(f, [(x0, 0), (x1, 0), (x1, 1), (x0, 1)], [], ROOF, "cast", 0.0, [((x0, t), (x1, t)) for t in np.linspace(0.04, 0.96, 24)])
    for t in (0.30, 0.38, 0.62, 0.70):  # stiffening ribs, along the car
        p = f(np.array([(x0, t), (x1, t)]))
        k.tube(p, 0.013, ROOF, "cast", 6)
    L = x1 - x0
    for c in ((x0 + x1) / 2 - L * 0.26, (x0 + x1) / 2 + L * 0.26):  # two air conditioners
        k.box((c, 0, 3.58), (2.05, 1.50, 0.30), "#a7acb0", "cast", 0.05)
        k.box((c, 0, 3.44), (2.2, 1.62, 0.06), "#74797e", "cast", 0.02)
        for dx in (-0.5, 0.5):
            k.lathe([(0, 0.36), (0.045, 0.36), (0.045, 0.31), (0.012, 0.30), (0.012, 0.0)], (c + dx, 0, 3.73), "#3d4145", "cast", "Z", 28)
            for a in range(8):
                t = a * math.pi / 8
                k.bar((c + dx - 0.31 * math.cos(t), -0.31 * math.sin(t), 3.768), (c + dx + 0.31 * math.cos(t), 0.31 * math.sin(t), 3.768), 0.006, "#8d9296", "steel", 5)
            for r in (0.12, 0.22):
                a = np.linspace(0, math.tau, 25)
                k.tube(np.column_stack([c + dx + r * np.cos(a), r * np.sin(a), np.full(25, 3.768)]), 0.006, "#8d9296", "steel", 5, False)
        for s in (-1, 1):
            for i in range(9):
                k.box((c - 0.8 + i * 0.2, s * 0.752, 3.57), (0.15, 0.012, 0.16), "#5b6065", "cast", 0.004)
    k.tube([(x0 + 0.3, 0.98, 3.42), (x1 - 0.3, 0.98, 3.42)], 0.028, "#5b6065", "rubber", 8)


def wheelset(k: Kit, x: float) -> None:
    for s in (-1, 1):
        # tread, flange, dished web and hub of a real railway wheel
        pr = [(-0.075, 0.30), (-0.075, 0.345), (-0.06, 0.36), (0.035, 0.365), (0.05, 0.395), (0.068, 0.395), (0.072, 0.32), (0.05, 0.29), (0.028, 0.15), (0.075, 0.12), (0.075, 0.0)]
        k.lathe([(-h * s, r) for h, r in pr], (x, s * RAIL_Y, 0.36), "#767a7e", "steel", "Y", 40)
        k.lathe([(-h * s, r) for h, r in ((-0.075, 0.345), (-0.062, 0.30), (-0.03, 0.28), (-0.02, 0.15), (-0.09, 0.12), (-0.09, 0.0))][::-1], (x, s * RAIL_Y, 0.36), "#4d4540", "cast", "Y", 40)
        k.lathe([(-0.02, 0.0), (-0.02, 0.27), (0.02, 0.27), (0.02, 0.0)], (x, s * 0.50, 0.36), "#8a8d90", "steel", "Y", 32)  # brake disc
    k.bar((x, -1.05, 0.36), (x, 1.05, 0.36), 0.07, "#5b5753", "cast", 14)


def bogie(k: Kit, x: float) -> None:
    """Two wheelsets in a cast frame, axle boxes on coil springs, air springs, dampers, motor and current shoe."""
    base = 0.98
    for dx in (-base, base):
        wheelset(k, x + dx)

    def flank_frame() -> None:
        y = -1.08
        T = np.array([[1, 0, 0, x], [0, 0, -1, y], [0, 1, 0, 0], [0, 0, 0, 1]], float)
        low = [(-1.42, 0.60), (-1.30, 0.50), (-0.72, 0.52), (-0.50, 0.36), (0.50, 0.36), (0.72, 0.52), (1.30, 0.50), (1.42, 0.60)]
        high = [(1.42, 0.74), (0.72, 0.76), (0.48, 0.66), (-0.48, 0.66), (-0.72, 0.76), (-1.42, 0.74)]
        k.plate(low + high, 0.13, FRAME, "cast", T, bevel=0.02)
        for dx in (-base, base):
            k.box((x + dx, y, 0.36), (0.30, 0.17, 0.27), "#4a4e52", "cast", 0.03)
            k.lathe([(0.0, 0.115), (-0.05, 0.115), (-0.065, 0.10), (-0.065, 0.0)], (x + dx, y - 0.085, 0.36), "#6d7276", "cast", "Y", 20)
            for a in range(6):
                t = a * math.tau / 6
                k.dome((x + dx + 0.082 * math.cos(t), y - 0.15, 0.36 + 0.082 * math.sin(t)), (0.012, 0.012, 0.009), "#9a9ea2", "steel", 6, 3, normal=(0, -1, 0))
            for e in (-0.21, 0.21):  # coil springs beside the axle box
                a = np.linspace(0, math.tau * 4.5, 60)
                k.tube(np.column_stack([x + dx + e + 0.055 * np.cos(a), y + 0.055 * np.sin(a), 0.335 + 0.2 * a / a[-1]]), 0.013, "#c8a63a", "paint", 6)
                k.box((x + dx + e, y, 0.325), (0.16, 0.15, 0.03), "#4a4e52", "cast", 0.01)
        k.lathe([(0, 0.0), (0, 0.25), (0.05, 0.28), (0.10, 0.28), (0.13, 0.24), (0.19, 0.28), (0.24, 0.24), (0.26, 0.0)], (x, y + 0.10, 0.70), RUBBER, "rubber", "Z", 26)  # air spring
        k.bar((x - 0.34, y - 0.11, 0.62), (x - 0.34, y - 0.11, 0.96), 0.035, "#2d3a55", "paint", 12)  # damper
        k.bar((x - 0.34, y - 0.11, 0.48), (x - 0.34, y - 0.11, 0.64), 0.022, "#b9bdc0", "chrome", 10)
        k.bar((x + 0.15, y - 0.09, 0.86), (x + 0.95, y - 0.09, 0.70), 0.03, "#2d3a55", "paint", 12)  # yaw damper
        k.box((x, y - 0.21, 0.30), (0.95, 0.07, 0.10), "#6b4f35", "wood", 0.012)  # shoe beam
        k.box((x, y - 0.30, 0.255), (0.26, 0.15, 0.025), "#9a6a3c", "steel", 0.008)
        k.tube(smooth_path([(x + 0.1, y - 0.2, 0.36), (x + 0.3, y - 0.13, 0.5), (x + 0.5, y + 0.1, 0.8), (x + 0.6, y + 0.3, 1.0)]), 0.018, BLACK, "rubber", 7)

    for flip in (False, True):
        k.place(flank_frame, flip_y=flip)
    k.box((x, 0, 0.60), (0.55, 2.05, 0.17), FRAME, "cast", 0.03)
    for dx in (-0.5, 0.5):
        k.lathe([(-0.33, 0.0), (-0.33, 0.17), (-0.27, 0.21), (0.27, 0.21), (0.33, 0.17), (0.33, 0.0)], (x + dx, 0.0, 0.42), "#54585d", "cast", "Y", 20)
        for i in range(7):
            k.lathe([(-0.006, 0.0), (-0.006, 0.228), (0.006, 0.228), (0.006, 0.0)], (x + dx, -0.18 + i * 0.06, 0.42), "#4a4e52", "cast", "Y", 20)


def underframe(k: Kit, x0: float, x1: float) -> None:
    k.box(((x0 + x1) / 2, 0, 1.09), (x1 - x0, 2.70, 0.12), "#2c2f33", "cast", 0.01)

    def row(boxes) -> None:
        for c, w, h, col, kind in boxes:
            if kind == "tank":
                k.lathe([(-w / 2, 0.0), (-w / 2 + 0.03, 0.12), (-w / 2 + 0.09, 0.175), (w / 2 - 0.09, 0.175), (w / 2 - 0.03, 0.12), (w / 2, 0.0)], (c, -1.08, 0.80), col, "paint", "X", 22)
                for e in (-w * 0.28, w * 0.28):
                    a = np.linspace(0, math.tau, 21)
                    k.tube(np.column_stack([np.full(21, c + e), -1.08 + 0.18 * np.cos(a), 0.80 + 0.18 * np.sin(a)]), 0.012, INOX_LOW, "steel", 5, False)
                    k.bar((c + e, -1.08, 0.96), (c + e, -1.08, 1.05), 0.02, FRAME, "cast", 6)
                continue
            k.box((c, -0.98, 1.03 - h / 2), (w, 0.62, h), col, "cast", 0.022)
            k.box((c, -1.293, 1.03 - h / 2), (w - 0.10, 0.012, h - 0.09), col, "cast", 0.006)
            if kind == "vent":
                for i in range(int((h - 0.16) / 0.045)):
                    k.box((c, -1.302, 1.03 - h + 0.10 + i * 0.045), (w - 0.18, 0.02, 0.022), "#6a6f74", "cast", 0.005, turn=("X", 28))
            else:
                for e in (-1, 1):
                    k.box((c + e * (w / 2 - 0.12), -1.303, 1.03 - h * 0.35), (0.05, 0.02, 0.09), "#8a8f94", "steel", 0.006)

    left = [(-2.1, 0.85, 0.50, "#474b50", "vent"), (-1.05, 1.05, 0.42, "#54595e", "door"), (0.1, 1.05, 0.0, "#3d4247", "tank"), (1.25, 1.0, 0.52, "#474b50", "vent"), (2.15, 0.62, 0.36, "#5b6065", "door")]
    right = [(-2.0, 1.1, 0.46, "#54595e", "door"), (-0.75, 1.15, 0.52, "#474b50", "vent"), (0.55, 1.25, 0.40, "#5b6065", "door"), (1.85, 1.1, 0.0, "#3d4247", "tank")]
    k.place(lambda: row(left))
    k.place(lambda: row(right), flip_y=True)
    for y, z in ((-0.55, 0.99), (-0.48, 0.985), (0.52, 0.99)):
        k.tube([(x0 + 0.3, y, z), (x1 - 0.3, y, z)], 0.02, "#7d8287", "steel", 7)


def loop3(x: float, w: float, z0: float, z1: float, r: float = 0.18) -> np.ndarray:
    q = rrect(0, (z0 + z1) / 2, w, z1 - z0, r, 4)
    return np.column_stack([np.full(len(q), x), q])


def bellows(k: Kit, x0: float, x1: float) -> None:
    """The accordion between two cars, folds and all, and the steel frame it is bolted on."""
    rings = [loop3(x0 + (x1 - x0) * i / 12, 1.62 - (0.13 if i % 2 else 0), 1.30 + (0.05 if i % 2 else 0), 3.14 - (0.06 if i % 2 else 0)) for i in range(13)]
    n = len(rings[0])
    f = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(12) for i in range(n)]
    s = 1 if x1 > x0 else -1
    for d in (1, -1):
        k.add(np.vstack(rings) * (1, 1 if d > 0 else 0.97, 1), f if s * d > 0 else [q[::-1] for q in f], "#2a2c30", "rubber")


def end_wall(k: Kit, x: float, s: int) -> None:
    """The end of a car: ribbed steel with the gangway opening."""
    sec = section()
    T = np.array([[0, 0, 1, x - s * 0.02], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    k.plate(sec, 0.04, INOX_LOW, "steel", T, holes=[rrect(0, 2.24, 1.02, 1.76, 0.14)])
    for y in (-1.15, -0.95, 0.95, 1.15):
        k.box((x + s * 0.012, y, 2.1), (0.03, 0.05, 1.7), INOX_LOW, "steel", 0.012)
    bellows(k, x, x + s * 0.28)
    k.box((x + s * 0.12, 0, 0.92), (0.30, 0.34, 0.22), "#33363a", "cast", 0.03)
    k.bar((x - s * 0.1, 0, 0.92), (x + s * 0.28, 0, 0.92), 0.10, "#5b6065", "steel", 14)
    for y in (-0.5, 0.5):
        k.tube(smooth_path([(x, y, 1.02), (x + s * 0.12, y * 0.95, 0.80), (x + s * 0.28, y * 0.9, 0.74)]), 0.024, BLACK, "rubber", 8)


def section() -> np.ndarray:
    """The outline of the body seen from the front, counter-clockwise in (y, z)."""
    z = np.array([1.04, 1.6, 2.2, 2.55, 2.7, 2.85, 2.98, 3.10])
    a = np.linspace(0, math.pi, 21)[1:-1]
    top = np.column_stack([1.36 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.75, 3.10 + 0.40 * np.sin(a) ** 0.8])
    right = np.column_stack([half(z), z])
    return np.vstack([right, top, (right * (-1, 1))[::-1]])


def saloon(k: Kit, x0: float, x1: float, doors) -> None:
    """The inside: floor, lit ceiling, benches of moulded seats, poles, straps and draught screens."""
    c, L = (x0 + x1) / 2, x1 - x0
    k.box((c, 0, FLOOR_Z - 0.03), (L, 2.72, 0.06), FLOOR, "rubber", 0.004)
    k.box((c, 0, 3.12), (L, 2.58, 0.04), CEIL, "plain", 0.004)
    for y in (-0.55, 0.55):
        k.box((c, y, 3.085), (L - 0.2, 0.20, 0.03), "#c9c6bd", "plain", 0.008)
        k.box((c, y, 3.072), (L - 0.24, 0.13, 0.02), WARM, "lamp", 0.006)
    for i in range(int(L / 1.2)):
        k.box((x0 + 0.7 + i * 1.2, 0, 3.095), (0.8, 0.34, 0.012), "#8f9499", "steel", 0.004)
    edges = [x0 + 0.05, *[e for d in doors for e in (d - DOOR_W / 2, d + DOOR_W / 2)], x1 - 0.05]
    spans = [(a, b) for a, b in zip(edges[::2], edges[1::2]) if b - a > 0.75]

    def half_side() -> None:
        for a, b in spans:
            a, b = a + 0.12, b - 0.12
            n = max(1, round((b - a) / 0.47))
            p = (b - a) / n
            k.box(((a + b) / 2, -1.13, 1.57), (b - a, 0.36, 0.30), "#8a8f94", "steel", 0.02)
            for i in range(n):
                u = a + p * (i + 0.5)

                def shell(q, u=u):  # a seat pan rolling up into its back, dished in the middle
                    t = q[:, 1]
                    dish = 0.022 * np.cos(np.clip(q[:, 0] / (p / 2), -1, 1) * math.pi / 2)
                    back = np.clip((t - 0.45) / 0.55, 0, 1)
                    y = -0.90 - 0.36 * np.clip(t / 0.5, 0, 1) - 0.045 * back
                    z = 1.80 - 0.02 * np.sin(np.clip(t / 0.5, 0, 1) * math.pi) - dish * (1 - back) + 0.40 * back**1.15
                    return np.column_stack([u + q[:, 0], y - dish * back, z])

                k.skin(shell, rrect(0, 0.5, p - 0.03, 1.0, 0.06, 3), [], SEAT, "plain", 0.09, inward=True)
            for e in (a - 0.03, b + 0.03):  # a glass screen by the door, in its steel hoop
                q = smooth_path([(e, -1.33, 1.38), (e, -0.80, 1.40), (e, -0.74, 1.9), (e, -0.74, 2.6), (e, -0.78, 3.08)], 5)
                k.tube(q, 0.017, POLE, "chrome", 8)
            k.tube([(a, -0.80, 2.86), (b, -0.80, 2.86)], 0.016, POLE, "chrome", 8)
            for i in range(int((b - a) / 0.34)):  # straps
                u = a + 0.2 + i * 0.34
                k.box((u, -0.80, 2.76), (0.026, 0.008, 0.19), "#4b4f55", "cloth", 0.003)
                t = np.linspace(0, math.tau, 15)
                k.tube(np.column_stack([u + 0.045 * np.cos(t), np.full(15, -0.80), 2.63 + 0.045 * np.sin(t)]), 0.008, "#e8e6df", "plain", 6, False)

    for flip in (False, True):
        k.place(half_side, flip_y=flip)
    for d in doors:
        k.bar((d, 0, FLOOR_Z), (d, 0, 3.1), 0.019, POLE, "chrome", 10)
        k.lathe([(0, 0.05), (0.02, 0.05), (0.03, 0.02)], (d, 0, FLOOR_Z), POLE, "chrome", "Z", 14)


def shell(k: Kit, x0: float, x1: float, doors) -> None:
    for flip in (False, True):
        k.place(lambda: side(k, x0, x1, doors), flip_y=flip)
    roof(k, x0, x1)
    underframe(k, x0, x1)


def metro_car():
    """Middle car: three pairs of doors, accordions at both ends."""
    k = Kit()
    shell(k, -5.72, 5.72, DOORS)
    saloon(k, -5.70, 5.70, DOORS)
    for s in (-1, 1):
        end_wall(k, 5.72 * s, s)
        bogie(k, 3.95 * s)
    return k.finish("metro_car")


def nose_x(y, z):
    """The front of the cab: hardly curved in plan, leaning back above the desk."""
    return 5.78 - 0.13 * np.abs(np.asarray(y) / W) ** 2.4 - 0.17 * np.clip((np.asarray(z) - 1.95) / 1.3, 0, 1) ** 1.3


def cut(loop: np.ndarray, z: float, above: bool) -> np.ndarray:
    """The part of a closed (y, z) outline above or below a height."""
    out = []
    for a, b in zip(loop, np.roll(loop, -1, 0)):
        if (a[1] >= z) == above:
            out.append(a)
        if (a[1] - z) * (b[1] - z) < 0:
            out.append(a + (b - a) * (z - a[1]) / (b[1] - a[1]))
    return np.array(out)


def cab_front(k: Kit, x: float) -> None:
    f = lambda p: np.column_stack([nose_x(p[:, 0], p[:, 1]), p[:, 0], p[:, 1]])
    sec, mid = section(), np.array([0, 2.2])
    face = mid + (sec - mid) * (0.925, 0.935)
    rings = []
    for q in np.linspace(0, 1, 9):  # the rounded steel rim from the flank to the face
        a = q * math.pi / 2
        s = mid + (sec - mid) * (1 - np.array([0.075, 0.065]) * (1 - math.cos(a)))
        end = nose_x(s[:, 0], s[:, 1])
        rings.append(np.column_stack([x + (end - x) * math.sin(a) ** 0.9 if q else np.full(len(s), x), s]))
    n = len(sec)
    k.add(np.vstack(rings), [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(8) for i in range(n)], INOX, "steel")
    split = 1.74
    mask, chin = cut(face, split, True), cut(face, split, False)
    screens = [rrect(s * 0.80, 2.47, 0.84, 0.94, 0.09) for s in (-1, 1)]
    dw, sign = rrect(0, 2.42, 0.46, 0.92, 0.07), rrect(0, 3.13, 0.62, 0.20, 0.03)
    k.skin(f, mask, [*screens, dw, sign], BLACK, "paint", 0.3, depth=0.05, reveal=(RUBBER, "rubber"))
    lamps = [rrect(s * 0.93, 1.50, 0.62, 0.22, 0.07) for s in (-1, 1)]
    k.skin(f, chin, lamps, INOX, "steel", 0.3, depth=0.07, reveal=(BLACK, "plain"))
    k.pane(f, [(-1.33, split - 0.035), (1.33, split - 0.035), (1.33, split + 0.02), (-1.33, split + 0.02)], 0.007, "#ffffff", "livery", 0.3)
    for w in screens:
        k.window(f, w, 0.055, 0.02, GLASS)
    # the end door: a raised leaf with its own pane, hinges, handle and step
    leaf = rrect(0, 2.17, 0.74, 1.74, 0.06)
    k.skin(f, leaf, [grown(dw, 0.0)], "#202327", "paint", 0.3, push=0.022)
    k.sleeve(f, leaf, 0.022, 0.0, "#202327", "paint", out=True)
    g = lambda p: f(p) + Kit.normal_of(f, p) * 0.022
    k.window(g, dw, 0.05, 0.03, GLASS)
    for z in (1.55, 2.17, 2.82):
        k.bar((nose_x(0.39, z) + 0.022, 0.385, z - 0.06), (nose_x(0.39, z) + 0.022, 0.385, z + 0.06), 0.017, INOX_LOW, "steel", 8)
    k.tube(smooth_path([(nose_x(0.28, 1.72) + 0.02, -0.29, 1.62), (nose_x(0.28, 1.75) + 0.075, -0.29, 1.68), (nose_x(0.28, 1.95) + 0.075, -0.29, 1.94), (nose_x(0.28, 2) + 0.02, -0.29, 2.0)], 4), 0.011, POLE, "chrome", 8)
    k.pane(f, sign, -0.03, "#ffb43a", "screen", 0.2)
    k.window(f, sign, 0.03, 0.012, "#0f1113")
    for s in (-1, 1):
        for y, r, col in ((0.75, 0.078, "#fff4da"), (0.93, 0.078, "#fff4da"), (1.115, 0.056, "#ff2a1c")):
            px = float(nose_x(y, 1.5))
            k.lathe([(-0.075, 0.0), (-0.07, r * 0.8), (-0.012, r * 1.08), (0.006, r * 1.08), (0.006, r * 0.94)], (px - 0.012, s * y, 1.50), "#d5d8da", "chrome", "X", 20)
            k.dome((px - 0.024, s * y, 1.50), (r * 0.94, r * 0.94, 0.026), col, "lamp", 18, 6, normal=(1, 0, 0))
        px = lambda y, z: float(nose_x(y, z)) + 0.03  # the wiper: pivot, arm and blade
        k.dome((px(0.8, 1.93) - 0.03, s * 0.80, 1.90), (0.035, 0.035, 0.03), "#2c2f33", "cast", 10, 4, normal=(1, 0, 0))
        k.bar((px(0.8, 1.93), s * 0.80, 1.90), (px(0.55, 2.4), s * 0.60, 2.36), 0.011, "#2c2f33", "cast", 6)
        k.bar((px(0.62, 2.1) - 0.005, s * 0.66, 2.06), (px(0.5, 2.7) - 0.005, s * 0.53, 2.72), 0.010, RUBBER, "rubber", 6)
        k.tube(smooth_path([(nose_x(1.3, 1.9) - 0.02, s * 1.31, 1.85), (nose_x(1.3, 1.9) + 0.06, s * 1.33, 1.9), (nose_x(1.3, 2.5) + 0.06, s * 1.33, 2.5), (nose_x(1.3, 2.6) - 0.02, s * 1.31, 2.56)], 4), 0.012, POLE, "chrome", 8)
        T = np.array([[0, 0, 1, 5.60], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
        k.plate([(s * 0.42, 1.0), (s * 1.30, 1.0), (s * 1.22, 0.36), (s * 0.95, 0.24), (s * 0.42, 0.30)][:: s], 0.05, "#44494e", "cast", T, bevel=0.012)  # the plough
    for i in range(3):  # anti-climber
        k.box((5.70, 0, 1.13 + i * 0.055), (0.15, 1.5, 0.022), "#7d8287", "steel", 0.006)
    k.box((5.66, 0, 0.88), (0.24, 0.42, 0.34), "#33373b", "cast", 0.03)  # coupler: box, face with cone and cup, pipes
    k.bar((5.4, 0, 0.88), (5.88, 0, 0.88), 0.085, "#6b7075", "steel", 14)
    k.box((5.90, 0, 0.88), (0.09, 0.34, 0.30), "#8a8f94", "steel", 0.025)
    k.lathe([(0, 0.06), (0.05, 0.03), (0.055, 0.0)], (5.945, 0.08, 0.90), "#a5aaae", "steel", "X", 14)
    k.lathe([(0, 0.065), (0.02, 0.06), (0.012, 0.045), (-0.04, 0.02)], (5.945, -0.08, 0.90), "#565b60", "steel", "X", 14)
    k.box((5.90, 0, 0.67), (0.10, 0.30, 0.09), "#5b6065", "cast", 0.015)
    for y in (-0.33, 0.33, 0.45):
        k.tube(smooth_path([(5.62, y, 1.02), (5.80, y, 0.90), (5.80, y * 0.98, 0.70), (5.62, y * 0.9, 0.62)], 6), 0.022, BLACK, "rubber", 8)


def cab_inside(k: Kit, x: float) -> None:
    """What the driver has: desk with its dials, levers, seat, wall with a glazed door behind."""
    k.box((5.32, 0, 1.62), (0.50, 2.45, 0.52), "#33383e", "plain", 0.03)
    k.box((5.22, 0.55, 1.93), (0.46, 1.10, 0.05), "#24282d", "rubber", 0.02, turn=("Y", 14))
    for y in (0.25, 0.55, 0.85):
        k.box((5.33, y, 2.02), (0.03, 0.24, 0.15), "#15181b", "plain", 0.012, turn=("Y", -28))
        k.box((5.317, y, 2.02), (0.012, 0.20, 0.115), ("#3fae6a", "#e8a33a", "#4a90d9")[int((y - 0.2) / 0.3)], "screen", 0.004, turn=("Y", -28))
    for i in range(9):
        k.dome((5.12 + 0.05 * (i % 3), 0.20 + 0.09 * i, 1.965 - 0.012 * (i % 3)), (0.013, 0.013, 0.012), ("#d9362b", "#e6e6e6", "#f2c200")[i % 3], "plain", 8, 3)
    for y in (0.40, 0.74):
        k.bar((5.18, y, 1.95), (5.13, y, 2.07), 0.010, POLE, "chrome", 7)
        k.dome((5.13, y, 2.06), (0.028, 0.028, 0.034), "#17191c", "rubber", 10, 5)
    k.box((4.86, 0.55, 1.80), (0.44, 0.46, 0.10), "#2b3340", "cloth", 0.04)
    k.box((4.64, 0.55, 2.13), (0.10, 0.44, 0.60), "#2b3340", "cloth", 0.045, turn=("Y", -8))
    k.box((4.62, 0.55, 2.50), (0.08, 0.28, 0.16), "#2b3340", "cloth", 0.035)
    k.bar((4.86, 0.55, FLOOR_Z), (4.86, 0.55, 1.78), 0.045, "#6b7075", "steel", 12)
    T = np.array([[0, 0, 1, x], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    k.plate([(-1.33, FLOOR_Z), (1.33, FLOOR_Z), (1.33, 2.6), (1.27, 3.08), (-1.27, 3.08), (-1.33, 2.6)], 0.05, WALL, "plain", T, holes=[rrect(0.80, 2.45, 0.74, 0.80, 0.07), rrect(-0.32, 2.19, 0.92, 1.62, 0.05)])
    k.box((5.05, 0, FLOOR_Z - 0.03), (1.3, 2.62, 0.06), "#2c3138", "rubber", 0.004)
    k.box((4.82, 0, 3.10), (0.98, 2.3, 0.04), CEIL, "plain", 0.004)


def metro_head():
    """Cab car: two pairs of doors in the saloon and the driver's door window, the cab at +X."""
    k = Kit()
    doors = DOORS[:2] + (3.35,)
    shell(k, -5.72, 5.20, doors)
    saloon(k, -5.70, 4.30, doors)
    end_wall(k, -5.72, -1)
    bogie(k, -3.95)
    bogie(k, 3.70)
    cab_front(k, 5.20)
    cab_inside(k, 4.32)
    return k.finish("metro_head")


# ---- the gondola -----------------------------------------------------------------------------------------------------

CAB_L, CAB_W = 1.20, 0.98  # half length and half width at the waist


def cabin_scale(z):
    """The faces lean in from the waist (0.86 m), more towards the roof than the floor."""
    z = np.asarray(z, float)
    return np.where(z > 0.86, 1 - 0.20 * ((z - 0.86) / 1.16) ** 1.35, 1 - 0.13 * ((0.86 - z) / 0.80) ** 1.6)


def cable_cabin():
    """A gondola for ten: aluminium frame, big leaning panes, coloured lower panels, twin sliding doors, bent hanger, grip on the rope."""
    k = Kit()
    alu, dark = "#c9cdd0", "#2b2e32"

    def wall(half_run: float, dist: float):
        def f(p):
            s = cabin_scale(p[:, 1])
            bow = 0.045 * (1 - (p[:, 0] / half_run) ** 2)  # blown panes: a little fuller in the middle
            return np.column_stack([p[:, 0] * s, -(dist * s + bow), p[:, 1]])

        return f

    def face(run: float, dist: float, doors: bool) -> None:
        f, r = wall(run, dist), run - 0.10
        lo, hi = (0.12, 0.74), (0.86, 1.86)
        cols = [(-r, -0.03), (0.03, r)] if doors else [(-r, r)]
        upper = [rrect((a + b) / 2, sum(hi) / 2, b - a - 0.05, hi[1] - hi[0], 0.07) for a, b in cols]
        lower = [rrect((a + b) / 2, sum(lo) / 2, b - a - 0.05, lo[1] - lo[0], 0.05) for a, b in cols]
        out = [(-run, 0.06), (run, 0.06), (run, 2.02), (-run, 2.02)]
        lines = [((-run, z), (run, z)) for z in (0.25, 0.45, 0.65, 0.80, 0.92, 1.1, 1.3, 1.5, 1.7, 1.9)]
        k.skin(f, out, upper + lower, alu, "steel", 0.25, lines, depth=0.05)
        k.skin(f, out, upper + lower, "#8f959a", "plain", 0.25, lines, inward=True, push=-0.05)
        for u in upper:
            k.window(f, u, 0.045, 0.012, "#25333c")
        for q in lower:
            k.pane(f, grown(q, 0.004), -0.012, "#ffffff", "livery", 0.2)
            k.pane(f, grown(q, 0.004), -0.045, "#aeb3b7", "plain", 0.3, both=True)
            c, w = q[:, 0].mean(), np.ptp(q[:, 0])
            for i in range(4):
                e = np.column_stack([np.linspace(c - w * 0.36, c + w * 0.36, 7), np.full(7, 0.26 + i * 0.045)])
                k.tube(f(e) + Kit.normal_of(f, e) * -0.010, 0.008, "#f4f4f4", "livery", 6)
        if doors:  # rail, rollers, handles and the rubber where the leaves meet
            for z in (0.10, 1.95):
                e = np.column_stack([np.linspace(-r, r, 9), np.full(9, z)])
                k.tube(f(e) + Kit.normal_of(f, e) * 0.028, 0.020, "#8a8f94", "steel", 8)
            e = np.column_stack([np.zeros(12), np.linspace(0.10, 1.93, 12)])
            k.tube(f(e) + Kit.normal_of(f, e) * 0.004, 0.018, RUBBER, "rubber", 8)
            for s in (-1, 1):
                e = np.column_stack([np.full(6, s * 0.075), np.linspace(0.95, 1.30, 6)])
                k.tube(f(e) + Kit.normal_of(f, e) * 0.030, 0.012, "#2b2e32", "rubber", 8)
                for a in (-r * 0.8, -r * 0.25, r * 0.25, r * 0.8):
                    p = f(np.array([(a, 1.95)]))[0]
                    k.lathe([(-0.02, 0.0), (-0.02, 0.034), (0.02, 0.034), (0.02, 0.0)], (p[0], p[1] - 0.045, 1.95), dark, "rubber", "Y", 14)

    k.place(lambda: face(CAB_L, CAB_W, True))
    k.place(lambda: face(CAB_L, CAB_W, False), turn=180)
    k.place(lambda: face(CAB_W, CAB_L, False), turn=90)
    k.place(lambda: face(CAB_W, CAB_L, False), turn=-90)
    for sx in (-1, 1):  # the corner posts, with their bumpers
        for sy in (-1, 1):
            z = np.linspace(0.05, 2.03, 15)
            s = cabin_scale(z)
            k.tube(np.column_stack([sx * CAB_L * s, sy * CAB_W * s, z]), 0.048, alu, "steel", 12)
            s = float(cabin_scale(0.86))
            k.box((sx * (CAB_L * s + 0.02), sy * (CAB_W * s + 0.02), 0.80), (0.11, 0.11, 0.16), RUBBER, "rubber", 0.035)
    s0, s1 = float(cabin_scale(0.05)), float(cabin_scale(2.02))
    k.box((0, 0, 0.06), (CAB_L * s0 * 2, CAB_W * s0 * 2, 0.07), dark, "cast", 0.025)
    k.box((0, 0, 0.105), (CAB_L * s0 * 2 - 0.1, CAB_W * s0 * 2 - 0.1, 0.02), "#5b6066", "rubber", 0.004)
    for x in (-0.7, 0.0, 0.7):
        k.box((x, 0, 0.012), (0.07, CAB_W * 1.5, 0.05), "#6b7075", "cast", 0.012)
    for y in (-0.45, 0.45):
        k.box((0, y, 0.014), (CAB_L * 1.5, 0.06, 0.045), "#6b7075", "cast", 0.012)

    def cap(p):  # the roof: a shallow dome with a rolled edge
        x, y = p[:, 0], p[:, 1]
        e = np.maximum(np.abs(x) / (CAB_L * s1 + 0.05), np.abs(y) / (CAB_W * s1 + 0.05))
        return np.column_stack([x, y, 2.05 + 0.15 * (1 - e**3.2) ** 0.6 * np.ones_like(x)])

    edge = rrect(0, 0, 2 * CAB_L * s1 + 0.08, 2 * CAB_W * s1 + 0.08, 0.10)
    k.skin(cap, grown(edge, -0.004), [], "#e4e6e7", "paint", 0.07)
    k.plate(edge, 0.06, "#e4e6e7", "paint", np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 2.035], [0, 0, 0, 1]], float), bevel=0.015)
    k.box((0, 0, 1.99), (2 * CAB_L * s1 - 0.12, 2 * CAB_W * s1 - 0.12, 0.02), "#dfe1e2", "plain", 0.004)
    k.box((0, 0, 1.975), (0.9, 0.10, 0.02), WARM, "lamp", 0.006)
    for y in (-0.36, 0.36):  # roof rails that carry the hanger
        k.box((0, y, 2.215), (1.5, 0.06, 0.06), "#8a8f94", "cast", 0.012)
    k.box((0, 0, 2.235), (0.20, 0.86, 0.06), "#8a8f94", "cast", 0.012)
    for sx in (-1, 1):
        for y in (-0.36, 0.36):
            k.dome((sx * 0.62, y, 2.245), (0.018, 0.018, 0.014), "#b8bcc0", "steel", 6, 3)

    # inside: a bench at each end, slatted back, pole, floor hatch
    for s in (-1, 1):
        k.box((s * 0.83, 0, 0.53), (0.38, 1.50, 0.06), "#34506e", "cloth", 0.028)
        k.box((s * 1.03, 0, 0.92), (0.06, 1.46, 0.42), "#34506e", "cloth", 0.028, turn=("Y", s * 6))
        for y in (-0.6, 0.0, 0.6):
            k.box((s * 0.86, y, 0.31), (0.32, 0.04, 0.40), "#8a8f94", "steel", 0.01)
        k.bar((s * 0.62, -0.62, 1.80), (s * 0.62, 0.62, 1.80), 0.014, POLE, "chrome", 8)
    k.bar((0, 0.30, 0.11), (0, 0.30, 1.98), 0.018, POLE, "chrome", 10)

    # the hanger: a pivot on the roof with its damper, an arm that steps aside and comes back under the rope
    k.lathe([(-0.09, 0.0), (-0.09, 0.075), (0.09, 0.075), (0.09, 0.0)], (0, 0, 2.33), "#6b7075", "steel", "Y", 18)
    for s in (-1, 1):
        k.box((0, s * 0.115, 2.30), (0.15, 0.03, 0.17), "#8a8f94", "cast", 0.01)
    arm = smooth_path([(0, 0, 2.33), (0, 0.02, 2.44), (0, 0.17, 2.56), (0, 0.21, 2.70), (0, 0.16, 2.84), (0, 0.06, 2.90)], 7)
    k.tube(arm, 0.046, alu, "steel", 14)
    k.bar((0.10, 0.05, 2.30), (0.06, 0.18, 2.62), 0.020, "#2b2e32", "rubber", 10)
    # the carriage on the rope: two plates, four grooved wheels, the jaw, its spring, the guard
    for s in (-1, 1):
        T = np.array([[1, 0, 0, 0], [0, 0, -1, s * 0.065], [0, 1, 0, 2.93], [0, 0, 0, 1]], float)
        k.plate([(-0.44, -0.02), (-0.36, -0.06), (0.36, -0.06), (0.44, -0.02), (0.44, 0.05), (0.12, 0.075), (-0.12, 0.075), (-0.44, 0.05)], 0.018, "#5b6065", "cast", T, bevel=0.004)
    for x in (-0.36, -0.13, 0.13, 0.36):
        k.lathe([(-0.045, 0.0), (-0.045, 0.085), (-0.03, 0.088), (-0.012, 0.064), (0.012, 0.064), (0.03, 0.088), (0.045, 0.085), (0.045, 0.0)], (x, 0, 2.95), "#33363a", "rubber", "Y", 28)
        k.lathe([(-0.088, 0.0), (-0.088, 0.024), (0.088, 0.024), (0.088, 0.0)], (x, 0, 2.95), "#b8bcc0", "steel", "Y", 12)
    k.box((0, 0, 2.86), (0.24, 0.11, 0.08), "#6b7075", "cast", 0.015)
    a = np.linspace(0, math.tau * 6, 72)
    k.tube(np.column_stack([-0.30 + 0.2 * a / a[-1], -0.10 + 0.028 * np.cos(a), 2.86 + 0.028 * np.sin(a)]), 0.008, "#c8a63a", "paint", 6)
    k.box((0, 0, 3.035), (0.30, 0.05, 0.012), "#8a8f94", "steel", 0.004)
    return k.finish("cable_cabin", reach=0.6)


MODELS = {"metro_head": metro_head, "metro_car": metro_car, "cable_cabin": cable_cabin}


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="apps/web/public/models")
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    wanted = [n for n in args.only.split(",") if n] or list(MODELS)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in wanted:
        obj = MODELS[name]()
        obj.name = name
        tris, size = bm.export(obj, args.out)
        box = [max(v[i] for v in obj.bound_box) - min(v[i] for v in obj.bound_box) for i in range(3)]
        print(f"{name:12s} {tris:6d} triangles  {size / 1024:7.1f} KB  {box[0]:.2f} x {box[1]:.2f} x {box[2]:.2f} m")
        bpy.data.objects.remove(obj)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
