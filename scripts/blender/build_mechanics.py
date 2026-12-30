"""The running gear of the road vehicles a song builds piece by piece (bpy 5): engine, gearbox, frame, axles and brakes under the body of each.

    scripts/blender/tools/run.sh build_mechanics mech_saloon mech_hatch ...      then      ship_mechanics.sh mech_saloon ...

One file for each kind of vehicle, in the frame of its model in `public/models` (its nose at the same place, its wheels on the same axles):
- `mech_saloon`  saloon, taxi and police car: four cylinders across, front wheels driven, three arms a side behind
- `mech_hatch`   hatchback: the same engine in black, a beam that twists behind
- `mech_city`    city car: three cylinders, a beam behind
- `mech_suv`     SUV: four cylinders, a shaft to a second differential, four driven wheels
- `mech_van`     van and ambulance: diesel along the van, ladder frame, live axle on leaf springs
- `mech_lorry`, `mech_fire`   six cylinders under the cab, two axles on leaf springs, air tanks
- `mech_bus`, `mech_double`   six cylinders in the tail, axles on air springs
Own designs after the ways of real ones: no make. The parts and their order: `mech_kit.py`.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from mech_kit import (  # noqa: E402
    ALU, AHEAD, BEHIND, BELOW, BLACK, BLUE, COAT, DOWN, RED, SATIN, SIDE, STEEL, YELLOW, ZINC, Mech, air_spring, battery, engine, exhaust, front_axle, gearbox,
    circle, heavy_brake, ladder_frame, leaf_spring, propeller, radiator, rear_axle, rect, solid_axle, stands, tank,
)


def car(name: str, L: float, W: float, fo: float, wb: float, r: float, tyre: float, cover: str, rear: str, tower, hood: float, n: int = 4, tails=(0.55, -0.55), **own):
    """A car whose engine lies across, over its front wheels. `tower`: (y, z) of the top of a front strut; `hood`: height of the radiator's top."""
    k = Mech()
    xf, xr = L / 2 - fo, L / 2 - fo - wb
    half = W / 2 - tyre / 2 - 0.012
    c = dict(xf=xf, xr=xr, r=r, half=half, rear=rear, tower=tower, disc=r * 0.50, xd=xf + 0.015, zd=r + 0.005, **own)
    # the engine: its shaft along Y, pulleys toward the right wheel (-Y), the box on the left; its exhaust looks at the cabin
    crank = (xf + 0.150, -0.09 if n == 4 else -0.05, r + 0.075)
    k.floor = -crank[2] + 0.002
    fixed: dict = {}
    k.place(lambda: fixed.update(engine(k, n, cover)), crank, -90)
    k.place(lambda: gearbox(k, fixed["x0"], True, (-0.135, -0.070)), crank, -90)
    on = lambda p: np.array([crank[0] + p[1], crank[1] - p[0], crank[2] + p[2]])  # a place of the engine in the car

    k.begin("frame")
    kick = lambda x: 0.16 * np.exp(-(((x - xr) / 0.42) ** 4)) + 0.10 / (1 + np.exp(-(x - xf + 0.35) / 0.07))
    z = r * 0.72
    last = max(xr - 0.62, -L / 2 + 0.24)
    ladder_frame(k, last, xf + fo - 0.16, 0.46, z, 0.085, [last + 0.02, xr + 0.62, (xf + xr) / 2 + 0.1, xf - 0.52], COAT, 0.065, kick)
    k.part(BELOW)  # the cradle under the engine
    low = r - 0.10
    for s in (-1, 1):
        k.beam([(xf - 0.34, s * 0.36, low), (xf - 0.10, s * 0.33, low - 0.01), (xf + 0.18, s * 0.33, low - 0.01), (xf + 0.40, s * 0.38, low + 0.02)], 0.060, 0.055, SATIN, "paint")
    for d in (-0.30, 0.36):
        k.beam([(xf + d, -0.36, low), (xf + d, 0.36, low)], 0.075, 0.050, SATIN, "paint")
    spots = [(xf - 0.62, s * 0.46, z - 0.0425 + kick(xf - 0.62)) for s in (-1, 1)] + [(xr + 0.72, s * 0.46, z - 0.0425 + kick(xr + 0.72)) for s in (-1, 1)]
    stands(k, spots)
    k.part(DOWN)  # the bulkhead before the feet of the driver
    wall, up = xf - 0.42, hood + 0.13
    k.across(np.array([(-0.50, z + 0.05), (-0.20, z + 0.02), (-0.14, z + 0.13), (0.14, z + 0.13), (0.20, z + 0.02), (0.50, z + 0.05), (0.56, up - 0.10), (0.44, up), (-0.44, up), (-0.56, up - 0.10)]), wall, 0.010, COAT, "paint")
    for h in np.linspace(z + 0.20, up - 0.05, 4):
        k.box((wall, 0, h), (0.022, 0.92, 0.014), COAT, "paint", 0.005)
    for q in (-1, 1):  # the towers that take the front struts
        k.part(DOWN)
        ty, tz = q * tower[0], tower[1]
        k.beam([(xf - 0.035, q * 0.45, z + kick(xf) + 0.03), (xf - 0.035, q * (tower[0] - 0.10), tz - 0.16), (xf - 0.035, q * (tower[0] - 0.09), tz - 0.01)], 0.17, 0.018, COAT, "paint")
        k.beam([(wall, q * 0.47, tz - 0.02), (xf - 0.035, q * (tower[0] - 0.085), tz - 0.005), (xf + 0.22, q * 0.48, tz - 0.08), (xf + 0.36, q * 0.47, z + kick(xf + 0.36) + 0.03)], 0.050, 0.045, COAT, "paint")
        k.flat(rect(0.19, 0.20, xf - 0.035, ty, 0.05), tz + 0.004, 0.010, COAT, "paint", [circle(xf - 0.035, ty, 0.036, 20)])
    k.part(DOWN)  # the arch that takes the rear dampers
    ry = half - 0.28
    k.beam([(xr - 0.17, -0.46, z + kick(xr - 0.17)), (xr - 0.17, -ry + 0.02, r + 0.36), (xr - 0.17, -ry + 0.06, r + 0.425), (xr - 0.17, ry - 0.06, r + 0.425), (xr - 0.17, ry - 0.02, r + 0.36), (xr - 0.17, 0.46, z + kick(xr - 0.17))], 0.060, 0.030, COAT, "paint")
    k.part(AHEAD)  # the beam behind the bumper
    xb = xf + fo - 0.15
    k.beam([(xb - 0.10, -W * 0.36, z + 0.10), (xb, -W * 0.22, z + 0.10), (xb + 0.012, 0, z + 0.10), (xb, W * 0.22, z + 0.10), (xb - 0.10, W * 0.36, z + 0.10)], 0.045, 0.095, ZINC, "steel")
    radiator(k, xb - 0.09, z + 0.03, hood, W * 0.40, 2, (on((0.10, 0.10, 0.27)), on((0.22, 0.08, 0.10))))
    battery(k, xf + 0.16, 0.50, r + 0.27, 0.92)
    k.part(DOWN)  # the box of the air filter, and its pipe
    a = on(fixed["intake"])
    k.box((xf + 0.36, 0.42, hood - 0.02), (0.20, 0.20, 0.12), BLACK, "plain", 0.025)
    for d in range(5):
        k.box((xf + 0.29 + d * 0.035, 0.42, hood + 0.042), (0.008, 0.16, 0.006), BLACK, "plain", 0.001)
    k.bellows((xf + 0.36, 0.33, hood - 0.02), a, 0.036, 0.034, 9)
    k.part(DOWN)  # the brake servo and its reservoir
    k.lathe([(-0.10, 0.0), (-0.10, 0.10), (-0.075, 0.115), (-0.035, 0.115), (0.0, 0.08), (0.0, 0.025), (0.10, 0.022), (0.10, 0.0)], (xf - 0.30, 0.36, hood + 0.02), BLACK, "steel", "X", 28)
    k.box((xf - 0.245, 0.36, hood + 0.062), (0.10, 0.055, 0.045), "#e6e3d6", "plain", 0.010)
    k.lathe([(0.082, 0.017), (0.100, 0.017), (0.100, 0.0)], (xf - 0.245, 0.36, hood), YELLOW, "plain", "Z", 14)
    k.part(DOWN)  # the coolant
    k.box((xf - 0.16, -0.50, hood - 0.02), (0.13, 0.15, 0.13), "#dfe4df", "plain", 0.03)
    k.lathe([(0.045, 0.022), (0.065, 0.022), (0.065, 0.0)], (xf - 0.16, -0.50, hood), BLUE, "plain", "Z", 14)
    tank(k, xr + 0.62, 0.0, z + 0.085, (0.42, 0.78, 0.19))
    end = last + 0.12
    e = on(fixed["exhaust"])
    q = z - 0.015
    exhaust(k, e, [e + (-0.05, 0, -0.10), (xf - 0.30, e[1] * 0.5, q), (xf - 0.95, 0.0, q), (xr + 0.95, 0.06, q), (xr + 0.36, 0.30, q + 0.01), (xr - 0.02, 0.33, q + 0.05), (end + 0.02, 0.26, q + 0.05)], ((end, -0.30, q + 0.05), (end, 0.30, q + 0.05)),
            [((end - 0.09, t * 0.52, q + 0.05), (-L / 2 + 0.17, t, c.get("tail", r - 0.13))) for t in tails], 0.024)
    k.part(BELOW)  # brake and fuel lines along the floor
    for i, col in enumerate((ZINC, "#7d8a4a", ZINC)):
        k.curve([(xf - 0.40, 0.40 - i * 0.018, z + 0.05), (xf - 0.80, 0.41 - i * 0.018, z + 0.01), (xr + 0.85, 0.41 - i * 0.018, z + 0.01), (xr + 0.35, 0.40 - i * 0.018, z + 0.12)], 0.0035, col, "steel", 6)

    k.begin("axles")
    front_axle(k, c)
    if rear == "driven":
        propeller(k, xf - 0.16, r - 0.03, xr + 0.17, r - 0.01, 0.030)
    rear_axle(k, c)
    return k.made(name)


def saloon():
    return car("mech_saloon", 4.68, 1.83, 0.86, 2.80, 0.335, 0.225, RED, "links", (0.545, 0.775), 0.68, damper=BLUE, tail=0.20)


def hatch():
    return car("mech_hatch", 4.28, 1.80, 0.84, 2.63, 0.325, 0.215, "#2b2e34", "beam", (0.535, 0.79), 0.69, tails=(0.52,), springs=BLUE, damper=RED, caliper=YELLOW, tail=0.215)


def city():
    return car("mech_city", 3.60, 1.65, 0.66, 2.30, 0.295, 0.19, "#2d6f9f", "beam", (0.475, 0.80), 0.69, 3, tails=(0.42,), arm=0.34, damper="#3c4249", caliper="#3c4249", tail=0.225)


def suv():
    return car("mech_suv", 4.60, 1.87, 0.90, 2.69, 0.365, 0.24, "#b8481a", "driven", (0.565, 0.93), 0.84, springs=YELLOW, damper=BLUE, tails=(), spring=0.064)


def heavy(name: str, xf: float, xr: float, r: float, half: float, crank, n: int, s: float, rails, back: bool = False, **o):
    """A van, a lorry, a bus: a ladder frame, two bridges. `crank`: (x, z) of the middle of its engine; `s`: how much larger than a car's; `rails`: (tail, nose, y, z, height);
    `back`: an engine in the tail looks backwards, its box toward the axle."""
    k = Mech()
    x, z = crank
    k.floor = -z / s + 0.002
    fixed: dict = {}

    def sized(build):
        keep = k.at.copy()
        from mathutils import Matrix
        k.at = k.at @ Matrix.Translation((x, 0, z)) @ Matrix.Rotation(np.pi if back else 0.0, 4, "Z") @ Matrix.Scale(s, 4)
        build()
        k.at = keep
    sized(lambda: fixed.update(engine(k, n, o.get("cover", "#3d6e4e"), True, True, o.get("fan", True))))
    sized(lambda: fixed.update(end=gearbox(k, fixed["x0"], False)))
    turn = np.array([-1, -1, 1]) if back else np.ones(3)
    end = x + fixed["end"] * s * turn[0]
    on = lambda p: np.array([x, 0, z]) + np.array(p) * s * turn

    k.begin("frame")
    x0, x1, y, zr, high = rails
    ladder_frame(k, x0, x1, y, zr, high, o["crosses"], o.get("paint", SATIN), 0.075 if s > 1.1 else 0.065, o.get("kick"))
    stands(k, [(a, q * y, zr + (o["kick"](a) if o.get("kick") else 0) - high / 2) for a in o["stands"] for q in (-1, 1)])
    if o.get("radiator"):
        a, lo, hi, wide = o["radiator"]
        radiator(k, a, lo, hi, wide, 1, (on((0.25, 0.03, 0.30)), on((0.25, 0.08, 0.10))), o.get("fan", True) is False)
    battery(k, *o["battery"], 1.15)
    if o.get("battery2"):
        battery(k, *o["battery2"], 1.15)
    for a, b, h, size, col in o.get("tanks", ()):
        tank(k, a, b, h, size, col)
    for a, b, h, long in o.get("air", ()):  # bottles of compressed air for the brakes
        k.part(BELOW)
        k.lathe([(a - long / 2, 0.0), (a - long / 2 + 0.01, 0.08), (a - long / 2 + 0.05, 0.118), (a + long / 2 - 0.05, 0.118), (a + long / 2 - 0.01, 0.08), (a + long / 2, 0.0)], (0, b, h), o.get("bottles", "#5a6067"), "steel", "X", 26)
        for d in (-0.25, 0.25):
            k.lathe([(a + d * long - 0.014, 0.121), (a + d * long + 0.014, 0.121)], (0, b, h), ZINC, "steel", "X", 26)
        k.curve([(a, b, h + 0.118), (a, b, h + 0.17), (a - 0.2, b * 0.9, h + 0.20), (a - 0.5, b * 0.8, h + 0.20)], 0.007, BLUE, "rubber", 8)
    e = on(fixed["exhaust"])
    exhaust(k, e, [e + (-0.05, 0, -0.12), *o["pipe"]], o["silencer"], o["tails"], 0.030 if s < 1.1 else 0.045)
    k.part(DOWN)  # the filter of the air
    a, b, h = o["filter"]
    k.lathe([(a - 0.17, 0.0), (a - 0.17, 0.115), (a - 0.155, 0.125), (a + 0.155, 0.125), (a + 0.17, 0.10), (a + 0.17, 0.0)], (0, b, h), BLACK, "plain", "X", 26)
    k.bellows((a - 0.17, b, h), on(fixed["intake"]), 0.05, 0.045, 8)

    k.begin("axles")
    face = half - 0.075
    solid_axle(k, xf, r, face, False, 1.0 if s < 1.1 else 1.35, o.get("drop", 0.0))
    k.place(lambda: solid_axle(k, 0.0, r, face - o.get("twin", 0.0), True, 1.15 if s < 1.1 else 1.5), (xr, 0, 0), 180 if back else 0)
    lift = lambda a: zr + (o["kick"](a) if o.get("kick") else 0) - high / 2
    if o.get("air_springs"):
        for a in (xf, xr):
            for d in ((-0.30, 0.30) if a == xr else (0.0,)):
                for q in (-1, 1):
                    air_spring(k, a + d, q * (y + 0.02), r + 0.05, max(0.18, lift(a) - r - 0.05), 0.12)
            for q in (-1, 1):  # the arms that hold it in line, and the dampers
                k.part(SIDE)
                k.beam([(a - 0.36, q * (y + 0.02), r + 0.02), (a + 0.36, q * (y + 0.02), r + 0.02)] if a == xr else [(a, q * (y + 0.02), r - 0.02), (a, q * (y + 0.02), r + 0.05)], 0.09, 0.05, SATIN, "paint")
                k.link((a + 0.02, q * (y - 0.16), r + 0.05), (a + 0.62, q * (y - 0.10), lift(a) - 0.02), 0.020, ALU, 0.034, (0, 1, 0))
    else:
        for a, long in ((xf, o["leaf"][0]), (xr, o["leaf"][1])):
            for q in (-1, 1):
                leaf_spring(k, a, q * y, r + (0.10 if a == xf else 0.16) * (1 if s > 1.1 else 0.72), long, 6 if a == xf else 9, 0.075 if s > 1.1 else 0.062)
    for a, sgn in ((xf, 1), (xr, -1)):
        def damper(a=a, sgn=sgn):
            k.part(SIDE)
            u, v = np.array([a + sgn * 0.16, -(y + 0.13), r + 0.02]), np.array([a + sgn * 0.30, -(y + 0.085), lift(a) + high * 0.4])
            t = v - u
            k.tube([u, u + t * 0.50], 0.034, o.get("damper", YELLOW), "paint", 18)
            k.tube([u + t * 0.46, u + t * 0.94], 0.041, BLACK, "steel", 18)
            for p in (u, v):
                k.bar(p - (0, 0.03, 0), p + (0, 0.03, 0), 0.026, BLACK, "rubber", 16)
        k.sides(damper)
    k.sides(lambda: heavy_brake(k, xf, -face, r, r * 0.46, o.get("caliper", RED)))
    k.sides(lambda: heavy_brake(k, xr, -(face - o.get("twin", 0.0)), r, r * 0.46, o.get("caliper", RED)))
    if end > xr:
        propeller(k, end + 0.02, z - 0.01, xr + 0.215 * (1.15 if s < 1.1 else 1.5), r, 0.040 if s < 1.1 else 0.052)
    else:  # an engine in the tail: the shaft goes forward to the bridge
        propeller(k, xr - 0.215 * 1.5, r, end + 0.02, z - 0.01, 0.052)
    k.part(BELOW)  # the steering box and its rod
    side = 0.32 if s < 1.1 else y + 0.08
    k.box((xf + 0.42, side, lift(xf) + 0.05), (0.16, 0.12, 0.16), ALU, "cast", 0.02)
    k.bar((xf + 0.42, side, lift(xf) - 0.04), (xf - 0.16, side, r - 0.03), 0.016, ZINC, "steel", 12)
    return k.made(name)


def van():
    kick = lambda x: 0.17 * np.exp(-(((x + 1.70) / 0.55) ** 4)) + 0.10 / (1 + np.exp(-(x - 1.45) / 0.06))
    return heavy("mech_van", 1.87, -1.70, 0.35, 1.01 - 0.1175 - 0.03, (2.12, 0.62), 4, 1.05, (-2.62, 2.60, 0.44, 0.40, 0.12), crosses=[-2.55, -1.05, -0.2, 0.75, 2.52], kick=kick, stands=(0.95, -0.75), radiator=(2.60, 0.52, 0.98, 0.72), battery=(2.25, 0.62, 0.72),
                 tanks=[(0.15, -0.68, 0.42, (0.85, 0.36, 0.26), BLACK)], pipe=[(1.45, -0.20, 0.36), (0.75, -0.20, 0.33), (-0.35, 0.22, 0.33)], silencer=((-0.35, 0.22, 0.33), (-0.95, 0.22, 0.33)), tails=[((-0.95, 0.22, 0.33), (-2.70, 0.62, 0.36))], filter=(2.32, -0.52, 0.92), leaf=(1.0, 1.35), cover="#2d6f9f")


def lorry():
    return heavy("mech_lorry", 2.80, -1.95, 0.49, 1.21 - 0.15 - 0.03, (2.72, 0.76), 6, 1.28, (-4.0, 3.55, 0.40, 0.86, 0.22), crosses=[-3.9, -2.9, -1.1, 0.1, 1.2, 3.45], stands=(1.55, -0.70), radiator=(3.62, 0.62, 1.12, 0.86), battery=(1.35, -0.80, 0.78), battery2=(1.05, -0.80, 0.78),
                 tanks=[(0.55, 0.80, 0.72, (1.0, 0.50, 0.50), STEEL)], air=[(-0.75, 0.30, 0.62, 0.60), (-0.75, -0.30, 0.62, 0.60)], pipe=[(2.1, -0.34, 0.50), (1.3, -0.40, 0.50), (0.75, -0.62, 0.55)], silencer=((0.75, -0.66, 0.58), (0.10, -0.66, 0.58)), tails=[((0.10, -0.66, 0.58), (-0.35, -1.10, 0.52))], filter=(1.55, 0.52, 1.02), leaf=(1.35, 1.55), twin=0.10)


def fire():
    return heavy("mech_fire", 2.72, -1.75, 0.49, 1.225 - 0.15 - 0.03, (2.72, 0.76), 6, 1.28, (-4.1, 3.55, 0.40, 0.86, 0.22), crosses=[-4.0, -3.0, -0.9, 0.1, 1.2, 3.45], stands=(1.45, -0.55), radiator=(3.66, 0.62, 1.12, 0.86), battery=(1.35, -0.80, 0.78), battery2=(1.05, -0.80, 0.78),
                 tanks=[(0.55, 0.80, 0.72, (1.0, 0.50, 0.50), STEEL)], air=[(-0.55, 0.30, 0.62, 0.60), (-0.55, -0.30, 0.62, 0.60)], pipe=[(2.1, -0.34, 0.50), (1.3, -0.40, 0.50), (0.75, -0.62, 0.55)], silencer=((0.75, -0.66, 0.58), (0.10, -0.66, 0.58)), tails=[((0.10, -0.66, 0.58), (-0.30, -1.10, 0.52))], filter=(1.55, 0.52, 1.02), leaf=(1.35, 1.55), twin=0.10, cover="#b3120f", paint="#7c1512")


def coach(name: str, x0: float, long: float, wheels, cover: str, paint: str):
    xf, xr = x0 - wheels[0], x0 - wheels[1]
    tail = x0 - long
    kick = lambda x: 0.30 * np.exp(-(((x - xr) / 0.75) ** 4)) + 0.26 * np.exp(-(((x - xf) / 0.62) ** 4)) + 0.22 / (1 + np.exp((x - (xr - 1.1)) / 0.12))
    return heavy(name, xf, xr, 0.48, 1.275 - 0.145 - 0.03, (tail + 0.62, 0.74), 6, 1.18, back=True, rails=(tail + 0.15, x0 - 0.35, 0.50, 0.42, 0.14), crosses=[*np.arange(tail + 0.22, x0 - 0.4, 1.15)], kick=kick, stands=(xf - 0.95, xr + 1.05, (xf + xr) / 2), battery=(xf + 1.05, 0.75, 0.52), battery2=(xf + 1.35, 0.75, 0.52), fan=True,
                 tanks=[(xf - 1.15, 0.0, 0.62, (0.75, 0.80, 0.24), BLACK)], air=[(xf - 1.95, 0.24, 0.55, 0.62), (xf - 1.95, -0.24, 0.55, 0.62), (xr + 1.35, 0.24, 0.55, 0.62)], bottles="#c7ccd0", pipe=[(tail + 0.95, 0.55, 0.52), (tail + 1.30, 0.72, 0.52), (tail + 1.55, 0.80, 0.55)], silencer=((tail + 1.55, 0.82, 0.58), (tail + 0.80, 0.82, 0.58)),
                 tails=[((tail + 0.80, 0.82, 0.58), (tail + 0.03, 0.95, 0.42))], filter=(tail + 0.95, -0.72, 1.05), air_springs=True, twin=0.12, cover=cover, paint=paint)


def bus():
    return coach("mech_bus", 6.0, 12.0, (2.72, 8.62), "#0f7f86", COAT)


def double():
    return coach("mech_double", 5.45, 10.9, (2.62, 7.05), RED, COAT)


MODELS = {"mech_saloon": saloon, "mech_hatch": hatch, "mech_city": city, "mech_suv": suv, "mech_van": van, "mech_lorry": lorry, "mech_fire": fire, "mech_bus": bus, "mech_double": double}

if __name__ == "__main__":
    _ = BEHIND
    raise SystemExit(ba.run(MODELS))
