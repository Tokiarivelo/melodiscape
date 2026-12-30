"""What drives boats, trains and aircraft (bpy 5), part by part as `mech_kit.py` does for cars: ship's gearbox, shaft, screw and rudder, the tall engine of a
cargo ship, a flat four, a turboprop, the core of a jet, the turbine and gearbox of a helicopter, the motor bogie of a metro.

Each is drawn round its own shaft: along X, the way it pushes toward +X. Metres; `Mech.sized` puts it at its place.
"""

from __future__ import annotations

import math

import numpy as np
from mech_kit import (
    ALU, BEHIND, BELOW, BLACK, BLUE, BRASS, COAT, COPPER, DOWN, HOT, IRON, RED, RUBBER, SATIN, SCREW, SIDE, SIDE_SCREW, STEEL, YELLOW, ZINC, AHEAD, CRADLE, Mech,
    around, circle, gear, rect,
)

TAU = math.tau
BRONZE = "#c08a45"


def ring_of_bolts(k: Mech, x: float, r: float, n: int, size: float, way: int = 1, y: float = 0.0, z: float = 0.0) -> None:
    for a in np.arange(n) * TAU / n:
        k.bolt((x, y + math.cos(a) * r, z + math.sin(a) * r), (way, 0, 0), size, size * 1.1)


def flange(k: Mech, x: float, r: float, thick: float = 0.02, color: str = ZINC) -> None:
    k.lathe([(x - thick, 0.0), (x - thick, r), (x + thick, r), (x + thick, 0.0)], (0, 0, 0), color, "steel", "X", 28)


# -- boats ----------------------------------------------------------------------------------------------------------------
def screw(k: Mech, r: float, blades: int = 4, color: str = BRONZE, hub: float = 0.17) -> None:
    """A ship's propeller at the origin, its boss along X; wide blades that twist."""
    k.lathe([(-r * 0.36, 0.0), (-r * 0.30, r * hub * 0.45), (-r * 0.12, r * hub), (r * 0.14, r * hub * 1.05), (r * 0.16, r * hub * 0.9), (r * 0.16, 0.0)], (0, 0, 0), color, "chrome", "X", 28)
    for i in range(blades):
        a = i * TAU / blades
        u, w = np.array([0, math.cos(a), math.sin(a)]), np.array([0, -math.sin(a), math.cos(a)])
        rows = []
        for q in np.linspace(hub * 0.8, 1.0, 12):
            chord = r * (0.62 if blades < 4 else 0.50) * math.sin(math.pi * min(1, 0.22 + 0.76 * q)) ** 0.75 * (1 - 0.72 * max(0, (q - 0.82) / 0.18) ** 2)
            twist = math.atan2(0.62, TAU * max(q, 0.2) * 0.72)
            lay = w * math.cos(twist) + np.array([1, 0, 0]) * math.sin(twist)
            skew = w * r * 0.16 * q**2
            thick = r * 0.030 * (1.15 - q)
            nose = np.cross(u, lay)
            c = np.linspace(-0.5, 0.5, 9)
            rows.append(np.vstack([u * q * r + skew + lay * e * chord + nose * thick * (1 - (2 * e) ** 2) for e in c] + [u * q * r + skew + lay * e * chord - nose * thick * (1 - (2 * e) ** 2) for e in c[::-1][1:-1]]))
        rr = np.array(rows)
        n, m = rr.shape[:2]
        f = [(j * m + b, j * m + (b + 1) % m, (j + 1) * m + (b + 1) % m, (j + 1) * m + b) for j in range(n - 1) for b in range(m)]
        v = rr.reshape(-1, 3)
        q = v[np.array(f)]
        out = (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * (q.mean(1) - np.repeat(rr.mean(1), m, 0)[: len(f)])).sum()
        k.add(v, f if out > 0 else [e[::-1] for e in f], color, "chrome")


def trestle(k: Mech, x: float, y: float, top: float, floor: float, long: float, wide: float, r: float = 0.022) -> None:
    """What an engine is put together on, in the workshop; it goes once the frame is there to take it."""
    k.part(CRADLE)
    high = top - floor
    for q in (-1, 1):
        k.bar((x - long / 2, y + q * wide / 2, top), (x + long / 2, y + q * wide / 2, top), r, YELLOW, "paint", 10)
        for p in (-1, 1):
            foot = (x + p * (long / 2 + high * 0.07), y + q * (wide / 2 + high * 0.10), floor)
            k.bar((x + p * long * 0.42, y + q * wide / 2, top), foot, r, YELLOW, "paint", 10)
            k.box((foot[0], foot[1], floor + r * 0.4), (r * 5, r * 5, r * 0.8), YELLOW, "paint", r * 0.2)
    for p in (-1, 1):
        k.bar((x + p * long * 0.42, y - wide / 2, top), (x + p * long * 0.42, y + wide / 2, top), r, YELLOW, "paint", 10)
        k.bar((x + p * (long * 0.44 + high * 0.035), y - wide / 2 - high * 0.05, top - high / 2), (x + p * (long * 0.44 + high * 0.035), y + wide / 2 + high * 0.05, top - high / 2), r * 0.7, YELLOW, "paint", 10)


def reducer(k: Mech, x: float, s: float = 1.0) -> float:
    """The ship's gearbox behind an engine whose flywheel is at `x`: housing, cooler, flange. Answers the x of the flange."""
    k.part(BEHIND, runs="x")
    k.across(gear(0, 0, 0.138, 96, 0.004), x - 0.022, 0.012, ZINC, "steel")
    k.part(BEHIND)
    k.lathe([(x - 0.004, 0.155), (x - 0.02, 0.158), (x - 0.10, 0.128), (x - 0.12, 0.12)], (0, 0, 0), COAT, "cast", "X", 36)
    k.box((x - 0.21, 0, -0.03), (0.20, 0.27, 0.31), COAT, "cast", 0.03)
    for a in np.linspace(x - 0.14, x - 0.28, 4):
        k.box((a, 0, -0.03), (0.010, 0.285, 0.325), COAT, "cast", 0.004)
    k.part(SIDE)
    k.lathe([(x - 0.30, 0.0), (x - 0.295, 0.04), (x - 0.11, 0.04), (x - 0.105, 0.0)], (0, 0.175, 0.07), BRASS, "steel", "X", 20)
    k.curve([(x - 0.11, 0.175, 0.07), (x - 0.02, 0.19, 0.08), (x + 0.10, 0.18, 0.05)], 0.012, COPPER, "steel", 10)
    k.part(BEHIND, runs="x")
    k.lathe([(x - 0.31, 0.0), (x - 0.31, 0.055), (x - 0.35, 0.055), (x - 0.35, 0.078), (x - 0.372, 0.078), (x - 0.372, 0.0)], (0, 0, -0.06), ZINC, "steel", "X", 28)
    ring_of_bolts(k, x - 0.372, 0.062, 6, 0.008, -1, 0, -0.06)
    del s
    return x - 0.372


def shaft_line(k: Mech, a, b, r: float, color: str = STEEL, bearings: int = 2, tube: float = 0.35) -> None:
    """From the gearbox `a` to the screw `b`: coupling, shaft, bearings on their blocks, the tube through the hull and its gland."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    at = lambda q: a + (b - a) * q
    long = np.linalg.norm(b - a)
    k.part(BEHIND, runs="x")
    e = r * 1.2 / long
    k.tube([a, at(e), at(e * 1.01), at(1)], [r * 2.1, r * 2.1, r, r], color, "chrome", 24)
    for i in range(bearings):
        q = (0.12 + (1 - tube - 0.18) * (i + 0.5) / bearings)
        p = at(q)
        k.part(DOWN)
        k.box(p + (0, 0, -r * 0.4), (r * 3.2, r * 5.0, r * 3.4), COAT, "cast", r * 0.3)
        k.lathe([(-r * 1.4, r * 1.9), (r * 1.4, r * 1.9)], p, COAT, "cast", "X", 24)
        k.box(p + (0, 0, -r * 2.6), (r * 3.6, r * 7.0, r * 1.0), COAT, "cast", r * 0.2)
        k.lathe([(r * 1.9, r * 0.35), (r * 2.8, r * 0.35), (r * 2.8, 0)], p, BRASS, "steel", "Z", 10)
    k.part(BEHIND)
    k.tube([at(1 - tube), at(1 - tube + 0.02), at(1 - tube + 0.021), at(0.985)], [r * 2.3, r * 2.3, r * 1.6, r * 1.6], BRONZE, "steel", 24)


def rudder(k: Mech, x: float, y: float, z0: float, z1: float, chord: float, top: float, color: str, tiller: float = 0.0) -> None:
    """A blade hung on its stock, `x` the axis; the stock goes up to `top`, with its quadrant."""
    t = np.linspace(0, math.pi, 12)
    prof = np.vstack([np.column_stack([chord * (0.24 - 0.5 * (1 - np.cos(t))), chord * 0.085 * np.sin(t) ** 0.8 * (1.0 - 0.35 * (1 - np.cos(t)) / 2)]), np.column_stack([chord * (0.24 - 0.5 * (1 - np.cos(t[::-1][1:-1]))), -chord * 0.085 * np.sin(t[::-1][1:-1]) ** 0.8 * (1.0 - 0.35 * (1 - np.cos(t[::-1][1:-1])) / 2)])])
    k.part(BEHIND)
    k.flat(prof[::-1] + (x, y), (z0 + z1) / 2, z1 - z0, color, "paint", (), chord * 0.02)
    k.part(DOWN)
    r = chord * 0.055
    k.bar((x, y, z1 - 0.02), (x, y, top), r, ZINC, "chrome", 16)
    k.lathe([(z1 + 0.02, r * 1.9), (z1 + r * 3, r * 1.9), (z1 + r * 3, r)], (x, y, 0), BRONZE, "steel", "Z", 18)
    k.part(DOWN)
    if tiller:
        k.tube([(x, y, top - 0.02), (x + tiller * 0.4, y, top + 0.05), (x + tiller, y, top + 0.06)], [r * 1.5, r * 1.2, r * 0.9], "#a4703d", "wood", 10)
    else:
        a = np.linspace(-0.9, 0.9, 13)
        k.flat(np.vstack([[(x - r * 2, y - r * 2), (x - r * 2, y + r * 2)][::-1], np.column_stack([x + chord * 0.42 * np.cos(a), y + chord * 0.42 * np.sin(a)])]), top - r, r * 1.2, SATIN, "steel")
        for s in (-1, 1):
            k.bar((x + chord * 0.30, y + s * chord * 0.30, top - r), (x + chord * 0.95, y + s * chord * 0.34, top - r), r * 0.55, ZINC, "chrome", 10)
            k.bar((x + chord * 0.62, y + s * chord * 0.32, top - r), (x + chord * 1.25, y + s * chord * 0.35, top - r), r * 1.1, YELLOW, "paint", 14)


def nozzle(k: Mech, x: float, y: float, z: float, r: float, color: str) -> None:
    k.part(BEHIND)
    k.lathe([(-r * 0.55, r * 1.10), (-r * 0.30, r * 1.17), (r * 0.30, r * 1.30), (r * 0.52, r * 1.28), (r * 0.55, r * 1.20), (r * 0.30, r * 1.06), (0.0, r * 1.035), (-r * 0.55, r * 1.08), (-r * 0.55, r * 1.10)], (x, y, z), color, "paint", "X", 48)


def cathedral(k: Mech, n: int = 6, paint: str = "#7f9a86") -> dict:
    """The engine of a cargo ship: two strokes, as tall as a house. Its crank at the origin, `n` cylinders along X, 1 m from one to the next."""
    p, L = 1.0, n * 1.0 + 0.7
    xs = (np.arange(n) - (n - 1) / 2) * p
    k.part(DOWN)  # the bed
    k.box((0, 0, -0.62), (L, 2.5, 0.55), paint, "paint", 0.05)
    for x in np.linspace(-L / 2 + 0.2, L / 2 - 0.2, n + 1):
        for s in (-1, 1):
            k.bolt((x, s * 1.12, -0.34), (0, 0, 1), 0.06, 0.10)
    k.part(DOWN, runs="x")  # the crank
    k.tube([(-L / 2 - 0.5, 0, 0), (L / 2 + 0.2, 0, 0)], 0.22, ZINC, "chrome", 24)
    for i, x in enumerate(xs):
        for a in (i * TAU / n, i * TAU / n + math.pi):
            c = np.array([0, math.cos(a), math.sin(a)])
            for d in (-0.20, 0.20):
                k.box((x + d, c[1] * 0.18, c[2] * 0.18), (0.10, 0.34, 0.66), STEEL, "steel", 0.03, ("X", math.degrees(a) + 90))
    k.part(DOWN)  # the frame box with its doors
    for s in (-1, 1):
        k.box((0, s * 1.02, 0.75), (L, 0.08, 2.2), paint, "paint", 0.02, ("X", s * 9))
        for x in xs:
            k.box((x, s * 1.12, 0.62), (0.62, 0.05, 1.05), "#8fa996", "paint", 0.06, ("X", s * 9))
            k.lathe([(s * 1.16, 0.16), (s * 1.21, 0.14), (s * 1.21, 0.0)], (x, 0, 0.62), IRON, "cast", "Y", 18)
    for x in np.linspace(-L / 2 + 0.05, L / 2 - 0.05, n + 1):
        k.across([(-1.02, -0.34), (1.02, -0.34), (0.82, 1.85), (-0.82, 1.85)], x, 0.07, paint, "paint")
    k.part(DOWN)
    k.box((0, 0, 1.98), (L, 1.75, 0.26), paint, "paint", 0.04)
    for i, x in enumerate(xs):  # each cylinder: its jacket, its cover, its valve
        k.part(DOWN)
        k.lathe([(2.10, 0.40), (3.25, 0.40), (3.27, 0.45), (3.42, 0.45), (3.44, 0.40)], (x, 0, 0), paint, "paint", "Z", 32)
        k.lathe([(3.44, 0.43), (3.74, 0.43), (3.80, 0.36), (3.80, 0.0)], (x, 0, 0), COAT, "cast", "Z", 32)
        for a in np.arange(8) * TAU / 8:
            k.tube([(x + math.cos(a) * 0.36, math.sin(a) * 0.36, 3.70), (x + math.cos(a) * 0.36, math.sin(a) * 0.36, 3.92)], 0.032, ZINC, "steel", 8)
        k.part(DOWN)
        k.lathe([(3.80, 0.20), (4.12, 0.18), (4.14, 0.13), (4.42, 0.13), (4.44, 0.0)], (x, 0, 0), ALU, "cast", "Z", 22)
        k.curve([(x + 0.16, 0.05, 4.38), (x + 0.20, 0.42, 4.44), (x + 0.20, 0.74, 3.7), (x + 0.20, 0.86, 2.4)], 0.03, BRASS, "steel", 10)
    k.part(SIDE)  # the two great pipes: air in, gases out
    k.lathe([(-L / 2, 0.0), (-L / 2 + 0.08, 0.34), (-L / 2 + 0.25, 0.42), (L / 2 - 0.25, 0.42), (L / 2 - 0.08, 0.34), (L / 2, 0.0)], (0, -1.05, 3.95), "#b9b3a6", "steel", "X", 32)
    for x in xs:
        k.curve([(x, -0.15, 4.05), (x, -0.42, 4.08), (x, -0.72, 4.0)], 0.15, "#b9b3a6", "steel", 16)
    k.part(SIDE)
    k.lathe([(-L / 2 + 0.05, 0.0), (-L / 2 + 0.10, 0.36), (L / 2 - 0.10, 0.36), (L / 2 - 0.05, 0.0)], (0, -1.18, 2.55), paint, "paint", "X", 30)
    k.part(BEHIND)  # the turbocharger
    k.lathe([(-0.55, 0.30), (-0.50, 0.44), (-0.15, 0.52), (0.0, 0.34), (0.15, 0.50), (0.55, 0.42), (0.75, 0.42), (0.78, 0.36)], (-L / 2 - 0.75, -1.05, 3.65), ALU, "cast", "X", 32)
    k.curve([(-L / 2 - 0.55, -1.05, 4.05), (-L / 2 - 0.35, -1.05, 4.35), (-L / 2 + 0.05, -1.05, 4.2)], 0.24, "#b9b3a6", "steel", 18)
    k.part(BEHIND)
    k.curve([(-L / 2 - 1.1, -1.05, 4.0), (-L / 2 - 1.25, -1.05, 4.8), (-L / 2 - 1.3, -0.9, 6.0)], 0.30, "#aaa49a", "steel", 20)
    k.part(SIDE)  # the fuel pumps and their pipes
    for x in xs:
        k.lathe([(2.10, 0.13), (2.55, 0.13), (2.60, 0.08), (2.75, 0.08), (2.76, 0.0)], (x, 0.98, 0), BLUE, "paint", "Z", 16)
        k.curve([(x, 0.98, 2.74), (x + 0.05, 0.95, 3.4), (x + 0.10, 0.40, 3.85), (x + 0.10, 0.22, 3.86)], 0.022, ZINC, "steel", 8)
    for z, y in ((1.95, 1.0), (3.30, 0.62)):  # the galleries people walk on
        for s in (1, -1):
            k.part(SIDE)
            k.box((0, s * (y + 0.62), z), (L + 0.3, 0.80, 0.05), "#5b6168", "steel", 0.004)
            for x in np.linspace(-L / 2 - 0.1, L / 2 + 0.1, 8):
                k.bar((x, s * (y + 1.0), z), (x, s * (y + 1.0), z + 1.0), 0.022, YELLOW, "paint", 6)
            for h in (0.5, 1.0):
                k.bar((-L / 2 - 0.15, s * (y + 1.0), z + h), (L / 2 + 0.15, s * (y + 1.0), z + h), 0.022, YELLOW, "paint", 6)
    k.part(BEHIND, runs="x")  # the flywheel
    k.across(gear(0, 0, 1.05, 90, 0.05), -L / 2 - 0.35, 0.16, ZINC, "steel", [circle(math.cos(a) * 0.62, math.sin(a) * 0.62, 0.20, 18) for a in np.arange(6) * TAU / 6])
    return dict(end=-L / 2 - 0.5, L=L)


# -- aircraft -------------------------------------------------------------------------------------------------------------
def boxer(k: Mech, fire: float = -0.42) -> None:
    """A flat four cooled by the air, its crank at the origin, the propeller's flange at x = 0.34; held by its mount to the wall at x = `fire`."""
    k.part(DOWN)  # the case, in two halves
    k.box((0, 0, 0), (0.50, 0.17, 0.20), "#8f9499", "cast", 0.03)
    k.box((0, 0, 0), (0.52, 0.016, 0.24), "#9a9fa4", "cast", 0.004)
    k.lathe([(0.24, 0.075), (0.30, 0.055), (0.32, 0.05), (0.32, 0.0)], (0, 0, 0), "#8f9499", "cast", "X", 24)
    for x in np.linspace(-0.21, 0.21, 6):
        k.bolt((x, 0.008, 0.112), (0, 1, 0), 0.008, 0.012)
    k.part(AHEAD, runs="x")
    k.lathe([(0.30, 0.030), (0.332, 0.030), (0.332, 0.085), (0.345, 0.085), (0.345, 0.0)], (0, 0, 0), ZINC, "chrome", "X", 28)
    k.across(gear(0, 0, 0.165, 90, 0.004), 0.318, 0.012, IRON, "steel", [circle(math.cos(a) * 0.11, math.sin(a) * 0.11, 0.026, 14) for a in np.arange(6) * TAU / 6])
    for i, (x, s) in enumerate(((0.155, 1), (0.105, -1), (-0.075, 1), (-0.125, -1))):  # the cylinders and their fins
        k.part(SIDE)
        k.lathe([(s * 0.08, 0.062), (s * 0.23, 0.062)], (x, 0, 0), "#6d7276", "steel", "Y", 24)
        for y in np.arange(0.095, 0.232, 0.0125):
            k.lathe([(s * y, 0.055), (s * y, 0.086), (s * (y + 0.004), 0.086), (s * (y + 0.004), 0.055)], (x, 0, 0), "#7c8287", "steel", "Y", 28)
        k.part(SIDE)
        for y in np.arange(0.236, 0.316, 0.013):
            k.box((x, s * y, 0), (0.185, 0.005, 0.175), ALU, "cast", 0.002)
        k.box((x, s * 0.275, 0), (0.13, 0.09, 0.13), ALU, "cast", 0.012)
        k.box((x, s * 0.335, 0.012), (0.155, 0.040, 0.115), "#3f7fa6" if i < 0 else "#a9aeb2", "cast", 0.016)
        k.part(SIDE)
        for d in (-0.022, 0.022):
            k.bar((x + d, s * 0.075, 0.075), (x + d, s * 0.325, 0.046), 0.009, ZINC, "chrome", 10)
        k.part(SIDE_SCREW)
        for h in (0.062, -0.062):
            k.lathe([(s * 0.255, 0.012), (s * 0.290, 0.012), (s * 0.292, 0.006), (s * 0.31, 0.006)], (x - 0.075, 0, h), "#e8e6de", "plain", "Y", 10)
            k.curve([(x - 0.075, s * 0.31, h), (x - 0.12, s * 0.33, h * 1.3), (-0.22, s * 0.16, 0.09), (-0.27, s * 0.05, 0.06)], 0.005, "#3a3d42", "rubber", 7)
        k.part(BELOW)  # the pipes: air from the sump, gases to the muffler
        k.curve([(x + 0.04, s * 0.03, -0.17), (x + 0.045, s * 0.16, -0.175), (x + 0.045, s * 0.27, -0.13), (x + 0.045, s * 0.275, -0.075)], 0.020, ALU, "steel", 12)
        k.curve([(x - 0.045, s * 0.275, -0.075), (x - 0.045, s * 0.275, -0.15), (x - 0.02, s * 0.24, -0.215), (-0.10, s * 0.16, -0.235)], 0.019, HOT, "steel", 12)
    k.part(BELOW)
    k.box((0.02, 0, -0.145), (0.36, 0.20, 0.09), "#8f9499", "cast", 0.03)
    k.part(BELOW)
    k.lathe([(-0.24, 0.0), (-0.235, 0.05), (0.06, 0.05), (0.065, 0.0)], (0, 0, -0.245), HOT, "steel", "X", 22)
    k.part(BEHIND)
    k.box((-0.275, 0, 0.0), (0.05, 0.19, 0.21), ALU, "cast", 0.02)
    for s in (-1, 1):
        k.lathe([(-0.40, 0.0), (-0.395, 0.036), (-0.33, 0.045), (-0.29, 0.045)], (0, s * 0.055, 0.055), BLACK, "steel", "X", 20)
    k.lathe([(-0.40, 0.0), (-0.40, 0.036), (-0.30, 0.036)], (0, 0.0, -0.055), "#e8e4d8", "paint", "X", 20)
    k.part(SIDE)
    k.lathe([(0.02, 0.032), (0.18, 0.034), (0.20, 0.022), (0.28, 0.022), (0.28, 0.0)], (0, -0.115, -0.105), BLACK, "steel", "X", 18)
    k.lathe([(0.10, 0.042), (0.20, 0.044), (0.21, 0.030), (0.24, 0.030), (0.24, 0.0)], (0, 0.125, -0.115), ALU, "cast", "X", 20)
    k.part(BEHIND)  # the mount
    for s in (-1, 1):
        for a, b in (((-0.18, 0.09, 0.09), (fire, 0.22, 0.20)), ((-0.18, 0.09, -0.09), (fire, 0.22, -0.20)), ((-0.18, 0.09, 0.09), (fire, 0.22, -0.20)), ((fire, 0.22, 0.20), (fire, 0.22, -0.20))):
            k.bar(np.array(a) * (1, s, 1), np.array(b) * (1, s, 1), 0.011, "#e9e6da", "paint", 10)
    for z in (0.20, -0.20):
        k.bar((fire, -0.22, z), (fire, 0.22, z), 0.011, "#e9e6da", "paint", 10)


def stages(k: Mech, xs, r0, r1, blades: int = 30, color: str = "#9aa1a6") -> None:
    """A drum of short blades: a compressor or a turbine."""
    for x, a, b in zip(xs, np.broadcast_to(r0, len(xs)), np.broadcast_to(r1, len(xs))):
        for i in range(blades):
            t = i * TAU / blades
            u, w = np.array([0, math.cos(t), math.sin(t)]), np.array([0, -math.sin(t), math.cos(t)])
            c = (b - a) * 0.36
            p = [np.array([x + c * 0.6, 0, 0]) + u * a + w * c * 0.4, np.array([x - c * 0.6, 0, 0]) + u * a - w * c * 0.4, np.array([x - c * 0.7, 0, 0]) + u * b - w * c * 0.6, np.array([x + c * 0.7, 0, 0]) + u * b + w * c * 0.6]
            k.add(p, [(0, 1, 2, 3), (3, 2, 1, 0)], color, "steel")


def turboprop(k: Mech) -> None:
    """1.45 m of turbine: gears in front (+X), exhaust stubs behind them, burner, compressor, accessories at the tail."""
    k.part(AHEAD, runs="x")
    k.lathe([(0.62, 0.0), (0.62, 0.045), (0.74, 0.045), (0.74, 0.10), (0.765, 0.10), (0.765, 0.0)], (0, 0, 0), ZINC, "chrome", "X", 28)
    k.part(DOWN)
    k.lathe([(0.63, 0.05), (0.60, 0.10), (0.48, 0.15), (0.40, 0.175), (0.27, 0.185), (0.27, 0.20), (0.24, 0.20), (0.24, 0.15)], (0, 0, 0), "#8f979c", "cast", "X", 40)
    for a in np.arange(12) * TAU / 12:
        c, s = math.cos(a), math.sin(a)
        k.tube([(0.58, c * 0.108, s * 0.108), (0.28, c * 0.186, s * 0.186)], 0.008, "#8f979c", "cast", 6)
    k.part(DOWN, runs="x")
    k.lathe([(0.24, 0.05), (-0.35, 0.05)], (0, 0, 0), ZINC, "steel", "X", 20)
    stages(k, (0.06, 0.00), 0.07, 0.15, 34, "#b98f6a")
    k.part(DOWN, runs="x")
    stages(k, (-0.30, -0.36, -0.42), 0.075, (0.13, 0.14, 0.15), 28)
    k.lathe([(-0.18, 0.05), (-0.19, 0.15), (-0.21, 0.15), (-0.26, 0.07), (-0.44, 0.075)], (0, 0, 0), STEEL, "steel", "X", 28)
    k.part(BEHIND)
    k.lathe([(0.24, 0.17), (0.16, 0.20), (0.10, 0.19), (0.08, 0.175), (0.08, 0.215), (0.06, 0.215), (0.05, 0.19), (-0.13, 0.19), (-0.15, 0.215), (-0.17, 0.215), (-0.18, 0.18), (-0.24, 0.165)], (0, 0, 0), "#a8937c", "steel", "X", 40)
    ring_of_bolts(k, 0.07, 0.205, 20, 0.006)
    ring_of_bolts(k, -0.16, 0.205, 20, 0.006)
    k.part(SIDE)  # fourteen nozzles and the pipe that feeds them
    a = np.linspace(0, TAU, 43)
    k.tube(np.column_stack([np.full(43, -0.06), np.cos(a) * 0.225, np.sin(a) * 0.225]), 0.007, ZINC, "steel", 6, caps=False)
    for q in np.arange(14) * TAU / 14:
        k.tube([(-0.06, math.cos(q) * 0.185, math.sin(q) * 0.185), (-0.06, math.cos(q) * 0.232, math.sin(q) * 0.232)], 0.010, BRASS, "steel", 8)
    k.part(BEHIND)  # the cage that lets the air in
    for q in np.arange(30) * TAU / 30:
        k.bar((-0.25, math.cos(q) * 0.175, math.sin(q) * 0.175), (-0.46, math.cos(q) * 0.175, math.sin(q) * 0.175), 0.0035, "#c9ced2", "steel", 5)
    for x in (-0.25, -0.32, -0.39, -0.46):
        k.tube(np.column_stack([np.full(43, x), np.cos(a) * 0.175, np.sin(a) * 0.175]), 0.005, "#c9ced2", "steel", 6, caps=False)
    k.part(BEHIND)
    k.lathe([(-0.46, 0.19), (-0.50, 0.19), (-0.52, 0.16), (-0.60, 0.15), (-0.61, 0.0)], (0, 0, 0), "#8f979c", "cast", "X", 36)
    k.part(BEHIND)
    for y, z, r, long, col in ((0.0, 0.08, 0.055, 0.17, BLACK), (0.085, -0.03, 0.040, 0.12, ZINC), (-0.085, -0.03, 0.040, 0.13, BRASS), (0.0, -0.09, 0.035, 0.09, BLUE)):
        k.lathe([(-0.61, r), (-0.61 - long, r), (-0.61 - long - 0.01, r * 0.7), (-0.61 - long - 0.01, 0.0)], (0, y, z), col, "steel", "X", 20)
    k.part(SIDE)
    for s in (-1, 1):
        k.curve([(-0.62, s * 0.09, -0.10), (-0.40, s * 0.17, -0.12), (-0.10, s * 0.20, -0.13), (0.30, s * 0.16, -0.12)], 0.008, COPPER if s > 0 else ZINC, "steel", 8)


def jet_core(k: Mech, r: float = 0.52) -> None:
    """The heart of a jet behind its fan: low and high compressors, burner, turbines, casing with its pipes; from x = 0.5 back to -2.0."""
    k.part(DOWN, runs="x")
    k.lathe([(0.52, 0.05), (0.50, 0.24), (0.10, 0.30), (-0.70, 0.25), (-0.72, 0.10), (-1.75, 0.10), (-1.76, 0.0)], (0, 0, 0), STEEL, "steel", "X", 32)
    k.part(DOWN, runs="x")
    stages(k, np.linspace(0.42, 0.10, 4), 0.27, np.linspace(0.52, 0.46, 4), 44)
    k.part(DOWN, runs="x")
    stages(k, np.linspace(-0.02, -0.62, 8), 0.27, np.linspace(0.44, 0.33, 8), 40)
    k.part(DOWN)
    k.lathe([(-0.68, 0.34), (-0.74, 0.40), (-1.02, 0.40), (-1.08, 0.34), (-1.08, 0.24), (-1.02, 0.20), (-0.74, 0.20), (-0.68, 0.24)], (0, 0, 0), HOT, "steel", "X", 40)
    k.part(BEHIND, runs="x")
    stages(k, np.linspace(-1.16, -1.66, 5), 0.20, np.linspace(0.38, 0.52, 5), 48, "#b98f6a")
    k.part(BEHIND)
    k.lathe([(0.52, r + 0.07), (0.50, r + 0.10), (0.44, r + 0.10), (0.42, r + 0.04), (0.02, r - 0.02), (0.0, r + 0.03), (-0.05, r + 0.03), (-0.07, r - 0.05), (-0.64, r - 0.13), (-0.66, r - 0.06), (-0.71, r - 0.06), (-0.73, r - 0.07), (-1.04, r - 0.07), (-1.08, r - 0.02), (-1.13, r - 0.02), (-1.15, r - 0.08), (-1.68, r + 0.03), (-1.72, r + 0.07), (-1.78, r + 0.07)], (0, 0, 0), "#a7adb1", "steel", "X", 48)
    for x, rr in ((-0.025, r + 0.03), (-0.685, r - 0.06), (-1.105, r - 0.02)):
        ring_of_bolts(k, x + 0.03, rr - 0.014, 28, 0.010)
    k.part(SIDE)
    a = np.linspace(0, TAU, 49)
    for x, rr, col in ((-0.82, r + 0.0, ZINC), (-0.92, r + 0.0, COPPER)):
        k.tube(np.column_stack([np.full(49, x), np.cos(a) * rr, np.sin(a) * rr]), 0.013, col, "steel", 8, caps=False)
    for q in np.arange(20) * TAU / 20:
        k.tube([(-0.82, math.cos(q) * (r - 0.09), math.sin(q) * (r - 0.09)), (-0.82, math.cos(q) * (r + 0.02), math.sin(q) * (r + 0.02))], 0.016, BRASS, "steel", 8)
    k.part(BELOW)  # the box of accessories under it
    k.box((-0.28, 0, -r - 0.10), (0.62, 0.50, 0.15), "#8f979c", "cast", 0.04)
    for x, y, col in ((-0.48, 0.13, BLACK), (-0.25, 0.14, ZINC), (-0.45, -0.13, BRASS), (-0.15, -0.13, BLUE)):
        k.lathe([(-0.62, 0.0), (-0.61, 0.075), (-0.20, 0.075)], (x + 0.05, y, -r - 0.10), col, "steel", "X", 20)
    for s, z in ((1, 0.12), (-1, -0.05), (1, -0.25)):
        k.part(SIDE)
        c = [(0.30, r + 0.06), (0.0, r + 0.06), (-0.4, r + 0.02), (-0.8, r + 0.03), (-1.3, r + 0.03)]
        k.curve([(x, s * math.sqrt(max(0.01, q * q - z * z)), z) for x, q in c], 0.026, "#b7bcc0", "steel", 10)


def fan_mount(k: Mech, r: float) -> None:
    k.part(DOWN)
    for s in (-1, 1):
        k.bar((0.35, s * r * 0.55, r * 0.85), (0.25, s * 0.12, r + 0.62), 0.035, IRON, "steel", 10)
        k.bar((-1.2, s * r * 0.45, r * 0.75), (-1.35, s * 0.12, r + 0.55), 0.03, IRON, "steel", 10)


# -- helicopter -----------------------------------------------------------------------------------------------------------
def turboshaft(k: Mech) -> None:
    """A small turbine on a deck, its power out in front (+X): 0.95 m long."""
    k.part(DOWN, runs="x")
    stages(k, (-0.02, -0.07, -0.12), 0.05, 0.115, 24)
    k.lathe([(0.30, 0.0), (0.30, 0.03), (-0.55, 0.03), (-0.55, 0.0)], (0, 0, 0), ZINC, "steel", "X", 16)
    k.part(DOWN)
    k.lathe([(0.12, 0.06), (0.10, 0.13), (0.02, 0.14), (0.0, 0.155), (-0.02, 0.155), (-0.03, 0.13), (-0.16, 0.125), (-0.17, 0.15), (-0.19, 0.15), (-0.20, 0.165), (-0.42, 0.165), (-0.44, 0.13), (-0.46, 0.13), (-0.60, 0.145)], (0, 0, 0), "#a8937c", "steel", "X", 36)
    ring_of_bolts(k, 0.0, 0.147, 16, 0.006)
    ring_of_bolts(k, -0.165, 0.142, 16, 0.006)
    k.part(AHEAD)
    k.box((0.20, 0, -0.03), (0.16, 0.24, 0.24), "#8f979c", "cast", 0.03)
    k.part(SIDE)
    a = np.linspace(0, TAU, 37)
    k.tube(np.column_stack([np.full(37, -0.30), np.cos(a) * 0.182, np.sin(a) * 0.182]), 0.006, COPPER, "steel", 6, caps=False)
    for q in np.arange(10) * TAU / 10:
        k.tube([(-0.30, math.cos(q) * 0.16, math.sin(q) * 0.16), (-0.30, math.cos(q) * 0.19, math.sin(q) * 0.19)], 0.009, BRASS, "steel", 8)
    k.part(BEHIND)
    for s in (-1, 1):
        k.lathe([(0.16, 0.0), (0.155, 0.045), (0.02, 0.045), (0.015, 0.0)], (0.10, s * 0.13, -0.12), BLACK if s > 0 else BRASS, "steel", "X", 18)


def rotor_head(k: Mech, z0: float, z1: float, blades: int, R: float, hub: float, color: str = "#24282c") -> None:
    """Main gearbox at the origin's foot, mast up to `z1`, swash plate, head, then the blades, one a part."""
    k.begin("gearbox")
    k.part(DOWN)
    k.lathe([(-0.30, 0.20), (-0.28, 0.24), (-0.10, 0.25), (-0.08, 0.28), (-0.04, 0.28), (-0.02, 0.22), (0.10, 0.14), (0.16, 0.11)], (0, 0, z0), "#8f979c", "cast", "Z", 40)
    for a in np.arange(12) * TAU / 12:
        k.box((math.cos(a) * 0.20, math.sin(a) * 0.20, z0 + 0.02), (0.13, 0.012, 0.10), "#8f979c", "cast", 0.003, ("Z", math.degrees(a)))
        k.bolt((math.cos(a) * 0.265, math.sin(a) * 0.265, z0 - 0.04), (0, 0, 1), 0.010, 0.014)
    k.part(DOWN)
    for a in np.radians((45, 135, 225, 315)):  # the four struts that carry the whole machine
        k.link((math.cos(a) * 0.20, math.sin(a) * 0.20, z0 + 0.02), (math.cos(a) * 0.44, math.sin(a) * 0.36, z0 - 0.42), 0.018, ZINC, 0.030, (0, 1, 0))
    k.part(DOWN, runs="z")
    k.lathe([(z0 - 0.10, 0.0), (z0 - 0.10, 0.045), (z1 - 0.04, 0.045), (z1 - 0.04, 0.0)], (0, 0, 0), ZINC, "chrome", "Z", 24)
    k.part(DOWN)
    zs = z0 + 0.34
    k.lathe([(zs - 0.03, 0.06), (zs - 0.03, 0.15), (zs, 0.15), (zs, 0.06)], (0, 0, 0), ALU, "steel", "Z", 32)
    for a in np.radians((0, 120, 240)):
        k.bar((math.cos(a) * 0.13, math.sin(a) * 0.13, zs - 0.03), (math.cos(a) * 0.19, math.sin(a) * 0.19, z0 + 0.0), 0.012, YELLOW, "paint", 10)
    k.part(DOWN, runs="z")
    k.lathe([(zs + 0.004, 0.06), (zs + 0.004, 0.145), (zs + 0.03, 0.145), (zs + 0.03, 0.06)], (0, 0, 0), STEEL, "steel", "Z", 32)
    for a in np.arange(blades) * TAU / blades + 0.35:
        k.bar((math.cos(a) * 0.14, math.sin(a) * 0.14, zs + 0.02), (math.cos(a) * 0.17, math.sin(a) * 0.17, z1 - 0.03), 0.010, ZINC, "steel", 8)
    k.part(DOWN, runs="z")
    k.lathe([(z1 - 0.06, 0.0), (z1 - 0.06, 0.13), (z1 + 0.03, 0.15), (z1 + 0.05, 0.10), (z1 + 0.08, 0.0)], (0, 0, 0), "#3a3f43", "steel", "Z", 28)
    for a in np.arange(blades) * TAU / blades:
        u, w = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        k.tube([np.array([0, 0, z1 - 0.01]) + u * 0.10, np.array([0, 0, z1]) + u * hub], 0.045, "#3a3f43", "steel", 12)
        k.tube([np.array([0, 0, z1]) + u * hub * 0.55 - w * 0.05, np.array([0, 0, z1]) + u * hub * 0.55 + w * 0.12], 0.022, ZINC, "steel", 10)
    k.begin("rotor")
    k.part(SIDE, runs="z")  # all together: a rotor turns as one
    for a in np.arange(blades) * TAU / blades:
        u, w = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        rows = [np.array([[0, 0, z1 - 0.34 * q**2.2]]) + u * q * R + np.array([w * e * 0.30 + (0, 0, b) for e, b in ((0.5, 0.0), (0.2, 0.022), (-0.5, 0.0), (0.2, -0.012))]) for q in np.linspace(hub * 0.9 / R, 1, 14)]
        for part, col in ((rows[:-1], color), (rows[-2:], YELLOW)):
            r = np.array(part)
            n = len(r)
            f = [(j * 4 + i, j * 4 + (i + 1) % 4, (j + 1) * 4 + (i + 1) % 4, (j + 1) * 4 + i) for j in range(n - 1) for i in range(4)] + [(3, 2, 1, 0), tuple((n - 1) * 4 + i for i in range(4))]
            v = r.reshape(-1, 3)
            q = v[np.array(f)]
            out = (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * (q.mean(1) - v.mean(0)))[:, 2].sum()
            k.add(v, f if out > 0 else [e[::-1] for e in f], col, "paint")


# -- metro ----------------------------------------------------------------------------------------------------------------
def geared_axle(k: Mech, x: float, s: int, z: float = 0.36, motor: float = 0.48) -> None:
    """The great wheel of an axle at `x`, the pinion of its motor `motor` metres toward `s`, their case, brakes on their discs."""
    y = 0.415
    k.begin("wheels")
    k.part(SIDE, runs="y")
    k.upright(gear(x, z, 0.275, 60, 0.012), y, 0.05, ZINC, "steel", [circle(x + math.cos(a) * 0.17, z + math.sin(a) * 0.17, 0.045, 18) for a in np.arange(6) * TAU / 6])
    k.lathe([(y - 0.05, 0.10), (y + 0.05, 0.10), (y + 0.05, 0.07), (y - 0.05, 0.07), (y - 0.05, 0.10)], (x, 0, z), STEEL, "steel", "Y", 28)
    k.begin("engine")
    m = x + s * motor
    k.part(SIDE, runs="y")
    k.upright(gear(m, 0.42, 0.190, 40, 0.012), y, 0.05, BRASS, "steel")
    k.bar((m, 0.30, 0.42), (m, y + 0.03, 0.42), 0.045, ZINC, "steel", 16)
    k.part(SIDE)  # the case
    k.upright(around([(x, z, 0.295), (m, 0.42, 0.215)])[::2], y + 0.055, 0.020, "#6d7f72", "cast", (), 0.006)
    k.upright(around([(x, z, 0.295), (m, 0.42, 0.215)])[::2], y - 0.055, 0.020, "#6d7f72", "cast", (), 0.006)
    for a in np.arange(10) * TAU / 10:
        k.bolt((x + math.cos(a) * 0.27, y + 0.066, z + math.sin(a) * 0.27), (0, 1, 0), 0.009, 0.010)
    k.part(DOWN)  # its cables
    for i, col in enumerate((RED, YELLOW, BLUE)):
        d = -0.16 + i * 0.09
        k.curve([(m, d, 0.62), (m + s * -0.05, d, 0.74), (m - s * 0.20, d * 1.2, 0.84), (m - s * 0.30, d * 1.3, 0.93)], 0.018, col, "rubber", 8)
        k.box((m, d, 0.62), (0.05, 0.05, 0.05), BLACK, "steel", 0.008)
    k.begin("bogies")
    for q in (-1, 1):
        k.part(SIDE)
        c = (x - s * 0.24, q * 0.50, z + 0.14)
        k.box(c, (0.16, 0.13, 0.17), RED, "paint", 0.02)
        k.box((x - s * 0.36, q * 0.50, z + 0.20), (0.16, 0.10, 0.12), IRON, "cast", 0.02)
        k.curve([(x - s * 0.40, q * 0.50, z + 0.26), (x - s * 0.44, q * 0.44, 0.76), (x - s * 0.36, q * 0.36, 0.92)], 0.012, RUBBER, "rubber", 7)


_ = (COAT, SCREW, rect, flange)
