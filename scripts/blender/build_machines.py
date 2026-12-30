"""What a song puts inside the metro, the boats, the aircraft and the cable car before their skin closes (bpy 5).

    scripts/blender/tools/run.sh build_machines mech_metro mech_sail ...      then      ship_mechanics.sh mech_metro ...

One file for each model of `public/models`, in its frame, its bones cut to its own shape (`bones_kit.py`), its engines from `power_kit.py`:
- `mech_metro`     wheelsets and their great wheels, motors and gear cases, bogies, sills and joists, posts and roof bows, air and cables
- `mech_cable`     the rope on a gantry, jaws, springs and lever of the grip, pivot and damper of the hanger, frame and door gear of the cabin
- `mech_sail`      oak frames, ballast keel, small diesel, shaft, spade rudder;  `mech_fishing`  oak frames, four-cylinder diesel, screw, tiller
- `mech_speed`     frames and stringers, outboard engine, its lower unit and screw
- `mech_tug`, `mech_ferry`   steel frames, belly, two diesels, two screws (the tug's in nozzles);  `mech_cargo`  the same with a two-stroke as tall as a house
- `mech_airliner`  jets, frames, ribs, landing gear;  `mech_light`  flat four;  `mech_sea`  two turboprops, floats;  `mech_heli`  turbine, gearbox, rotor
- `mech_airship`   rings, girders, gas cells, two engines;  `mech_balloon`  burners, hoses, bottles, wires
Own designs after the ways of real ones: no make.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import build_aircraft as air  # noqa: E402
import build_boats as boats  # noqa: E402
import build_transit as transit  # noqa: E402
import numpy as np  # noqa: E402
from bones_kit import OAK, OXIDE, PRIMER, TAU, Body, Hull, belly, cables, caught, fuselage_bones, shores, skeleton, stations_body, wing_bones  # noqa: E402
from mech_kit import (  # noqa: E402
    ALU, BEHIND, BELOW, BLACK, BLUE, BRASS, COAT, COPPER, CRADLE, DOWN, HOT, IRON, RED, RUBBER, SATIN, SCREW, SIDE, STAND, STEEL, YELLOW, ZINC, Mech, battery, circle, engine, rect, tank,
)
from power_kit import (  # noqa: E402
    BRONZE, boxer, cathedral, geared_axle, jet_core, nozzle, reducer, rotor_head, rudder, screw, shaft_line, trestle, turboprop, turboshaft,
)

SHIP = {"engine": 0, "keel": 1, "frames": 2, "shaft": 3, "hull": 4, "deck": 5, "house": 6, "fitting": 7}
PLANE = {"engine": 0, "structure": 1, "wings": 2, "gear": 3, "cabin": 4, "skin": 5}
HELI = {"engine": 0, "gearbox": 1, "structure": 2, "cabin": 3, "skin": 4, "rotor": 5}
RAIL = {"wheels": 0, "engine": 1, "bogies": 2, "chassis": 3, "equipment": 4}
CABLE = {"grip": 0, "hanger": 1, "structure": 2, "doors": 3}
AIRSHIP = {"structure": 0, "cells": 1, "engine": 2, "cabin": 3}
BALLOON = {"burner": 0, "basket": 1, "bottles": 2, "rigging": 3, "envelope": 4}


# -- boats ----------------------------------------------------------------------------------------------------------------
def diesel(k: Mech, x: float, y: float, z: float, s: float, n: int, cover: str, screw_at, r_shaft: float, floor: float, funnel=None, bearings: int = 2) -> None:
    """An engine on its bearers, its gearbox, its shaft down to the screw at `screw_at`."""
    got: dict = {}
    k.begin("engine")
    trestle(k, x - 0.08 * s, y, z - 0.17 * s, floor, (n * 0.09 + 0.5) * s, 0.42 * s, 0.022 * max(1.0, 0.6 * s))
    k.part(DOWN)
    for q in (-1, 1):
        k.box((x - 0.08 * s, y + q * 0.20 * s, z - 0.10 * s), ((n * 0.09 + 0.62) * s, 0.06 * s, 0.10 * s), SATIN, "paint", 0.01 * s)
    k.sized(lambda: got.update(engine(k, n, cover, True, True, False, stand=False)), (x, y, z), s)
    k.sized(lambda: got.update(end=reducer(k, got["x0"])), (x, y, z), s)
    k.begin("shaft")
    if funnel is not None:
        e = np.array([x, y, z]) + np.array(got["exhaust"]) * s
        k.part(DOWN)
        f = np.asarray(funnel, float)
        k.curve([e, e + (-0.12 * s, -0.02 * s, 0.05 * s), (e[0] * 0.4 + f[0] * 0.6, e[1] * 0.4 + f[1] * 0.6, max(e[2] + 0.1 * s, f[2] * 0.45 + e[2] * 0.55)), f], 0.040 * s, HOT, "steel", 14)
    shaft_line(k, (x + got["end"] * s, y, z - 0.06 * s), screw_at, r_shaft, STEEL, bearings)


def put_screw(k: Mech, p, r: float, blades: int, mirror: bool = False) -> None:
    k.part(BEHIND, runs="x")
    k.place(lambda: k.sized(lambda: screw(k, r, blades), (p[0], p[1] * (-1 if mirror else 1), p[2])), flip_y=mirror)


def sail():
    k = Mech(SHIP)
    h = Hull(boats.sloop)
    skeleton(k, h, 17, OAK, "wood", 0.045, 0.075, 0.09, (0.5, 0.78), 0.42)
    k.begin("keel")  # the fin of lead that keeps it upright, and the bolts that hold it
    k.part(BELOW)
    rows = []
    for q in np.linspace(0, 1, 7):
        c, x, z = 1.75 - 0.45 * q, 1.35 - 0.35 * q, -0.58 - 1.02 * q
        a = k_airfoil(c, 0.11)
        rows.append(np.column_stack([x - a[:, 0], a[:, 1], np.full(len(a), z)]))
    loft(k, rows, "#5d646b", "cast")
    k.part(BELOW)
    k.lathe([(-1.05, 0.0), (-0.85, 0.07), (-0.35, 0.15), (0.35, 0.18), (0.75, 0.13), (0.92, 0.0)], (0.35, 0, -1.66), "#5d646b", "cast", "X", 28)
    k.part(SCREW)
    for x in np.linspace(-0.25, 1.15, 6):
        k.bar((x, 0, -0.72), (x, 0, -0.44), 0.014, ZINC, "steel", 8)
        k.bolt((x, 0, -0.45), (0, 0, 1), 0.028, 0.03)
    diesel(k, -2.55, 0, -0.10, 0.72, 3, RED, (-4.02, 0, -0.66), 0.018, -1.84, (-5.30, -0.62, 0.55), 1)
    put_screw(k, (-4.08, 0, -0.66), 0.20, 3)
    k.part(BELOW)
    for s in (-1, 1):
        k.beam([(-3.86, s * 0.02, -0.64), (-3.80, s * 0.16, -0.44)], 0.05, 0.016, BRONZE, "steel")
    rudder(k, -4.72, 0, -1.42, h.under(-4.72) + 0.05, 0.52, 1.02, "#e8e6de")
    k.part(DOWN)
    k.curve([(-4.66, 0.18, 0.99), (-4.35, 0.30, 0.80), (-4.05, 0.12, 0.85), (-3.92, 0.02, 1.02)], 0.008, ZINC, "steel", 7)
    tank(k, -0.9, 0.42, -0.02, (0.9, 0.36, 0.30), STEEL)
    k.begin("shaft")
    battery(k, -1.75, -0.45, 0.0, 1.2)
    return k.made("mech_sail")


def k_airfoil(c, t):
    from craft_kit import Craft
    return Craft.airfoil(c, t, camber=0)


def loft(k: Mech, rows, color, matter="paint") -> None:
    """A closed skin through rows of points, with both ends."""
    r = np.asarray(rows, float)
    n, m = r.shape[:2]
    f = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(n - 1) for i in range(m)]
    v = r.reshape(-1, 3)
    q = v[np.array(f)]
    out = (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * (q.mean(1) - v.mean(0))).sum() > 0
    k.add(v, f if out else [e[::-1] for e in f], color, matter)
    for e in (0, n - 1):
        c = r[e].mean(0)
        g = [(i, (i + 1) % m, m) for i in range(m)]
        w = np.cross(r[e][0] - c, r[e][m // 4] - c) @ (c - v.mean(0))
        k.add(np.vstack([r[e], c]), g if w > 0 else [t[::-1] for t in g], color, matter)


def fishing():
    k = Mech(SHIP)
    h = Hull(boats.fishing)
    skeleton(k, h, 19, OAK, "wood", 0.05, 0.07, 0.36, (0.45, 0.75), 0.45, 0.06, 0.94)
    diesel(k, -1.15, 0, -0.06, 0.86, 4, "#2d6f4e", (-4.10, 0, -0.33), 0.022, -0.62, (-1.55, -0.52, 0.52))
    put_screw(k, (-4.16, 0, -0.33), 0.25, 3)
    rudder(k, -4.52, 0, -0.60, 0.70, 0.40, 1.62, "#7c2620", 0.62)
    k.part(SIDE)
    for z in (0.05, 0.55):
        k.box((-4.40, 0, z), (0.24, 0.09, 0.05), IRON, "steel", 0.008)
    tank(k, 1.15, 0.0, 0.10, (0.8, 0.62, 0.40), STEEL)
    k.begin("shaft")
    battery(k, -0.35, -0.5, 0.12, 1.2)
    return k.made("mech_fishing")


def speed():
    k = Mech(SHIP)
    h = Hull(boats.speed)
    skeleton(k, h, 14, "#c7b98f", "wood", 0.03, 0.055, 0.06, (0.35, 0.62), 0.5, 0.03, 0.95, beams=False, inside=0.045)
    k.begin("keel")
    for y in (-0.42, 0.42):  # the girders that take the blows
        k.part(DOWN)
        k.beam([(-3.55, y, -0.14), (0.3, y, -0.14), (1.2, y * 0.8, -0.06)], 0.05, 0.16, "#c7b98f", "wood")
    got: dict = {}
    k.begin("engine")
    trestle(k, -3.95, 0, 0.55, -0.62, 0.42, 0.36, 0.018)
    k.sized(lambda: got.update(engine(k, 4, RED, False, False, False, stand=False)), (-3.795, 0, 0.93), 0.74, ((0, 0, 1), (0, 1, 0), (-1, 0, 0)))
    k.part(DOWN)
    k.lathe([(1.165, 0.0), (1.165, 0.135), (1.185, 0.135), (1.20, 0.09), (1.20, 0.0)], (-3.795, 0, 0), BLACK, "cast", "Z", 32)
    k.begin("shaft")
    k.part(BELOW, runs="z")
    k.bar((-3.93, 0, 0.42), (-3.93, 0, -0.34), 0.016, ZINC, "chrome", 14)
    k.part(BEHIND)  # the leg, its plate, its bullet and its fin
    a = k_airfoil(0.34, 0.20)
    loft(k, [np.column_stack([-3.80 - a[:, 0] * q, a[:, 1] * q, np.full(len(a), z)]) for z, q in ((0.46, 1.05), (0.0, 1.0), (-0.20, 0.95), (-0.40, 0.85))], "#1b1c1f")
    k.flat(rect(0.52, 0.24, -4.03, 0, 0.08), -0.20, 0.02, "#1b1c1f", "paint")
    k.lathe([(-0.24, 0.0), (-0.24, 0.05), (-0.12, 0.066), (0.10, 0.060), (0.20, 0.032), (0.24, 0.0)], (-3.92, 0, -0.45), "#1b1c1f", "paint", "X", 28)
    k.flat(np.column_stack([-3.88 - k_airfoil(0.22, 0.10)[:, 0], k_airfoil(0.22, 0.10)[:, 1]]), -0.58, 0.18, "#1b1c1f", "paint")
    put_screw(k, (-4.23, 0, -0.45), 0.185, 3)
    k.part(BEHIND)  # the bracket on the transom and the ram that steers
    for s in (-1, 1):
        k.box((-3.70, s * 0.13, 0.52), (0.12, 0.035, 0.42), SATIN, "cast", 0.012)
    k.bar((-3.72, -0.34, 0.78), (-3.72, 0.34, 0.78), 0.022, ZINC, "chrome", 14)
    k.bar((-3.72, -0.16, 0.78), (-3.72, 0.16, 0.78), 0.036, BLACK, "steel", 16)
    tank(k, -1.35, 0.0, -0.02, (1.1, 0.62, 0.26), STEEL)
    k.begin("shaft")
    battery(k, -2.9, 0.38, 0.12, 1.1)
    k.part(SIDE)
    k.curve([(-2.95, 0.42, 0.24), (-3.2, 0.5, 0.35), (-3.45, 0.4, 0.55), (-3.60, 0.12, 0.70)], 0.012, RED, "rubber", 8)
    return k.made("mech_speed")


def twin(name: str, builder, depth: float, frames: int, drop: float, wide: float, deep: float, eng, prop, r: float, funnel, bulkheads, kort: bool, lengths: int, red: str, yaw: float = 0.0):
    """A ship of steel with two engines and two screws."""
    k = Mech(SHIP)
    h = Hull(builder, depth, 0.22)
    skeleton(k, h, frames, OXIDE, "paint", wide, deep, drop, (0.4, 0.62, 0.82), 0.26, 0.02, 0.965, bulkheads)
    x, y, z, s, n = eng
    for side in (1, -1):
        diesel(k, x, side * y, z, s, n, BLUE if kort else "#2d6f4e", (prop[0], side * prop[1], prop[2]), r * 0.075, -depth, (funnel[0], side * funnel[1], funnel[2]))
        put_screw(k, (prop[0] - r * 0.12, side * prop[1], prop[2]), r, 4, side < 0)
        if kort:
            nozzle(k, prop[0] - r * 0.12, side * prop[1], prop[2], r, "#8b2a20")
        k.part(BELOW)
        t = h.at(prop[0] + r * 0.9)
        k.beam([(prop[0] + r * 0.9, side * prop[1], prop[2] + r * 0.12), (prop[0] + r * 0.9, side * prop[1], min(h.low(t) + 0.55, prop[2] + r * 1.6))], r * 0.30, r * 0.07, red, "paint")
        rudder(k, prop[0] - r * 1.35, side * prop[1], prop[2] - r * 0.95, prop[2] + r * 0.98, r * 1.15, h.c["sheer"](0.03) - drop - 0.12, red)
    k.begin("shaft")
    for side in (1, -1):
        tank(k, x + 4.6, side * y * 1.1, z + 0.15 * s, (2.2, 1.3, 1.1), COAT)
    k.part(DOWN)  # the generator set between them
    k.box((x + 1.9, 0, z + 0.05), (1.5, 0.62, 0.70), BLUE, "paint", 0.05)
    k.lathe([(-0.55, 0.0), (-0.54, 0.30), (0.10, 0.30), (0.12, 0.0)], (x + 3.15, 0, z + 0.08), COAT, "cast", "X", 26)
    k.box((x + 2.4, 0, z - 0.36), (2.7, 0.8, 0.14), SATIN, "steel", 0.02)
    k.part(SIDE)
    for i, col in enumerate((COPPER, ZINC, YELLOW)):
        k.curve([(x + 5.2, y * 0.6, z - 0.25 + i * 0.12), (x + 2.0, y * 0.45, z - 0.32 + i * 0.12), (x - 1.2, y * 0.42, z - 0.30 + i * 0.12)], 0.035, col, "steel", 10)
    k.begin("hull")
    belly(k, h, red, lengths)
    shores(k, h, (-0.30 * h.L, 0.0, 0.26 * h.L), -depth, YELLOW, 0.07 if h.L < 40 else 0.3)
    return k.made(name)


def tug():
    return twin("mech_tug", boats.tug, 2.9, 24, 1.02, 0.07, 0.17, (-1.6, 1.55, -1.15, 3.5, 6), (-10.2, 2.05, -1.95), 0.85, (-1.95, 1.75, 4.4), (4, 10, 16), True, 6, "#8b2a20")


def ferry():
    return twin("mech_ferry", boats.ferry, 2.3, 26, 0.12, 0.07, 0.17, (-3.6, 1.35, -0.85, 3.1, 6), (-12.1, 1.65, -1.62), 0.62, (-2.6, 0.25, 6.9), (5, 12, 19), False, 7, "#7c2620")


def cargo():
    k = Mech(SHIP)
    h = Hull(boats.cargo, 5.6, 0.18)
    skeleton(k, h, 34, OXIDE, "paint", 0.32, 0.62, 0.05, (0.35, 0.6, 0.82), 0.20, 0.015, 0.97, (4, 6, 12, 18, 24, 30))
    x, z = -41.0, -3.2
    k.begin("engine")
    got: dict = {}
    trestle(k, x, 0, z - 1.56, -5.6, 10.5, 4.0, 0.16)
    k.sized(lambda: got.update(cathedral(k)), (x, 0, z), 1.75)
    k.begin("shaft")
    k.part(DOWN)
    k.curve([(x - 7.6, -1.6, z + 10.5), (-51.0, -1.0, 8.0), (-52.9, 0, 9.5), (-52.9, 0, 18.5)], 0.55, "#aaa49a", "steel", 18)
    for y in (-4.6, 4.6):  # the sets that make the current, the tanks
        k.part(DOWN)
        k.box((-36.0, y, z + 0.6), (5.0, 1.8, 2.4), BLUE, "paint", 0.15)
        k.lathe([(-1.6, 0.0), (-1.55, 1.0), (0.9, 1.0), (0.95, 0.0)], (-31.6, y, z + 0.6), COAT, "cast", "X", 28)
        k.part(DOWN)
        k.lathe([(-1.6, 0.0), (-1.5, 1.2), (3.6, 1.2), (3.9, 0.0)], (-47.5, y * 0.9, 0), COAT, "steel", "Z", 28)
    shaft_line(k, (x + got["end"] * 1.75, 0, z), (-53.2, 0, -3.35), 0.34, STEEL, 2)
    put_screw(k, (-53.8, 0, -3.35), 2.05, 5)
    rudder(k, -56.4, 0, -5.5, -1.1, 2.6, 4.9, "#8b2a20")
    k.begin("hull")
    belly(k, h, "#8b2a20", 10)
    shores(k, h, (-36.0, -10.0, 16.0, 38.0), -5.6, YELLOW, 0.32)
    return k.made("mech_cargo")


# -- aircraft -------------------------------------------------------------------------------------------------------------
def leg(k: Mech, x: float, y: float, top: float, r: float, wheel: float, two: bool = True, steer: bool = False) -> None:
    """A landing gear leg: oil strut, torque links, brace, a pair of wheels with their brakes; its tyres on z = 0."""
    k.part(BELOW)
    k.bar((x, y, top), (x, y, top - (top - wheel) * 0.52), r, "#d9dcde", "paint", 20)
    k.bar((x, y, top - (top - wheel) * 0.50), (x, y, wheel), r * 0.72, ZINC, "chrome", 20)
    k.bar((x, y, top - r), (x + (0.9 if steer else 0.75) * top * 0.6, y, top - r * 0.5), r * 0.55, "#d9dcde", "paint", 12)
    k.bar((x, y, wheel + (top - wheel) * 0.48), (x + r * 2.6, y, wheel + (top - wheel) * 0.28), r * 0.30, "#d9dcde", "paint", 8)
    k.bar((x + r * 2.6, y, wheel + (top - wheel) * 0.28), (x, y, wheel + r * 0.6), r * 0.30, "#d9dcde", "paint", 8)
    for q in (-1, 1) if two else (0,):
        k.part(SIDE)
        c, w = y + q * wheel * 0.48, wheel * 0.26
        k.lathe([(-w, wheel * 0.55), (-w * 1.05, wheel * 0.80), (-w * 0.7, wheel * 0.96), (0, wheel), (w * 0.7, wheel * 0.96), (w * 1.05, wheel * 0.80), (w, wheel * 0.55)], (x, c, wheel), RUBBER, "rubber", "Y", 40)
        k.lathe([(-w * 0.6, 0.0), (-w * 0.6, wheel * 0.25), (-w * 0.95, wheel * 0.56), (w * 0.95, wheel * 0.56), (w * 0.6, wheel * 0.25), (w * 0.6, 0.0)], (x, c, wheel), "#d9dcde", "steel", "Y", 32)
    if two:
        k.bar((x, y - wheel * 0.5, wheel), (x, y + wheel * 0.5, wheel), r * 0.6, STEEL, "steel", 14)


def airliner():
    k = Mech(PLANE)
    (_, st, *_rest), _kw = caught(air, "fuselage", air.airliner)
    b = stations_body(st)
    z = 3.0
    k.begin("engine")
    for s in (-1, 1):
        trestle(k, 3.5, s * 5.05, z - 2.36, 0.0, 1.5, 0.7, 0.035)
        k.sized(lambda: jet_core(k, 0.56), (4.3 - 0.12, s * 5.05, z - 1.72), 1.0)
    k.begin("structure")
    fuselage_bones(k, b, [*np.arange(-17.2, 17.3, 0.86)], 0.05, 0.13, 0.05, [q for q in range(0, 360, 20)], r=0.022, n=44, solid=(1, 38, 39))
    k.part(DOWN)
    for y in (-0.55, 0.55):  # the floor's rails
        k.beam([(-12.6, y, z - 0.62), (14.6, y, z - 0.62)], 0.08, 0.10, ALU, "steel")
    k.part(DOWN)
    for x in np.arange(-12.0, 14.6, 0.86):
        w = b.ring(x, 0.18, angles=(-18,))[0]
        k.beam([(x, -w[0], z - 0.70), (x, w[0], z - 0.70)], 0.05, 0.10, PRIMER)
    k.begin("wings")
    secs = [(5.2, -1.3, z - 1.05, 7.6, 0.13), (1.75, -6.0, z - 0.62, 4.5, 0.115), (-3.6, -15.9, z + 0.42, 1.85, 0.10)]
    k.sides(lambda: wing_bones(k, secs, 17, thick=0.045, spars=(0.18, 0.64), u0=0.0, keep=0.88))
    k.part(BELOW)  # the box that joins them under the floor
    k.box((2.1, 0, z - 1.16), (3.3, 2.5, 0.62), PRIMER, "paint", 0.05)
    k.sides(lambda: wing_bones(k, [(-15.6, -0.5, z + 0.75, 3.2, 0.09), (-18.6, -6.2, z + 1.35, 1.25, 0.08)], 8, thick=0.03, keep=0.82))
    wing_bones(k, [(-11.9, 0, z + 1.25, 5.8, 0.10), (-13.6, 0, z + 2.9, 4.9, 0.10), (-17.4, 0, z + 7.7, 2.1, 0.09)], 9, upright=True, thick=0.03, u0=0.12)
    k.begin("gear")
    for s in (-1, 1):
        leg(k, -0.55, s * 2.9, z - 0.95, 0.13, 0.56)
    leg(k, 14.2, 0, z - 1.7, 0.09, 0.38, steer=True)
    k.begin("cabin")  # the seats, a row at a time, and the lockers over them
    for x in np.arange(12.4, -11.6, -0.82):
        for q in (-1, 1):
            k.part(DOWN)
            for y in (0.52, 1.02, 1.50):
                k.box((x, q * y, z - 0.30), (0.46, 0.43, 0.10), "#1f6f78", "cloth", 0.03)
                k.box((x - 0.25, q * y, z + 0.02), (0.11, 0.43, 0.58), "#1f6f78", "cloth", 0.04)
                k.box((x - 0.24, q * y, z + 0.30), (0.10, 0.28, 0.14), "#d9d5c8", "cloth", 0.03)
            k.bar((x, q * 0.52, z - 0.42), (x, q * 1.50, z - 0.42), 0.022, ALU, "steel", 8)
            for y in (0.66, 1.36):
                k.bar((x, q * y, z - 0.42), (x - 0.12, q * y, z - 0.64), 0.018, ALU, "steel", 8)
    for x in np.arange(11.6, -11.0, -1.9):
        for q in (-1, 1):
            k.part(DOWN)
            k.box((x, q * 1.16, z + 0.98), (1.8, 0.52, 0.34), "#e8e6de", "paint", 0.07)
    k.begin("gear")
    for s in (-1, 1):
        cables(k, [(13.0, s * 0.35, z - 0.85), (2.5, s * 0.35, z - 0.85), (-9.0, s * 0.30, z - 0.55), (-15.0, s * 0.18, z + 0.50)], 0.012, pulleys=[(2.5, s * 0.35, z - 0.85), (-9.0, s * 0.30, z - 0.55)])
    return k.made("mech_airliner")


def shell_body(builder) -> Body:
    """The field of a cabin of `build_aircraft.py`, and the box it lives in."""
    (_, field, lo, hi, *_rest), _kw = caught(air, "cabin_shell", builder)
    return Body(field, lo, hi)


def light():
    k = Mech(PLANE)
    b = shell_body(air.light_plane)
    k.begin("engine")
    trestle(k, 2.64, 0, 0.98, 0.0, 0.42, 0.30, 0.013)
    k.sized(lambda: boxer(k, -0.62), (2.66, 0, 1.24), 0.88)
    k.begin("structure")
    fuselage_bones(k, b, [-3.75, -3.3, -2.85, -2.4, -1.95, -1.5, -1.10, -0.85, 0.16, 1.22, 1.60, 1.95], 0.010, 0.055, 0.018, (20, 55, 90, 125, 160, 205, 235, 270, 305, 335), r=0.0075, solid=(0, 10))
    k.begin("wings")
    secs = [(1.05, -0.35, 2.10, 1.60, 0.14), (1.05, -3.0, 2.16, 1.60, 0.14), (0.85, -5.0, 2.22, 1.20, 0.13), (0.70, -5.45, 2.25, 0.85, 0.10)]
    k.sides(lambda: wing_bones(k, secs, 14, thick=0.012, u0=0.0, u1=0.95))
    for s in (-1, 1):
        k.part(DOWN)
        k.box((0.42, s * 1.0, 2.125), (0.52, 0.85, 0.10), STEEL, "steel", 0.03)
    k.sides(lambda: wing_bones(k, [(-3.2, -0.08, 1.52, 1.05, 0.10), (-3.45, -1.75, 1.54, 0.70, 0.09)], 6, thick=0.010, u0=0.06, keep=0.82))
    wing_bones(k, [(-2.7, 0, 1.6, 1.35, 0.10), (-3.0, 0, 1.95, 1.25, 0.10), (-3.65, 0, 2.95, 0.80, 0.09)], 7, upright=True, thick=0.010, u0=0.12, keep=0.82)
    k.begin("gear")
    for s in (-1, 1):  # pedals, sticks' chains, cables to the tail
        k.part(DOWN)
        k.bar((1.52, s * 0.25, 0.98), (1.52, s * 0.25, 1.14), 0.010, ZINC, "steel", 8)
        k.box((1.52, s * 0.25, 1.15), (0.03, 0.10, 0.07), BLACK, "steel", 0.006)
        cables(k, [(1.40, s * 0.12, 0.93), (-0.9, s * 0.12, 0.96), (-2.4, s * 0.10, 1.30), (-3.5, s * 0.06, 1.50)], 0.0045, pulleys=[(-0.9, s * 0.12, 0.96), (-2.4, s * 0.10, 1.30)])
    battery(k, -1.6, 0.0, 1.10, 0.9)
    return k.made("mech_light")


def seaplane():
    k = Mech(PLANE)
    b = shell_body(air.seaplane)
    z = 2.75
    k.begin("engine")
    for s in (-1, 1):
        trestle(k, 2.45, s * 2.75, z + 0.76, 0.0, 0.8, 0.36, 0.022)
        k.sized(lambda: turboprop(k), (2.42, s * 2.75, z + 1.02), 1.0)
        k.part(BEHIND)  # its cradle
        for a in np.radians((45, 135, 225, 315)):
            c, d = math.cos(a), math.sin(a)
            k.bar((2.20, s * 2.75 + c * 0.22, z + 1.02 + d * 0.22), (1.42, s * 2.75 + c * 0.30, z + 1.02 + d * 0.30), 0.016, "#e9e6da", "paint", 10)
        k.tube(np.column_stack([np.full(33, 2.20), s * 2.75 + np.cos(np.linspace(0, TAU, 33)) * 0.232, z + 1.02 + np.sin(np.linspace(0, TAU, 33)) * 0.232]), 0.014, "#e9e6da", "paint", 8, caps=False)
    k.begin("structure")
    clear = [-6.9, -6.3, -5.7, -5.1, -4.5, -3.9, -3.3, -2.66, -1.74, -0.82, 0.10, 1.02, 1.94, 2.86, 3.78, 4.16, 5.55, 6.0, 6.5, 7.0]
    fuselage_bones(k, b, clear, 0.016, 0.075, 0.022, (15, 50, 70, 90, 110, 130, 165, 205, 235, 270, 305, 335), r=0.010, solid=(0, 7, 18))
    k.begin("wings")
    secs = [(1.75, 0.0, z + 1.05, 1.98, 0.15), (1.75, -9.6, z + 1.30, 1.98, 0.15)]
    k.sides(lambda: wing_bones(k, secs, 18, thick=0.018, u0=0.02))
    k.sides(lambda: wing_bones(k, [(-5.7, -0.1, z + 1.55, 1.75, 0.10), (-5.85, -3.1, z + 1.55, 1.35, 0.09)], 7, thick=0.014, keep=0.82))
    wing_bones(k, [(-4.6, 0, z + 0.6, 2.9, 0.10), (-5.6, 0, z + 1.6, 2.25, 0.10), (-6.6, 0, z + 3.5, 1.45, 0.09)], 8, upright=True, thick=0.014, u0=0.10, keep=0.82)
    k.begin("gear")
    prof = np.array([(-4.4, 0.10, 0.62, 0.78), (-3.4, 0.26, 0.46, 0.84), (-1.4, 0.36, 0.28, 0.90), (-0.6, 0.38, 0.22, 0.92), (-0.58, 0.40, 0.04, 0.92), (1.4, 0.42, 0.0, 0.96), (3.4, 0.38, 0.10, 1.02), (4.7, 0.24, 0.40, 1.06), (5.3, 0.05, 0.85, 1.05)])

    def floats():
        y0 = -1.75
        for x in (-3.6, -2.7, -1.8, -0.9, 0.0, 0.9, 1.8, 2.7, 3.6, 4.4):
            w, lo, hi = (np.interp(x, prof[:, 0], prof[:, i]) for i in (1, 2, 3))
            k.part(DOWN)
            q = np.linspace(0.06, 0.96, 9)
            side = np.column_stack([w * np.minimum(1, q * 2.4) ** 0.8 * 0.95 - 0.004, lo + 0.012 + (hi - lo - 0.02) * q])
            k.across(np.vstack([side, (side * (-1, 1))[::-1]]) + (y0, 0), x, 0.016, PRIMER, "paint", [circle(y0, lo + (hi - lo) * 0.62, (hi - lo) * 0.20, 18)])
        k.part(DOWN)
        k.beam([(-3.6, y0, 0.53), (-1.4, y0, 0.36), (0.8, y0, 0.12), (3.0, y0, 0.16), (4.5, y0, 0.44)], 0.03, 0.06, PRIMER)
    k.sides(floats)
    for s in (-1, 1):
        cables(k, [(4.4, s * 0.3, z - 0.72), (-2.6, s * 0.3, z - 0.70), (-5.0, s * 0.22, z + 0.15), (-6.4, s * 0.10, z + 0.55)], 0.007, pulleys=[(-2.6, s * 0.3, z - 0.70), (-5.0, s * 0.22, z + 0.15)])
    return k.made("mech_sea")


def helicopter():
    k = Mech(HELI)
    b = shell_body(air.helicopter)
    k.begin("engine")
    trestle(k, -0.42, 0, 2.05, 0.0, 1.5, 0.52, 0.022)
    for x in (-0.98, -0.66):
        k.part(CRADLE)
        for q in (-1, 1):
            k.bar((x, q * 0.26, 2.05), (x, q * 0.12, 2.30), 0.018, YELLOW, "paint", 10)
    k.sized(lambda: turboshaft(k), (-0.72, 0, 2.40), 0.92)
    k.part(BEHIND)
    for s in (-1, 1):
        k.curve([(-1.22, s * 0.05, 2.42), (-1.34, s * 0.14, 2.44), (-1.50, s * 0.18, 2.46)], 0.095, "#6b6259", "steel", 16)
    k.sized(lambda: rotor_head(k, 2.36, 3.36, 4, 5.35, 0.75), (0.15, 0, 0))
    k.begin("gearbox")
    k.part(BEHIND, runs="x")  # the shaft to the tail, on its bearings
    k.tube([(-0.12, 0, 2.30), (-0.42, 0, 2.30)], 0.030, ZINC, "chrome", 16)
    k.begin("structure")
    fuselage_bones(k, b, [-6.4, -5.8, -5.2, -4.6, -4.0, -3.4, -2.8, -2.2, -1.6, -1.1, -0.62, -0.20, 0.14, 1.24, 2.50, 2.86], 0.030, 0.055, 0.018, (20, 90, 160, 200, 230, 270, 310, 340), r=0.008, solid=(10,))
    k.part(BEHIND, runs="x")
    k.tube([(-1.9, 0, 2.03), (-4.0, 0, 2.12), (-6.15, 0, 2.215)], 0.022, ZINC, "chrome", 14)
    k.part(BEHIND)
    for x in (-2.4, -3.3, -4.2, -5.1):
        w = np.interp(x, (-6.15, -4.0, -1.9), (2.215, 2.12, 2.03))
        k.across(circle(0, w, 0.052, 20), x, 0.03, SATIN, "cast", [circle(0, w, 0.026, 16)])
    k.part(BEHIND)
    k.box((-6.30, 0.02, 2.24), (0.20, 0.13, 0.15), "#8f979c", "cast", 0.03)
    k.part(DOWN)
    low = lambda x: float(b.ring(x, 0.0, angles=(-90,))[0][1])  # the belly rises toward the tail
    for y in (-0.22, 0.22):
        k.beam([(x, y, low(x) + 0.16) for x in np.linspace(-0.3, 2.2, 8)], 0.04, 0.08, PRIMER)
    for x in np.arange(-0.3, 2.3, 0.42):
        k.beam([(x, -0.42, low(x) + 0.20), (x, 0.42, low(x) + 0.20)], 0.03, 0.05, PRIMER)
    tank(k, -0.52, 0.0, 1.62, (0.24, 0.62, 0.46), STEEL)
    for s in (-1, 1):
        cables(k, [(1.9, s * 0.18, 0.96), (-0.35, s * 0.18, 0.98), (-0.45, s * 0.14, 2.1)], 0.006, pulleys=[(-0.35, s * 0.18, 0.98)])
    return k.made("mech_heli")


def airship():
    k = Mech(AIRSHIP)
    (_, st, *_rest), _kw = caught(air, "fuselage", air.airship)
    b = stations_body(st)
    z = 9.6
    xs = [-26.6, -24.0, -20.5, -16.5, -12.0, -7.0, -2.0, 3.0, 8.0, 12.5, 16.5, 20.5, 24.0, 26.8]
    n = 16
    corners = {x: b.ring(x, 0.16, angles=np.arange(n) * 360 / n) for x in xs}
    k.begin("structure")
    for i, x in enumerate(xs):  # rings of three chords, laced
        k.part(DOWN)
        o = np.column_stack([np.full(n, x), corners[x]])
        c = np.array([x, 0, z])
        deep = min(0.55, 0.12 * np.linalg.norm(o[0] - c))
        chords = [o + (0.16, 0, 0), o - (0.16, 0, 0), o + (c - o) / np.linalg.norm(o - c, axis=1)[:, None] * deep]
        for q in chords:
            k.tube(np.vstack([q, q[:1]]), 0.040, ALU, "steel", 6, caps=False)
        for j in range(n):
            for m in range(2):
                u, v = (j + m * 0.5) % n, (j + (m + 1) * 0.5) % n
                at = lambda q, w: q[int(w)] * (1 - w % 1) + q[(int(w) + 1) % n] * (w % 1)
                k.bar(at(chords[m], u), at(chords[2], (j + m * 0.5 + 0.25) % n), 0.018, ALU, "steel", 5)
                k.bar(at(chords[2], (j + m * 0.5 + 0.25) % n), at(chords[1 - m], v), 0.018, ALU, "steel", 5)
        if i in (3, 7, 10):  # the wires that keep three of them round
            for j in range(n // 2):
                k.bar(o[j], o[j + n // 2], 0.012, ZINC, "steel", 4)
    for j in range(n):  # the girders from end to end
        k.part(SIDE)
        line = np.array([(x, *corners[x][j]) for x in xs])
        k.tube(line, 0.045, ALU, "steel", 6)
        inner = line + (np.array([0, 0, z]) - line * (0, 1, 1)) * 0.035
        k.tube(inner, 0.030, ALU, "steel", 5)
        for a in range(len(xs) - 1):
            for m in range(4):
                p, q = (line, inner) if m % 2 else (inner, line)
                k.bar(p[a] + (p[a + 1] - p[a]) * m / 4, q[a] + (q[a + 1] - q[a]) * (m + 1) / 4, 0.014, ALU, "steel", 4)
    k.begin("cells")
    for a, c in zip(xs[1:-2], xs[2:-1]):  # one bag of gas between two rings
        k.part(DOWN)
        prof = []
        for q in np.linspace(0, 1, 15):
            x = a + 0.22 + (c - a - 0.44) * q
            r = float(np.interp(x, np.asarray(st, float)[:, 0], np.asarray(st, float)[:, 1])) - 0.80
            prof.append((x, max(0.02, r * (1 - abs(2 * q - 1) ** 7) ** 0.5)))
        k.lathe(prof, (0, 0, z), "#d9c79a", "cloth", "X", 48)
        for q in (0.3, 0.7):
            x = a + (c - a) * q
            r = float(np.interp(x, np.asarray(st, float)[:, 0], np.asarray(st, float)[:, 1])) - 0.79
            t = np.linspace(0, TAU, 49)
            k.tube(np.column_stack([np.full(49, x), np.cos(t) * r, z + np.sin(t) * r]), 0.02, "#b59f6c", "cloth", 5, caps=False)
    k.begin("engine")
    for s in (-1, 1):
        k.sized(lambda: boxer(k, -0.55), (-0.88, s * 3.2, 2.75), 0.98)
    k.begin("cabin")
    k.part(SIDE)
    for s in (-1, 1):
        tank(k, -0.9, s * 0.55, 3.55, (1.3, 0.6, 0.36), STEEL)
    for s in (-1, 1):
        cables(k, [(3.6, s * 0.5, 3.45), (-3.2, s * 0.5, 3.5), (-14.0, s * 1.4, 4.6), (-20.5, s * 2.2, 7.2)], 0.018, pulleys=[(-3.2, s * 0.5, 3.5)])
    return k.made("mech_airship")


def balloon():
    k = Mech(BALLOON)
    k.begin("burner")
    k.part(STAND)  # the trestle the burners are tried on
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.bar((sx * 0.50, sy * 0.40, 2.46), (sx * 0.95, sy * 0.80, 0.02), 0.028, YELLOW, "paint", 10)
        k.bar((sx * 0.74, -0.61, 1.2), (sx * 0.74, 0.61, 1.2), 0.022, YELLOW, "paint", 10)
    k.part(DOWN)  # the frame that swings in its ring
    for y in (-0.44, 0.44):
        k.bar((-0.55, y, 2.50), (0.55, y, 2.50), 0.022, ZINC, "chrome", 14)
    for x in (-0.55, 0.55):
        k.bar((x, -0.44, 2.50), (x, 0.44, 2.50), 0.022, ZINC, "chrome", 14)
    for y in (-0.22, 0.22):
        k.part(DOWN)  # the coil in which the gas boils before it burns
        a = np.linspace(0, TAU * 6, 160)
        k.tube(np.column_stack([np.cos(a) * 0.135, y + np.sin(a) * 0.135, 2.60 + a / a[-1] * 0.36]), 0.0105, COPPER, "chrome", 8)
        k.part(DOWN)
        k.lathe([(2.52, 0.0), (2.52, 0.045), (2.60, 0.050), (2.61, 0.11), (2.63, 0.11), (2.63, 0.0)], (0, y, 0), BRASS, "steel", "Z", 26)
        for g in np.arange(14) * TAU / 14:
            k.tube([(math.cos(g) * 0.095, y + math.sin(g) * 0.095, 2.63), (math.cos(g) * 0.095, y + math.sin(g) * 0.095, 2.655)], 0.007, BRASS, "steel", 6)
        k.part(SIDE)
        k.box((0.0, y * 1.35, 2.44), (0.10, 0.06, 0.08), BRASS, "steel", 0.008)
        k.box((0.09, y * 1.45, 2.43), (0.16, 0.022, 0.026), RED if y > 0 else BLUE, "paint", 0.006)
        k.part(SIDE)
        k.lathe([(2.37, 0.034), (2.37, 0.036), (2.385, 0.036), (2.385, 0.0)], (-0.10, y * 1.35, 0), ALU, "steel", "Z", 18)
    k.begin("bottles")
    for x in (-0.55, 0.55):
        for y in (-0.32,):
            k.part(DOWN)
            k.lathe([(0.10, 0.0), (0.10, 0.17), (0.95, 0.17), (1.02, 0.08), (1.06, 0.05), (1.06, 0.0)], (x, y, 0), "#b9bec2", "steel", "Z", 28)
        for y in (-0.32, 0.32):
            k.part(DOWN)
            k.lathe([(1.03, 0.04), (1.09, 0.035), (1.10, 0.0)], (x, y, 0), BRASS, "steel", "Z", 16)
            k.lathe([(1.10, 0.05), (1.115, 0.05), (1.115, 0.0)], (x, y, 0), RED, "paint", "Z", 16)
            for z in (0.35, 0.75):
                k.lathe([(z, 0.173), (z + 0.035, 0.173)], (x, y, 0), "#5a3420", "leather", "Z", 28)
            k.part(DOWN)
            s = 1 if x > 0 else -1
            k.curve([(x, y, 1.08), (x * 1.1, y * 1.3, 1.25), (s * 0.60, y * 1.45, 1.8), (s * 0.40, y * 1.35, 2.38), (s * 0.05, (0.22 if y > 0 else -0.22) * 1.35, 2.42)], 0.012, BLACK, "rubber", 9)
    k.begin("envelope")
    k.part(DOWN)  # the wire of the parachute at the crown, and the ring the tapes meet on
    a = np.linspace(0, TAU, 41)
    k.tube(np.column_stack([np.cos(a) * 0.42, np.sin(a) * 0.42, np.full(41, 24.86)]), 0.03, ZINC, "steel", 8, caps=False)
    k.part(DOWN)
    k.tube([(0.30, 0.0, 24.7), (0.45, 0.0, 15.0), (0.50, 0.0, 6.0), (0.42, 0.10, 2.65)], 0.012, RED, "cloth", 6)
    return k.made("mech_balloon")


# -- metro and cable car --------------------------------------------------------------------------------------------------
def metro():
    k = Mech(RAIL)
    x0, x1, doors = -5.72, 5.20, transit.DOORS[:2] + (3.35,)
    for c in (-3.95, 3.70):
        geared_axle(k, c - 0.98, 1)
        k.place(lambda c=c: geared_axle(k, 0.0, 1), (c + 0.98, 0, 0), 180)
        k.begin("bogies")
        k.part(DOWN)  # the pivot, its rubber, the rods that pull
        k.lathe([(0.66, 0.0), (0.66, 0.17), (0.74, 0.17), (0.76, 0.10), (1.02, 0.10), (1.02, 0.0)], (c, 0, 0), IRON, "cast", "Z", 30)
        k.lathe([(0.70, 0.185), (0.73, 0.20), (0.76, 0.185)], (c, 0, 0), RUBBER, "rubber", "Z", 30)
        for s in (-1, 1):
            k.part(SIDE)
            k.link((c + s * 0.06, s * 0.22, 0.78), (c + s * 0.62, s * 0.22, 0.86), 0.026, YELLOW, 0.042, (0, 1, 0))
    k.begin("chassis")
    for y in (-0.42, 0.42):
        k.part(DOWN)
        k.beam([(x0 + 0.1, y, 0.955), (x1 - 0.1, y, 0.955)], 0.10, 0.13, OXIDE)
    for x in np.arange(-5.3, 5.1, 0.92):
        k.part(DOWN)
        k.beam([(x, -0.62, 0.955), (x, 0.62, 0.955)], 0.09, 0.11, OXIDE)
    for x in np.arange(x0 + 0.25, x1 - 0.1, 0.48):  # joists of the floor
        k.part(DOWN)
        k.beam([(x, -1.34, 1.225), (x, 1.34, 1.225)], 0.05, 0.13, "#a7acb0", "steel")
    holes = sorted([*[(c - w / 2, c + w / 2) for c, w in transit.windows_of(x0, x1, doors)], *[(d - 0.70, d + 0.70) for d in doors]])
    gaps = [(a[1], b[0]) for a, b in zip([(x0, x0)] + holes, holes + [(x1, x1)])]
    sec = lambda z, inset: float(transit.half(z)) - inset
    for a, b in gaps:  # posts, and the bow that ties a pair over the roof
        if b - a < 0.07:
            continue
        x, w = (a + b) / 2, min(0.10, (b - a) * 0.55)
        z = np.array([1.12, 1.6, 2.1, 2.55, 2.8, 3.0, 3.06])
        g = np.linspace(0.06, 0.94, 15)
        up = np.column_stack([np.full(7, x), [-sec(q, 0.055) for q in z], z])
        roof = np.column_stack([np.full(15, x), -(1.36 * np.sign(np.cos(g * math.pi)) * np.abs(np.cos(g * math.pi)) ** 0.75) * 0.965, 3.045 + 0.40 * np.abs(np.sin(g * math.pi)) ** 0.8])
        k.part(DOWN)
        k.strip(np.vstack([up, roof, (up * (1, -1, 1))[::-1]]), (1, 0, 0), w, 0.045, OXIDE)
    for s in (-1, 1):
        k.part(SIDE)
        k.beam([(x0 + 0.05, s * sec(3.06, 0.06), 3.07), (x1 - 0.05, s * sec(3.06, 0.06), 3.07)], 0.05, 0.06, OXIDE)
    k.begin("equipment")
    k.part(BELOW)  # the compressor and its motor, the bottles of air
    k.lathe([(-0.40, 0.0), (-0.39, 0.13), (0.05, 0.13), (0.06, 0.0)], (-0.1, 0, 0.72), BLUE, "paint", "X", 24)
    for q in np.linspace(-0.44, -0.06, 9):
        k.lathe([(q - 0.004, 0.0), (q - 0.004, 0.142), (q + 0.004, 0.142), (q + 0.004, 0.0)], (-0.1, 0, 0.72), BLUE, "paint", "X", 24)
    k.box((0.16, 0, 0.72), (0.34, 0.30, 0.26), COAT, "cast", 0.03)
    for s in (-1, 1):
        k.lathe([(0.10, 0.075), (0.24, 0.075), (0.25, 0.05), (0.25, 0.0)], (0.16, 0, 0.72), IRON, "cast", "Y", 20) if s > 0 else k.lathe([(-0.25, 0.0), (-0.25, 0.05), (-0.24, 0.075), (-0.10, 0.075)], (0.16, 0, 0.72), IRON, "cast", "Y", 20)
    for y in (-0.22, 0.22):
        k.part(BELOW)
        k.lathe([(-0.55, 0.0), (-0.52, 0.09), (-0.45, 0.13), (0.45, 0.13), (0.52, 0.09), (0.55, 0.0)], (1.35, y * 0.85, 0.74), "#c7ccd0", "steel", "X", 26)
    k.part(BELOW)
    k.curve([(0.30, 0.0, 0.86), (0.55, -0.10, 0.90), (0.80, -0.19, 0.86)], 0.016, COPPER, "steel", 8)
    for y, col in ((-0.30, COPPER), (-0.24, ZINC), (0.24, YELLOW), (0.30, RUBBER)):  # pipes and cables from bogie to bogie
        k.part(BELOW)
        k.curve([(-3.5, y, 0.90), (-2.0, y, 0.87), (2.0, y * 1.1, 0.875), (3.3, y, 0.90)], 0.017, col, "steel" if col in (COPPER, ZINC) else "rubber", 8)
    for x in (-1.55, 0.95, 2.35):
        k.part(DOWN)
        k.box((x, 0.0, 0.905), (0.26, 0.40, 0.05), BLACK, "steel", 0.008)
    return k.made("mech_metro")


def cable():
    k = Mech(CABLE)
    rope = 3.035
    k.begin("grip")
    k.part(STAND)  # a gantry in the workshop, a length of rope between its posts
    for s in (-1, 1):
        for y in (-1.25, 1.25):
            k.bar((s * 1.55, y, 0.0), (s * 1.55, y * 0.10, rope + 0.10), 0.035, YELLOW, "paint", 12)
        k.bar((s * 1.55, -0.72, 1.35), (s * 1.55, 0.72, 1.35), 0.028, YELLOW, "paint", 10)
        k.bar((s * 1.55, -1.35, 0.03), (s * 1.55, 1.35, 0.03), 0.040, YELLOW, "paint", 12)
        k.box((s * 1.55, 0, rope), (0.10, 0.24, 0.22), YELLOW, "paint", 0.02)
    k.part(STAND)
    a = np.linspace(0, 1, 90)
    k.bar((-1.75, 0, 3.0), (1.75, 0, 3.0), 0.018, "#8a8f94", "steel", 12)
    for j in range(6):
        k.tube(np.column_stack([-1.75 + 3.5 * a, np.cos(a * TAU * 9 + j * TAU / 6) * 0.019, 3.0 + np.sin(a * TAU * 9 + j * TAU / 6) * 0.019]), 0.0085, "#9aa0a5", "steel", 5)
    k.part(SIDE)  # the two jaws that close on it
    k.box((0.0, 0.040, 2.955), (0.20, 0.036, 0.125), STEEL, "chrome", 0.010)
    k.part(SIDE)
    k.box((0.0, -0.040, 2.955), (0.20, 0.036, 0.125), STEEL, "chrome", 0.010)
    k.part(SIDE)
    k.bar((0.0, -0.13, 2.905), (0.0, 0.13, 2.905), 0.016, ZINC, "chrome", 14)
    for y in (-0.13, 0.13):
        k.bolt((0.0, y, 2.905), (0, math.copysign(1, y), 0), 0.022, 0.022)
    for x in (0.12, 0.24):  # its springs, one inside the other
        k.part(SIDE)
        k.coil((x, 0.10, 2.862), (x + 0.0, 0.30, 2.862), 0.040, 0.0075, 6.5, RED)
        k.coil((x, 0.10, 2.862), (x + 0.0, 0.30, 2.862), 0.024, 0.0055, 8, YELLOW)
        k.bar((x, 0.07, 2.862), (x, 0.325, 2.862), 0.010, ZINC, "chrome", 12)
        k.lathe([(0.300, 0.0), (0.300, 0.050), (0.312, 0.050), (0.312, 0.0)], (x, 0, 2.862), BLACK, "steel", "Y", 22)
    k.part(SIDE)  # the lever a rail pushes in the station, and its roller
    k.beam([(0.18, 0.31, 2.862), (0.10, 0.36, 2.93), (-0.10, 0.37, 3.00), (-0.22, 0.36, 3.05)], 0.030, 0.050, SATIN, "cast")
    k.lathe([(0.335, 0.0), (0.335, 0.045), (0.385, 0.045), (0.385, 0.0)], (-0.24, 0, 3.055), "#d9d5c8", "rubber", "Y", 24)
    k.part(SIDE)  # the shoe that brakes and launches it in the station
    k.box((0.0, -0.20, 3.075), (0.62, 0.13, 0.022), BRASS, "steel", 0.006)
    for x in (-0.22, 0.22):
        k.beam([(x, -0.085, 2.99), (x, -0.15, 3.05), (x, -0.20, 3.062)], 0.035, 0.016, SATIN, "cast")
    k.begin("hanger")
    k.part(SIDE)
    k.bar((0, -0.165, 2.33), (0, 0.165, 2.33), 0.030, ZINC, "chrome", 18)
    for y in (-0.165, 0.165):
        k.bolt((0, y, 2.33), (0, math.copysign(1, y), 0), 0.040, 0.030)
    k.part(SIDE)  # two dampers against the swing
    for s in (-1, 1):
        u, v = np.array([s * 0.42, 0.30, 2.27]), np.array([s * 0.05, 0.19, 2.60])
        k.tube([u, u + (v - u) * 0.55], 0.024, YELLOW, "paint", 16)
        k.tube([u + (v - u) * 0.52, v], 0.011, ZINC, "chrome", 12)
        k.lathe([(0.17 if s < 0 else 0.17, 0.0), (0.17, 0.026), (0.21, 0.026), (0.21, 0.0)], (v[0], 0, v[2]), RUBBER, "rubber", "Y", 16)
    k.part(DOWN)
    for x in (-0.55, 0.55):  # rubber feet between the hanger's beam and the roof
        for y in (-0.36, 0.36):
            k.lathe([(2.165, 0.050), (2.18, 0.058), (2.20, 0.050)], (x, y, 0), RUBBER, "rubber", "Z", 18)
    k.begin("structure")
    low, top = float(transit.cabin_scale(0.05)), float(transit.cabin_scale(2.02))
    L, W = transit.CAB_L, transit.CAB_W
    for z, s, h in ((0.055, low, 0.05), (2.035, top, 0.04)):
        k.part(DOWN)
        c = [(L * s - 0.07, W * s - 0.07, z), (-L * s + 0.07, W * s - 0.07, z), (-L * s + 0.07, -W * s + 0.07, z), (L * s - 0.07, -W * s + 0.07, z)]
        for p, q in zip(c, c[1:] + c[:1]):
            k.bar(p, q, h * 0.5, ALU, "steel", 10)
        for x in (-0.55, 0.0, 0.55):
            k.beam([(x, -W * s + 0.08, z), (x, W * s - 0.08, z)], 0.05, h * 0.8, ALU, "steel")
    k.begin("doors")
    k.part(DOWN)  # over the ceiling: the screw, its motor, the arms that push the leaves apart
    y = -W * top + 0.13
    for i in range(1):
        a = np.linspace(0, TAU * 26, 26 * 14)
        k.tube(np.column_stack([-0.72 + 1.44 * a / a[-1], y + np.cos(a) * 0.0125, 2.012 + np.sin(a) * 0.0125]), 0.0040, ZINC, "steel", 5)
        k.bar((-0.74, y, 2.012), (0.74, y, 2.012), 0.0105, ZINC, "chrome", 12)
    k.part(DOWN)
    k.box((0.0, y + 0.06, 2.012), (0.20, 0.07, 0.036), BLUE, "paint", 0.008)
    for s in (-1, 1):
        k.part(SIDE)
        k.box((s * 0.36, y, 2.012), (0.08, 0.05, 0.038), BRASS, "steel", 0.006)
        k.box((s * 0.36, y - 0.045, 1.985), (0.05, 0.05, 0.02), SATIN, "steel", 0.004)
    return k.made("mech_cable")


MODELS = {
    "mech_metro": metro, "mech_cable": cable, "mech_sail": sail, "mech_fishing": fishing, "mech_speed": speed, "mech_tug": tug, "mech_ferry": ferry, "mech_cargo": cargo,
    "mech_airliner": airliner, "mech_light": light, "mech_sea": seaplane, "mech_heli": helicopter, "mech_airship": airship, "mech_balloon": balloon,
}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
