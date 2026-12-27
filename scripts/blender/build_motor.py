"""Street cars sculpted at real size (bpy 5): a shell with real windows, seats behind them, lamps with depth, gaps between the panels.

    ~/.venvs/bpy/bin/python scripts/blender/build_motor.py --out <scratch> [--only car,car_sedan,car_suv,car_city]

- `car`       compact five-door hatchback, 4.28 x 1.80 x 1.46 m, wheelbase 2.63 m
- `car_sedan` long saloon with a fast roof, 4.68 x 1.83 x 1.43 m, wheelbase 2.80 m
- `car_suv`   family SUV, black cladding, roof rails, 4.60 x 1.87 x 1.69 m, wheelbase 2.69 m
- `car_city`  small three-door city car with round lamps, 3.60 x 1.65 x 1.48 m, wheelbase 2.30 m
Own designs from the proportions of real cars: no make, no badge. Nose toward +X. The body is `livery`: the app gives each car its paint.

How a body is drawn (`Shape`): the side view, the plan and the section of the lower body, crossed with round edges; the same for the
cabin; the two joined with a fillet; swollen round the wheels. Then the knife: cabin hollowed, windows, wheel arches, lamps, grilles,
gaps of 6 mm between the panels.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from real_kit import MATTER, grown, rrect, smooth_path, srgb  # noqa: E402
from sculpt_kit import Sculpt, chain, drum, ease, ell, outline, prism, resample, ribbon_loop, slab_box, smax, smin  # noqa: E402

BLACK, TRIM, SEAT, INK = "#0d0e10", "#1c1d20", "#2b2c30", "#08090a"
SILVER, ALLOY = "#c9cdd2", "#b9bdc3"


def shape(c: dict):
    """The closed outside of the body as a field."""
    L, W = c["L"], c["W"]
    X = lambda u: L / 2 - u  # the drawings count from the nose
    side = outline([(X(u), z) for u, z in smooth_path(c["body"], 8)] + [(X(u), z) for u, z in c["under"]])
    cab = outline([(X(u), z) for u, z in smooth_path(c["cabin"], 8)] + [(X(c["cabin"][-1][0] + 0.05), 0.62), (X(c["cabin"][0][0] - 0.05), 0.62)])
    h = W / 2
    zs, zb = c["shoulder"], c["belt"]
    sec = [(0, c["sill"]), (h * 0.80, c["sill"]), (h * 0.93, c["sill"] + 0.05), (h * 0.985, c["sill"] + 0.20), (h * 1.0, zs - 0.26), (h * 0.992, zs - 0.12), (h * 1.0, zs), (h * 0.965, zs + 0.035), (h * 0.945, zb), (h * 0.90, zb + 0.20), (h * 0.80, zb + 0.5), (0, zb + 0.5)]
    section = outline(sec + [(-y, z) for y, z in sec[::-1][1:-1]])
    t, r = c["tumble"], h * 0.955
    top = c["roof"]
    cs = [(0, 0.5), (r, 0.5), (r, zb), (r - t * 0.33, zb + (top - zb) * 0.45), (r - t * 0.78, zb + (top - zb) * 0.86), (r - t * 1.15, top + 0.05), (0, top + 0.09)]
    cabin_section = outline(cs + [(-y, z) for y, z in cs[::-1][1:-1]])
    k = c.get("corner", 4.2)
    a = np.linspace(-math.pi / 2, math.pi / 2, 40)
    e = lambda s, p: np.sign(s) * np.abs(s) ** (2 / p)
    front = [(L / 2 - 0.55 + 0.55 * e(np.cos(q), 2.6), h * 1.01 * e(np.sin(q), k)) for q in a]
    rear = [(-L / 2 + 0.45 - 0.45 * e(np.cos(q), 2.8), -h * 1.01 * e(np.sin(q), k)) for q in a]
    plan = outline(front + rear)
    wheels = [X(c["fo"]), X(c["fo"] + c["wb"])]
    ra = c["arch"]

    def field(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        n = np.abs(y) / h
        crown = 0.05 * n**2.6
        nose, tail = c.get("bow", 0.17) * n**2.6, 0.12 * n**2.8
        x1 = x + nose * ease((x + 0.2) / 1.6) - tail * ease((-x + 0.2) / 1.6)
        low = smax(smax(side(x1, z + crown), section(y, z), 0.10), plan(x, y), 0.14)
        bow = 0.13 * n**2.4
        x2 = x + bow * ease((x + 0.3) / 0.8) - 0.10 * n**2.4 * ease((-x - 0.3) / 0.8)
        up = smax(cab(x2, z + 0.035 * n**2), cabin_section(y, z), 0.13)
        d = smin(low, up, 0.05)
        for w in wheels:  # the wings swell round the wheels
            r = np.hypot(x - w, z - c["r"])
            swell = smax(smax(r - ra - 0.055, np.abs(y) - h - 0.012, 0.05), 0.55 - np.abs(y), 0.05)
            d = smin(d, smax(swell, c["sill"] + 0.10 - z, 0.06), 0.09)
        for zone in c.get("dents", ()):  # hollows and folds: (x0, x1, z, tall, deep)
            u0, u1, zz, tall, deep = zone
            on = ease((X(u0) - x) / 0.25) * ease((x - X(u1)) / 0.25) * np.exp(-(((z - zz) / tall) ** 2)) * ease((n - 0.8) / 0.12)
            d = d + deep * on
        return d

    return field, wheels, X


def wheel(k: Sculpt, r: float, w: float, style: str) -> None:
    """A wheel at the origin, its face toward -Y: tyre with its grooves, rim, spokes, disc and caliper."""
    h = w / 2
    rr = r * 0.70
    k.lathe([(h * 0.55, rr - 0.012), (h * 0.93, rr + 0.004), (h, rr + (r - rr) * 0.35), (h * 0.97, r * 0.93), (h * 0.84, r * 0.988), *[(q, r - (0.009 if i % 2 else 0)) for i, q in enumerate(np.linspace(h * 0.70, -h * 0.70, 20))], (-h * 0.84, r * 0.988), (-h * 0.97, r * 0.93), (-h, rr + (r - rr) * 0.35), (-h * 0.93, rr + 0.004), (-h * 0.55, rr - 0.012)], (0, 0, 0), "#17181a", "rubber", "Y", 56)
    k.lathe([(-h * 0.93, rr + 0.006), (-h * 0.99, rr + 0.001), (-h * 0.99, rr - 0.012), (-h * 0.80, rr - 0.024), (h * 0.6, rr - 0.045), (h * 0.62, rr)], (0, 0, 0), ALLOY, "steel", "Y", 56, inside=True)
    k.lathe([(h * 0.55, 0.0), (h * 0.55, rr - 0.03)], (0, 0, 0), "#101113", "plain", "Y", 40)
    k.lathe([(h * 0.05, 0.05), (h * 0.05, r * 0.52), (-0.005, r * 0.52), (-0.005, 0.05)], (0, 0, 0), "#7d8084", "steel", "Y", 40)  # brake disc
    k.box((r * 0.40, h * 0.02, r * 0.18), (0.075, 0.07, 0.15), "#35373b", "cast", 0.02, ("Y", -24))
    n = {"five": 5, "ten": 10, "seven": 7, "dish": 12}[style]
    y = -h * 0.72
    for i in range(n):
        def spoke():
            for s in ((-1, 1) if n == 5 else (0,)):
                a, b = (0.02 * s, r * 0.13), (0.055 * s, rr - 0.012)
                wide0, wide1 = (0.016, 0.021) if n == 5 else (0.017, 0.022) if n < 12 else (0.02, 0.034)
                q = np.linspace(0, 1, 7)
                mid = np.column_stack([a[0] + (b[0] - a[0]) * q, y + 0.030 * (1 - q) ** 2 - 0.010 * np.sin(q * math.pi), a[1] + (b[1] - a[1]) * q])
                ww = wide0 + (wide1 - wide0) * q
                rows = np.stack([mid + np.column_stack([-ww, np.full(7, 0.022), 0 * q]), mid + np.column_stack([-ww * 0.8, np.full(7, 0.0), 0 * q]), mid + np.column_stack([ww * 0.8, np.full(7, 0.0), 0 * q]), mid + np.column_stack([ww, np.full(7, 0.022), 0 * q])], 1)
                v = rows.reshape(-1, 3)
                f = [(j * 4 + m, (j + 1) * 4 + m, (j + 1) * 4 + m + 1, j * 4 + m + 1) for j in range(6) for m in range(3)]
                k.add(v, [q_[::-1] for q_ in f], ALLOY, "steel")
        t = i * math.tau / n
        R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
        first = len(k.v)
        keep, k.at = k.at.copy(), k.at @ _m4(R)
        spoke()
        k.at = keep
        del first
    k.lathe([(y + 0.05, r * 0.16), (y + 0.012, r * 0.155), (y - 0.004, r * 0.12), (y - 0.004, 0.036), (y - 0.012, 0.033), (y - 0.014, 0.0)], (0, 0, 0), ALLOY, "steel", "Y", 32)
    k.lathe([(y - 0.0145, 0.026), (y - 0.0165, 0.0)], (0, 0, 0), "#5a5e64", "steel", "Y", 20)
    for i in range(5):
        a = i * math.tau / 5 + 0.6
        k.lathe([(y + 0.01, 0.011), (y - 0.010, 0.010), (y - 0.012, 0.0)], (math.cos(a) * r * 0.105 + 0, 0, math.sin(a) * r * 0.105), "#8b8f95", "chrome", "Y", 6)


def _m4(R):
    from mathutils import Matrix
    return Matrix(R.tolist()).to_4x4()


def seat(k: Sculpt, x: float, y: float, z: float, w: float = 0.50, colour=SEAT, bench: bool = False, keep: float = 0.35) -> None:
    """A car seat: cushion, back with its bolsters, head rest on two steel rods."""
    def body(P):
        q = P - np.array([x, y, z])
        a = math.radians(16)
        lean = np.column_stack([q[:, 0] * math.cos(a) + q[:, 2] * math.sin(a), q[:, 1], -q[:, 0] * math.sin(a) + q[:, 2] * math.cos(a)])
        cushion = slab_box(q, (-0.24, -w / 2, -0.10), (0.27, w / 2, 0.05), 0.05)
        back = slab_box(lean, (-0.32, -w / 2 + 0.01, -0.02), (-0.19, w / 2 - 0.01, 0.60), 0.055)
        d = smin(cushion, back, 0.05)
        if not bench:
            for s in (-1, 1):
                d = smin(d, chain(q, [(-0.20, s * (w / 2 - 0.05), 0.04, 0.045), (0.0, s * (w / 2 - 0.045), 0.055, 0.05), (0.22, s * (w / 2 - 0.05), 0.03, 0.04)], 3), 0.04)
                d = smin(d, chain(lean, [(-0.20, s * (w / 2 - 0.05), 0.08, 0.045), (-0.18, s * (w / 2 - 0.05), 0.28, 0.05), (-0.21, s * (w / 2 - 0.06), 0.52, 0.04)], 3), 0.04)
        for hy in ((0,) if not bench else (-w * 0.32, w * 0.32)):
            d = np.minimum(d, slab_box(lean - np.array([0, hy, 0]), (-0.31, -0.13, 0.65), (-0.21, 0.13, 0.82), 0.045))
        return d

    k.put(k.solid(body, (x - 0.62, y - w / 2 - 0.1, z - 0.18), (x + 0.36, y + w / 2 + 0.1, z + 0.94), 0.022, keep), colour, "cloth")
    for hy in ((0,) if not bench else (-w * 0.32, w * 0.32)):
        for s in (-1, 1):
            k.bar((x - 0.42, y + hy + s * 0.05, z + 0.52), (x - 0.445, y + hy + s * 0.05, z + 0.66), 0.006, SILVER, "chrome", 6)


def both(k: Sculpt, build) -> None:
    build()
    k.place(build, flip_y=True)


def lamp_pod(k: Sculpt, surf, loop, kind: str, down: float) -> None:
    """What is in the hole of a lamp: bowls and light guides under clear glass, or a red block with its bars of light."""
    from sculpt_kit import resample as rs
    loop = rs(loop, 0.05)
    lo, hi = loop.min(0), loop.max(0)
    mid, size = (lo + hi) / 2, hi - lo
    if kind == "tail":
        k.pane(surf, grown(loop, -0.004), -0.004, "#6d0a0c", "paint", 0.05)
        inner = grown(loop, -0.022)
        k.rim(surf, inner, grown(inner, -0.010), -0.002, "#ff2a1c", "lamp")
        return
    k.pane(surf, grown(loop, -0.001), -down + 0.004, "#2c2f33", "steel", 0.05)
    n = 2 if size[0] > size[1] * 1.6 else 1
    for i in range(n):
        c = np.array([[mid[0] + (i - (n - 1) / 2) * size[0] * 0.42, mid[1] - size[1] * 0.05]])
        p, nn = surf(c)[0], np.array([1.0, 0, 0.0])
        r = min(size[1] * 0.40, size[0] / n * 0.40)
        at = p - nn * down * 0.9
        k.lathe([(0.0, r * 0.35), (down * 0.30, r * 0.75), (down * 0.62, r), (down * 0.64, r * 1.08)], at, "#dfe3e8", "chrome", "X", 24, inside=True)
        k.dome(at + nn * down * 0.22, (r * 0.62, r * 0.62, r * 0.5), "#fff6e2", "lamp", 18, 6, (1, 0, 0))
    inner = grown(loop, -0.012)
    pick = loop[:, 1] > mid[1] + size[1] * 0.12
    if n == 2 and pick.sum() > 3:  # the light guide along the brow
        path = inner[pick]
        path = path[np.argsort(path[:, 0])]
        k.tube(surf(path) - np.array([0.012, 0, 0]), 0.0055, "#ffffff", "lamp", 6)
    elif n == 1:
        k.rim(surf, inner, grown(inner, -0.010), -0.012, "#ffffff", "lamp")
    k.pane(surf, grown(loop, -0.002), -0.002, "#cfd8dd", "glass", 0.05)


def plate_number(k: Sculpt, p, back: bool) -> None:
    """A long white plate with its frame and characters that spell nothing."""
    s = -1 if back else 1
    x, z = p[0] + s * 0.014, p[2]
    k.box((x, 0, z), (0.012, 0.54, 0.125), "#17181a", "plain", 0.004)
    k.box((x + s * 0.006, 0, z), (0.006, 0.52, 0.11), "#e8e6de", "paint", 0.002)
    k.box((x + s * 0.0095, -s * 0.235, z), (0.001, 0.045, 0.104), "#27439a", "paint", 0.0004)
    for i, (w, q) in enumerate(((0.034, 1), (0.034, 1), (0.012, 0.2), (0.034, 1), (0.030, 1), (0.034, 1), (0.012, 0.2), (0.034, 1), (0.034, 1))):
        y = s * (-0.19 + i * 0.048)
        if q < 1:
            k.box((x + s * 0.0095, y, z), (0.001, w, 0.010), INK, "plain", 0.0003)
            continue
        k.box((x + s * 0.0095, y - 0.013, z), (0.001, 0.008, 0.072), INK, "plain", 0.0003)
        for dz in ((-0.032, 0.032), (0.0, 0.032), (-0.032, 0.0))[i % 3]:
            k.box((x + s * 0.0095, y, z + dz), (0.001, w, 0.008), INK, "plain", 0.0003)
        if i % 2:
            k.box((x + s * 0.0095, y + 0.013, z + 0.01), (0.001, 0.008, 0.05), INK, "plain", 0.0003)


def car(c: dict):
    k = Sculpt()
    field, wheels, X = shape(c)
    L, W, r, ra = c["L"], c["W"], c["r"], c["arch"]
    h = W / 2
    roof = c["roof"]
    floor = 0.30 + (r - 0.31)
    u0, u1 = c["room"]
    room = lambda P: smax(field(P) + 0.045, slab_box(P, (X(u1), -h, floor), (X(u0), h, 3), 0.05), 0.05)
    shell = lambda P: np.maximum(field(P), -room(P))
    lo, hi = (-L / 2 - 0.08, -h - 0.10, 0.08), (L / 2 + 0.08, h + 0.10, roof + 0.10)
    s = k.solid(shell, lo, hi, c.get("step", 0.02), 0.6, lambda P: np.where(np.abs(field(P)) > 0.004, 1.0, np.where(P[:, 2] < c["sill"] + 0.04, 0.8, 0.02)))
    s.field = field
    side = k.thrown(field, "side", -h - 0.06, -0.15)
    front = k.thrown(field, "front", L / 2 + 0.06, 0.25)
    back = k.thrown(field, "back", -L / 2 - 0.06, -0.15)
    top = k.thrown(field, "top", roof + 0.12, 0.5)
    U = lambda pts: np.array([(X(u), z) for u, z in pts])

    # the glass --------------------------------------------------------------------------------------------------------
    def corner(loop, rad=0.03, n=4):
        """The drawing with its corners rounded."""
        p, out = np.asarray(loop, float), []
        for i in range(len(p)):
            a, b, q = p[i - 1], p[i], p[(i + 1) % len(p)]
            da, dq = np.linalg.norm(a - b), np.linalg.norm(q - b)
            s0, s1 = b + (a - b) * min(rad / da, 0.45), b + (q - b) * min(rad / dq, 0.45)
            out += [s0 * (1 - t) ** 2 + 2 * b * t * (1 - t) + s1 * t * t for t in np.linspace(0, 1, n)]
        return np.array(out)

    def ccw(p):
        p = np.asarray(p, float)
        return p if (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() > 0 else p[::-1]

    glass = [ccw(corner(U(g), 0.035)) for g in c["glass"]]
    cut = []
    for g in glass:
        for s_ in (-1, 1):
            cut.append(prism(resample(g, 0.035), "y", s_ * 0.30, s_ * (h + 0.3)))
    ws, bl = c["screen"], c["back_glass"]
    mk = lambda q: ccw(corner(np.array([(-q[1], q[0]), (q[1], q[0]), (q[3], q[2]), (-q[3], q[2])]), 0.06))
    screen, rear_glass = mk(ws), mk(bl)
    bend = lambda g, a: np.column_stack([g[:, 0], g[:, 1] + a * (1 - (g[:, 0] / h) ** 2)])  # their lower and upper edges are arcs
    screen, rear_glass = bend(resample(screen, 0.12), 0.030), bend(resample(rear_glass, 0.12), 0.022)
    cut += [k.slab(front, screen, 0.06, 0.12, 0.10), k.slab(back, rear_glass, 0.06, 0.12, 0.10)]
    # the wheels -------------------------------------------------------------------------------------------------------
    for w in wheels:
        for s_ in (-1, 1):
            cut.append(drum((w, s_ * (h - 0.07), r + 0.005), ra, 0.23, "y", 84))
    # lamps, grilles, panels -------------------------------------------------------------------------------------------
    pods = []
    for kind, loop, down in c["lamps"]:
        loop = ccw(resample(smooth_loop(loop), 0.05))
        surf = back if kind == "tail" else front
        pods.append((surf, loop, kind, down))
        for sgn in (1, -1):
            q = loop * (sgn, 1)
            cut.append(k.slab(surf, ccw(q), 0.05, down, 0.05))
    for loop, down, *_ in c["grilles"]:
        cut.append(k.slab(front, ccw(corner(loop, 0.05)), 0.05, down, 0.07))
    for surf, path, closed in c["gaps"](X, c):
        surf = {"side": side, "front": front, "back": back, "top": top}[surf]
        cutters = k.gap(surf, path, 0.0055, 0.016, 0.05, closed)
        cut.append(cutters)
        if surf is side:
            v, f = cutters
            cut.append((v * (1, -1, 1), [t[::-1] for t in f]))
        elif not closed and np.abs(np.asarray(path)[:, 0 if surf in (front, back) else 1]).min() > 0.05:
            other = np.asarray(path) * ((-1, 1) if surf in (front, back) else (1, -1))
            cut.append(k.gap(surf, other, 0.0055, 0.016, 0.05, closed))
    dishes = []
    for u, z in c["handles"]:
        d = ccw(np.array([(X(u) + 0.075 * math.cos(a), z + 0.026 * math.sin(a)) for a in np.linspace(0, math.tau, 24, endpoint=False)]))
        dishes.append((u, z))
        v, f = k.slab(side, d, 0.03, 0.018, 0.04)
        cut += [(v, f), (v * (1, -1, 1), [t[::-1] for t in f])]
    s = s.cut(*cut)
    if c.get("clad"):  # black plastic along the sills and round the arches of an SUV
        zc = c["clad"]
        line = [(L / 2 + 0.3, zc), *[(w + (ra + 0.075) * math.cos(a), max(zc, r + (ra + 0.075) * math.sin(a))) for w in wheels for a in np.linspace(0, math.pi, 22)], (-L / 2 - 0.3, zc), (-L / 2 - 0.3, 0.0), (L / 2 + 0.3, 0.0)]
        low, s = s.split(prism(line, "y", -h - 0.3, h + 0.3))
        k.put(low, "#232427", "rubber", ("#141517", "rubber"))
    else:
        low, s = s.split(prism([(L / 2 + 0.3, c["sill"] + 0.055), (-L / 2 - 0.3, c["sill"] + 0.055), (-L / 2 - 0.3, 0.0), (L / 2 + 0.3, 0.0)], "y", -h - 0.3, h + 0.3))
        k.put(low, "#1b1c1f", "rubber", ("#141517", "rubber"))
    k.put(s, "#ffffff", "livery", ("#17181b", "rubber"))

    # panes ------------------------------------------------------------------------------------------------------------
    tint = "#1c2428"
    def panes():
        for g, q in zip(c["glass"], c["glass"][1:]):  # gloss black between the side windows
            a, b = sorted(g, key=lambda p: -p[0])[:2], sorted(q, key=lambda p: p[0])[:2]
            (a0, a1), (b0, b1) = sorted(a, key=lambda p: p[1]), sorted(b, key=lambda p: p[1])
            k.pane(side, ccw(U([a0, b0, b1, a1])), 0.0035, "#0c0d0f", "paint", 0.03)
        for g in glass:
            k.glaze(side, resample(g, 0.10), 0.030, 0.012, tint, "#0e0f11")
    both(k, panes)
    k.glaze(front, screen, 0.035, 0.010, tint, "#0e0f11")
    k.glaze(back, rear_glass, 0.035, 0.010, tint, "#0e0f11")
    # what is in the lamps and in the grilles
    for surf, loop, kind, down in pods:
        both(k, lambda: lamp_pod(k, surf, loop, kind, down))
    for loop, down, rows, colour in c["grilles"]:
        g = np.asarray(loop, float)
        z0, z1 = g[:, 1].min(), g[:, 1].max()
        for z in np.linspace(z0, z1, rows + 2)[1:-1]:
            cross = []
            for a, b in zip(g, np.roll(g, -1, 0)):
                if (a[1] - z) * (b[1] - z) < 0:
                    cross.append(a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]))
            y = np.linspace(min(cross) + 0.008, max(cross) - 0.008, 17)
            p = front(np.column_stack([y, np.full(17, z)])) - np.array([0.018, 0, 0])
            k.tube(p, 0.0075, colour[0], colour[1], 6)
        for y in np.arange(-0.6, 0.61, 0.10):
            if g[:, 0].min() + 0.06 < y < g[:, 0].max() - 0.06:
                p = front(np.column_stack([np.full(3, y), np.linspace(z0 + 0.01, z1 - 0.01, 3)])) - np.array([0.030, 0, 0])
                k.tube(p, 0.005, BLACK, "plain", 5)
    # handles, mirrors, plates, wipers ---------------------------------------------------------------------------------
    def outside():
        for u, z in dishes:
            p = k.on_surface(side, [(X(u) - 0.085, z + 0.004), (X(u) + 0.085, z + 0.004)], 0.012, 0.03)
            v = [p[0] + (0, 0.022, 0), *p, p[-1] + (0, 0.022, 0)]
            k.tube(smooth_path(v, 3), 0.0095, "#ffffff", "livery", 8)
        mu, mz = c["mirror"]
        base = side(np.array([[X(mu), mz]]))[0]
        o = base + np.array([0.0, -0.115, 0.055])
        egg = lambda P: smax(ell(P, o, (0.085, 0.115, 0.078)), -(P[:, 0] - (o[0] - 0.035)), 0.02)
        k.put(k.solid(egg, o - 0.16, o + 0.16, 0.009, 0.5), "#ffffff", "livery")
        k.plate(rrect(0, 0, 0.19, 0.115, 0.045), 0.004, "#aeb8c0", "chrome", _face((o[0] - 0.036, o[1], o[2]), (-1, 0, 0)))
        k.tube(smooth_path([base + (0.0, 0.01, 0.0), base + (0.01, -0.03, 0.012), o + (0.02, 0.02, -0.06)], 4), 0.020, TRIM, "rubber", 8)
        k.box((o[0] + 0.062, o[1] - 0.05, o[2] - 0.012), (0.03, 0.08, 0.008), "#ff9a2a", "paint", 0.003)
        for w in wheels:
            k.place(lambda: wheel(k, r, c["tyre"], c["rims"]), (w, -(h - c["tyre"] / 2 - c.get("tuck", 0.012)), r))
    both(k, outside)
    for w in wheels:  # axles and the pan: something is there when one looks under
        k.bar((w, -h + 0.2, r), (w, h - 0.2, r), 0.035, "#2a2b2d", "cast", 8)
    fp = front(np.array([[0.0, c["plates"][0]]]))[0]
    plate_number(k, fp, False)
    bp = back(np.array([[0.0, c["plates"][1]]]))[0]
    plate_number(k, bp, True)
    wz = ws[0] + 0.045
    for y0, y1 in ((0.10, 0.62), (-0.52, 0.02)):
        q = front(np.column_stack([np.linspace(y0, y1, 6), np.linspace(wz, wz + 0.02, 6)])) + (0.008, 0, 0.008)
        k.tube(q, 0.006, BLACK, "rubber", 6)
        k.tube([q[2] + (0.0, 0, 0.004), front(np.array([[y0 - 0.05, wz - 0.06]]))[0] + (0.012, 0, 0.006)], 0.007, BLACK, "plain", 6)
    if c.get("fin", True):
        p = top(np.array([[c["fin_x"], 0.0]]))[0]
        k.put(k.solid(lambda P: smax(ell(P, p + (0.0, 0, 0.0), (0.10, 0.026, 0.055)), p[2] - 0.004 - P[:, 2], 0.004), p - 0.13, p + 0.13, 0.007, 0.6), "#ffffff", "livery")
    for y in c.get("pipes", ()):
        p = back(np.array([[-y, c["sill"] + 0.09]]))[0]
        k.lathe([(-0.02, 0.040), (0.10, 0.040), (0.10, 0.034), (-0.018, 0.034)], (p[0] - 0.0, y, c["sill"] + 0.045), SILVER, "chrome", "X", 20)
    if c.get("rails"):
        def rail():
            a, b, y = c["rails"]
            q = np.column_stack([np.linspace(X(a), X(b), 14), np.full(14, -y)])
            p = top(q) + (0, 0, 0.045)
            p[0] -= (0, 0, 0.045)
            p[-1] -= (0, 0, 0.045)
            k.tube(p, 0.014, "#8f9398", "steel", 8)
            k.box(p[7] - (0, 0, 0.028), (0.06, 0.02, 0.045), "#8f9398", "steel", 0.004)
        both(k, rail)
    c.get("extra", lambda *a: None)(k, c, X, front, back, side, top)
    # inside -----------------------------------------------------------------------------------------------------------
    xs, zf = c["seats"], floor + 0.24
    for y in (-0.36, 0.36):
        seat(k, X(xs[0]), y, zf, 0.50, c.get("cloth", SEAT))
    seat(k, X(xs[1]), 0.0, zf + 0.02, W - 0.52, c.get("cloth", SEAT), True)
    zb = c["belt"]
    dash = lambda P: smax(slab_box(P, (X(u0) - 0.62, -h, zb - 0.32), (X(u0) - 0.03, h, zb - 0.015 + 0.0), 0.06), room(P) + 0.004, 0.02)
    k.put(k.solid(dash, (X(u0) - 0.75, -h - 0.05, zb - 0.45), (X(u0) + 0.1, h + 0.05, zb + 0.1), 0.026, 0.4), "#212327", "rubber")
    xw = X(xs[0]) + 0.40
    t = np.linspace(0, math.tau, 33)
    a = math.radians(24)
    ring = np.column_stack([np.sin(t) * 0.18 * math.sin(a), np.cos(t) * 0.18, np.sin(t) * 0.18 * math.cos(a)]) + (xw, 0.36, zb - 0.06)
    k.tube(ring, 0.015, "#151618", "cloth", 8, caps=False)
    k.dome((xw + 0.005, 0.36, zb - 0.06), (0.062, 0.062, 0.03), "#1d1e21", "rubber", 16, 5, (-math.cos(a), 0, math.sin(a)))
    k.tube([(xw + 0.02, 0.36, zb - 0.07), (xw + 0.30, 0.36, zb - 0.18)], 0.03, "#1d1e21", "rubber", 8)
    k.box((xw + 0.02, 0.36, zb - 0.06), (0.012, 0.33, 0.03), "#1d1e21", "rubber", 0.005, ("Y", -24))
    k.box((X(u0) - 0.55, 0.0, zb + 0.045), (0.02, 0.26, 0.15), "#0b1a26", "screen", 0.006)
    p = front(np.array([[0.0, ws[2] - 0.05]]))[0]
    k.box(p + (-0.10, 0, -0.02), (0.03, 0.22, 0.06), "#1a1b1d", "rubber", 0.012)
    k.box((0, 0, 0.0 + floor - 0.02), (X(u0) - X(u1) - 0.1, W - 0.35, 0.02), "#17181a", "cloth", 0.004)
    whole = lambda P: np.minimum(field(P), np.min([slab_wheel(P, w, s_ * (h - 0.13), r) for w in wheels for s_ in (-1, 1)], axis=0))
    if c.get("paint"):  # a taxi, a police car: its own colour, not the one the app gives
        for i, m in enumerate(k.m):
            if len(m) and m[0] == MATTER["livery"]:
                k.c[i], k.m[i] = np.tile(srgb(c["paint"]), (len(m), 1)), np.full(len(m), float(MATTER["paint"]))
    k.stand_in(whole, (-L / 2 - 0.1, -h - 0.1, -0.05), (L / 2 + 0.1, h + 0.1, roof + c.get("above", 0.12)), 0.05, 0.22)
    return k.finish(c["name"], 0.72, 0.55, 28, ground=True)


def slab_wheel(P, x, y, r):
    return np.maximum(np.hypot(P[:, 0] - x, P[:, 2] - r) - r, np.abs(P[:, 1] - y) - 0.10)


def _face(p, n):
    """The matrix of a plate drawn in (u across, v up), standing at `p` and looking along `n` (horizontal)."""
    from mathutils import Matrix, Vector
    n = Vector(n).normalized()
    v = Vector((0, 0, 1))
    u = v.cross(n)
    return Matrix(((u.x, v.x, n.x, p[0]), (u.y, v.y, n.y, p[1]), (u.z, v.z, n.z, p[2]), (0, 0, 0, 1)))


def smooth_loop(loop, n: int = 5):
    p = np.asarray(loop, float)
    return smooth_path(np.vstack([p[-2:], p, p[:2]]), n)[2 * n : (len(p) + 2) * n]


# -- the four bodies ---------------------------------------------------------------------------------------------------
def gaps(front_cut, mid, rear_cut, belt, hood, hatch, seam):
    """Panel gaps: front door edge, the pillar between the doors, the back edge, bonnet, tail gate, bumpers."""
    def lines(X, c):
        z0 = c["sill"] + 0.13
        w0, w1 = c["fo"], c["fo"] + c["wb"]
        ra = c["arch"] + 0.045
        out = [("side", [(X(front_cut), belt + 0.01), (X(front_cut - 0.015), belt - 0.25), (X(front_cut - 0.01), z0), (X(mid), z0)], False), ("side", [(X(mid), belt + 0.02), (X(mid), z0)], False)]
        if rear_cut:
            q = [(X(rear_cut), belt + 0.02), (X(rear_cut - 0.02), c["r"] + ra * 0.93)]
            a1 = math.acos(min(1, max(-1, (w1 - rear_cut + 0.02) / ra)))
            q += [(X(w1 - ra * math.cos(a)), c["r"] + ra * math.sin(a)) for a in np.linspace(a1, 0.20, 12)]
            q += [(X(w1 - ra * 0.985), z0), (X(mid), z0)]
            out.append(("side", q, False))
        (hu0, hz), (hu1, hy) = hood
        out.append(("top", [(X(hu1), -hy + 0.03), (X((hu0 + hu1) / 2), -hy), (X(hu0) - c.get("bow", 0.17) * (hy * 0.95 / (c["W"] / 2)) ** 2.6 - 0.074, -hy * 0.95)], False))
        bow = lambda y: c.get("bow", 0.17) * (abs(y) / (c["W"] / 2)) ** 2.6
        out.append(("top", [(X(hu0) - bow(y) - 0.10 * (abs(y) / hy) ** 6, y) for y in np.linspace(-hy * 0.95, hy * 0.95, 21)], False))
        if hatch:
            (z_low, y_low, z_top, y_top) = hatch
            out.append(("back", [(y_top, z_top), (y_low, (z_top + z_low) / 2 + 0.05), (y_low, z_low), (0.0, z_low - 0.01)], False))
            out.append(("back", [(-y_top, z_top), (-y_low, (z_top + z_low) / 2 + 0.05), (-y_low, z_low), (0.0, z_low - 0.01)], False))
        out.append(("side", [(X(w0 - ra * math.cos(math.radians(seam[1]))), c["r"] + ra * math.sin(math.radians(seam[1]))), (X(0.34), seam[0]), (X(0.2), seam[0] + 0.01)], False))
        out.append(("side", [(X(w1 + ra * math.cos(math.radians(seam[1]))), c["r"] + ra * math.sin(math.radians(seam[1]))), (X(c["L"] - 0.30), seam[2]), (X(c["L"] - 0.18), seam[2])], False))
        if c.get("fuel"):
            u, z = c["fuel"]
            out.append(("side", rrect(X(u), z, 0.17, 0.15, 0.035), True))
        return out
    return lines


def hatchback():
    return car(dict(
        name="car", L=4.28, W=1.80, fo=0.84, wb=2.63, r=0.325, arch=0.375, sill=0.17, shoulder=0.80, belt=0.94, roof=1.46, tumble=0.27, tyre=0.215, rims="five", bow=0.19,
        body=[(0.02, 0.34), (-0.01, 0.52), (0.03, 0.66), (0.16, 0.765), (0.55, 0.86), (1.05, 0.945), (1.35, 0.975), (2.6, 0.985), (3.7, 1.02), (4.10, 0.99), (4.22, 0.86), (4.27, 0.66), (4.25, 0.45)],
        under=[(4.12, 0.25), (3.7, 0.18), (0.5, 0.18), (0.12, 0.22)],
        cabin=[(0.98, 0.90), (1.28, 1.06), (1.72, 1.31), (2.02, 1.425), (2.45, 1.462), (3.05, 1.452), (3.62, 1.405), (3.82, 1.35), (3.98, 1.13), (4.12, 0.92)],
        room=(1.30, 3.85), seats=(2.12, 3.02), 
        glass=[[(1.62, 0.985), (2.50, 0.995), (2.50, 1.345), (2.16, 1.335), (1.95, 1.265)], [(2.60, 0.997), (3.50, 1.025), (3.42, 1.30), (3.30, 1.325), (2.60, 1.348)]],
        screen=(0.985, 0.66, 1.385, 0.50), back_glass=(1.055, 0.585, 1.275, 0.50),
        lamps=[("head", [(0.47, 0.655), (0.62, 0.66), (0.765, 0.685), (0.80, 0.745), (0.70, 0.745), (0.56, 0.72), (0.46, 0.69)], 0.07), ("fog", [(0.60, 0.375), (0.70, 0.385), (0.70, 0.425), (0.60, 0.415)], 0.04),
               ("tail", [(0.44, 0.80), (0.60, 0.80), (0.78, 0.83), (0.80, 0.93), (0.72, 0.965), (0.46, 0.92)], 0.03)],
        grilles=[([(-0.42, 0.635), (0.42, 0.635), (0.41, 0.70), (-0.41, 0.70)], 0.06, 3, (BLACK, "plain")), ([(-0.52, 0.30), (0.52, 0.30), (0.46, 0.44), (-0.46, 0.44)], 0.07, 4, (BLACK, "plain"))],
        gaps=gaps(1.28, 2.55, 3.46, 0.96, ((0.10, 0.765), (1.12, 0.70)), (0.60, 0.62, 1.00, 0.72), (0.60, 42, 0.62)),
        handles=[(2.36, 0.865), (3.30, 0.885)], mirror=(1.50, 0.985), plates=(0.52, 0.72), fin_x=-1.35, pipes=(0.52,), fuel=(3.72, 0.86),
        dents=[(1.1, 3.6, 0.46, 0.09, 0.012), (0.9, 3.9, 0.70, 0.04, 0.005)],
        extra=lambda k, c, X, front, back, side, top: lip(k, top, X(3.80), 0.52),
    ))


def lip(k, top, x, y, long=0.17):
    """The little roof spoiler of a hatchback: the roof goes on behind the glass, `x` is where it leaves the body."""
    ys = np.linspace(-y, y, 21)
    ref = top(np.column_stack([np.full(21, x), ys]))[:, 2]
    slope = (ref[10] - top(np.array([[x + 0.12, 0.0]]))[0][2]) / -0.12

    def f(P):
        z = P[:, 2] - np.interp(P[:, 1], ys, ref) + (x - P[:, 0]) * slope * 0.8
        u = P[:, 0] - x + 0.10 * (P[:, 1] / y) ** 4
        return smax(slab_box(np.column_stack([u, P[:, 1], z]), (-long, -y, -0.030), (0.10, y, 0.004), 0.008), -z - 0.012 - 0.12 * np.maximum(u + long, 0), 0.006)
    k.put(k.solid(f, (x - long - 0.05, -y - 0.05, ref.min() - 0.16), (x + 0.16, y + 0.05, ref.max() + 0.08), 0.008, 1), "#ffffff", "livery")
    k.box((x - long - 0.001, 0, ref[10] - long * slope * 0.8 - 0.009), (0.006, 0.26, 0.009), "#c01812", "lamp", 0.002)


def sedan(**own):
    return car(dict(dict(
        name="car_sedan", L=4.68, W=1.83, fo=0.86, wb=2.80, r=0.335, arch=0.383, sill=0.155, shoulder=0.79, belt=0.915, roof=1.43, tumble=0.30, tyre=0.225, rims="ten", bow=0.20,
        body=[(0.03, 0.32), (-0.01, 0.48), (0.03, 0.62), (0.17, 0.725), (0.60, 0.82), (1.15, 0.905), (1.50, 0.945), (2.7, 0.965), (3.75, 1.005), (4.30, 1.025), (4.60, 1.005), (4.66, 0.90), (4.67, 0.66), (4.64, 0.42)],
        under=[(4.50, 0.24), (4.0, 0.165), (0.5, 0.165), (0.12, 0.20)],
        cabin=[(1.10, 0.86), (1.42, 1.02), (1.88, 1.265), (2.20, 1.385), (2.62, 1.43), (3.05, 1.42), (3.45, 1.35), (3.85, 1.20), (4.18, 1.045), (4.42, 0.93)],
        room=(1.42, 3.95), seats=(2.28, 3.18), 
        glass=[[(1.78, 0.955), (2.68, 0.97), (2.68, 1.315), (2.38, 1.315), (2.12, 1.235)], [(2.78, 0.972), (3.52, 0.99), (3.52, 1.215), (3.30, 1.295), (2.78, 1.316)], [(3.60, 0.995), (3.88, 1.03), (3.60, 1.165)]],
        screen=(0.955, 0.68, 1.345, 0.49), back_glass=(1.075, 0.60, 1.325, 0.47),
        lamps=[("head", [(0.44, 0.625), (0.62, 0.625), (0.785, 0.655), (0.825, 0.70), (0.72, 0.695), (0.56, 0.68), (0.43, 0.66)], 0.07),
               ("tail", [(0.30, 0.865), (0.55, 0.85), (0.80, 0.86), (0.82, 0.925), (0.62, 0.94), (0.30, 0.925)], 0.03)],
        grilles=[([(-0.36, 0.40), (0.36, 0.40), (0.42, 0.55), (0.35, 0.665), (-0.35, 0.665), (-0.42, 0.55)], 0.07, 7, (SILVER, "chrome")), ([(-0.55, 0.255), (0.55, 0.255), (0.50, 0.34), (-0.50, 0.34)], 0.06, 2, (BLACK, "plain")), ([(0.56, 0.34), (0.74, 0.36), (0.70, 0.45), (0.60, 0.44)], 0.05, 2, (BLACK, "plain")), ([(-0.56, 0.34), (-0.60, 0.44), (-0.70, 0.45), (-0.74, 0.36)], 0.05, 2, (BLACK, "plain"))],
        gaps=gaps(1.42, 2.73, 3.62, 0.935, ((0.12, 0.72), (1.28, 0.72)), (0.62, 0.68, 0.985, 0.70), (0.56, 40, 0.62)),
        handles=[(2.52, 0.855), (3.46, 0.875)], mirror=(1.66, 0.955), plates=(0.44, 0.70), fin_x=-1.12, pipes=(-0.55, 0.55), fuel=(3.92, 0.83), cloth="#5a4636",
        dents=[(1.2, 3.8, 0.44, 0.09, 0.012), (0.8, 4.4, 0.70, 0.035, 0.006)],
    ), **own))


def suv():
    return car(dict(
        name="car_suv", L=4.60, W=1.87, fo=0.90, wb=2.69, r=0.365, arch=0.425, sill=0.24, shoulder=0.96, belt=1.11, roof=1.67, tumble=0.22, tyre=0.24, rims="seven", bow=0.14, clad=0.40, corner=5.0,
        body=[(0.04, 0.42), (0.0, 0.62), (0.02, 0.82), (0.12, 0.95), (0.45, 1.03), (1.05, 1.10), (1.35, 1.13), (2.6, 1.14), (3.9, 1.17), (4.42, 1.15), (4.55, 1.02), (4.59, 0.78), (4.56, 0.52)],
        under=[(4.42, 0.34), (4.0, 0.245), (0.6, 0.245), (0.16, 0.32)],
        cabin=[(1.02, 1.05), (1.32, 1.23), (1.68, 1.48), (1.98, 1.615), (2.4, 1.665), (3.2, 1.665), (3.95, 1.62), (4.20, 1.55), (4.36, 1.32), (4.48, 1.10)],
        room=(1.32, 4.30), seats=(2.15, 3.05), 
        glass=[[(1.66, 1.15), (2.52, 1.16), (2.52, 1.54), (2.12, 1.53), (1.94, 1.46)], [(2.62, 1.162), (3.48, 1.175), (3.48, 1.525), (2.62, 1.542)], [(3.58, 1.18), (4.08, 1.215), (3.94, 1.455), (3.58, 1.515)]],
        screen=(1.15, 0.69, 1.58, 0.55), back_glass=(1.23, 0.61, 1.475, 0.54),
        lamps=[("head", [(0.46, 0.83), (0.62, 0.825), (0.80, 0.845), (0.835, 0.925), (0.72, 0.93), (0.45, 0.905)], 0.07), ("fog", [(0.62, 0.52), (0.74, 0.53), (0.74, 0.60), (0.62, 0.59)], 0.05),
               ("tail", [(0.50, 1.00), (0.70, 1.00), (0.84, 1.02), (0.85, 1.13), (0.76, 1.20), (0.70, 1.10), (0.50, 1.075)], 0.03)],
        grilles=[([(-0.38, 0.66), (0.38, 0.66), (0.42, 0.78), (0.40, 0.915), (-0.40, 0.915), (-0.42, 0.78)], 0.07, 6, ("#33363a", "steel")), ([(-0.50, 0.40), (0.50, 0.40), (0.44, 0.54), (-0.44, 0.54)], 0.07, 3, (BLACK, "plain"))],
        gaps=gaps(1.34, 2.57, 3.52, 1.13, ((0.09, 0.955), (1.14, 0.74)), (0.72, 0.66, 1.18, 0.76), (0.76, 40, 0.80)),
        handles=[(2.38, 1.03), (3.32, 1.045)], mirror=(1.55, 1.15), plates=(0.585, 0.86), fin_x=-1.45, pipes=(), fuel=(3.98, 1.00), rails=(2.05, 4.05, 0.60),
        dents=[(1.3, 3.7, 0.62, 0.10, 0.014), (0.9, 4.3, 0.86, 0.04, 0.006)],
        extra=lambda k, c, X, front, back, side, top: (lip(k, top, X(4.16), 0.56, 0.18), skid(k, c, front, back)),
    ))


def skid(k, c, front, back):
    for s, surf in ((1, front), (-1, back)):
        p = surf(np.column_stack([np.linspace(-0.42, 0.42, 9), np.full(9, 0.355)]))
        k.tube(p + (s * 0.004, 0, 0), 0.022, "#9a9ea3", "steel", 8)


def city():
    return car(dict(
        name="car_city", L=3.60, W=1.65, fo=0.66, wb=2.30, r=0.295, arch=0.345, sill=0.18, shoulder=0.80, belt=0.95, roof=1.49, tumble=0.24, tyre=0.19, rims="dish", bow=0.24, corner=3.4,
        body=[(0.06, 0.32), (0.0, 0.48), (0.02, 0.66), (0.12, 0.80), (0.38, 0.905), (0.75, 0.965), (1.05, 0.985), (2.2, 0.99), (3.1, 1.00), (3.42, 0.95), (3.55, 0.80), (3.585, 0.60), (3.55, 0.42)],
        under=[(3.44, 0.26), (3.1, 0.185), (0.5, 0.185), (0.18, 0.22)],
        cabin=[(0.72, 0.92), (1.00, 1.08), (1.30, 1.30), (1.58, 1.435), (1.95, 1.49), (2.45, 1.475), (2.88, 1.39), (3.15, 1.24), (3.36, 1.05), (3.48, 0.88)],
        room=(1.02, 3.10), seats=(1.78, 2.55), step=0.018,
        glass=[[(1.30, 1.00), (2.20, 1.005), (2.20, 1.385), (1.74, 1.375), (1.56, 1.30)], [(2.31, 1.008), (2.95, 1.03), (2.86, 1.20), (2.66, 1.315), (2.31, 1.382)]],
        screen=(1.005, 0.60, 1.415, 0.45), back_glass=(1.08, 0.50, 1.36, 0.40),
        lamps=[("head", [(0.555 + 0.105 * math.cos(a), 0.74 + 0.10 * math.sin(a)) for a in np.linspace(0, math.tau, 12, endpoint=False)], 0.08), ("fog", [(0.54 + 0.06 * math.cos(a), 0.475 + 0.055 * math.sin(a)) for a in np.linspace(0, math.tau, 10, endpoint=False)], 0.05),
               ("tail", [(0.60 + 0.065 * math.cos(a), 0.82 + 0.105 * math.sin(a)) for a in np.linspace(0, math.tau, 10, endpoint=False)], 0.03)],
        grilles=[([(-0.34, 0.33), (0.34, 0.33), (0.30, 0.45), (-0.30, 0.45)], 0.06, 3, (BLACK, "plain")), ([(-0.26, 0.685), (0.26, 0.685), (0.26, 0.71), (-0.26, 0.71)], 0.04, 1, (SILVER, "chrome"))],
        gaps=gaps(0.98, 2.255, None, 0.97, ((0.08, 0.80), (0.86, 0.62)), (0.56, 0.44, 1.02, 0.60), (0.60, 45, 0.58)),
        handles=[(2.06, 0.885)], mirror=(1.20, 1.00), plates=(0.56, 0.68), fin=False, fin_x=0, pipes=(0.42,), fuel=(2.98, 0.84), cloth="#8a3a2c",
        dents=[(0.9, 2.6, 0.46, 0.08, 0.010)],
        extra=lambda k, c, X, front, back, side, top: band(k, c, X, side),
    ))


def band(k, c, X, side):
    """A chrome strip along the doors."""
    both(k, lambda: k.tube(k.on_surface(side, [(X(0.98), 0.60), (X(1.7), 0.605), (X(2.5), 0.60)], 0.003, 0.12), 0.009, SILVER, "chrome", 6))


MODELS = {"car": hatchback, "car_sedan": sedan, "car_suv": suv, "car_city": city}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
