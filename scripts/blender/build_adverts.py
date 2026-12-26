"""City adverts at real size (bpy 5): printed billboards, an LED wall, a poster column, a hologram kiosk.

    ~/.venvs/bpy/bin/python scripts/blender/build_adverts.py --out <scratch> [--only ad_led_screen,...]

Metres, Z up, front toward -Y. A poster is a picture painted by numbers in the colours of a fine sheet (`poster`); a lit screen is the
matter `advert` (its film is drawn by the shader, `_room` = place on the screen in heights of the screen); a hologram is `holo`.
Invented brands only.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_street import BLACK, GALV, GREEN, bolts, upright, words  # noqa: E402
from mathutils import Matrix  # noqa: E402
from real_kit import rrect, smooth_path, srgb  # noqa: E402
from sculpt_kit import Sculpt, chain, ell, smin  # noqa: E402

TAU = math.tau
STEEL, DARK = "#7f858a", "#2c3034"


# -- pictures ------------------------------------------------------------------------------------------------------------
def rgb(h):
    return np.array([int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)])


def over(img, mask, color):
    """Paint through a mask (0..1); `color` one colour or one per pixel."""
    m = np.clip(mask, 0, 1)[..., None]
    return img * (1 - m) + np.asarray(color) * m


def edge(d, w=0.006):
    """Inside of a distance, soft over `w`."""
    return np.clip(0.5 - d / w, 0, 1)


def ramp(t, *stops):
    t = np.clip(t, 0, 1) * (len(stops) - 1)
    c = np.array([rgb(s) for s in stops])
    i = np.minimum(t.astype(int), len(stops) - 2)
    return c[i] + (c[i + 1] - c[i]) * (t - i)[..., None]


def poster(k, paint, x0, x1, z0, z1, y, nx=300, nz=100):
    """The picture `paint(u, v)` (u along, in heights; v up, 0..1; returns sRGB) on a sheet facing -Y, averaged over each cell."""
    a = (x1 - x0) / (z1 - z0)
    u, v = (np.arange(nx * 3) + 0.5) / (nx * 3) * a, (np.arange(nz * 3) + 0.5) / (nz * 3)
    img = np.clip(paint(*np.meshgrid(u, v, indexing="ij")), 0, 1)
    lin = np.where(img <= 0.04045, img / 12.92, ((img + 0.055) / 1.055) ** 2.4)
    lin = lin.reshape(nx, 3, nz, 3, 3).mean((1, 3))
    X, Z = np.linspace(x0, x1, nx), np.linspace(z0, z1, nz)
    gx, gz = np.meshgrid(X, Z, indexing="ij")
    p = np.column_stack([gx.ravel(), np.full(nx * nz, y), gz.ravel()])
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(nz - 1), indexing="ij")
    q = (i * nz + j).ravel()
    k.add(p, np.column_stack([q, q + nz, q + nz + 1, q + 1]), "#ffffff", "plain", np.tile((0, -1.0, 0), (len(p), 1)), rank=0)
    k.c[-1] = lin.reshape(-1, 3)


def soda(u, v):
    """A cold bottle on red, a splash of light, bubbles."""
    c = ramp(0.5 + 0.55 * np.hypot(u - 2.05, v - 0.55), "#ff5a3a", "#d81f2a", "#8f0f1f")
    a = np.arctan2(v - 0.5, u - 2.25)
    c = over(c, 0.10 * (np.sin(a * 24) > 0), (1, 0.75, 0.55))
    wave = v - (0.16 + 0.06 * np.sin(u * 3.2) + 0.02 * np.sin(u * 9))
    c = over(c, edge(wave), rgb("#f7ede0"))
    c = over(c, edge(np.abs(wave - 0.035) - 0.010), rgb("#f2b33a"))
    x, y = u - 2.25, (v - 0.06) / 0.90  # the bottle
    w = np.interp(y, [0, 0.03, 0.30, 0.40, 0.52, 0.62, 0.80, 0.90, 0.93, 0.95, 1.0], [0.10, 0.118, 0.118, 0.105, 0.118, 0.095, 0.045, 0.042, 0.05, 0.05, 0.05])
    d = np.where((y > 0) & (y < 1), np.abs(x) - w, 1.0)
    glass = ramp((x / np.maximum(w, 1e-3) + 1) / 2, "#2a0a06", "#6a2412", "#a8441c", "#5a1a0c", "#1c0604")
    glass = over(glass, edge(np.abs(x + w * 0.62) - 0.008, 0.012) * (y < 0.9), (1, 0.86, 0.72))
    glass = over(glass, edge(np.abs(x - w * 0.72) - 0.004, 0.012) * 0.7 * (y < 0.86), (1, 0.8, 0.6))
    label = (y > 0.22) & (y < 0.46)
    glass = over(glass, label * 1.0, ramp((x / np.maximum(w, 1e-3) + 1) / 2, "#a89c88", "#fbf4e6", "#fdf8ee", "#c9bda6"))
    glass = over(glass, label * edge(np.abs(y - 0.34) - 0.045), rgb("#d81f2a"))
    glass = over(glass, (y > 0.925) * 1.0, ramp((x / 0.05 + 1) / 2, "#8a8d90", "#f4f5f6", "#9a9da0"))
    c = over(c, edge(d), glass)
    r = np.random.default_rng(4)
    for _ in range(90):  # bubbles and drops
        bx, by, br = r.uniform(1.5, 2.95), r.uniform(0.08, 1.0), r.uniform(0.004, 0.022)
        q = np.hypot(u - bx, v - by)
        c = over(c, edge(np.abs(q - br) - 0.0018, 0.004) * 0.7, (1, 0.95, 0.9))
        c = over(c, edge(np.hypot(u - bx + br * 0.35, v - by - br * 0.35) - br * 0.25, 0.004), (1, 1, 1))
    return c


def bay(u, v):
    """A bay at sunset: sky, sun and its path on the sea, islands, a beach and palms."""
    c = ramp((v - 0.42) / 0.58, "#ffd9a0", "#ff9a62", "#d85f7a", "#5a4a8a")
    s = np.hypot(u - 0.95, v - 0.52)
    c = c + np.exp(-s * 6)[..., None] * (0.35, 0.22, 0.08)
    c = over(c, edge(s - 0.085), (1, 0.96, 0.82))
    for y0, x0, w0 in ((0.72, 0.4, 0.9), (0.80, 1.9, 1.1), (0.66, 2.5, 0.7)):
        cl = np.abs(v - y0 - 0.01 * np.sin(u * 14)) - 0.018 * np.clip(1 - ((u - x0) / w0) ** 2, 0, 1)
        c = over(c, edge(cl, 0.02) * 0.55, (1, 0.78, 0.66))
    for x0, h, w0, col in ((2.1, 0.15, 0.62, "#8a5a7c"), (2.6, 0.22, 0.55, "#5c4268"), (0.1, 0.10, 0.5, "#8a5a7c")):
        hill = 0.42 + h * np.clip(1 - np.abs((u - x0) / w0) ** 1.7, 0, 1) * (1 + 0.10 * np.sin(u * 23) + 0.05 * np.sin(u * 61))
        c = over(c, edge(v - hill) * (v > 0.42), rgb(col))
    sea = ramp((0.42 - v) / 0.34, "#ffb27a", "#4f8ba0", "#1c6d84")
    sea = sea + (np.sin(v * 420 + 3 * np.sin(u * 9)) * 0.03)[..., None]
    sea = over(sea, np.exp(-((u - 0.95) / (0.05 + (0.42 - v) * 0.5)) ** 2) * (0.5 + 0.5 * np.sin(v * 260 + np.sin(u * 40) * 2)), (1, 0.88, 0.62))
    c = np.where((v < 0.42)[..., None], sea, c)
    shore = 0.10 + 0.05 * np.sin(u * 1.7 + 0.6)
    c = over(c, edge(v - shore - 0.012), (1, 0.97, 0.92))
    c = over(c, edge(v - shore), ramp(v / 0.16, "#b98a5a", "#f0cf9c"))
    for x0, h, lean in ((2.42, 0.62, 0.10), (2.72, 0.74, -0.08)):
        t = np.clip((v - 0.06) / h, 0, 1)
        c = over(c, edge(np.abs(u - x0 - lean * t ** 2) - (0.014 - 0.006 * t)) * (v > 0.05) * (v < 0.06 + h), rgb("#2c1c1c"))
        px, py = u - x0 - lean, v - 0.06 - h
        for i in range(9):
            a = -0.5 + i * (math.pi + 1.0) / 8
            q = np.clip((px * math.cos(a) + py * math.sin(a)) / 0.25, 0, 1)
            off = -px * math.sin(a) + py * math.cos(a) + 0.16 * q ** 2 * math.cos(a) * 1.0
            c = over(c, edge(np.abs(off) - 0.020 * np.sin(np.pi * np.clip(q, 0.02, 1)) * (0.6 + 0.4 * (np.sin(q * 70) > 0))) * (q > 0) * (q < 1), rgb("#1d2a22"))
    return c


def record(u, v):
    """A record on midnight blue, the grooves catching the light, the arm of the player."""
    c = ramp(0.4 + 0.5 * np.hypot(u - 2.2, v - 0.5), "#2b3f7a", "#182350", "#0a0f28")
    x, y = u - 2.2, v - 0.48
    r, a = np.hypot(x, y), np.arctan2(y, x)
    c = over(c, edge(np.hypot(x - 0.03, y + 0.035) - 0.43, 0.10) * 0.6, (0.01, 0.01, 0.03))
    vinyl = 0.05 + 0.03 * (np.sin(r * 520) > 0)
    shine = np.abs(np.cos(a - 0.7)) ** 26 * 0.42 + np.abs(np.cos(a - 2.0)) ** 40 * 0.22
    disc = (vinyl + shine * (0.7 + 0.3 * np.sin(r * 300)))[..., None] * (0.95, 0.97, 1.05)
    disc = over(disc, edge(r - 0.150), ramp((y + 0.15) / 0.3, "#f0603a", "#f7b23c"))
    disc = over(disc, edge(np.abs(r - 0.115) - 0.003), rgb("#5a1c14"))
    disc = over(disc, edge(r - 0.012), rgb("#e8e8ea"))
    c = over(c, edge(r - 0.42), disc)
    for (x0, y0, x1, y1, w) in ((2.86, 0.86, 2.74, 0.42, 0.011), (2.74, 0.42, 2.50, 0.30, 0.011), (2.52, 0.31, 2.46, 0.28, 0.022)):
        d = np.array([x1 - x0, y1 - y0])
        t = np.clip(((u - x0) * d[0] + (v - y0) * d[1]) / (d @ d), 0, 1)
        q = np.hypot(u - x0 - d[0] * t, v - y0 - d[1] * t)
        c = over(c, edge(q - w), (0.55 + 0.4 * np.clip(1 - q / w, 0, 1))[..., None] * np.array([1, 1, 1.02]))
    c = over(c, edge(np.hypot(u - 2.86, v - 0.86) - 0.055), ramp((v - 0.80) / 0.12, "#5c6068", "#e6e8ec"))
    return c


def ibeam(k, x, y, z0, z1, w=0.26, color=STEEL):
    for s in (-1, 1):
        k.box((x, y + s * w / 2, (z0 + z1) / 2), (w * 0.8, 0.016, z1 - z0), color, "steel", 0.002)
    k.box((x, y, (z0 + z1) / 2), (0.012, w, z1 - z0), color, "steel", 0)


def billboard(name, paint, lines):
    """Printed billboard, 12 x 4 m, its foot at 3.6 m: a steel frame on three columns, a walkway with a rail, four lamps on arms."""
    k = Sculpt(61)
    W, Z0, Z1 = 12.0, 3.6, 7.6
    zc = (Z0 + Z1) / 2
    for x in (-4.0, 0, 4.0):
        k.box((x, 0.55, 0.10), (1.0, 1.0, 0.22), "#a8a49a", "stone", 0.03)
        k.box((x, 0.55, 0.225), (0.50, 0.50, 0.03), STEEL, "steel", 0.004)
        bolts(k, [(x + a * 0.19, 0.55 + b * 0.19, 0.24) for a in (-1, 1) for b in (-1, 1)], 0.022)
        ibeam(k, x, 0.55, 0.24, Z1 - 0.15, 0.34)
        for z in (Z0 + 0.5, Z1 - 0.6):
            k.bar((x, 0.40, z), (x, 0.10, z), 0.04, STEEL, "steel", 8)
    for z in np.linspace(Z0 + 0.3, Z1 - 0.3, 4):
        k.box((0, 0.13, z), (W - 0.2, 0.06, 0.12), STEEL, "steel", 0.003)
    for x in np.linspace(-W / 2 + 0.3, W / 2 - 0.3, 13):
        k.box((x, 0.075, zc), (0.05, 0.05, Z1 - Z0 - 0.1), STEEL, "steel", 0.002)
    for a, b in ((-4, 0), (0, 4)):
        k.bar((a, 0.72, 1.0), (b, 0.72, Z0 - 0.2), 0.018, STEEL, "steel", 6)
        k.bar((b, 0.72, 1.0), (a, 0.72, Z0 - 0.2), 0.018, STEEL, "steel", 6)
    k.box((0, 0.035, zc), (W, 0.02, Z1 - Z0), "#6a6f73", "steel", 0)
    poster(k, paint, -W / 2, W / 2, Z0, Z1, 0.020)
    f = 0.14
    for x, z, w, h in ((0, Z1 + f / 2, W + 2 * f, f), (0, Z0 - f / 2, W + 2 * f, f), (-W / 2 - f / 2, zc, f, Z1 - Z0), (W / 2 + f / 2, zc, f, Z1 - Z0)):
        k.box((x, 0.0, z), (w, 0.12, h), "#3a3f44", "paint", 0.012)
    for text, high, color, x, z in lines:
        words(k, text, high, color, upright((x, 0.016, z)))
    # the walkway and its rail
    k.box((0, -0.55, Z0 - 0.36), (W + 0.2, 0.07, 0.08), STEEL, "steel", 0.003)
    k.box((0, -0.05, Z0 - 0.36), (W + 0.2, 0.07, 0.08), STEEL, "steel", 0.003)
    for y in np.linspace(-0.50, -0.10, 9):
        k.box((0, y, Z0 - 0.31), (W + 0.2, 0.006, 0.03), "#8d9398", "steel", 0)
    for x in np.linspace(-W / 2, W / 2, 9):
        k.bar((x, -0.57, Z0 - 0.36), (x, -0.57, Z0 + 0.62), 0.016, "#8d9398", "steel", 6)
        k.bar((x, 0.38, Z0 - 0.75), (x, -0.55, Z0 - 0.40), 0.022, STEEL, "steel", 6)
    for z in (Z0 + 0.12, Z0 + 0.62):
        k.bar((-W / 2, -0.57, z), (W / 2, -0.57, z), 0.014, "#8d9398", "steel", 6)
    for x in (-4.5, -1.5, 1.5, 4.5):  # lamps on arms over the top
        p = smooth_path([(x, 0.10, Z1 + 0.10), (x, -0.10, Z1 + 0.62), (x, -0.80, Z1 + 0.82), (x, -1.45, Z1 + 0.70)], 6)
        k.tube(p, 0.022, DARK, "paint", 8)
        at = Matrix.Translation((x, -1.52, Z1 + 0.62)) @ Matrix.Rotation(math.radians(-38), 4, "X")
        keep, k.at = k.at.copy(), at
        k.box((0, 0, 0.03), (0.62, 0.20, 0.09), DARK, "paint", 0.02)
        k.box((0, 0, -0.018), (0.56, 0.15, 0.006), "#ffe9c4", "lamp", 0.002)
        k.at = keep
    for y in (0.80,):  # a ladder up the middle column
        for s in (-0.2, 0.2):
            k.bar((s, y, 0.6), (s, y, Z0 + 0.5), 0.014, "#8d9398", "steel", 6)
        for z in np.arange(0.7, Z0 + 0.5, 0.28):
            k.bar((-0.2, y, z), (0.2, y, z), 0.010, "#8d9398", "steel", 5)
    return k.finish(name, 0.6, 0.7, 24, ground=True)


def ad_billboard():
    return billboard("ad_billboard", soda, [("ZINGO", 1.15, "#fdf6ea", -2.6, 5.95), ("LE SODA QUI CHANTE", 0.34, "#f7c14a", -2.6, 4.92)])


def ad_billboard_travel():
    return billboard("ad_billboard_travel", bay, [("BAIE D'AZUR", 0.80, "#fffaf0", -0.6, 6.75), ("3 H DE VOL", 0.32, "#7a2f4c", -0.6, 6.06)])


def ad_billboard_car():
    return billboard("ad_billboard_car", record, [("NUIT VINYLE", 0.72, "#fff4dc", -2.45, 5.95), ("21 JUIN - KIOSQUE DU PARC", 0.30, "#f7b23c", -2.55, 5.05)])


def screen(k, corners, uv, rank=0):
    v = [np.asarray(c, float) for c in corners]
    k.add(np.array(v), [(0, 1, 2, 3)], "#0a0c10", "advert", room=np.array(uv, float), rank=rank)


def ad_led_screen():
    """LED wall, 14 x 8 m, its top at 14 m: a cabinet of 7 x 4 modules in a frame, a lattice behind, one tapered column, a walkway, a ladder."""
    k = Sculpt(67)
    W, H, Z0 = 14.0, 8.0, 6.0
    zc = Z0 + H / 2
    k.box((0, 0.6, 0.2), (3.0, 3.0, 0.42), "#a8a49a", "stone", 0.05)
    k.lathe([(0.40, 0.95), (0.46, 0.95), (0.46, 0.62)], (0, 0.6, 0), STEEL, "steel", "Z", 40)
    bolts(k, [(0.80 * math.cos(a), 0.6 + 0.80 * math.sin(a), 0.46) for a in np.linspace(0, TAU, 16, endpoint=False)], 0.035)
    for i in range(8):
        a = TAU * i / 8
        k.plate(np.array([(0.55, 0), (0.88, 0), (0.55, 0.55)]), 0.02, STEEL, "steel", Matrix.Translation((0, 0.6, 0.46)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"))
    k.lathe([(0.46, 0.60), (Z0 + 1.2, 0.46)], (0, 0.6, 0), "#5c6266", "paint", "Z", 40)
    k.box((0, 0.60, Z0 + 0.6), (9.5, 0.55, 0.60), STEEL, "steel", 0.02)
    k.box((0, 0.60, Z0 + 5.0), (9.5, 0.45, 0.45), STEEL, "steel", 0.02)
    k.lathe([(Z0 + 1.0, 0.46), (Z0 + 5.4, 0.36), (Z0 + 5.42, 0.0)], (0, 0.6, 0), "#5c6266", "paint", "Z", 32)
    k.box((0, 0.16, zc), (W + 0.36, 0.34, H + 0.36), "#25282c", "paint", 0.03)
    for x in np.linspace(-W / 2, W / 2, 8):
        k.bar((x, 0.50, Z0 + 0.1), (x, 0.50, Z0 + H - 0.1), 0.045, STEEL, "steel", 8)
        k.bar((x, 0.34, Z0 + 0.2), (x, 0.50, Z0 + 0.2), 0.03, STEEL, "steel", 6)
        k.bar((x, 0.34, Z0 + H - 0.2), (x, 0.50, Z0 + H - 0.2), 0.03, STEEL, "steel", 6)
    xs = np.linspace(-W / 2, W / 2, 8)
    for a, b in zip(xs, xs[1:]):
        k.bar((a, 0.52, Z0 + 0.2), (b, 0.52, zc), 0.025, STEEL, "steel", 6)
        k.bar((b, 0.52, zc), (a, 0.52, Z0 + H - 0.2), 0.025, STEEL, "steel", 6)
    for i in range(6):
        for z in (Z0 + 1.6, Z0 + 5.9):  # fans of the cabinet
            k.box((-W / 2 + 1.0 + i * 2.4, 0.345, z), (0.70, 0.05, 0.70), "#1a1c1f", "paint", 0.02)
            for j in range(8):
                k.box((-W / 2 + 1.0 + i * 2.4, 0.375, z - 0.28 + j * 0.08), (0.62, 0.02, 0.012), "#3a3e42", "steel", 0)
    # the lit face, module by module with a hair of dark between them
    nx, nz = 7, 4
    for i in range(nx):
        for j in range(nz):
            x0, x1 = -W / 2 + W * i / nx + 0.004, -W / 2 + W * (i + 1) / nx - 0.004
            z0, z1 = Z0 + H * j / nz + 0.004, Z0 + H * (j + 1) / nz - 0.004
            screen(k, [(x0, -0.022, z0), (x1, -0.022, z0), (x1, -0.022, z1), (x0, -0.022, z1)], [(x0 / H, (z0 - Z0) / H), (x1 / H, (z0 - Z0) / H), (x1 / H, (z1 - Z0) / H), (x0 / H, (z1 - Z0) / H)])
    for x, z, w, h in ((0, Z0 + H + 0.11, W + 0.44, 0.22), (0, Z0 - 0.11, W + 0.44, 0.22), (-W / 2 - 0.11, zc, 0.22, H), (W / 2 + 0.11, zc, 0.22, H)):
        k.box((x, -0.03, z), (w, 0.14, h), "#33373b", "paint", 0.02)
    words(k, "ECLAT", 0.13, "#d8dcdf", upright((0, -0.101, Z0 - 0.11)))
    for y in (-0.15, -0.80):
        k.box((0, y, Z0 - 0.50), (W + 0.4, 0.07, 0.10), STEEL, "steel", 0.003)
    for y in np.linspace(-0.74, -0.20, 10):
        k.box((0, y, Z0 - 0.44), (W + 0.4, 0.006, 0.03), "#8d9398", "steel", 0)
    for x in np.linspace(-W / 2, W / 2, 11):
        k.bar((x, -0.82, Z0 - 0.5), (x, -0.82, Z0 + 0.55), 0.018, "#8d9398", "steel", 6)
        k.bar((x, 0.32, Z0 - 0.15), (x, -0.80, Z0 - 0.52), 0.025, STEEL, "steel", 6)
    for z in (Z0 + 0.05, Z0 + 0.55):
        k.bar((-W / 2, -0.82, z), (W / 2, -0.82, z), 0.016, "#8d9398", "steel", 6)
    for s in (-0.22, 0.22):
        k.bar((s, 1.25, 1.2), (s, 1.18, Z0 + 0.3), 0.018, "#8d9398", "steel", 6)
    for z in np.arange(1.3, Z0 + 0.3, 0.28):
        k.bar((-0.22, 1.23, z), (0.22, 1.23, z), 0.012, "#8d9398", "steel", 5)
    for z in np.arange(2.8, Z0 + 0.3, 0.7):  # its safety hoops
        a = np.linspace(-0.2, math.pi + 0.2, 14)
        k.tube(np.column_stack([0.36 * np.cos(a), 1.25 + 0.62 * np.sin(a), np.full(14, z)]), 0.010, "#8d9398", "steel", 5)
    return k.finish("ad_led_screen", 0.6, 0.9, 24, ground=True)


def ad_column():
    """Poster column, 4.4 m: green cast iron, a round lit screen between ribs, a frieze, a scalloped canopy, an onion dome and its spike."""
    k = Sculpt(71)
    G, G2, GOLD = GREEN, "#2a4c3c", "#b08a3c"
    k.lathe([(0, 0.70), (0.10, 0.70), (0.13, 0.67), (0.30, 0.665), (0.34, 0.70), (0.40, 0.70), (0.43, 0.65), (0.50, 0.62), (0.52, 0.60)], (0, 0, 0), G, "cast", "Z", 64)
    for i in range(24):
        a = TAU * i / 24
        k.box((0.668 * math.cos(a), 0.668 * math.sin(a), 0.22), (0.02, 0.10, 0.11), G2, "cast", 0.008, ("Z", math.degrees(a)))
    n, r, z0, z1 = 96, 0.565, 0.56, 3.02
    a = np.linspace(0, TAU, n + 1)
    c = np.column_stack([r * np.cos(a), r * np.sin(a)])
    h = z1 - z0
    v = np.vstack([np.column_stack([c, np.full(n + 1, z)]) for z in (z0, z1)])
    arc = (a * 3 / TAU % 1.0)  # three films round the column
    m = n // 3
    for t in range(3):
        i = np.arange(t * m, (t + 1) * m + 1)
        s = (i - i[0]) / m - 0.5
        wide = TAU * r / 3 / h
        p = np.vstack([np.column_stack([c[i], np.full(len(i), z)]) for z in (z0, z1)])
        L = len(i)
        k.add(p, [(q, q + 1, L + q + 1, L + q) for q in range(L - 1)], "#0a0c10", "advert", room=np.vstack([np.column_stack([s * wide, np.full(L, float(j))]) for j in (0, 1)]), rank=0)
    for t in range(6):
        b = TAU * t / 6
        e = np.array([math.cos(b), math.sin(b)])
        w = 0.09 if t % 2 == 0 else 0.014
        if t % 2 == 0:
            k.box((*(e * 0.585), (z0 + z1) / 2), (0.05, w, h), G, "cast", 0.012, ("Z", math.degrees(b)))
            k.box((*(e * 0.612), (z0 + z1) / 2), (0.012, w * 0.4, h - 0.2), GOLD, "steel", 0.004, ("Z", math.degrees(b)))
    k.lathe([(0.50, 0.62), (0.555, 0.60), (0.58, 0.57)], (0, 0, 0), G2, "cast", "Z", 64)
    k.lathe([(3.00, 0.57), (3.03, 0.615), (3.08, 0.625), (3.10, 0.60), (3.36, 0.60), (3.38, 0.63), (3.42, 0.66), (3.46, 0.78), (3.50, 0.84), (3.54, 0.84), (3.56, 0.80), (3.62, 0.62), (3.66, 0.56)], (0, 0, 0), G, "cast", "Z", 72)
    for i in range(16):
        b = TAU * i / 16
        k.lathe([(0.0, 0.034), (0.02, 0.026)], (0, 0, 0), GOLD, "steel", "Z", 3) if False else None
        k.dome((0.605 * math.cos(b), 0.605 * math.sin(b), 3.23), (0.05, 0.05, 0.022), GOLD, "steel", 16, 4, (math.cos(b), math.sin(b), 0))
    for i in range(32):  # the lace under the canopy
        b = TAU * (i + 0.5) / 32
        o = np.vstack([[(-0.075, 0), ], np.column_stack([0.075 * np.cos(np.linspace(math.pi, TAU, 9)), 0.09 * np.sin(np.linspace(math.pi, TAU, 9)) - 0.01]), [(0.075, 0)]])
        k.plate(o[1:-1], 0.012, G2, "cast", upright((0.80 * math.cos(b), 0.80 * math.sin(b), 3.49), (math.cos(b), math.sin(b), 0)), (np.column_stack([0.022 * np.cos(np.linspace(0, TAU, 12, endpoint=False)), 0.022 * np.sin(np.linspace(0, TAU, 12, endpoint=False)) - 0.045])[::-1],))
    z = np.linspace(0, 1, 16)
    prof = [(3.64 + 0.62 * t, 0.55 * (1 - t) ** 0.55 * (1 + 0.55 * math.sin(math.pi * t) * (1 - t)) + 0.02) for t in z]
    m2 = 64
    b = np.linspace(0, TAU, m2, endpoint=False)
    v = np.vstack([np.column_stack([q * (1 + 0.03 * np.abs(np.sin(b * 8))) * np.cos(b), q * (1 + 0.03 * np.abs(np.sin(b * 8))) * np.sin(b), np.full(m2, zz)]) for zz, q in prof])
    k.add(v, [(j * m2 + i, j * m2 + (i + 1) % m2, (j + 1) * m2 + (i + 1) % m2, (j + 1) * m2 + i) for j in range(15) for i in range(m2)], G2, "cast")
    k.lathe([(4.24, 0.05), (4.27, 0.075), (4.31, 0.05), (4.34, 0.03), (4.40, 0.045), (4.46, 0.02), (4.62, 0.0)], (0, 0, 0), GOLD, "steel", "Z", 24)
    return k.finish("ad_column", 0.65, 0.35, 28, ground=True)


def ad_hologram():
    """Hologram kiosk, 4.4 m: a round steel plinth with a lit ring, lenses in black glass, a dancer and two rings of light above."""
    k = Sculpt(73)
    k.lathe([(0, 1.20), (0.06, 1.20), (0.08, 1.17), (0.08, 1.02), (0.10, 1.0), (0.62, 0.94), (0.66, 0.97), (0.72, 0.97), (0.76, 0.93), (0.78, 0.80)], (0, 0, 0), "#a9afb4", "steel", "Z", 80)
    k.lathe([(0.655, 0.978), (0.725, 0.978)], (0, 0, 0), "#9aeeff", "lamp", "Z", 80)
    k.lathe([(0.775, 0.93), (0.785, 0.80), (0.80, 0.78), (0.80, 0.0)], (0, 0, 0), "#0b0d10", "chrome", "Z", 64)
    for i in range(12):
        a = TAU * i / 12
        k.dome((0.64 * math.cos(a), 0.64 * math.sin(a), 0.80), (0.055, 0.055, 0.03), "#bff4ff", "lamp", 16, 4)
        k.lathe([(0.80, 0.075), (0.82, 0.070), (0.82, 0.055)], (0.64 * math.cos(a), 0.64 * math.sin(a), 0), "#6d7378", "steel", "Z", 20)
        k.box((0.985 * math.cos(a), 0.985 * math.sin(a), 0.36), (0.012, 0.02, 0.46), "#5f656a", "steel", 0.002, ("Z", math.degrees(a)))
    k.plate(rrect(0, 0, 0.42, 0.26, 0.02), 0.012, "#0c1418", "screen", upright((0, -1.005, 0.38)))
    words(k, "TOUCHER", 0.05, "#9aeeff", upright((0, -1.012, 0.38)))
    # the dancer, on one foot, arms like a crescent
    z = 1.55
    P0 = lambda *p: np.array(p, float) + (0, 0, z)
    limbs = [
        [(*P0(0.02, 0, 0.06), 0.030), (*P0(0.0, 0.02, 0.12), 0.036), (*P0(0.0, 0.0, 0.50), 0.052), (*P0(0.02, -0.02, 0.56), 0.052), (*P0(0.03, 0.0, 0.98), 0.085)],
        [(*P0(0.0, 0.02, 0.10), 0.030), (*P0(0.03, -0.10, 0.02), 0.022)],
        [(*P0(0.05, 0.0, 1.00), 0.088), (*P0(0.30, -0.10, 1.12), 0.062), (*P0(0.44, -0.12, 1.14), 0.054), (*P0(0.80, 0.0, 1.22), 0.036), (*P0(0.95, 0.03, 1.27), 0.020)],
        [(*P0(0.10, 0, 1.48), 0.045), (*P0(0.26, -0.03, 1.62), 0.036), (*P0(0.30, -0.04, 1.86), 0.028), (*P0(0.22, -0.05, 2.06), 0.022)],
        [(*P0(-0.12, 0, 1.47), 0.045), (*P0(-0.34, -0.02, 1.48), 0.036), (*P0(-0.58, -0.05, 1.58), 0.028), (*P0(-0.70, -0.06, 1.70), 0.020)],
        [(*P0(0, 0, 1.50), 0.045), (*P0(-0.01, 0, 1.62), 0.040)],
    ]
    def body(P):
        d = ell(P, P0(0.02, 0, 1.05), (0.145, 0.115, 0.12))
        d = smin(d, ell(P, P0(0.0, 0.0, 1.20), (0.105, 0.080, 0.16)), 0.06)
        d = smin(d, ell(P, P0(-0.01, 0.0, 1.38), (0.145, 0.095, 0.13)), 0.06)
        for q in limbs:
            d = smin(d, chain(P, q), 0.035)
        d = smin(d, ell(P, P0(-0.03, -0.01, 1.76), (0.082, 0.098, 0.115)), 0.02)
        d = smin(d, ell(P, P0(-0.05, 0.10, 1.84), (0.05, 0.05, 0.05)), 0.02)
        r = np.hypot(P[:, 0] - 0.02, P[:, 1])  # the skirt, a wheel with waves
        a = np.arctan2(P[:, 1], P[:, 0])
        s = np.abs(P[:, 2] - z - 1.06 + (r - 0.12) * 0.12 - 0.05 * np.sin(a * 9) * np.clip(r - 0.15, 0, 1) * 2.2) - 0.012
        return smin(d, np.maximum(s, r - 0.52 - 0.02 * np.sin(a * 9)), 0.02)
    k.put(k.solid(body, (-0.85, -0.65, z - 0.1), (1.05, 0.65, z + 2.2), 0.016, 0.35), "#7fe8ff", "holo", rank=0)
    t = np.linspace(0, TAU, 73)
    for r, zz, tx, w in ((1.05, 2.45, 0.24, 0.018), (0.92, 3.05, -0.30, 0.014)):
        k.tube(np.column_stack([r * np.cos(t), r * np.sin(t), zz + tx * r * np.sin(t)]), w, "#7fe8ff", "holo", 8, False)
        for i in range(24):
            b = TAU * i / 24
            k.dome((r * math.cos(b), r * math.sin(b), zz + tx * r * math.sin(b)), (0.035,) * 3, "#7fe8ff", "holo", 8, 3)
    return k.finish("ad_hologram", 0.6, 0.35, 24, ground=True)


MODELS = {f.__name__: f for f in (ad_billboard, ad_billboard_travel, ad_billboard_car, ad_led_screen, ad_column, ad_hologram)}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
