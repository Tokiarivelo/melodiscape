"""Machines made in front of the listener: a skeleton clock under its dome, a skeleton watch, an engine and its car.

    ~/.venvs/bpy/bin/python -W ignore scripts/blender/build_making.py OUT_DIR [clock watch engine]

Nothing here copies an existing maker's design: the trains are worked out from tooth counts, so they mesh and the hands turn at the right pace.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import making_kit as K  # noqa: E402
from making_kit import (  # noqa: E402
    TAU,
    Machine,
    box,
    escape_wheel,
    jewel,
    joined,
    lathe,
    moved,
    outline,
    ring_path,
    screw,
    spiral,
    text,
    tube,
    wheel,
)

UPRIGHT = (90, 0, 0)  # what is drawn flat faces the front (-Y)


def capsule(a, b, w0: float, w1: float | None = None, n: int = 8) -> list[tuple[float, float]]:
    """Outline of a bar with round ends."""
    w1 = w0 if w1 is None else w1
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    return [(b[0] + w1 * math.cos(t - math.pi / 2 + math.pi * i / n), b[1] + w1 * math.sin(t - math.pi / 2 + math.pi * i / n)) for i in range(n + 1)] + [
        (a[0] + w0 * math.cos(t + math.pi / 2 + math.pi * i / n), a[1] + w0 * math.sin(t + math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]


def bowed(points, wide: float) -> list[tuple[float, float]]:
    """Outline of a band along a curved line, wider in its middle."""
    left, right = [], []
    n = len(points) - 1
    for i, (x, y) in enumerate(points):
        ax, ay = points[max(0, i - 1)]
        bx, by = points[min(n, i + 1)]
        d = math.hypot(bx - ax, by - ay)
        w = wide * (0.72 + 0.28 * math.sin(math.pi * i / n))
        nx, ny = -(by - ay) / d * w, (bx - ax) / d * w
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return left + right[::-1]


def curve(a, c, b, n: int = 14):
    return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * c[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * c[1] + t * t * b[1]) for t in (i / n for i in range(n + 1))]


ROMAN = ("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")


def leaf_hand(long: float, wide: float, thick: float, name: str = "blued"):
    """A hand along +y with a ring near its end, as the hands of old watches."""
    eye, ring = 0.68 * long, 1.15 * wide
    body = [(-0.45 * wide, 0), (-0.32 * wide, eye - ring), (0.32 * wide, eye - ring), (0.45 * wide, 0)]
    tip = [(-0.4 * wide, eye + 0.8 * ring), (0, long), (0.4 * wide, eye + 0.8 * ring)]
    tail = [(-0.4 * wide, 0), (0.4 * wide, 0), (0.55 * wide, -0.16 * long), (-0.55 * wide, -0.16 * long)]
    return joined(outline([body[::-1]], thick, 0.2 * thick, name), outline([tip[::-1]], thick, 0.2 * thick, name), outline([tail], thick, 0.2 * thick, name),
                  moved(outline([ring_path(ring, 24), ring_path(0.62 * ring, 20)], thick, 0.2 * thick, name), (0, eye, 0)), lathe([(0, -0.6 * thick), (0.95 * wide, -0.6 * thick), (0.95 * wide, 0.7 * thick), (0, 1.0 * thick)], name, 24))


# --- the clock ---------------------------------------------------------------------------------------------------------------------------------------

def clock(out: str) -> None:
    """A skeleton clock under a glass dome, 0.40 m high: mahogany base, two cut brass plates, spring barrel, going train, anchor escapement, pendulum, bell."""
    m = Machine("making_clock", [("base", 0.1), ("frame", 0.14), ("train", 0.27), ("escapement", 0.16), ("dial", 0.21), ("case", 0.12)], 0.44, runs="escapement", pace="tick")
    M = 0.0012
    # Tooth counts: great 96 -> 12 centre 80 -> 10 third 75 -> 10 escape. The anchor lets one tooth of thirty go at each second beat.
    def reach(a: int, b: int) -> float:
        return M * (a + b) / 2

    great = (0.0, 0.128)
    centre = (0.0, great[1] + reach(96, 12))
    third = (centre[0] + reach(80, 10) * math.cos(math.radians(28)), centre[1] + reach(80, 10) * math.sin(math.radians(28)))
    escape = (third[0] + reach(75, 10) * math.cos(math.radians(129)), third[1] + reach(75, 10) * math.sin(math.radians(129)))
    anchor = (escape[0], escape[1] + 0.041)
    turns = {"escape": 1.0}
    turns["third"] = -turns["escape"] * 10 / 75
    turns["centre"] = -turns["third"] * 10 / 80
    turns["great"] = -turns["centre"] * 12 / 96
    front, back = -0.030, 0.030

    # Base.
    oval = (1.0, 0.68, 1.0)
    base = moved(lathe([(0, 0.006), (0.146, 0.006), (0.152, 0.010), (0.152, 0.020), (0.147, 0.026), (0.139, 0.030), (0.136, 0.040), (0.133, 0.046), (0.126, 0.049), (0, 0.049)], "wood", 96), scale=oval)
    m.add("base_wood", base, "base", come=(0, 0, 0.9))
    for k, (x, y) in enumerate(((-0.105, -0.055), (0.105, -0.055), (0.105, 0.055), (-0.105, 0.055))):
        m.add(f"base_foot_{k}", lathe([(0, 0), (0.011, 0), (0.014, 0.004), (0.013, 0.008), (0.009, 0.010), (0, 0.010)], "brass", 32), "base", (x, y, 0), come=(1.6 * x / 0.1, 1.6 * y / 0.1, 0.25), spin=2)
    m.add("base_ring", moved(lathe([(0.1275, 0.046), (0.1345, 0.046), (0.1345, 0.052), (0.1325, 0.0545), (0.1295, 0.0545), (0.1275, 0.052)], "brass", 96, True), scale=oval), "base", come=(0, 0, 1.1))
    m.add("base_velvet", moved(lathe([(0, 0.049), (0.1265, 0.049), (0.1265, 0.0505), (0, 0.0508)], "dark", 96), scale=oval), "base", come=(0, 0, 0.9))

    # Two plates, each cut from one sheet: arches from the feet to the pivots, rings at the pivots.
    foot = 0.052
    pivots = {"great": great, "centre": centre, "third": third, "escape": escape, "anchor": anchor}

    def plate(at_front: bool):
        lines = []
        for s in (-1, 1):
            lines.append(bowed(curve((s * 0.058, foot + 0.004), (s * 0.075, 0.120), (s * 0.044, 0.185)), 0.0052))
            lines.append(bowed(curve((s * 0.044, 0.185), (s * 0.026, 0.215), (s * 0.030, 0.252)), 0.0046))
            lines.append(bowed(curve((s * 0.030, 0.252), (s * 0.032, 0.292), (0, 0.318)), 0.0044))
            lines.append(bowed(curve((s * 0.066, 0.110), (s * 0.034, 0.100), (0, great[1])), 0.0042))
            lines.append(bowed(curve((s * 0.044, 0.185), (s * 0.02, 0.182), centre), 0.0042))
            lines.append(capsule((s * 0.040, foot + 0.005), (s * 0.076, foot + 0.005), 0.0062))
        lines.append(bowed(curve((-0.058, foot + 0.02), (0, 0.108), (0.058, foot + 0.02)), 0.0042))
        lines.append(bowed(curve((0.030, 0.252), (0.036, 0.236), third), 0.0036))
        lines.append(bowed(curve((-0.030, 0.252), (-0.01, 0.262), escape), 0.0036))
        lines.append(bowed(curve((0.030, 0.258), (0.02, 0.268), escape), 0.0036))
        lines.append(bowed(curve((-0.025, 0.290), (-0.01, 0.300), anchor), 0.0036))
        parts = [outline([line], 0.0050, 0.0007, "brass") for line in lines]
        for i, p in enumerate(parts):
            moved(p, (0, 0, 0.00001 * i))
        for name, p in pivots.items():
            r = 0.0105 if name in ("great", "centre") else 0.0082
            parts.append(moved(outline([ring_path(r, 40), ring_path(0.0022, 16)], 0.0056, 0.0008, "brass"), (*p, 0)))
        parts.append(moved(outline([ring_path(0.0100, 40)], 0.0060, 0.0008, "brass"), (0, 0.318, 0)))
        return joined(*parts)

    m.add("plate_back", plate(False), "frame", (0, back, 0), UPRIGHT, come=(0, 1.2, 0.2))
    posts = ((-0.058, foot + 0.005), (0.058, foot + 0.005), (-0.044, 0.185), (0.044, 0.185), (0, 0.318))
    for k, (x, z) in enumerate(posts):
        pillar = lathe([(0, -0.0275), (0.0062, -0.0275), (0.0062, -0.022), (0.0045, -0.020), (0.0036, -0.012), (0.0050, -0.002), (0.0050, 0.002), (0.0036, 0.012), (0.0045, 0.020), (0.0062, 0.022), (0.0062, 0.0275), (0, 0.0275)], "brass", 32)
        m.add(f"pillar_{k}", pillar, "frame", (x, 0, z), UPRIGHT, come=(0.3 * x / 0.05, -1.3, 0.1), spin=4)

    def pinion(n: int, long: float, y: float):
        """Leaves cut in the arbor itself."""
        return moved(wheel(n, M, long, "steel", 0), (0, 0, -y))

    def arbor(a: float, b: float, r: float = 0.0019):
        """From y = a to y = b, thinner at its pivots."""
        return lathe([(0, -b), (0.0012, -b), (0.0012, -b + 0.004), (r, -b + 0.0045), (r, -a - 0.0045), (0.0012, -a - 0.004), (0.0012, -a), (0, -a)], "steel", 20)

    def on(name: str, how: str = "turn", **more) -> dict:
        return {"how": how, "ratio": round(turns[name], 6), **more}

    # Depths of the wheels, front to back.
    dg, dc, dt, de = 0.014, 0.000, -0.012, 0.012
    m.add("spring", spiral(0.0075, 0.040, 11, 0.00045, 0.0085, "blued"), "train", (great[0], dg - 0.010, great[1]), UPRIGHT, come=(-1.3, 0, 0.2), spin=3, run=on("great"))
    great_wheel = joined(moved(wheel(96, M, 0.0032, "brass", 6), (0, 0, -dg)), arbor(front - 0.012, back + 0.004, 0.0034),
                         moved(lathe([(0.0425, 0), (0.0445, 0), (0.0445, 0.0125), (0.0425, 0.0125)], "brass", 72, True), (0, 0, -dg + 0.0016)))
    m.add("great_wheel", great_wheel, "train", (great[0], 0, great[1]), UPRIGHT, come=(-1.2, -0.5, 0.1), spin=1.5, run=on("great"))
    # A tooth of one in a gap of the next: worked out for a wheel whose tooth starts at angle 0.
    def meshed(a: float, z0: int, z1: int, way: float) -> float:
        """Turn of the second wheel (degrees) for a turn `a` of the first, the way from one to the other being `way`."""
        return way + 180 - 180 / z1 + z0 / z1 * (way - a)

    turn_c = meshed(0, 96, 12, 90)
    m.add("centre_wheel", moved(joined(moved(wheel(80, M, 0.0026, "rose", 5), (0, 0, -dc)), pinion(12, 0.008, dg), arbor(front - 0.018, back + 0.002, 0.0024)), turn=(0, 0, turn_c)), "train", (centre[0], 0, centre[1]), UPRIGHT, come=(1.2, -0.4, 0.3), spin=-2, run=on("centre"))
    turn_t = meshed(turn_c, 80, 10, 28)
    m.add("third_wheel", moved(joined(moved(wheel(75, M, 0.0024, "brass", 5), (0, 0, -dt)), pinion(10, 0.008, dc), arbor(front + 0.0005, back, 0.0019)), turn=(0, 0, turn_t)), "train", (third[0], 0, third[1]), UPRIGHT, come=(1.1, -0.3, 0.6), spin=3, run=on("third"))
    turn_e = meshed(turn_t, 75, 10, 129)
    m.add("escape_arbor", moved(joined(pinion(10, 0.007, dt), arbor(front + 0.0005, back, 0.0018), moved(lathe([(0, -0.003), (0.0045, -0.003), (0.0045, 0.003), (0, 0.003)], "brass", 28), (0, 0, -de))), turn=(0, 0, turn_e)), "train", (escape[0], 0, escape[1]), UPRIGHT, come=(-0.9, -0.2, 0.7), spin=-4, run=on("escape"))
    ratchet = joined(outline([[(0.0150 * (1.0 if j else 0.86) * math.cos(TAU * (i + 0.06 * j) / 24), 0.0150 * (1.0 if j else 0.86) * math.sin(TAU * (i + 0.06 * j) / 24)) for i in range(24) for j in (0, 1)], ring_path(0.003, 16)], 0.0022, 0.0003, "steel"),
                     moved(box((0.0052, 0.0052, 0.006), "steel", 0.0005), (0, 0, 0.004)))
    m.add("plate_front", plate(True), "train", (0, front, 0), UPRIGHT, come=(0, -1.3, 0.1))
    for k, (x, z) in enumerate(posts):
        m.add(f"screw_front_{k}", screw(0.0046, 0.007), "train", (x, front - 0.0026, z), UPRIGHT, come=(0, -0.9, 0), spin=7)
    m.add("ratchet", ratchet, "train", (great[0], front - 0.0044, great[1]), UPRIGHT, come=(-0.8, -0.9, 0), spin=2)
    click = joined(outline([capsule((0, 0), (-0.0125, 0.0045), 0.0026, 0.0011)], 0.0022, 0.0003, "steel"), screw(0.0027, 0.004))
    m.add("click", click, "train", (great[0] + 0.0265, front - 0.0044, great[1] + 0.003), UPRIGHT, come=(0.8, -0.8, 0), spin=1)
    for name, p in pivots.items():
        if name in ("great", "centre"):
            continue
        m.add(f"jewel_{name}", jewel(0.0042), "train", (p[0], front - 0.0031, p[1]), UPRIGHT, come=(0.2, -0.9, 0.2), spin=3, wait=20)

    # Escapement.
    m.add("escape_wheel", moved(escape_wheel(30, 0.0300, 0.0020, "steel"), turn=(0, 0, 4)), "escapement", (escape[0], de, escape[1]), UPRIGHT, come=(-1.0, -0.2, 0.4), spin=-3, run=on("escape"))
    pallet = joined(outline([bowed(curve((-0.0240, -0.0200), (-0.021, 0.004), (0, 0.0035)), 0.0021)], 0.0028, 0.0004, "steel"), outline([bowed(curve((0.0240, -0.0200), (0.021, 0.004), (0, 0.0035)), 0.0021)], 0.0028, 0.0004, "steel"),
                    moved(outline([ring_path(0.0052, 28), ring_path(0.0016, 14)], 0.0036, 0.0005, "steel"), (0, 0, 0)), moved(box((0.0035, 0.0055, 0.0036), "ruby", 0.0004), (-0.0236, -0.0212, 0), (0, 0, 24)), moved(box((0.0035, 0.0055, 0.0036), "ruby", 0.0004), (0.0236, -0.0212, 0), (0, 0, -24)))
    swing = {"how": "swing", "ratio": 0.055, "phase": 0}
    m.add("anchor", joined(moved(pallet, (0, 0, -de)), arbor(front + 0.0005, back + 0.012, 0.0017)), "escapement", (anchor[0], 0, anchor[1]), UPRIGHT, come=(0, -0.3, 0.9), run=swing)
    bob_z, py = 0.098, back + 0.012
    long = anchor[1] - bob_z
    rod = joined(moved(outline([capsule((0, 0), (0, -long + 0.012), 0.0014)], 0.0016, 0.0003, "steel")), moved(outline([ring_path(0.0046, 24), ring_path(0.0013, 12)], 0.0026, 0.0004, "brass")))
    m.add("pendulum_rod", rod, "escapement", (anchor[0], py, anchor[1]), UPRIGHT, come=(0, 0.6, 1.0), run=swing)
    # Turned with its middle at the hook, so that it swings with the rod.
    bob = moved(lathe([(0, -0.0075), (0.012, -0.0068), (0.020, -0.0038), (0.0232, 0), (0.0222, 0.0022), (0.0200, 0.0040), (0.0180, 0.0046), (0.0170, 0.0040), (0.0120, 0.0066), (0, 0.0078)], "brass", 64), (0, -long, 0))
    m.add("pendulum_bob", bob, "escapement", (anchor[0], py, anchor[1]), UPRIGHT, come=(-1.1, 0.4, 0), run=swing)
    m.add("pendulum_nut", moved(joined(lathe([(0, -0.004), (0.0042, -0.004), (0.0042, 0.004), (0, 0.004)], "steel", 24)), (0, -long - 0.027, 0), (90, 0, 0)), "escapement", (anchor[0], py, anchor[1]), UPRIGHT, come=(0, 0.3, -0.1), run=swing)

    # Dial, hands, bell.
    dial_y = front - 0.0165
    ring = joined(lathe([(0.0515, -0.0008), (0.0725, -0.0008), (0.0725, 0.0006), (0.0720, 0.0011), (0.0520, 0.0011), (0.0515, 0.0006)], "enamel", 128, True), lathe([(0.0722, -0.0016), (0.0752, -0.0016), (0.0756, 0.0010), (0.0742, 0.0026), (0.0724, 0.0012)], "brass", 128, True),
                  lathe([(0.0490, -0.0014), (0.0517, -0.0014), (0.0518, 0.0012), (0.0504, 0.0022), (0.0488, 0.0010)], "brass", 128, True))
    m.add("dial_ring", ring, "dial", (centre[0], dial_y, centre[1]), UPRIGHT, come=(0, -1.3, 0.4), spin=0.5)
    for k in range(3):
        a = TAU * k / 3 + math.pi / 2
        x, z = centre[0] + 0.049 * math.cos(a), centre[1] + 0.049 * math.sin(a)
        m.add(f"dial_leg_{k}", lathe([(0, -0.0135), (0.0018, -0.0135), (0.0018, -0.0005), (0.0030, -0.0005), (0.0030, 0.0012), (0, 0.0018)], "brass", 20), "dial", (x, dial_y, z), UPRIGHT, come=(0, -0.8, 0), spin=5)
    for h, word in enumerate(ROMAN):
        a = TAU * h / 12
        numeral = moved(text(word, 0.0140, 0.0006, 0.00012, "ink"), (0, 0.0610, 0), scale=(0.82, 1, 1))
        m.add(f"hour_{h}", moved(numeral, (0, 0, 0.0014), (0, 0, -math.degrees(a))), "dial", (centre[0], dial_y, centre[1]), UPRIGHT, come=(0.8 * math.sin(a), -0.5, 0.8 * math.cos(a)))
    minutes = joined(*[moved(box((0.0004 if i % 5 else 0.0010, 0.0022, 0.0004), "ink"), (0.0700 * math.sin(TAU * i / 60), 0.0700 * math.cos(TAU * i / 60), 0.0013), (0, 0, -6 * i)) for i in range(60)])
    m.add("minutes", minutes, "dial", (centre[0], dial_y, centre[1]), UPRIGHT, come=(0, -0.7, 0), spin=1)
    m.add("cannon", lathe([(0, -0.004), (0.0040, -0.004), (0.0040, 0.004), (0.0026, 0.0045), (0.0026, 0.0105), (0, 0.0105)], "brass", 28), "dial", (centre[0], front - 0.010, centre[1]), UPRIGHT, come=(0, -0.7, 0), spin=4)
    m.add("hand_hour", leaf_hand(0.043, 0.0046, 0.0011), "dial", (centre[0], front - 0.0205, centre[1]), UPRIGHT, come=(-0.7, -0.7, 0.3), spin=2, run={"how": "hand", "ratio": -1 / 12})
    m.add("hand_minute", leaf_hand(0.0635, 0.0040, 0.0010), "dial", (centre[0], front - 0.0232, centre[1]), UPRIGHT, come=(0.7, -0.7, 0.3), spin=-2, run={"how": "hand", "ratio": -1})
    m.add("hand_nut", lathe([(0, 0), (0.0034, 0), (0.0034, 0.0014), (0.0022, 0.0030), (0, 0.0034)], "brass", 28), "dial", (centre[0], front - 0.0238, centre[1]), UPRIGHT, come=(0, -0.6, 0), spin=6)
    bell = joined(lathe([(0.0030, 0.0130), (0.0140, 0.0118), (0.0215, 0.0070), (0.0248, 0.0005), (0.0262, 0.0), (0.0256, 0.0014), (0.0224, 0.0084), (0.0146, 0.0134), (0.0030, 0.0148)], "rose", 72, True), lathe([(0, 0.0), (0.0024, 0.0), (0.0024, 0.0150), (0.0044, 0.0156), (0.0044, 0.0180), (0, 0.0200)], "steel", 24))
    m.add("bell", bell, "dial", (0, 0, 0.328), come=(0, 0, 0.8), spin=1)
    m.add("bell_post", lathe([(0, 0), (0.0036, 0), (0.0036, 0.006), (0.0026, 0.0075), (0.0026, 0.0140), (0, 0.0140)], "brass", 24), "dial", (0, 0, 0.3225), come=(0, 0, 0.7), spin=4, wait=-1.5)
    hammer = joined(tube([(0, 0, 0), (0.002, 0, 0.020), (0.001, 0, 0.040), (-0.004, 0, 0.0505)], 0.0011, "steel", 10), moved(lathe([(0, -0.0045), (0.0034, -0.0045), (0.0040, -0.003), (0.0040, 0.003), (0.0034, 0.0045), (0, 0.0045)], "brass", 24), (-0.0055, 0, 0.0515), (0, 90, 0)), moved(lathe([(0, -0.004), (0.0034, -0.004), (0.0034, 0.004), (0, 0.004)], "steel", 24), (0, 0, 0), UPRIGHT))
    m.add("hammer", hammer, "dial", (0.0352, 0, 0.2835), come=(1.1, 0, 0.3), axis=(0, -1, 0), run={"how": "strike", "ratio": 0.045})

    # Case.
    dome = moved(lathe([(0.1290, 0.0505), (0.1310, 0.0505), (0.1310, 0.2700), (0.1270, 0.3080), (0.1150, 0.3460), (0.0930, 0.3780), (0.0620, 0.4000), (0.0300, 0.4100), (0, 0.4125)], "glass", 96), scale=oval)
    knob = lathe([(0, 0.4120), (0.0055, 0.4125), (0.0045, 0.4160), (0.0100, 0.4230), (0.0115, 0.4290), (0.0085, 0.4350), (0, 0.4385)], "glass", 40)
    m.add("key", joined(moved(outline([ring_path(0.0100, 40), ring_path(0.0060, 30)], 0.0028, 0.0006, "steel"), (-0.0085, 0.012, 0), scale=(0.9, 1.2, 1)), moved(outline([ring_path(0.0100, 40), ring_path(0.0060, 30)], 0.0028, 0.0006, "steel"), (0.0085, 0.012, 0), scale=(0.9, 1.2, 1)),
                        moved(lathe([(0, -0.03), (0.0036, -0.03), (0.0036, -0.018), (0.0022, -0.016), (0.0022, 0.004), (0, 0.004)], "steel", 24), turn=(-90, 0, 0), scale=(1, 1, 1))), "case", (0.072, -0.050, 0.0530), (0, 0, 24), come=(0.8, -0.8, 0.3), spin=1)
    m.add("plaque", joined(outline([K_rrect(0.052, 0.012, 0.003)], 0.0018, 0.0004, "brass"), moved(text("MELODISCAPE", 0.0060, 0.0004, 0.00005, "ink"), (0, 0, 0.0011))), "case", (0, -0.1012, 0.0165), UPRIGHT, come=(0, -0.9, 0))
    m.add("dome", joined(dome, knob), "case", come=(0, 0, 1.25))
    m.export(os.path.join(out, "making_clock.glb"))


def K_rrect(w: float, h: float, r: float, n: int = 6) -> list[tuple[float, float]]:
    return [(sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)) for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)) for a in (math.radians(a0 + 90 * i / n) for i in range(n + 1))]


BUILD = {"clock": clock}

if __name__ == "__main__":
    folder, *names = sys.argv[1:]
    os.makedirs(folder, exist_ok=True)
    for one in names or BUILD:
        K.clear()
        BUILD[one](folder)
    assert TAU
