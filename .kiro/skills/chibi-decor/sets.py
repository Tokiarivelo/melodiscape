"""The places of the characters: one function each, named like the character in `chibi-animate/arena/cast.json`. The photographs each one was drawn after are in `photos/` (CREDITS.md says what was taken from each).

Rules (SKILL.md § 2): nothing real stands in front of the figure (azimuths -50 to 50 are kept for what is farther than 5 heights and low); the figure's own colours are not the set's; the strongest light of the
set is behind the figure or on its rim side; one thing larger than all the others tells where we are."""
import math

import numpy as np

from kit import (Set, at, ball, baobab, box, branches, fan_palm, flower, grass, join, land, lantern, lathe, leaves, monolith, move, noise, ridge, rng, rock, roof, rows, scatter, tube, turned)


def plain(x, y):
    return np.zeros(len(x))


def rolling(high=0.5, scale=0.12, seed=0, flat=4.0, drop=0.0):
    """Ground that is level where they fight and rises and falls further away."""
    def height(x, y):
        r = np.hypot(x, y)
        k = np.clip((r - flat) / 5, 0, 1)
        return k * k * (3 - 2 * k) * (high * noise(np.stack([x, y, np.zeros(len(x))], 1), scale, seed, 5)) - drop * np.clip(r - flat, 0, None)
    return height


def floor(s, matter, height=plain, outer=11.0, far=None, reach=90.0, bumps=0.0, seed=0):
    """The real floor, and the painted one beyond."""
    h = (lambda x, y: height(x, y) + bumps * noise(np.stack([x, y, np.zeros(len(x))], 1), 1.3, seed, 4) * np.clip(np.hypot(x, y) - 1.2, 0, 1)) if bumps else height
    s.put("floor", land(0.001, outer, h, 170, 66, 1.5), matter, (0, 0, -0.004), smooth=True)
    s.real("floor")
    if far:
        s.put("ground", land(outer * 0.92, reach, height, 220, 90, 2.0), far, (0, 0, -0.03), smooth=True)


def ondin():
    """A rock in the sea at night: the lighthouse, its beam, the swell (photos/lighthouse_rock.jpg, lighthouse_storm.jpg, lighthouse_stone.jpg)."""
    s = Set("ondin", haze="#1c4257", mist=(9, 75, 0.88), lamps=dict(key="#d9ecff", rim="#ffd98a", back="#5fc4e8"))
    s.sky([(-0.2, "#0a2233"), (0.0, "#2f6478"), (0.10, "#1d4a60"), (0.4, "#0c2538"), (1.0, "#050f1c")], 1.0, clouds=("#4f7f92", 0.55, 1.1, "#0d2433"), stars=1.2, sun=(28, 17, "#a8d8e8", 1, 0.9))
    stone = s.matter("stone", "#0c1113", "#3a4442", 1.1, 0.42, 1.0, moss=("#2c3a22", 0.5))
    sea = s.matter("sea", "#04161f", "#0d3442", 0.5, 0.10, 0.55, stretch=(1, 2.4, 1))
    white = s.matter("white", "#a9aca4", "#dcdccf", 3.0, 0.8, 0.35)
    red = s.matter("red", "#5e1712", "#93291d", 4.0, 0.6, 0.2)
    iron = s.matter("iron", "#0e1213", "#2a2f30", 6, 0.5, 0.2)
    wood = s.matter("wood", "#2a1f16", "#5b4632", 3, 0.85, 0.6, stretch=(1, 1, 0.2))
    lamp = s.light("lamp", "#ffdf9a", 9)
    moon = s.light("moon", "#dcefff", 2.2)

    def height(x, y):
        r = np.hypot(x, y)
        p = np.stack([x, y, np.zeros(len(x))], 1)
        k = np.clip((r - 3.2) / 6, 0, 1)
        return 0.55 * k * (1 - k) * 4 * np.clip(noise(p, 0.45, 4, 5) + 0.15, 0, 1) - 1.4 * np.clip((r - 7 - 1.5 * noise(p, 0.3, 8, 2)) / 5, 0, 1) ** 1.3
    s.put("floor", land(0.001, 12.5, height, 190, 72, 1.4), stone, smooth=True)
    s.real("floor")
    swell = lambda x, y: -0.62 + 0.13 * np.sin(y * 0.8 + 1.5 * noise(np.stack([x, y * 0 + 3, y * 0], 1), 0.13, 2, 2)) * np.exp(-np.hypot(x, y) / 60) + 0.22 * noise(np.stack([x, y * 1.8, y * 0], 1), 0.35, 5, 5)
    s.put("sea", land(4.0, 160, swell, 420, 260, 2.2), sea, smooth=True)
    # The tower, its gallery and its lamp.
    a, d = -16, 23.0
    o = at(a, d, 0.1)
    n = 40
    t = np.linspace(0, 1, 34)
    s.put("tower", lathe([(0.98 - 0.36 * k ** 0.8 + 0.12 * math.exp(-k * 14), 4.6 * k) for k in t], n), white, o, smooth=True)
    for z0, z1 in ((1.15, 2.05), (3.0, 3.8)):
        s.put("tower", lathe([(0.995 - 0.36 * (z / 4.6) ** 0.8, z) for z in np.linspace(z0, z1, 7)], n, False), red, o, smooth=True)
    s.put("tower", lathe([(0.70, 4.5), (0.98, 4.66), (0.98, 4.76), (0.5, 4.76)], n), iron, o)
    for j in range(16):
        s.put("tower", tube([(0.93 * math.cos(j * math.tau / 16), 0.93 * math.sin(j * math.tau / 16), z) for z in (4.74, 5.12)], 0.014, 4), iron, o)
    for z in (4.94, 5.12):
        s.put("tower", tube([(0.93 * math.cos(b), 0.93 * math.sin(b), z) for b in np.linspace(0, math.tau, 33)], 0.014, 4), iron, o)
    s.put("tower", lathe([(0.42, 4.80), (0.42, 5.42)], 12, False), lamp, o)
    for j in range(8):
        s.put("tower", tube([(0.5 * math.cos(j * math.tau / 8), 0.5 * math.sin(j * math.tau / 8), z) for z in (4.76, 5.5)], 0.022, 4), iron, o)
    s.put("tower", lathe([(0.62, 5.48), (0.56, 5.6), (0.34, 5.86), (0.08, 6.02), (0.07, 6.16), (0.02, 6.3)], 24), red, o, smooth=True)
    for z, w in ((0.0, 0), (1.45, 1), (2.6, 2), (3.5, 3)):
        g = np.radians(-(180 + a) - 90 + [18, 30, 4, 24][w])
        rr = 0.99 - 0.36 * (z / 4.6) ** 0.8
        p = o + (math.cos(g) * rr, math.sin(g) * rr, z)
        s.put("tower", box(0.10, 0.42 if w == 0 else 0.22, 0.75 if w == 0 else 0.34), iron if w != 1 else lamp, p, z=math.degrees(g))
    s.put("islet", rock((9, 6.5, 3.0), 77, 0.3, 48), stone, at(a, d, -0.95), z=30, smooth=True)
    s.lamp("#ffdf9a", 700, o + (0, 0, 5.15), 0.3)
    head = o + (0, 0, 5.15)

    def cone(side):
        """Light grows from the lamp and dies far away."""
        r = np.linspace(0.3, 24, 26)
        return rows(np.array([[(side * x, 0.16 * (0.5 + x * 0.42) * math.cos(b), 0.16 * (0.5 + x * 0.42) * math.sin(b) - x * 0.02) for b in np.arange(18) / 18 * math.tau] for x in r]))
    ray = s.light("ray", "#ffe9b8", 0.9)
    s.put("beam", join(cone(1), cone(-1)), ray, head, z=20)
    s.real("beam", spin=(0.055, (0, 0, 1)), about=head, beam=True)
    s.extras["beam"] = lambda v: 0.30 * np.exp(-np.linalg.norm(v - head, axis=1) / 8)
    # Stones, stakes with a rope, a boat pulled up.
    for i, (b, r, k) in enumerate([(-72, 4.2, 1.1), (-96, 3.6, 0.7), (47, 4.9, 1.5), (66, 3.7, 0.8), (104, 4.2, 1.2), (138, 4.4, 0.8), (-132, 4.4, 1.0), (30, 6.6, 1.0), (4, 7.2, 0.6), (-40, 4.6, 1.2), (-160, 6.4, 1.1)]):
        s.put(f"rock{i}", rock((k * 1.3, k, k * 0.95), i + 3), stone, at(b, r, 0.02), z=i * 50, smooth=True)
        s.real(f"rock{i}", about=at(b, r))
    posts = [at(27, 4.1), at(38, 3.7), at(51, 3.4), at(66, 3.2)]
    for i, p in enumerate(posts):
        s.put("stakes", lathe([(0.055, -0.1), (0.05, 0.5 + 0.06 * (i % 2)), (0.03, 0.53 + 0.06 * (i % 2))], 9), wood, p, y=3 * (-1) ** i)
    for p, q in zip(posts, posts[1:]):
        s.put("stakes", tube([p + (q - p) * k + (0, 0, 0.44 - 0.75 * k * (1 - k)) for k in np.linspace(0, 1, 12)], 0.013, 5), s.matter("rope", "#6b5a3c", "#8d7a55", 9), smooth=True)
    s.real("stakes", about=at(45, 3.5))
    # Far: two other rocks, the moon.
    for b, r, k in ((34, 46, 7), (52, 60, 11), (-78, 52, 9), (150, 60, 8)):
        s.put("islets", rock((k * 1.8, k, k * 0.7), int(b) + 200, 0.35, 40), stone, at(b, r, -1.0), z=b, smooth=True)
    s.put("moon", ball(32, 20), moon, at(28, 70, 22), 2.3, smooth=True)
    s.sun("#bfe0f2", 2.6, 28, 30, 2)
    s.particles("blow", "#cfeaf5", 60, 0.35, 0.010, 0.25, 0.7)
    return s


def ravinala():
    """The avenue of the baobabs at sunset, a traveller's palm, red earth (photos/baobab_day.jpg, baobab_sunset.jpg)."""
    s = Set("ravinala", haze="#d9793f", mist=(8, 70, 0.80), lamps=dict(key="#ffe2bd", rim="#ff9a4a", back="#ffc27a"))
    s.sky([(-0.2, "#6b2f1d"), (0.0, "#f2a455"), (0.08, "#ee8450"), (0.25, "#b5586a"), (0.55, "#5a4478"), (1.0, "#2a2c5c")], 1.0, clouds=("#ff9f63", 0.42, 0.9, "#8c4262"), sun=(16, 6, "#ffc46a", 1, 1.5))
    earth = s.matter("earth", "#5a2413", "#a24a22", 1.6, 0.95, 0.5)
    bark = s.matter("bark", "#4a2f26", "#946850", 2.4, 0.85, 0.6, stretch=(1, 1, 0.35))
    leaf = s.matter("leaf", "#1f3a12", "#5d7a26", 5, 0.6, 0.2, thin=0.35)
    palm = s.matter("palm", "#1d4a1e", "#5f9a35", 4, 0.45, 0.2, thin=0.4)
    stalk = s.matter("stalk", "#6f7d2e", "#a99d4a", 5, 0.6, 0.2)
    dry = s.matter("dry", "#8a5a24", "#d9a24e", 6, 0.8, 0.1, thin=0.4)
    hill = s.matter("hill", "#4d2a20", "#7a4a2c", 0.3, 0.95, 0.4)
    floor(s, earth, rolling(0.35, 0.16, 3), 11, earth, bumps=0.03)
    for i, (b, r, h) in enumerate([(-24, 13, 5.6), (-37, 21, 6.4), (-9, 27, 6.6), (10, 22, 6.2), (25, 14.5, 5.4), (-3, 42, 6.6), (6, 38, 6.0), (38, 26, 6.6), (-62, 19, 6.2), (80, 18, 6), (125, 17, 6.4), (-120, 16, 5.8), (175, 20, 6.4), (-150, 26, 6.2)]):
        wood, tips = baobab(i + 1, h)
        s.put(f"far{i}", wood, bark, at(b, r, -0.1), z=i * 77, smooth=True)
        s.put(f"far{i}", leaves(tips, 0.055 * h, 2600, 0.020 * h, i, 0.4), leaf, at(b, r, -0.1), z=i * 77)
    for i, (b, r, h, turn) in enumerate([(41, 4.3, 2.2, -28), (-46, 4.6, 1.9, 35), (100, 4.6, 2.3, 80), (-112, 4.5, 2.0, -70)]):
        green, blades = fan_palm(h, 15, i)
        s.put(f"palm{i}", green, stalk, at(b, r), z=turn, smooth=True)
        s.put(f"palm{i}", blades, palm, at(b, r), z=turn, smooth=True)
        s.real(f"palm{i}", about=at(b, r))
    for i, (b, r, k) in enumerate([(-33, 4.0, 0.55), (30, 5.0, 0.7), (62, 3.6, 0.5), (-80, 3.8, 0.8), (150, 4.4, 0.7), (-28, 5.8, 0.8)]):
        s.put(f"rock{i}", rock((k * 1.4, k, k * 0.8), i + 40), earth, at(b, r), z=i * 40, smooth=True)
        s.real(f"rock{i}", about=at(b, r))
    tufts = np.concatenate([at(b, r) + rng(i).normal(size=(26, 3)) * (0.13, 0.13, 0) for i, (b, r) in enumerate([(-38, 3.7), (24, 4.6), (50, 3.9), (-60, 4.0), (76, 3.8), (-20, 5.6), (120, 4), (-140, 4.2), (12, 6)])])
    s.put("tufts", grass(tufts, 0.36, 0.010, 5, 0.8), dry)
    s.real("tufts")
    far = scatter(9000, 6, 24, 9)
    s.put("field", grass(far, 0.34, 0.02, 6, 0.8, 2), dry)
    s.put("hills", ridge(80, 7, 5, wave=1.2), hill, smooth=True)
    s.put("sun", ball(32, 20), s.light("sun", "#ffe0a0", 6), at(16, 90, 9), 3.6, smooth=True)
    s.sun("#ffb066", 5.0, 16, 13, 2)
    s.particles("hang", "#ffcf8a", 70, 0.05, 0.011, 0.3, 0.9)
    return s


def marteau():
    """A circle of standing stones on a hill, the storm above (photos/stones.jpg, stones_dawn.jpg, stone_near.jpg, lightning.jpg)."""
    s = Set("marteau", haze="#4a4f78", mist=(9, 70, 0.86), lamps=dict(key="#dfe6ff", rim="#9cc4ff", back="#8f86e0"))
    s.sky([(-0.2, "#15172c"), (0.0, "#6d74a4"), (0.12, "#454a7c"), (0.45, "#23264a"), (1.0, "#101228")], 0.9, clouds=("#7d84b4", 0.95, 1.3, "#1a1c36"), sun=(-14, 9, "#b9c6ff", 1, 0.8))
    turf = s.matter("turf", "#0f1a10", "#40592c", 0.9, 0.95, 0.8, moss=("#4b6a30", 0.5))
    stone = s.matter("stone", "#33363b", "#7b7d7c", 2.4, 0.85, 0.7, moss=("#55603a", 0.6))
    rune = s.light("rune", "#7fd0ff", 5)
    bolt = s.light("bolt", "#dfe4ff", 16)
    blade = s.matter("blade", "#223018", "#5d7038", 5, 0.8, 0.1, thin=0.3)
    peak = s.matter("peak", "#1a1c2b", "#454b63", 0.25, 0.9, 0.7)
    floor(s, turf, rolling(0.7, 0.13, 6, 4.5, 0.03), 11, turf, bumps=0.05)
    ringed = [(-52, 4.6, 1.9, 0.75), (-29, 5.3, 2.3, 0.85), (-10, 6.6, 2.0, 0.8), (13, 6.4, 2.35, 0.85), (33, 5.2, 2.1, 0.8), (56, 4.5, 1.8, 0.85), (84, 4.6, 2.2, 0.8), (112, 4.8, 1.9, 0.8), (145, 5.4, 2.2, 0.8), (-172, 6.0, 2.1, 0.8), (-138, 5.2, 1.8, 0.8), (-108, 4.8, 2.3, 0.8), (-80, 4.6, 2.0, 0.8)]
    for i, (b, r, h, w) in enumerate(ringed):
        p = at(b, r, -0.12)
        s.put(f"stone{i}", monolith(h, w, 0.42, i + 1), stone, p, z=-b + rng(i).normal() * 9, x=rng(i + 50).normal() * 3, smooth=True)
        s.real(f"stone{i}", about=at(b, r))
    for i, (p, q, h) in enumerate([(at(-29, 5.3), at(-10, 6.6), 2.02), (at(33, 5.2), at(56, 4.5), 1.72)]):
        d = q - p
        s.put(f"lintel{i}", rows(np.array([[(x, y * 0.26, z * 0.17) for y, z in ((-1, -1), (1, -0.9), (0.95, 0.9), (-0.9, 1))] for x in np.linspace(-0.62, 0.62, 12) * np.linalg.norm(d)]) + 0.02 * rng(i).normal(size=(12, 4, 3)), caps=True), stone, (p + q) / 2 + (0, 0, h), z=math.degrees(math.atan2(d[1], d[0])), smooth=True)
        s.real(f"lintel{i}", about=(p + q) / 2)
    # Old signs cut in four of the stones, on the side of the figure.
    signs = [[((0, 0), (0, 1)), ((0, 1), (0.35, 0.7)), ((0.35, 0.7), (0, 0.45))], [((-0.25, 0), (0.25, 1)), ((0.25, 0), (-0.25, 1))], [((0, 0), (0, 1)), ((0, 0.8), (0.3, 1)), ((0, 0.5), (-0.3, 0.75))], [((-0.2, 0), (-0.2, 1)), ((0.2, 0), (0.2, 1)), ((-0.2, 0.7), (0.2, 0.35))]]
    for i, k in enumerate((1, 3, 4, 0)):
        b, r, h, w = ringed[k]
        for (x0, y0), (x1, y1) in signs[i]:
            s.put("signs", tube([(x * 0.42, 0, y * 0.5 + 0.75) for x, y in ((x0, y0), (x1, y1))], 0.016, 5), rune, at(b, r - 0.23), z=-b)
        s.lamp("#7fd0ff", 5, at(b, r - 0.6, 1.0), 0.2)
    s.real("signs")
    s.put("tufts", grass(scatter(1500, 2.2, 8.5, 3), 0.17, 0.012, 7, 0.7, 2, (0.5, 0.1)), blade)
    s.real("tufts")
    s.put("field", grass(scatter(26000, 6, 26, 4), 0.24, 0.02, 8, 0.7, 2, (0.5, 0.1)), blade)
    s.put("peaks", ridge(70, 15, 11, wave=1.5, sharp=0.8), peak, smooth=True)

    def strike(a, b, rough, seed, thick):
        r = rng(seed)
        pts = [np.array(a, float), np.array(b, float)]
        for k in range(6):
            pts = [q for p0, p1 in zip(pts, pts[1:]) for q in (p0, (p0 + p1) / 2 + r.normal(size=3) * rough * 0.5 ** k)] + [pts[-1]]
        return tube(pts, np.linspace(thick, thick * 0.4, len(pts)), 5), pts
    main, pts = strike(at(-15, 62, 26), at(-19, 60, 2), 2.6, 5, 0.13)
    s.put("bolt", main, bolt)
    for j, k in enumerate((14, 25, 38)):
        s.put("bolt", strike(pts[k], pts[k] + np.array([(-1) ** j * 5.5, 0, -7.0]), 1.3, j + 9, 0.05)[0], bolt)
    s.sun("#c3ccff", 2.6, -14, 24, 5)
    s.particles("fall", "#a9b8e8", 130, 2.6, 0.006, 0.12, 0.5)
    return s


def feo():
    """A stage at night: towers of loudspeakers, a frame of lamps, bars of light (photos/stage.jpg, stage_smoke.jpg)."""
    s = Set("feo", haze="#5a1f4a", mist=(7, 34, 0.75), lamps=dict(key="#ffe9e4", rim="#5fe0d3", back="#ff5fa8"))
    s.sky([(-0.2, "#0a0510"), (0.0, "#2a1030"), (0.2, "#1a0a22"), (1.0, "#08040d")], 0.7)
    deck = s.matter("deck", "#17121c", "#2a2230", 1.2, 0.28, 0.10)
    black = s.matter("black", "#0d0b10", "#1d1a22", 5, 0.6, 0.2)
    steel = s.matter("steel", "#55525e", "#8f8c99", 6, 0.35, 0.1, metal=0.6)
    grille = s.matter("grille", "#121016", "#3a3642", 60, 0.6, 0.8)
    pink, teal, gold, violet = s.light("pink", "#ff4f9a", 5), s.light("teal", "#4fe6d8", 5), s.light("gold", "#ffc45a", 5), s.light("violet", "#8f5cff", 5)
    floor(s, deck, plain, 11, deck)
    for i in range(3):
        s.put("inlay", tube([(math.cos(b) * (1.9 + i * 0.85), math.sin(b) * (1.9 + i * 0.85), 0.004) for b in np.linspace(0, math.tau, 121)], 0.016, 4), (teal, pink, violet)[i])
    s.tone = 9.0                                                       # a black deck that shines: from above it has nothing to show
    s.real("inlay")
    # Towers of boxes with their cones.
    for i, (b, r, high) in enumerate([(-37, 4.5, 4), (37, 4.5, 4), (-68, 4.0, 2), (68, 4.0, 2)]):
        p = at(b, r)
        for j in range(high):
            wide = 0.92 - 0.05 * j
            s.put(f"boxes{i}", box(wide, 0.55, 0.56, 0.03), black, p + (0, 0, 0.58 * j), z=-b)
            for x, q in ((-0.22, 0.19), (0.22, 0.19)) if j % 2 == 0 else ((0, 0.24),):
                cone = lathe([(q, 0), (q * 0.98, 0.025), (q * 0.86, 0.02), (q * 0.35, -0.05), (q * 0.3, -0.02), (0.01, -0.005)], 26, False)
                s.put(f"boxes{i}", (turned(cone[0], x=90) + (x, -0.285, 0.28), cone[1]), grille, p + (0, 0, 0.58 * j), z=-b, smooth=True)
                hoop = tube([(math.cos(a) * q, math.sin(a) * q, 0.02) for a in np.linspace(0, math.tau, 27)], 0.010, 4)
                s.put(f"boxes{i}", (turned(hoop[0], x=90) + (x, -0.285, 0.28), hoop[1]), (pink, teal)[(i + j) % 2], p + (0, 0, 0.58 * j), z=-b)
        s.real(f"boxes{i}", about=p)
    # The frame, with its lamps.
    def girder(p, q, w=0.16):
        p, q = np.asarray(p, float), np.asarray(q, float)
        d = (q - p) / np.linalg.norm(q - p)
        side = np.cross(d, (0, 1, 0))
        out = []
        c = [p * 0 + side * a * w + np.array([0, 1, 0]) * b * w for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        out += [tube([p + k, q + k], 0.022, 5) for k in c]
        n = max(2, int(np.linalg.norm(q - p) / 0.42))
        for j in range(n):
            u, v = p + (q - p) * j / n, p + (q - p) * (j + 1) / n
            out += [tube([u + c[j % 2 * 1], v + c[1 - j % 2]], 0.012, 4), tube([u + c[3 - j % 2], v + c[2 + j % 2]], 0.012, 4)]
        return join(*out)
    y0, high, wide = 6.2, 3.35, 4.6
    for x in (-wide, wide):
        s.put("frame", girder((x, y0, 0), (x, y0, high)), steel)
    s.put("frame", girder((-wide, y0, high), (wide, y0, high)), steel)
    s.real("frame", about=(0, y0, 0))
    colours = [pink, gold, teal, violet, teal, gold, pink]
    hexes = ["#ff4f9a", "#ffc45a", "#4fe6d8", "#8f5cff", "#4fe6d8", "#ffc45a", "#ff4f9a"]
    for j in range(7):
        x = -3.6 + 1.2 * j
        top = np.array([x, y0 - 0.1, high - 0.25])
        aim = np.array([x * 0.35, 1.2, 0.0])
        d = (aim - top) / np.linalg.norm(aim - top)
        s.put("cans", tube([top - d * 0.12, top + d * 0.16], [0.09, 0.12], 12), black)
        s.put("cans", tube([top + d * 0.15, top + d * 0.17], 0.105, 12), colours[j])
        s.lamp(hexes[j], 26, top + d * 0.3, 0.05)
        side = np.cross(d, (0, 1, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        long = np.linalg.norm(aim - top)
        cone = rows(np.array([[top + d * k + (math.cos(a) * side + math.sin(a) * up) * (0.10 + k * 0.095) for a in np.arange(16) / 16 * math.tau] for k in np.linspace(0.17, long, 16)]))
        s.put(f"beam{j}", cone, s.light(f"ray{j}", hexes[j], 0.8))
        s.real(f"beam{j}", about=top, beam=True)
        s.extras[f"beam{j}"] = lambda v, top=top: 0.16 * np.exp(-np.linalg.norm(v - top, axis=1) / 1.9)
    s.real("cans", about=(0, y0, high))
    # The wall of light behind: a score made of bars.
    r = rng(4)
    for j in range(64):
        x = -9.3 + j * 0.295
        h = 0.5 + 2.6 * abs(math.sin(j * 0.31) * math.cos(j * 0.117 + 1)) + r.uniform(0, 0.5)
        for k in range(int(h / 0.16)):
            s.put("bars", box(0.20, 0.05, 0.10), (teal, teal, violet, pink, pink, gold)[min(5, int(k / 3.6))], (x, 10.5 + 0.02 * abs(x) ** 2 * -0.8, 0.45 + k * 0.16))
    # The house: small lamps held up in the dark, all around.
    for j, p in enumerate(scatter(420, 13, 30, 8, sector=(60, 300))):
        s.put("house", box(0.05, 0.05, 0.05), (gold, pink, teal, violet)[j % 4], p + (0, 0, 0.1 + r.uniform(0, 0.5) + 0.06 * np.hypot(*p[:2]) - 0.6))
    s.lamp("#ff5fa8", 160, (-4, 9, 1.5), 0.6)
    s.lamp("#4fe6d8", 160, (4, 9, 1.5), 0.6)
    s.lamp("#ffe9e4", 60, (0, -2.5, 4.5), 1.2)
    s.particles("fall", "#ffd0e4", 70, 0.16, 0.016, 0.35, 1.0)
    return s


def voninafo():
    """At the foot of a volcano at night: crust with fire under it, flowers that burn (photos/volcano_night.jpg, volcano_day.jpg)."""
    s = Set("voninafo", haze="#7a2a18", mist=(9, 80, 0.78), lamps=dict(key="#ffe3cf", rim="#ff8a3a", back="#ff5a2a"))
    s.sky([(-0.2, "#1b0806"), (0.0, "#8a3018"), (0.09, "#5a1f1c"), (0.35, "#26131c"), (1.0, "#0d0a14")], 0.9, clouds=("#a3452a", 0.75, 1.0, "#2a1518"), stars=0.7, sun=(-10, 13, "#ff7a30", 1, 1.0))
    crust = s.matter("crust", "#120d0c", "#352722", 2.0, 0.8, 0.8, lines=("#ff4a10", 0.42, 0.016, 3.0))
    calm = s.matter("calm", "#130e0d", "#3a2a24", 2.2, 0.85, 0.8)
    cone = s.matter("cone", "#120c0d", "#33221f", 0.35, 0.9, 0.9)
    lava = s.light("lava", "#ff6a1c", 7)
    green = s.matter("green", "#1c2a12", "#4a5a22", 6, 0.6, 0.2, thin=0.3)
    fire = s.matter("fire", "#ff2a0a", "#ffa62a", 3.2, 0.6, 0.1, glow=1.5, thin=0.3)
    heart = s.light("heart", "#ffe08a", 7)
    floor(s, crust, rolling(0.4, 0.2, 9), 11, crust, bumps=0.05)
    r = rng(3)
    # Broken columns of basalt.
    for i, (b, d, many, high) in enumerate([(-44, 4.7, 11, 1.7), (44, 4.8, 12, 1.5), (90, 4.6, 9, 1.8), (-95, 4.6, 9, 1.6), (160, 5, 9, 1.4), (-150, 5, 9, 1.5), (-25, 6.6, 8, 1.0)]):
        o = at(b, d)
        for j in range(many):
            q = j * 2.4
            k = 0.21 * math.sqrt(j + 0.3)
            h = max(0.25, high * (1 - k * 0.75) * r.uniform(0.75, 1.1))
            s.put(f"basalt{i}", lathe([(0.20, 0), (0.195, h * 0.5), (0.19, h - 0.03), (0.165, h)], 6), calm, o + (math.cos(q) * k, math.sin(q) * k, -0.05), z=20, x=r.normal() * 2)
        s.real(f"basalt{i}", about=o)
    for i, (b, d, h) in enumerate([(-33, 3.7, 0.95), (-27, 4.3, 0.7), (31, 3.8, 1.0), (38, 3.6, 0.65), (25, 4.8, 0.75), (-56, 3.6, 0.8), (62, 3.6, 0.9), (110, 4, 0.9), (-120, 4, 0.9)]):
        leaf, red, gold = flower(i + 1, h, 0.52)
        for shape, m in ((leaf, green), (red, fire), (gold, heart)):
            s.put(f"flower{i}", shape, m, at(b, d), z=i * 50, smooth=True)
        s.real(f"flower{i}", about=at(b, d))
        s.lamp("#ff7a2a", 7, at(b, d, h + 0.25), 0.15)
    # The volcano and what runs down it.
    o = at(-9, 66, -1)
    n, m = 160, 60
    t = np.linspace(0, 1, m)
    p = np.array([[(math.cos(a) * (2.6 + 34 * (1 - k) ** 1.7), math.sin(a) * (2.6 + 34 * (1 - k) ** 1.7), 20 * k) for a in np.arange(n) / n * math.tau] for k in t]).reshape(-1, 3)
    p += p * (1, 1, 0) / (np.linalg.norm(p[:, :2], axis=1)[:, None] + 1e-6) * (noise(p * (1, 1, 0.3), 0.16, 5, 5) * (0.6 + 2.6 * (1 - p[:, 2] / 20)))[:, None]
    s.put("volcano", rows(p.reshape(m, n, 3)), cone, o, smooth=True)
    for j, (a0, long) in enumerate([(-96, 0.85), (-80, 0.55), (-112, 0.6), (-70, 0.95), (-125, 0.4)]):
        path, a = [], math.radians(a0)
        for k in np.linspace(1, 1 - long, 40):
            a += r.normal() * 0.035
            i = min(m - 1, int(k * (m - 1)))
            c = p.reshape(m, n, 3)[i, int(a / math.tau * n) % n]
            path.append(o + c * (1.012, 1.012, 1) + (0, 0, 0.05))
        s.put("lava", tube(path, np.linspace(0.34, 0.10, 40) * (1.3 if j == 0 else 1), 6), lava, smooth=True)
    s.put("lava", lathe([(2.7, 0), (0.1, 0.4)], 24), lava, o + (0, 0, 19.4))
    s.put("hills", ridge(85, 9, 8), cone, smooth=True)
    s.lamp("#ff5a1c", 26000, o + (0, -6, 25), 3)
    s.sun("#ff9a5a", 1.6, -10, 26, 6)
    s.lamp("#ffd9c0", 70, (1.5, -3, 4.5), 1.4)
    s.particles("rise", "#ff8a3a", 110, 0.30, 0.011, 0.25, 2.2)
    return s


def fanilo():
    """A pier on a lake, the night of the lanterns (photos/lantern_field.jpg, lanterns_air.jpg)."""
    s = Set("fanilo", haze="#3a3552", mist=(10, 80, 0.8), lamps=dict(key="#ffe6cc", rim="#ffa95a", back="#8f8cff"))
    s.sky([(-0.2, "#141226"), (0.0, "#6a4a5e"), (0.10, "#3d3560"), (0.40, "#1a1c40"), (1.0, "#0b0d22")], 0.9, clouds=("#6d5a7c", 0.4, 1.0, "#241f3c"), stars=1.4, sun=(0, 0, "#ff9a5a", 1, 0.35))
    plank = s.matter("plank", "#2c1c14", "#6e4a31", 2.2, 0.7, 0.5, stretch=(0.35, 3, 1))
    post = s.matter("post", "#241710", "#533621", 3, 0.8, 0.5, stretch=(1, 1, 0.25))
    water = s.matter("water", "#070d1c", "#101a30", 0.4, 0.06, 0.35, stretch=(1, 2.2, 1))
    paper = s.matter("paper", "#ff7a2a", "#ffc05a", 2.0, 0.7, 0.05, glow=2.4)
    rose = s.matter("rose", "#ff4a35", "#ff8f5a", 2.0, 0.7, 0.05, glow=2.0)
    wood = s.matter("wood", "#1d120c", "#3a2417", 6, 0.6, 0.2)
    hill = s.matter("hill", "#12142a", "#262a4a", 0.3, 0.95, 0.4)
    r = rng(6)
    # The deck: planks across, each with its own height.
    n = 0
    for x in np.arange(-6.2, 6.2, 0.36):
        for k in range(2):
            y0, y1 = (-6.4, 0.6 + (n % 3) * 0.9) if k == 0 else (0.62 + (n % 3) * 0.9, 5.4)
            s.put("floor", box(0.345, y1 - y0, 0.05), plank, (x + 0.18, (y0 + y1) / 2, -0.055 + r.uniform(-0.004, 0.004)))
        n += 1
    s.real("floor")
    s.put("lake", land(3, 170, lambda x, y: np.full(len(x), -0.55) + 0.012 * noise(np.stack([x, y * 2, y * 0], 1), 0.7, 3, 3), 260, 120, 2.2), water, smooth=True)
    posts = [at(-44, 5.0), at(-27, 5.7), at(27, 5.7), at(44, 5.0), at(72, 5.0), at(-72, 5.0), at(118, 5.4), at(-118, 5.4)]
    for i, p in enumerate(posts):
        s.put(f"post{i}", lathe([(0.085, -0.6), (0.075, 2.5), (0.10, 2.52), (0.10, 2.62), (0.02, 2.72)], 10), post, p, smooth=False)
        s.real(f"post{i}", about=p)
    lit = 0
    for i, (p, q) in enumerate([(posts[0], posts[1]), (posts[1], posts[2]), (posts[2], posts[3]), (posts[3], posts[4]), (posts[5], posts[0]), (posts[4], posts[6]), (posts[7], posts[5])]):
        many = max(3, int(np.linalg.norm(q - p) / 0.85))
        line = [p + (q - p) * k + (0, 0, 2.5 - 1.7 * k * (1 - k)) for k in np.linspace(0, 1, many * 4 + 1)]
        s.put(f"string{i}", tube(line, 0.009, 4), wood)
        for j in range(many):
            a = lantern(0.40 + 0.06 * (j % 2), 0.30)
            o = line[j * 4 + 2]
            s.put(f"string{i}", a[0], (paper, rose)[lit % 3 == 2], o, smooth=True)
            s.put(f"string{i}", a[1], wood, o)
            s.lamp("#ffab55", 6, o + (0, -0.1, -0.35), 0.18)
            lit += 1
        s.real(f"string{i}", about=(p + q) / 2)
    # The ones that fly: four near, hundreds far.
    for i, (b, d, z, k) in enumerate([(-20, 5.2, 1.9, 0.62), (17, 6.8, 2.6, 0.62), (52, 4.0, 2.1, 0.5), (-62, 4.0, 2.3, 0.55), (100, 4.6, 2.2, 0.6), (-140, 5, 2.4, 0.6)]):
        a = lathe([(0.24, -0.5), (0.31, -0.18), (0.30, 0.0), (0.16, 0.10), (0.01, 0.12)], 14, False)
        s.put(f"sky{i}", a, paper, at(b, d, z), k, smooth=True)
        s.real(f"sky{i}", float_=(0.10, 5 + i * 0.7), about=at(b, d, z))
        s.lamp("#ffab55", 5, at(b, d, z - 0.3), 0.15)
    small = lathe([(0.24, -0.5), (0.31, -0.18), (0.30, 0.0), (0.16, 0.10), (0.01, 0.12)], 9, False)
    for j in range(520):
        b, d = r.uniform(-180, 180), 13 + 75 * r.uniform() ** 1.2
        z = 0.6 + d * (0.02 + 0.42 * r.uniform() ** 1.7)
        s.put("lanterns", small, (paper, rose)[j % 4 == 0], at(b, d, z), 0.75, y=r.normal() * 6, smooth=True)
    for j in range(160):
        s.put("lanterns", small, paper, at(r.uniform(-180, 180), 9 + 45 * r.uniform() ** 1.4, -0.28), 0.55, smooth=True)
    s.put("hills", ridge(95, 13, 21, wave=0.9), hill, smooth=True)
    s.sun("#9fa6ff", 0.9, 25, 40, 5)
    s.lamp("#ffe0c0", 60, (1.2, -3, 4.2), 1.3)
    s.particles("hang", "#ffd98a", 50, 0.06, 0.012, 0.4, 2.0)
    return s


def lokanga():
    """A forest of the east in the morning mist, its waterfall (photos/fall_forest.jpg, fall_steps.jpg)."""
    s = Set("lokanga", haze="#a9c7b2", mist=(5, 34, 0.93), lamps=dict(key="#fff3d8", rim="#d8ffd9", back="#ffe7a8"))
    s.sky([(-0.2, "#4f6e5c"), (0.0, "#b9d3bd"), (0.3, "#dbe9d2"), (1.0, "#8fb3a3")], 0.9)
    soil = s.matter("soil", "#17140c", "#54452a", 0.8, 0.9, 1.0, moss=("#48692c", 0.55))
    bark = s.matter("bark", "#241b14", "#5d4a37", 2.6, 0.9, 0.9, moss=("#5a7d34", 0.8), stretch=(1, 1, 0.3))
    stone = s.matter("stone", "#22282a", "#5a635c", 2.2, 0.6, 0.8, moss=("#58802f", 0.95))
    leaf = s.matter("leaf", "#1d3d17", "#6b9a35", 5, 0.55, 0.1, thin=0.45)
    fern = s.matter("fern", "#24511d", "#86b23f", 5, 0.5, 0.1, thin=0.45)
    fall = s.matter("fall", "#b9d6d8", "#f4fbfa", 2.2, 0.4, 0.8, stretch=(4, 4, 0.18), glow=0.35)
    pool = s.matter("pool", "#1e3a35", "#3d5f52", 0.8, 0.05, 0.4)
    r = rng(12)
    floor(s, soil, rolling(0.7, 0.2, 13, 3.6), 11, soil, bumps=0.07)

    def trunk(high, thick, seed):
        q = rng(seed)
        t = np.linspace(0, 1, 26)
        a = np.arange(22) / 22 * math.tau
        k = q.uniform(0, 6)
        p = [[(math.cos(b) * w + 0.12 * high * 0.12 * math.sin(3 * h + k), math.sin(b) * w, h * high) for b in a for w in [thick * ((1 - 0.4 * h) + (0.9 * math.exp(-h * high * 2.4)) * (0.55 + 0.9 * max(0, math.sin(2.5 * b + k)) ** 2) + 0.05 * math.sin(7 * b + 5 * h))]] for h in t]
        return rows(np.array(p), caps=True)

    def ferns(place, high, seed, many=13):
        q = rng(seed)
        out = []
        for j in range(many):
            a, long, lift = j * 2.4 + q.normal() * 0.2, high * q.uniform(0.8, 1.2), q.uniform(0.7, 1.25)
            d, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
            for u in np.linspace(0.12, 1, 15):
                o = d * long * u * 0.9 + (0, 0, long * (lift * u - 0.95 * lift * u ** 2.2) + 0.02)
                w = 0.26 * long * math.sin(math.pi * min(1, 0.18 + 0.8 * u)) * (1 - 0.5 * u)
                for sg in (-1, 1):
                    e = o + side * sg * w + d * w * 0.45 - (0, 0, w * 0.35)
                    out.append(([o - d * 0.018 * long, o + d * 0.030 * long, e], [(0, 1, 2)]))
        v, f = join(*out)
        return v + place, f
    for i, (b, d, k) in enumerate([(-38, 4.4, 0.34), (43, 4.7, 0.40), (-68, 4.0, 0.26), (74, 4.4, 0.3), (112, 4.8, 0.4), (-118, 4.7, 0.36), (165, 5.5, 0.36)]):
        s.put(f"tree{i}", trunk(4.2, k, i + 2), bark, at(b, d, -0.1), smooth=True)
        s.put(f"tree{i}", leaves(at(b, d) + np.stack([r.normal(size=30) * 0.2, r.normal(size=30) * 0.2, r.uniform(0.6, 3.6, 30)], 1), 0.16, 420, 0.05, i, -0.4), leaf)
        s.real(f"tree{i}", about=at(b, d))
    spots = [(-28, 3.9, 0.55), (-48, 3.4, 0.6), (29, 4.2, 0.6), (52, 3.6, 0.7), (18, 6.0, 0.6), (-16, 6.2, 0.6), (90, 3.7, 0.6), (-92, 3.6, 0.6), (135, 4, 0.6), (-140, 4.2, 0.6)]
    for i, (b, d, h) in enumerate(spots):
        s.put(f"fern{i}", ferns(at(b, d), h, i + 1), fern)
        s.real(f"fern{i}", about=at(b, d))
    for i, (b, d, k) in enumerate([(-33, 3.6, 0.5), (36, 3.8, 0.7), (60, 3.3, 0.45), (-58, 3.5, 0.6), (22, 5.6, 0.8), (-100, 4, 0.8), (125, 4, 0.7)]):
        s.put(f"rock{i}", rock((k * 1.3, k, k * 0.85), i + 60), stone, at(b, d), z=i * 60, smooth=True)
        s.real(f"rock{i}", about=at(b, d))
    # The fall: three steps of white threads over dark stone, a pool.
    o = at(4, 17)
    y = 0.0
    for j, (z0, z1, wide) in enumerate([(3.9, 7.4, 1.15), (1.6, 4.0, 1.7), (-0.15, 1.7, 2.3)]):
        g = [[(x * wide * (1 + 0.10 * math.sin(k * 5 + j)) + 0.35 * math.sin(j * 2.1), y - 1.0 * j - 0.45 * k ** 0.5 - 0.10 * abs(math.sin(x * 9 + j)), z1 + (z0 - z1) * k) for x in np.linspace(-0.5, 0.5, 60)] for k in np.linspace(0, 1, 24)]
        s.put("fall", rows(np.array(g), closed=False), fall, o, smooth=True)
    s.put("fall", leaves(o + np.array([(0.3, -1.6, 1.7), (-0.2, -0.6, 4.0), (0, -2.9, 0.1), (0.7, -2.9, 0.1), (-0.7, -2.9, 0.1)]), (0.7, 0.3, 0.22), 1600, 0.05, 3), fall)
    u, h = np.meshgrid(np.linspace(-13, 13, 190), np.linspace(-0.8, 10.5, 110))
    gap = np.exp(-((u - 0.1) / (1.25 + 0.10 * (7.4 - np.clip(h, 0, 7.4)))) ** 2)
    ledge = -np.select([h < 1.62, h < 3.95], [2.0, 1.0], 0.0)                              # the dark stone stands just behind each step
    q = np.stack([u * 0.42, h * 0.30, u * 0], -1).reshape(-1, 3)
    out = 1.5 * noise(q, 0.9, 7, 5) + 0.45 * np.abs(noise(q * (1, 0.35, 1), 3.4, 9, 4))
    deep = gap * (ledge + 0.42) + (1 - gap) * (-1.2 - 0.9 * np.abs(u) / 13 - out.reshape(u.shape) + 0.16 * h)
    s.put("cliff", rows(np.stack([u, deep, h], -1), closed=False), stone, o, smooth=True)
    for j in range(26):
        side = -1 if j % 2 else 1
        s.put("cliff", rock(tuple(r.uniform(0.7, 1.7, 3) * (1, 1, 0.7)), j + 100, 0.3, 18), stone, at(4, 15.2) + (side * r.uniform(1.6, 6.5), r.uniform(-1.4, 0.5), -0.1), z=j * 47, smooth=True)
    for j in range(24):
        p = o + (r.uniform(-9, 9), 0, r.uniform(2, 9))
        if abs(p[0] - o[0]) > 1.8:
            s.put("bush", ferns(p + (0, -1.9, 0), r.uniform(0.7, 1.2), j + 220, 11), fern)
    s.put("pool", land(0.001, 4.2, plain, 60, 12), pool, at(4, 13.4, 0.10), smooth=True)
    # The forest behind, paler and paler.
    for j in range(120):
        b, d = r.uniform(-180, 180), 8.5 + 26 * r.uniform() ** 1.3
        if abs(b - 4) < 11 and d < 26:
            continue
        p = at(b, d, -0.2)
        h = r.uniform(7, 12)
        s.put("wood", trunk(h, r.uniform(0.18, 0.45), j + 300), bark, p, smooth=True)
        c = p + np.stack([r.normal(size=14) * 1.3, r.normal(size=14) * 1.3, r.uniform(0.35, 1.05, 14) * h], 1)
        s.put("wood", leaves(c, 0.9, 1500, 0.13, j, 0.1), leaf)
    for j in range(150):
        p = at(r.uniform(-180, 180), 6.5 + 14 * r.uniform())
        if np.hypot(*(p - at(4, 14))[:2]) > 3.5:
            s.put("bush", ferns(p, r.uniform(0.6, 1.2), j + 50, 11), fern)
    s.sun("#fff0c4", 3.2, 24, 48, 6)
    s.particles("hang", "#f4ffe0", 60, 0.05, 0.010, 0.35, 0.8)
    return s


def jiro():
    """A village at dusk among the ripe fields, its lamps being lit (photos/thatch.jpg, wheat.jpg, bales.jpg)."""
    s = Set("jiro", haze="#c78a62", mist=(10, 75, 0.82), lamps=dict(key="#ffe9c4", rim="#ffc35a", back="#9d9bff"))
    s.sky([(-0.2, "#5a3a30"), (0.0, "#f0ae72"), (0.08, "#d98a72"), (0.25, "#7f6590"), (0.6, "#34386e"), (1.0, "#191d45")], 0.85, clouds=("#f2a07a", 0.45, 0.9, "#5a456e"), stars=0.8, sun=(-20, 3, "#ffbd6a", 1, 1.1))
    path = s.matter("path", "#4a3320", "#94704a", 1.2, 0.95, 0.6)
    straw = s.matter("straw", "#8a6424", "#e2b858", 5, 0.8, 0.1, thin=0.35)
    thatch = s.matter("thatch", "#4a3620", "#93713f", 9, 0.95, 0.9, stretch=(1, 1, 0.25))
    wall = s.matter("wall", "#7d4a2f", "#b5764c", 2.0, 0.9, 0.4)
    wood = s.matter("wood", "#241710", "#51381f", 4, 0.8, 0.4)
    iron = s.matter("iron", "#17130f", "#332b22", 6, 0.5, 0.1, metal=0.4)
    lamp, window = s.light("lamp", "#ffc863", 8), s.light("window", "#ffb04a", 4)
    hill = s.matter("hill", "#3a2f35", "#6a5148", 0.3, 0.95, 0.4)
    leaf = s.matter("leaf", "#22301a", "#5a6b2c", 5, 0.6, 0.1, thin=0.3)
    r = rng(2)
    floor(s, path, rolling(0.35, 0.13, 7, 5), 11, path, bumps=0.025)

    def ears(places, high, seed, wide=0.012):
        """Stalks with an ear that hangs."""
        q = rng(seed)
        stalks = grass(places, high, wide * 0.55, seed, 0.35, 2, (0.18, 0))
        out = []
        for p in places:
            h, a = high * q.uniform(0.85, 1.1), q.uniform(-0.5, 0.9)
            o = np.asarray(p) + (0.10 * h, 0, h * 0.9)
            d = np.array([math.cos(a), math.sin(a), 0.55]) * high * 0.24
            side = np.cross(d, (0, 0, 1))
            side = side / np.linalg.norm(side) * wide * 1.5
            out.append(([o, o + d * 0.4 + side, o + d * 0.9 - (0, 0, 0.03 * high), o + d * 0.4 - side, o + d * 0.4 + (0, 0, wide * 1.4)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]))
        return join(stalks, *out)
    for i, (b, d) in enumerate([(-46, 4.0), (-34, 4.8), (33, 4.8), (46, 4.0), (62, 3.8), (-62, 3.8), (95, 4), (-95, 4), (135, 4.4), (-135, 4.4)]):
        s.put(f"wheat{i}", ears(at(b, d) + r.normal(size=(110, 3)) * (0.42, 0.30, 0), 0.62, i), straw)
        s.real(f"wheat{i}", about=at(b, d))
    far = np.concatenate([scatter(15000, 6.2, 17, 5, lambda x, y: np.abs(x - 0.10 * y) > 1.1), scatter(14000, 17, 42, 6, lambda x, y: np.abs(x - 0.10 * y) > 1.1)])
    s.put("field", ears(far[:15000], 0.62, 40, 0.016), straw)
    s.put("field", grass(far[15000:], 0.66, 0.045, 41, 0.35, 2, (0.18, 0)), straw)
    for i, (b, d, h) in enumerate([(-27, 4.5, 1.75), (24, 5.6, 1.75), (57, 4.2, 1.7), (-78, 4.2, 1.7), (108, 4.6, 1.7), (-150, 5, 1.7)]):
        p = at(b, d)
        s.put(f"lamp{i}", tube([(0, 0, -0.1), (0, 0, h)], [0.045, 0.035], 8), wood, p, smooth=True)
        s.put(f"lamp{i}", tube([(0, 0, h - 0.08), (-0.3 * np.sign(b), 0, h - 0.04), (-0.38 * np.sign(b), 0, h - 0.12)], 0.016, 6), iron, p, smooth=True)
        o = p + (-0.38 * np.sign(b), 0, h - 0.44)
        s.put(f"lamp{i}", lathe([(0.055, 0.02), (0.085, 0.10), (0.075, 0.20), (0.05, 0.235)], 14), lamp, o, smooth=True)
        s.put(f"lamp{i}", join(lathe([(0.07, -0.03), (0.085, 0.0), (0.05, 0.02)], 14), lathe([(0.10, 0.235), (0.05, 0.28), (0.02, 0.33)], 14), *[tube([(math.cos(a) * 0.092, math.sin(a) * 0.092, z) for z in (0, 0.24)], 0.006, 4) for a in np.arange(6) / 6 * math.tau]), iron, o)
        s.lamp("#ffb950", 22, o + (0, -0.02, 0.12), 0.08)
        s.real(f"lamp{i}", about=p)

    def house(place, x, y, z, turn, seed):
        q = rng(seed)
        s.put("houses", box(x, y, z), wall, place, z=turn)
        eave = []
        for k in np.linspace(0, 1, 12):
            h, w = z - 0.12 + (0.95 * x * 0.62) * k, (y / 2 + 0.30) * (1 - k ** 1.15) + 0.03
            eave.append([(sx * (x / 2 + 0.24), sy * w, h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        s.put("houses", rows(np.array(eave), caps=True), thatch, place, z=turn)
        n = 700
        sy = q.choice([-1, 1], n)
        k = q.uniform(0, 1, n)
        c = np.stack([q.uniform(-x / 2 - 0.2, x / 2 + 0.2, n), sy * ((y / 2 + 0.30) * (1 - k ** 1.15) + 0.04), z - 0.12 + 0.95 * x * 0.62 * k], 1)
        s.put("houses", leaves(c, 0.03, n * 3, 0.05, seed, -1.2, 2.6), thatch, place, z=turn)
        for u, lit in ((-0.28, window), (0.28, window), (0.0, wood)):
            s.put("houses", box(0.17 * x if lit == window else 0.2 * x, 0.04, 0.30 * z if lit == window else 0.72 * z), lit, place + turned([[u * x, -y / 2 - 0.01, 0.40 * z if lit == window else 0]], turn)[0], z=turn)
        s.lamp("#ffac48", 45, place + turned([[0.0, -y / 2 - 0.5, z * 0.7]], turn)[0], 0.2)
    for i, (b, d, x) in enumerate([(-20, 15, 2.6), (-31, 21, 2.8), (9, 27, 3.0), (-6, 31, 2.8), (19, 20, 2.6), (32, 29, 3), (-52, 18, 2.8), (70, 19, 3), (-110, 19, 3), (140, 22, 3), (-160, 26, 3)]):
        house(at(b, d, -0.05), x, x * 0.72, 1.35, -b * 0.8 + r.normal() * 14, i)
    for i, (b, d, h) in enumerate([(-26, 24, 5.5), (26, 26, 6), (2, 40, 6.5), (-44, 27, 6), (50, 24, 6), (100, 22, 6), (-130, 24, 6)]):
        w, tips = branches(i + 3, h, 0.16, 5, 0.75, (2, 3), 0.72)
        s.put("trees", w, wood, at(b, d), smooth=True)
        s.put("trees", leaves(tips, 0.75, 7000, 0.12, i, 0.2), leaf, at(b, d))
    for i, (b, d) in enumerate([(-39, 6.6), (40, 7.4), (13, 12)]):
        s.put(f"bale{i}", (turned(lathe([(0.02, -0.42), (0.60, -0.42), (0.63, -0.3), (0.63, 0.3), (0.60, 0.42), (0.02, 0.42)], 40)[0], x=90), lathe([(0.02, -0.42), (0.60, -0.42), (0.63, -0.3), (0.63, 0.3), (0.60, 0.42), (0.02, 0.42)], 40)[1]), thatch, at(b, d, 0.6), z=25 + i * 60, smooth=True)
        if d < 9:
            s.real(f"bale{i}", about=at(b, d))
    s.put("hills", ridge(85, 9, 14, wave=1.1), hill, smooth=True)
    s.sun("#ffb877", 2.6, -20, 13, 3)
    s.particles("hang", "#ffe08a", 55, 0.06, 0.012, 0.4, 2.0)
    return s


def rivotra():
    """The top of a hill above the clouds: kites, wind wheels (photos/kites.jpg, kite.jpg)."""
    s = Set("rivotra", haze="#bfe2ec", mist=(14, 90, 0.85), lamps=dict(key="#fffaf0", rim="#cfffe0", back="#ffe9b0"))
    s.sky([(-0.2, "#dff1f2"), (0.0, "#c9ecf0"), (0.12, "#7cc6de"), (0.45, "#3c93c4"), (1.0, "#1f6aa8")], 0.95, clouds=("#ffffff", 0.52, 0.8, "#b4d3e0"), sun=(32, 26, "#fff2cf", 1, 0.7))
    turf = s.matter("turf", "#2f5a1f", "#84a83a", 1.0, 0.95, 0.6)
    blade = s.matter("blade", "#4f8a2a", "#b5cf57", 4, 0.7, 0.1, thin=0.4)
    stone = s.matter("stone", "#6d706a", "#a9aba0", 2, 0.9, 0.7, moss=("#7d9a45", 0.6))
    white, wood = s.matter("white", "#d9dcd6", "#f7f7f0", 3, 0.7, 0.1), s.matter("wood", "#5a4027", "#94704a", 4, 0.8, 0.3)
    cloud = s.matter("cloud", "#d5e6ee", "#ffffff", 0.3, 1.0, 0.5, glow=0.25)
    dyes = [s.matter(n, a, b, 3, 0.6, 0.1, thin=0.35) for n, a, b in (("red", "#c22f2a", "#ef5b3c"), ("yellow", "#e8a51d", "#ffd34f"), ("teal", "#0f8f8a", "#3fc7b4"), ("violet", "#6a3fa8", "#9a6fd8"))]
    r = rng(8)
    top = lambda x, y: rolling(0.35, 0.16, 5, 4)(x, y) - 0.022 * np.clip(np.hypot(x, y) - 5, 0, None) ** 1.75
    floor(s, turf, top, 11, turf, reach=26, bumps=0.04)
    s.put("tufts", grass(scatter(3300, 1.7, 8.4, 3), 0.17, 0.011, 7, 0.7, 2, (0.6, 0.1)), blade)
    s.real("tufts")
    f = scatter(30000, 6, 19, 4)
    f[:, 2] = top(f[:, 0], f[:, 1])
    s.put("field", grass(f, 0.22, 0.018, 8, 0.7, 2, (0.6, 0.1)), blade)

    def wheel(d, sails=8):
        """A toy wheel seen from -y: folded sails around a hub."""
        out = []
        for j in range(sails):
            a = math.tau * j / sails
            c, n = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            g = [[c * d * k + n * w * d * 0.42 * k * (1.15 - 0.35 * k) - np.array([0, 1, 0]) * d * 0.20 * math.sin(math.pi * w) * k for w in np.linspace(0, 1, 6)] for k in np.linspace(0.10, 1, 8)]
            out.append(rows(np.array(g), closed=False))
        return out
    for i, (b, d, h, k) in enumerate([(-36, 4.2, 1.75, 0.55), (-25, 5.6, 1.4, 0.42), (34, 4.6, 1.95, 0.62), (47, 3.8, 1.25, 0.42), (-58, 3.9, 1.3, 0.45), (78, 4.0, 1.7, 0.55), (-100, 4.2, 1.7, 0.55), (130, 4.6, 1.8, 0.6), (-150, 5, 1.8, 0.6)]):
        p = at(b, d)
        s.put("poles", tube([p + (0, 0, -0.1), p + (0, 0.02, h)], [0.030, 0.022], 7), wood, smooth=True)
        hub = p + (0, -0.05, h)
        for j, sail in enumerate(wheel(k)):
            s.put(f"wheel{i}", sail, dyes[(j + i) % 4] if j % 2 == 0 else white, hub, smooth=True)
        s.put(f"wheel{i}", ball(12, 8), white, hub - (0, 0.03, 0), 0.05, smooth=True)
        s.real(f"wheel{i}", spin=(0.16 + 0.05 * (i % 3), (0, -1, 0)), about=hub)
    s.real("poles")

    def kite(k, seed):
        q = rng(seed)
        skin = [rows(np.array([[(0, 0, 0.62), (sg * 0.02, -0.10, 0.1)], [(sg * 0.42, 0.05, 0.12), (sg * 0.05, -0.10, 0.0)], [(0, 0, -0.62), (0, -0.09, -0.4)]]) * k, closed=False) for sg in (-1, 1)]
        tail = [np.array([0.10 * math.sin(t * 7 + seed), 0.05 * math.cos(t * 5), -0.62 - 1.7 * t]) * k for t in np.linspace(0, 1, 26)]
        bows = [(np.array([p + np.array(o) * k for o in ((-0.13, 0, 0.05), (0, 0, 0), (-0.13, 0, -0.05), (0.13, 0, 0.05), (0.13, 0, -0.05))]), [(0, 1, 2), (3, 4, 1)]) for p in tail[4::4]]
        return skin, tube(tail, 0.012 * k, 4), join(*bows), q
    for i, (b, d, z, k, lean) in enumerate([(-19, 7.0, 2.35, 0.9, 18), (21, 8.0, 2.7, 1.0, -22), (-48, 5.0, 2.5, 0.8, 24), (60, 5.2, 2.6, 0.8, -20), (120, 6, 2.8, 0.9, 10), (-130, 6, 2.8, 0.9, -10)]):
        skin, tail, bows, _ = kite(k, i)
        for j, x in enumerate(skin):
            s.put(f"kite{i}", x, dyes[(i + j) % 4], at(b, d, z), z=-b * 0.5, y=lean)
        s.put(f"kite{i}", tail, white, at(b, d, z), z=-b * 0.5, y=lean)
        s.put(f"kite{i}", bows, dyes[(i + 2) % 4], at(b, d, z), z=-b * 0.5, y=lean)
        s.real(f"kite{i}", float_=(0.13, 3.2 + i * 0.5), about=at(b, d, z))
    for j in range(16):
        b, d = r.uniform(-180, 180), r.uniform(18, 42)
        skin, tail, bows, _ = kite(1.5, j + 20)
        for q, x in enumerate(skin):
            s.put("kites", x, dyes[(j + q) % 4], at(b, d, d * r.uniform(0.10, 0.34)), z=-b, y=r.normal() * 22)
    for i, (b, d, k) in enumerate([(-31, 3.7, 0.4), (28, 4.0, 0.5), (66, 3.6, 0.5), (-80, 4, 0.7), (150, 4.4, 0.7)]):
        s.put(f"rock{i}", rock((k * 1.4, k, k * 0.8), i + 70), stone, at(b, d), z=i * 40, smooth=True)
        s.real(f"rock{i}", about=at(b, d))
    # Under the hill, the sea of clouds; other hills come out of it, with windmills.
    p = scatter(420, 24, 120, 9)
    for q in p:
        k = r.uniform(3, 7) * (0.7 + np.hypot(*q[:2]) / 90)
        v, f_ = ball(18, 12)
        s.put("clouds", (v * (1 + 0.28 * noise(v, 1.6, int(k * 100), 4))[:, None] * (k, k, k * 0.42), f_), cloud, q + (0, 0, -7.2), smooth=True)
    s.put("white", land(20, 170, lambda x, y: np.full(len(x), -7.2) + 0.9 * noise(np.stack([x, y, y * 0], 1), 0.12, 4, 4), 200, 70), cloud, smooth=True)
    for i, (b, d, h) in enumerate([(-13, 44, 9.5), (12, 58, 11), (-34, 60, 11), (40, 50, 9.5), (95, 50, 10), (-110, 50, 10), (170, 55, 10)]):
        g = lambda x, y, h=h, i=i: h * np.exp(-(np.hypot(x, y) / 7.5) ** 2) + 0.7 * noise(np.stack([x, y, y * 0 + i], 1), 0.25, i, 4)
        s.put("hills", land(0.001, 17, g, 70, 34, 1.0), turf, at(b, d, -8.2), smooth=True)
        o = at(b, d, h - 8.4)
        s.put("mills", lathe([(0.62, 0), (0.42, 2.3), (0.45, 2.36), (0.05, 2.95)], 18), white, o, smooth=True)
        for j in range(4):
            a = j * math.pi / 2 + 0.4 + i
            c, n = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            s.put("mills", rows(np.array([[c * u + n * w for w in (0, 0.42)] for u in (0.2, 2.1)]), closed=False), dyes[i % 3], o + turned([[0, -0.75, 2.3]], -b)[0], z=-b)
    s.sun("#fff3d6", 4.2, 32, 38, 1.5)
    s.particles("blow", "#e9ffd8", 60, 0.8, 0.018, 0.4, 0.8)
    return s


def vavahady():
    """Between two places: a dial of stone in the night, doors that stand alone, pieces of land that float (photos/stones_dawn.jpg, mist_ruin.jpg)."""
    s = Set("vavahady", haze="#5b3f86", mist=(10, 90, 0.78), lamps=dict(key="#f3e6ff", rim="#ffbc54", back="#9a6bff"))
    s.sky([(-0.2, "#1a0f33"), (0.0, "#7a4a94"), (0.12, "#4a2d74"), (0.45, "#22164a"), (1.0, "#0c0924")], 0.95, clouds=("#a45fae", 0.5, 0.8, "#2e1c58"), stars=3.0, sun=(-22, 20, "#ffa8d8", 1, 0.6))
    slab = s.matter("slab", "#2a2440", "#5d5478", 1.3, 0.6, 0.45, lines=("#141024", 0.75, 0.012, 0))
    stone = s.matter("stone", "#3a3350", "#847a9c", 2.0, 0.8, 0.7)
    gold = s.matter("gold", "#a8701c", "#ffcf6a", 4, 0.3, 0.1, metal=0.8, glow=0.35)
    fire, deep, moss = s.light("fire", "#ffb040", 7), s.light("deep", "#ffcf8a", 1.6), s.matter("moss", "#3d3a5a", "#7f86a8", 3, 0.9, 0.5)
    r = rng(10)
    floor(s, slab, plain, 7.4)
    rim = land(7.35, 8.4, lambda x, y: -1.6 * ((np.hypot(x, y) - 7.35) / 1.05) ** 2 + 0.12 * noise(np.stack([x, y, y * 0], 1), 1.4, 3, 4), 170, 12, 1.0)
    s.put("edge", rim, stone, smooth=True)
    s.real("edge")
    # The dial: rings and marks laid in the stone.
    for k, w in ((1.55, 0.020), (2.5, 0.014), (2.62, 0.014), (3.9, 0.022)):
        s.put("dial", rows(np.array([[(math.cos(a) * (k + e), math.sin(a) * (k + e), 0.006) for a in np.linspace(0, math.tau, 145)] for e in (-w, w)]), closed=False), gold)
    for j in range(40):
        a = math.tau * j / 40
        c, n = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        k0, k1, w = (2.66, 3.85, 0.020) if j % 4 == 0 else (2.72, 2.95, 0.012)
        s.put("dial", ([c * k0 - n * w + (0, 0, 0.007), c * k0 + n * w + (0, 0, 0.007), c * k1 + n * w * 0.4 + (0, 0, 0.007), c * k1 - n * w * 0.4 + (0, 0, 0.007)], [(0, 1, 2, 3)]), gold)
    s.real("dial")

    def arch(wide, high, seed, whole=1.0):
        q = rng(seed)
        out = []
        many = 15
        for sg in (-1, 1):
            for j in range(5):
                out.append(move(box(0.34, 0.42, high / 5 - 0.012, 0.05), (sg * wide / 2 + q.normal() * 0.012, q.normal() * 0.012, j * high / 5), z=q.normal() * 2))
        for j in range(many):
            a = math.pi * (j + 0.5) / many
            if a / math.pi > whole:
                break
            v, f = box(0.34, 0.42, math.pi * (wide / 2) / many * 1.02, 0.05)
            v = turned(v - (0, 0, math.pi * wide / 4 / many), y=-math.degrees(a))
            out.append((v + (math.cos(a) * wide / 2, 0, high + math.sin(a) * wide / 2), f))
        return join(*out)
    for i, (b, d, w, h, whole) in enumerate([(-33, 5.3, 1.25, 1.25, 1.0), (36, 5.2, 1.3, 1.35, 1.0), (0, 6.9, 1.7, 1.5, 1.0), (72, 4.8, 1.2, 1.2, 0.55), (-74, 4.8, 1.2, 1.2, 0.6), (120, 5.6, 1.3, 1.3, 1.0), (-122, 5.6, 1.3, 1.3, 1.0), (178, 6.4, 1.4, 1.3, 1.0)]):
        p = at(b, d)
        s.put(f"arch{i}", arch(w, h, i, whole), stone, p, z=-b)
        if whole == 1.0:
            c = p + (0, 0, h * 0.86)
            ring = lambda k, wob: tube([(math.cos(a) * w * k, 0.0, math.sin(a) * w * k * 1.35 + wob * math.sin(9 * a)) for a in np.linspace(0, math.tau, 61)], 0.016, 5)
            s.put(f"door{i}", ring(0.36, 0.012), fire, c, z=-b)
            s.put(f"door{i}", ring(0.33, 0.02), fire, c, z=-b)
            # What is seen through: a night that turns, brighter towards the middle.
            oval = lambda k, a, near=0.0: (math.cos(a) * w * k, 0.05 - near, math.sin(a) * w * k * 1.35)
            for (k0, k1), tone in zip(((0.0, 0.05), (0.05, 0.12), (0.12, 0.20), (0.20, 0.27), (0.27, 0.32)), ("#ffe2a8", "#d9709a", "#6d3a9c", "#3a2070", "#241349")):
                s.put(f"door{i}", rows(np.array([[oval(k, a) for a in np.linspace(0, math.tau, 49)] for k in (k0 + 1e-3, k1)]), closed=False), s.light(f"night{tone}", tone, 1.0), c, z=-b)
            for j in range(9):
                turn = math.tau * j / 9
                arm = [[oval(k, turn + 2.6 * (1 - k / 0.32) + side * 0.16 * (k / 0.32) * (1 - k / 0.33), 0.012) for side in (-1, 1)] for k in np.linspace(0.03, 0.318, 16)]
                s.put(f"door{i}", rows(np.array(arm), closed=False), (s.light("arm0", "#ff9ac0", 1.2), s.light("arm1", "#a05ae0", 1.1), s.light("arm2", "#ffc070", 1.4))[j % 3], c, z=-b)
            s.real(f"door{i}", about=c)
            s.lamp("#ffa040", 26, c + turned([[0, -0.5, 0]], -b)[0], 0.25)
        s.real(f"arch{i}", about=p)
    for i, (b, d, z, k) in enumerate([(-20, 6.6, 2.0, 0.55), (19, 6.4, 2.4, 0.5), (-50, 4.6, 1.9, 0.5), (54, 4.4, 2.1, 0.55), (-44, 4.0, 0.5, 0.28), (47, 3.9, 0.7, 0.3), (95, 5, 1.8, 0.6), (-100, 5, 1.7, 0.6), (150, 5, 2, 0.6)]):
        s.put(f"float{i}", rock((k * 1.3, k, k * 1.1), i + 90, 0.35), stone, at(b, d, z), z=i * 60, smooth=True)
        s.real(f"float{i}", float_=(0.09, 4 + 0.6 * i), about=at(b, d, z))
    # Islands with their own little arches, and a ringed world.
    for i in range(16):
        b, d, z, k = r.uniform(-180, 180) if i > 5 else (-30, -12, 11, 28, 46, -48)[i], r.uniform(22, 60), r.uniform(-4, 9), r.uniform(2.5, 6)
        v, f = ball(40, 26)
        v = v * (1 + 0.3 * noise(v, 1.5, i, 5))[:, None]
        v[:, 2] = np.where(v[:, 2] > 0.12, 0.12 + (v[:, 2] - 0.12) * 0.12, v[:, 2] * (1.1 + 0.6 * np.exp(-6 * (v[:, 0] ** 2 + v[:, 1] ** 2))))
        s.put("isles", (v * k * 0.6, f), stone, at(b, d, z), smooth=True)
        s.put("isles", grass(scatter(500, 0, k * 0.5, i) + (0, 0, k * 0.09), 0.5, 0.05, i, 0.5, 2), moss, at(b, d, z))
        if i % 2 == 0:
            s.put("isles", arch(1.3, 1.3, i), stone, at(b, d, z + k * 0.09), z=-b)
            s.put("isles", tube([(math.cos(a) * 0.5, 0, 1.15 + math.sin(a) * 0.7) for a in np.linspace(0, math.tau, 41)], 0.05, 5), fire, at(b, d, z + k * 0.09), z=-b)
    o = at(24, 85, 25)
    world = s.matter("world", "#5a3a8c", "#d98aa8", 0.16, 0.9, 0.2, stretch=(0.4, 0.4, 3), haze=False, glow=0.5)
    s.put("world", ball(60, 40), world, o, 7.5, x=18, y=14, smooth=True)
    for k, w in ((10.4, 0.6), (12.0, 0.7), (13.3, 0.25)):
        s.put("world", rows(np.array([[(math.cos(a) * (k + e), math.sin(a) * (k + e), 0) for a in np.linspace(0, math.tau, 145)] for e in (-w, w)]), closed=False), s.light(f"band{k}", "#c9a0d8", 0.55), o, x=18, y=14)
    s.sun("#ffd0ee", 2.4, -22, 34, 4)
    s.lamp("#e6d4ff", 80, (1.5, -3, 4.5), 1.4)
    s.particles("rise", "#ffc25a", 70, 0.10, 0.010, 0.35, 2.0)
    return s


def sakamanga():
    """The roofs of the old town under a very large moon (photos/gold_pavilion.jpg, tiles.jpg, moon_trees.jpg)."""
    s = Set("sakamanga", haze="#3a4a86", mist=(9, 70, 0.80), lamps=dict(key="#e6eeff", rim="#a8c8ff", back="#ffc98a"))
    s.sky([(-0.2, "#141a3a"), (0.0, "#5a6cb0"), (0.12, "#33437f"), (0.5, "#151d48"), (1.0, "#090d26")], 0.95, clouds=("#7f92cc", 0.42, 1.0, "#232c5a"), stars=1.6, sun=(11, 11, "#cfe0ff", 1, 0.9))
    deck = s.matter("deck", "#28241f", "#5a5047", 1.2, 0.7, 0.5, stretch=(0.35, 2.5, 1))
    tiles = s.matter("tiles", "#1c2540", "#46558a", 3.0, 0.45, 0.4)
    ridge_ = s.matter("ridge", "#232c48", "#59689a", 4.0, 0.5, 0.3)
    wall, wood = s.matter("wall", "#8d8a94", "#c9c4c4", 2.0, 0.9, 0.2), s.matter("wood", "#1c1512", "#43322a", 4, 0.7, 0.3)
    window, paper = s.light("window", "#ffbe6a", 3.2), s.matter("paper", "#ff9a4a", "#ffd08a", 2, 0.7, 0.05, glow=2.2)
    moon = s.matter("moon", "#a9b8dc", "#f4f8ff", 0.07, 1, 0.0, glow=1.25, haze=False)
    fur, eye = s.matter("fur", "#0c0f1c", "#1f2743", 6, 0.8, 0.3), s.light("eye", "#b8ff9a", 5)
    pink, bark = s.matter("pink", "#d987b0", "#ffd2e4", 5, 0.7, 0.05, thin=0.4), s.matter("bark", "#1d1618", "#4a3a38", 3, 0.9, 0.7)
    hill = s.matter("hill", "#141a38", "#2c3868", 0.3, 0.95, 0.4)
    r = rng(5)
    n = 0
    for y in np.arange(-6.3, 6.4, 0.42):
        for k in range(3):
            x0, x1 = [-6.5, -2.2 + (n % 3) * 0.6, 2.0 - (n % 2) * 0.7, 6.5][k:k + 2]
            s.put("floor", box(x1 - x0 - 0.012, 0.408, 0.05), deck, ((x0 + x1) / 2, y, -0.055 + r.uniform(-0.003, 0.003)))
        n += 1
    s.real("floor")

    def house(node, place, x, y, z, turn, lift=0.16, seed=0, ribs=20):
        q = rng(seed)
        s.put(node, box(x, y, z), wall, place, z=turn)
        t, e = roof(x, y, 0.42 * y, lift, 0.30, ribs, 0.045)
        s.put(node, t, tiles, place + (0, 0, z), z=turn)
        s.put(node, e, ridge_, place + (0, 0, z), z=turn, smooth=True)
        for sg in (-1, 1):
            for j in range(max(2, int(x / 0.8))):
                u = -x / 2 + x * (j + 0.5) / max(2, int(x / 0.8))
                s.put(node, box(0.42, 0.03, 0.46), window if q.uniform() < 0.6 else wood, place + turned([[u, sg * (y / 2 + 0.01), z * 0.36]], turn)[0], z=turn)
                for w in (-0.21, -0.07, 0.07, 0.21):
                    s.put(node, box(0.02, 0.05, 0.50), wood, place + turned([[u + w, sg * (y / 2 + 0.02), z * 0.36 - 0.02]], turn)[0], z=turn)
    # The rail of the terrace, two roofs right and left, one lower behind.
    for b0, b1 in ((-64, -30), (30, 64), (100, 170), (-170, -100)):
        line = [at(b, 5.0 / max(0.55, math.cos(math.radians(min(60, abs(abs(b) - 0) if abs(b) < 90 else 180 - abs(b)))))) for b in np.linspace(b0, b1, 9)]
        for h in (0.28, 0.52):
            s.put("rail", tube([p + (0, 0, h) for p in line], 0.022, 6), wood, smooth=True)
        for p in line:
            s.put("rail", box(0.06, 0.06, 0.60), wood, p)
    s.real("rail")
    house("left", at(-47, 7.0, -1.5), 3.4, 2.4, 1.75, 34, seed=1)
    house("right", at(46, 7.2, -1.6), 3.6, 2.4, 1.75, -30, seed=2)
    for w, p in (("left", at(-47, 7.0)), ("right", at(46, 7.2))):
        s.real(w, about=p)
    for i, (b, d, h) in enumerate([(-28, 5.4, 1.7), (28, 5.4, 1.7), (72, 4.6, 1.7), (-72, 4.6, 1.7)]):
        p, a = at(b, d), lantern(0.42, 0.32)
        s.put(f"lamp{i}", tube([p, p + (0, 0, h), p + (-0.30 * np.sign(b), 0, h + 0.05)], 0.022, 6), wood, smooth=True)
        s.put(f"lamp{i}", a[0], paper, p + (-0.28 * np.sign(b), 0, h + 0.03), smooth=True)
        s.put(f"lamp{i}", a[1], wood, p + (-0.28 * np.sign(b), 0, h + 0.03))
        s.lamp("#ffac58", 12, p + (-0.28 * np.sign(b), -0.05, h - 0.3), 0.15)
        s.real(f"lamp{i}", about=p)

    def cat(k):
        """Seated, from behind and a little from the side: body, head, ears, tail."""
        body = lathe([(0.02, 0), (0.17, 0.02), (0.185, 0.12), (0.15, 0.26), (0.10, 0.36), (0.03, 0.42)], 16)
        head = move(ball(16, 10), (0, -0.05, 0.46), 0.105)
        ears = [move(lathe([(0.042, 0), (0.002, 0.085)], 6), (sg * 0.055, -0.05, 0.53), y=sg * 14) for sg in (-1, 1)]
        tail = tube([(0.10, 0.10, 0.03), (0.22, 0.12, 0.02), (0.30, 0.03, 0.03), (0.33, -0.08, 0.10), (0.29, -0.10, 0.18)], [0.032, 0.032, 0.030, 0.028, 0.012], 8)
        return move(join(body, head, *ears, tail), size=k), join(*[move(ball(8, 6), (sg * 0.042 * k, -0.150 * k, 0.475 * k), 0.017 * k) for sg in (-1, 1)])
    for i, (p, k, turn) in enumerate([(at(-31.5, 5.55, 0.54), 0.85, 25), (at(35, 5.6, 0.54), 0.8, -35), (at(-47, 7.0, 1.28), 1.0, 20), (at(46, 7.2, 1.18), 1.0, -20)]):
        body, eyes = cat(k)
        s.put(f"cat{i}", body, fur, p, z=turn, smooth=True)
        s.put(f"cat{i}", eyes, eye, p, z=turn, smooth=True)
        s.real(f"cat{i}", about=p)
    w, tips = branches(7, 3.2, 0.10, 5, 0.85, (2, 3), 0.74, 0.25, 0.42)
    s.put("tree", w, bark, at(-60, 5.4, -0.6), z=200, smooth=True)
    s.put("tree", leaves(tips, 0.17, 5200, 0.030, 4, 0.2, 1.1), pink, at(-60, 5.4, -0.6), z=200)
    s.real("tree", about=at(-60, 5.4))
    # The town goes down to the horizon.
    for i in range(170):
        b, d = r.uniform(-180, 180), 10.5 + 44 * r.uniform() ** 1.1
        x = r.uniform(2.4, 4.2)
        house("town", at(b, d, -1.9 - 0.030 * d + r.uniform(-0.4, 0.5)), x, x * 0.66, 1.7, r.choice([0, 90]) + r.normal() * 8, 0.18, i, 9)
    for j, z in enumerate((0, 1.5, 2.8, 3.9)):
        x = 3.0 - 0.45 * j
        house("tower", at(-19, 24, -2.2 + z), x, x, 1.0, 12, 0.28, 900 + j, 12)
    s.put("ground", land(8, 90, lambda x, y: np.full(len(x), -3.4) - 0.035 * np.hypot(x, y), 90, 20), hill)
    s.put("hills", ridge(80, 9, 3, base=-8), hill, smooth=True)
    s.put("moon", ball(80, 50), moon, at(11, 95, 15.5), 10.5, smooth=True)
    s.sun("#cfdcff", 3.0, 11, 28, 2)
    s.lamp("#dfe6ff", 70, (1.5, -3, 4.5), 1.4)
    s.particles("fall", "#ffc4de", 60, 0.16, 0.022, 0.5, 0.9)
    return s


def landy():
    """A terrace among peaks that come out of the mist, a pavilion, bamboo (photos/pavilion.jpg, kiosk.jpg, gate_sea.jpg, bamboo.jpg)."""
    s = Set("landy", haze="#e6b7c4", mist=(8, 75, 0.88), lamps=dict(key="#fff0ea", rim="#ffb3cf", back="#ffd9a0"))
    s.sky([(-0.2, "#c98fa6"), (0.0, "#f8cfc4"), (0.12, "#eda4b4"), (0.4, "#a87aa8"), (1.0, "#5c5a96")], 0.9, clouds=("#ffe0d8", 0.45, 0.9, "#b27fa4"), sun=(14, 14, "#ffe3b0", 1, 0.9))
    slab = s.matter("slab", "#6d5f62", "#b3a29c", 1.4, 0.7, 0.35)
    stone = s.matter("stone", "#4d4a55", "#8e8788", 1.0, 0.9, 0.9, moss=("#5f7a4a", 0.75), stretch=(1, 1, 0.35))
    red, tiles = s.matter("red", "#7d1a1c", "#c2382c", 3, 0.45, 0.1), s.matter("tiles", "#1f3f42", "#4a7f78", 3, 0.4, 0.3)
    gold = s.matter("gold", "#9a6a1e", "#f0c25a", 4, 0.35, 0.1, metal=0.7)
    cane, leaf = s.matter("cane", "#4a7a2a", "#a3b84f", 3, 0.35, 0.1), s.matter("leaf", "#2f6326", "#93b848", 5, 0.5, 0.1, thin=0.45)
    pine, bark = s.matter("pine", "#20402c", "#56784a", 5, 0.7, 0.1, thin=0.25), s.matter("bark", "#30231f", "#6d5344", 3, 0.9, 0.7)
    paper, water = s.matter("paper", "#ff5a4a", "#ffa07a", 2, 0.7, 0.05, glow=1.4), s.matter("water", "#a97a94", "#d9a8ae", 0.3, 0.08, 0.2, stretch=(1, 2.5, 1))
    r = rng(14)
    # Flagstones in rings around the middle.
    radii = [0.001, 0.75, 1.5, 2.3, 3.15, 4.05, 5.0, 6.0, 7.05]
    for i, (a, b) in enumerate(zip(radii, radii[1:])):
        many = [1, 8, 12, 16, 22, 28, 34, 40][i]
        for j in range(many):
            u = np.linspace(math.tau * j / many + (0.012 / max(b, 0.5) if many > 1 else 0) + i * 0.3, math.tau * (j + 1) / many + i * 0.3 - (0.012 / max(b, 0.5) if many > 1 else 0), max(3, 40 // many + 1) if many > 1 else 41)
            h = r.uniform(-0.004, 0.004)
            for c0, c1 in zip(np.linspace(a + 0.008, b - 0.008, 3), np.linspace(a + 0.008, b - 0.008, 3)[1:]):
                s.put("floor", rows(np.array([[(math.cos(t) * c, math.sin(t) * c, h) for t in u] for c in (c0, c1)]), closed=False), slab)
    s.put("floor", land(0.001, 7.4, lambda x, y: np.full(len(x), -0.02), 90, 20), bark)
    s.real("floor")
    # The low wall of the terrace.
    for j in range(44):
        a = -180 + 360 * j / 44
        if abs(a) < 13:
            continue
        p = at(a, 7.0)
        s.put("rail", box(0.17, 0.17, 0.62, 0.02), stone, p, z=-a)
        s.put("rail", ball(10, 7), stone, p + (0, 0, 0.70), 0.09, smooth=True)
        if abs(a + 360 / 44) >= 13 and j < 43:
            q = at(a + 360 / 44, 7.0)
            for h, w in ((0.50, 0.05), (0.12, 0.04)):
                s.put("rail", tube([p + (0, 0, h), q + (0, 0, h)], w, 6), stone)
            for u in (0.25, 0.5, 0.75):
                s.put("rail", box(0.05, 0.05, 0.38), stone, p + (q - p) * u + (0, 0, 0.12))
    s.real("rail")
    # The pavilion: six red posts, green tiles, lanterns.
    o = at(-41, 5.7)
    s.put("pavilion", lathe([(1.35, 0), (1.35, 0.14), (1.2, 0.14), (1.2, 0.26)], 6), slab, o, z=20)
    for j in range(4):
        x, y = ((-1, -1), (1, -1), (1, 1), (-1, 1))[j]
        q = turned([[x * 0.80, y * 0.80, 0.24]], 41)[0]
        s.put("pavilion", lathe([(0.10, 0), (0.075, 0.08), (0.065, 1.55), (0.075, 1.6)], 12), red, o + q, smooth=True)
    for h, w in ((1.60, 0.12), (1.86, 0.10)):
        for t in range(4):
            c = turned([[-0.88, -0.80, h], [0.88, -0.80, h]], 41 + 90 * t)
            s.put("pavilion", tube(c, w / 2, 4), red if h < 1.7 else gold, o)
    for x, h, z in ((1.75, 0.62, 1.92), (0.85, 0.50, 2.62)):
        t, e = roof(x, x, h, 0.26, 0.34, 15, 0.045)
        s.put("pavilion", t, tiles, o + (0, 0, z), z=41)
        s.put("pavilion", e, gold, o + (0, 0, z), z=41, smooth=True)
    s.put("pavilion", box(0.8, 0.8, 0.30), red, o + (0, 0, 2.36), z=41)
    s.put("pavilion", lathe([(0.10, 0), (0.12, 0.08), (0.03, 0.2), (0.06, 0.26), (0.01, 0.42)], 12), gold, o + (0, 0, 3.10), smooth=True)
    for t in range(4):
        q = o + turned([[0.95, -0.95, 1.86]], 41 + 90 * t)[0]
        a = lantern(0.34, 0.27)
        s.put("pavilion", a[0], paper, q, smooth=True)
        s.put("pavilion", a[1], gold, q)
    s.real("pavilion", about=o)
    s.lamp("#ff9a6a", 18, o + (0, -0.2, 1.3), 0.3)
    # Bamboo.
    for i, (b, d, many) in enumerate([(38, 5.6, 13), (56, 5.2, 12), (84, 5.4, 10), (-84, 5.6, 10), (130, 5.8, 11), (-135, 5.8, 11)]):
        for j in range(many):
            p = at(b, d) + r.normal(size=3) * (0.55, 0.45, 0)
            h, lean, w = r.uniform(3.2, 5.0), r.normal(size=2) * 0.10, r.uniform(0.030, 0.048)
            pts, rad = [], []
            for u in np.linspace(0, 1, 13):
                c = p + np.array([lean[0] * u * u * h, lean[1] * u * u * h, u * h])
                pts += [c, c + (0, 0, 0.03)]
                rad += [w * (1.22 - 0.5 * u), w * (1.0 - 0.5 * u)]
            s.put(f"bamboo{i}", tube(pts, rad, 6), cane, smooth=True)
            c = np.array(pts[9:])
            s.put(f"bamboo{i}", leaves(c + r.normal(size=c.shape) * 0.12, 0.22, 95, 0.085, i * 50 + j, -0.7, 2.4), leaf)
        s.real(f"bamboo{i}", about=at(b, d))
    # Peaks: tall, steep, with trees on their heads, in the mist.
    peaks = [(-21, 32, 15, 3.4), (-9, 46, 21, 4.4), (4, 60, 17, 5), (20, 36, 18, 3.8), (31, 50, 23, 5), (12, 80, 24, 6), (-33, 56, 24, 6), (-3, 95, 26, 8), (46, 40, 18, 4.4), (-50, 40, 19, 4.6)] + [(b, r.uniform(34, 80), r.uniform(15, 25), r.uniform(4, 7)) for b in range(66, 300, 17)]
    for i, (b, d, h, w) in enumerate(peaks):
        t = np.linspace(0, 1, 60)
        a = np.arange(56) / 56 * math.tau
        p = np.array([[(math.cos(c) * w * m, math.sin(c) * w * m, u * h) for c in a for m in [(1 - 0.35 * u) * max(0.02, 1 - u ** 5) ** 0.55]] for u in t]).reshape(-1, 3)
        q = p * (1, 1, 0) / (np.linalg.norm(p[:, :2], axis=1)[:, None] + 1e-6)
        p = p + q * (noise(p * (1, 1, 0.35), 0.35, i, 5) * w * 0.42)[:, None]
        s.put("peaks", rows(p.reshape(60, 56, 3)), stone, at(b, d, -7), smooth=True)
        high = p[(p[:, 2] > h * 0.62)]
        c = high[r.integers(0, len(high), 70)]
        s.put("peaks", leaves(c, 0.55, 5200, 0.16, i, 0.5), pine, at(b, d, -7))
    s.put("water", land(7, 170, lambda x, y: np.full(len(x), -5.5), 120, 40), water, smooth=True)
    w, tips = branches(4, 2.6, 0.12, 4, 1.0, (2, 3), 0.75, 0.05, 0.5)
    s.put("oldpine", w, bark, at(24, 7.7, -0.5), z=140, smooth=True)
    s.put("oldpine", leaves(tips, (0.34, 0.34, 0.10), 5200, 0.045, 3, 0.7, 2.2), pine, at(24, 7.7, -0.5), z=140)
    s.real("oldpine", about=at(24, 7.7))
    s.sun("#ffe2c4", 3.4, 14, 32, 3)
    s.lamp("#fff0ea", 60, (1.5, -3, 4.5), 1.4)
    s.particles("fall", "#ffb9cf", 60, 0.15, 0.020, 0.5, 0.9)
    return s


def needle(high, wide, seed, n=40, m=70):
    """A tower of red rock left standing by the rain: hard beds stick out, soft ones are eaten, a stone on its head (photos/red_needles.jpg)."""
    t, a = np.linspace(0, 1, m), np.arange(n) / n * math.tau
    r = rng(seed)
    beds = np.interp(t, np.linspace(0, 1, 13), r.uniform(0.72, 1.12, 13)) * (1 + 0.05 * np.sin(t * high * 26 + seed))
    wide_ = wide * beds * (1.25 - 0.75 * t ** 0.8) * np.where(t > 0.86, 1.18, 1.0) * np.sqrt(np.clip((1 - t) / 0.05, 0.0004, 1))
    p = np.array([[(math.cos(c) * w, math.sin(c) * w, u * high) for c in a] for w, u in zip(wide_, t)]).reshape(-1, 3)
    q = p * (1, 1, 0) / (np.linalg.norm(p[:, :2], axis=1)[:, None] + 1e-6)
    p = p + q * (noise(p * (1, 1, 0.22), 1.6 / max(wide, 0.3), seed, 5) * 0.34 * wide_.repeat(n))[:, None]
    p[:, 0] += 0.10 * wide * np.sin(3 * p[:, 2] / high + seed)
    return rows(p.reshape(m, n, 3), caps=True)


def tany():
    """A pavement of six-sided stones among red needles, and far away a mountain that sleeps sitting, with muffs on its ears (photos/red_needles.jpg, basalt_fall.jpg, amethyst.jpg)."""
    s = Set("tany", haze="#d9b9a4", mist=(10, 82, 0.74), lamps=dict(key="#fff0dc", rim="#ffc27a", back="#8fd0d6"))
    s.sky([(-0.2, "#c79a80"), (0.0, "#ffd9ae"), (0.10, "#d9cdb8"), (0.4, "#6fa7b2"), (1.0, "#2f6076")], 0.9, clouds=("#ffe9cf", 0.42, 0.9, "#9fb0ae"), sun=(-24, 13, "#ffe0a6", 1, 0.9))
    basalt = s.matter("basalt", "#2b2d33", "#686a6c", 2.2, 0.75, 0.5)
    top = s.matter("top", "#4a4846", "#8d867b", 1.6, 0.8, 0.5, moss=("#6c7a3c", 0.16))
    red = s.matter("red", "#7a2c17", "#d2723c", 1.3, 0.9, 0.7, stretch=(0.4, 0.4, 2.6))
    pale = s.matter("pale", "#c08a62", "#efd2ae", 1.2, 0.9, 0.6, stretch=(0.5, 0.5, 2.2))
    earth = s.matter("earth", "#6d2a18", "#b45a33", 0.8, 0.95, 0.6)
    sleeper = s.matter("sleeper", "#4a2c2a", "#9a624c", 0.35, 0.95, 0.9, moss=("#6f7a4c", 0.7))
    muff = s.matter("muff", "#b25a5e", "#efa79a", 0.5, 0.9, 0.5)
    shrub = s.matter("shrub", "#3a4a26", "#8a9450", 5, 0.7, 0.1, thin=0.3)
    rose = s.matter("rose", "#8a2f56", "#ff9fbd", 1.4, 0.12, 0.15, glow=0.35)
    r = rng(16)
    # The pavement: columns side by side seen from above, level where they fight, rising in steps at the edge.
    c = 0.30
    hexa = lathe([(c * 0.955, -1.2), (c * 0.935, -0.010), (c * 0.86, 0.0)], 6)
    hexa = hexa[0], [f for f in hexa[1] if max(f) > 5]                                    # nobody sees the underside: 700 stones, and the file has a limit
    for i in range(-22, 23):
        for j in range(-26, 27):
            x, y = c * math.sqrt(3) * (i + 0.5 * (j % 2)), c * 1.5 * j
            d, b = math.hypot(x, y), math.degrees(math.atan2(x, y))
            if d > 7.2:
                continue
            side = np.clip((abs(b) - 24) / 14, 0, 1)
            up = r.uniform(-0.012, 0.012) + (np.clip(d - 4.3, 0, 3) * 0.30 * side + (r.uniform(0, 0.55) * side if d > 4.6 else 0))
            s.put("floor", hexa, top if r.uniform() < 0.6 else basalt, (x, y, up), 1.0, z=30)
    s.put("floor", land(0.001, 8.2, lambda x, y: np.full(len(x), -0.05), 90, 24), earth)
    s.real("floor")
    s.put("ground", land(7.4, 95, lambda x, y: -0.30 - 0.05 * np.clip(np.hypot(x, y) - 8, 0, 60) + 0.6 * noise(np.stack([x, y, 0 * x], 1), 0.12, 3, 5), 220, 90, 2.0), earth, smooth=True)
    # Two organs of basalt frame the picture, broken at different heights.
    for k, (b0, d0, tall, many) in enumerate([(41, 5.3, 2.5, 22), (-47, 5.0, 1.9, 18), (88, 5.0, 1.6, 14), (-98, 5.2, 2.2, 16), (150, 5.6, 1.8, 14), (-152, 5.6, 1.5, 12)]):
        o = at(b0, d0)
        for j in range(many):
            u, v = (j % 6) - 2.5, j // 6
            w = 0.155
            p = o + turned([[u * w * 1.74 + (v % 2) * w * 0.87, v * w * 1.5, 0]], -b0)[0]
            h = tall * (0.45 + 0.55 * math.cos(u * 0.42) * (0.55 + 0.18 * v)) * r.uniform(0.78, 1.08)
            s.put(f"organ{k}", lathe([(w * 0.97, -0.3), (w * 0.97, h * 0.34), (w * 0.93, h * 0.345), (w * 0.97, h * 0.36), (w * 0.95, h - 0.02), (w * 0.86, h)], 6), basalt if j % 3 else top, p, z=30 - b0)
        for j in range(5):
            s.put(f"organ{k}", rock((0.20, 0.17, 0.14), k * 9 + j, 0.28, 14), basalt, o + turned([[r.uniform(-1.0, 1.0), r.uniform(-0.75, -0.40), 0]], -b0)[0], r.uniform(0.6, 1.3))
        s.real(f"organ{k}", about=o)
    # A pocket of rose crystals at the foot of the right one, as in a broken geode.
    for k, (b0, d0, big) in enumerate([(27.5, 5.2, 1.0), (-31, 4.9, 0.7), (-125, 4.8, 0.9)]):
        o = at(b0, d0)
        for j in range(11):
            h, w = big * r.uniform(0.22, 0.62), big * r.uniform(0.045, 0.085)
            s.put(f"druse{k}", lathe([(w * 0.86, -0.12), (w, h * 0.74), (0.001, h)], 6), rose, o + (*(r.normal(size=2) * 0.09 * big), 0), z=r.uniform(0, 60), x=r.normal() * 24, y=r.normal() * 24)
        s.real(f"druse{k}", about=o)
        s.lamp("#ff8fb4", 5, o + (0, -0.35, 0.35), 0.15)
    # The needles: rows of them, near and dark, then far and pale, with a gap where the mountain is.
    for i in range(120):
        d = r.uniform(11, 48)
        b = r.uniform(-180, 180) if i > 62 else (r.uniform(9, 60) * r.choice([-1, 1]))
        if abs(b) < 13 and d < 44:
            continue
        h, w = r.uniform(1.8, 4.4) * (0.55 + d / 26), r.uniform(0.42, 0.85) * (0.6 + d / 34)
        p = at(b, d, -0.9 - 0.05 * max(0, d - 8))
        s.put("needles", needle(h, w, i), pale if r.uniform() < 0.22 else red, p, smooth=True)
        if i % 2:
            s.put("needles", needle(h * 0.62, w * 0.8, i + 300), red, p + at(b + 90, w * 1.5), smooth=True)
    for b, d, h, w, k in ((22, 9.6, 3.0, 0.50, 1), (-20, 10.6, 2.5, 0.46, 2), (31, 8.8, 3.6, 0.55, 3), (-29, 9.2, 3.2, 0.52, 4)):
        s.put("needles", needle(h, w, 500 + k), red, at(b, d, -0.6), smooth=True)
    # The sleeper: a mountain like somebody who sat down long ago. Head bent, arms round the knees, two round hills on its ears and a ridge from one to the other.
    o = at(3, 40, -4.6)

    def lump(size, seed, rough=0.10):
        v, f = ball(72, 48)
        v = v * (1 + rough * noise(v, 1.6, seed, 5) + 0.4 * rough * np.sin(v[:, 2] * 17 + seed))[:, None]                 # beds across it, like the needles
        return v * size, f
    for size, place, seed in (((6.4, 4.2, 5.6), (0, 0.6, 2.2), 1), ((4.4, 3.2, 3.2), (0, 0.2, 5.4), 6), ((2.5, 2.4, 4.6), (-3.9, -3.2, 1.8), 2), ((2.5, 2.4, 4.6), (3.9, -3.2, 1.8), 3), ((5.4, 1.5, 1.5), (0, -4.6, 5.2), 4), ((3.0, 2.8, 2.8), (0, -1.6, 8.9), 5)):
        s.put("sleeper", lump(size, seed), sleeper, o + place, smooth=True)
    for k in (-1, 1):
        s.put("sleeper", lump((0.85, 1.35, 1.35), 8 + k, 0.06), muff, o + (k * 3.05, -1.9, 8.7), smooth=True)
        x = np.linspace(-0.75, 0.75, 13)
        s.put("sleeper", tube([(k * 1.15 + u, -4.50 + 0.16 * abs(k * 1.15 + u), 8.75 - 0.30 * math.cos(u * 1.9)) for u in x], [0.05, 0.16, 0.21, 0.24, 0.26, 0.26, 0.26, 0.26, 0.26, 0.24, 0.21, 0.16, 0.05], 8), basalt, o, smooth=True)      # an eye, shut
    s.put("sleeper", tube([(3.05 * math.sin(a), -1.8, 8.9 + 2.95 * math.cos(a)) for a in np.linspace(-1.5, 1.5, 34)], 0.34, 10), muff, o, smooth=True)
    for i, p in enumerate(scatter(60, 8.4, 24, 5)):
        if abs(math.degrees(math.atan2(p[0], p[1]))) > 7:
            s.put("shrubs", leaves(p + r.normal(size=(5, 3)) * (0.25, 0.25, 0.08) + (0, 0, -0.35), 0.24, 260, 0.075, i, 0.7, 2.0), shrub)
    s.put("range", ridge(88, 9, 6, sharp=1.1, base=-6), sleeper, smooth=True)
    s.sun("#ffd9a0", 3.6, -30, 24, 3)
    s.lamp("#fff0dc", 60, (1.5, -3, 4.5), 1.4)
    s.particles("blow", "#ffd9a8", 60, 0.16, 0.016, 0.5, 0.9)
    return s


def peak(high, wide, seed, n=260, m=110, snow=0.46):
    """A pyramid of rock with one side in snow (photos/sharp_peak.jpg): (rock, snow), two shapes that share their edge. Its foot is at z 0."""
    a, t = np.arange(n) / n * math.tau, np.linspace(0, 1, m) ** 1.15
    p = np.array([[(math.cos(b), math.sin(b), 0) for b in a]] * m) * t[:, None, None]
    q = p.reshape(-1, 3)
    b, r = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1])
    side = np.abs(np.cos(2 * b + 0.35 + 0.5 * noise(q * (2, 2, 0), 1.0, seed, 3)))                                          # four edges and four hollow faces between them
    gully = np.abs(noise(np.stack([np.cos(b) * 3.2, np.sin(b) * 3.2, r * 0.9], 1), 1.5, seed + 5, 5))
    z = np.clip(1 - r * (1.16 - 0.24 * side), 0, 1) ** 1.18
    z = z - (0.20 * gully + 0.05 * noise(q * (6, 6, 0), 1.6, seed + 9, 6)) * np.clip(r / 0.22, 0.10, 1) * np.clip((1.02 - r) / 0.3, 0, 1)
    v = np.stack([q[:, 0] * wide, q[:, 1] * wide, z * high], 1)
    _, f = rows(v.reshape(m, n, 3))
    f = [x for x in f]
    c = np.array([v[list(x)].mean(0) for x in f])
    d1, d2 = np.array([v[x[1]] - v[x[0]] for x in f]), np.array([v[x[2]] - v[x[0]] for x in f])
    up = np.cross(d1, d2)
    up = np.abs(up[:, 2]) / (np.linalg.norm(up, axis=1) + 1e-9)
    lies = up + 0.30 * noise(c / wide * 9, 1.0, seed + 2, 5) + 0.22 * np.cos(np.arctan2(c[:, 1], c[:, 0]) - 0.6) + 0.18 * (c[:, 2] / high - 0.5) > snow + 0.16
    return (v, [x for x, k in zip(f, lies) if not k]), (v, [x for x, k in zip(f, lies) if k])


def doorway(ajar=0.0):
    """A door in its frame, one unit wide between the posts, its foot at z 0, seen from -y: dict of shapes by matter (photos/lone_door.jpg)."""
    w, h, k = 0.50, 2.05, 0.075
    frame = [move(box(2 * k, 0.16, h + 0.10, 0.012), (x * (w + k), 0, 0)) for x in (-1, 1)]
    frame += [move(box(2 * w + 4 * k + 0.10, 0.20, 0.13, 0.012), (0, 0, h + 0.05)), move(box(2 * w + 4 * k + 0.20, 0.25, 0.05, 0.01), (0, 0, h + 0.18)), move(box(2 * w + 4 * k + 0.14, 0.52, 0.10, 0.012), (0, -0.10, -0.03))]
    leaf = [move(box(2 * w, 0.045, h - 0.08), (w, 0, 0.08))]
    gold = [move(ball(14, 9), (2 * w - 0.09, y * 0.075, 0.98), 0.036) for y in (-1, 1)]
    bars = []
    for y in (-1, 1):
        for x in (0.055, w, 2 * w - 0.055):                                             # stiles and rails stand out, the panels are what is left between them
            bars.append(move(box(0.105, 0.022, h - 0.08, 0.004), (x, y * 0.033, 0.08)))
        for z, tall in ((0.08, 0.20), (0.86, 0.15), (1.42, 0.10), (1.88, 0.17)):
            bars.append(move(box(2 * w, 0.022, tall, 0.004), (w, y * 0.033, z)))
        for x in (0.28, 0.72):
            for z, tall in ((0.345, 0.45), (1.075, 0.28), (1.585, 0.23)):
                bars.append(move(box(0.21, 0.020, tall, 0.008), (x * 2 * w, y * 0.028, z)))
    hinge = lambda s: move((turned(s[0], ajar), s[1]), (-w, 0, 0))
    return dict(frame=join(*frame), leaf=hinge(join(*leaf, *bars)), gold=hinge(join(*gold)))


def nofy():
    """A plain of salt under a film of water, where a mountain meets the one it dreams of, tip to tip; doors that stand alone, and open on another hour of the day
    (photos/salt_flat.jpg, sharp_peak.jpg, lone_door.jpg)."""
    s = Set("nofy", haze="#2f6b70", mist=(12, 95, 0.62), lamps=dict(key="#fff1de", rim="#ffb87a", back="#6fd8d2"))
    s.sky([(-0.2, "#1d4a50"), (0.0, "#ffb873"), (0.045, "#e39a6a"), (0.13, "#5b8a83"), (0.34, "#1c5358"), (1.0, "#08222c")], 0.92, clouds=("#ffcf9a", 0.40, 0.8, "#1f4a50"), stars=1.6, sun=(-20, 5, "#ffc07a", 1, 0.9))
    salt = s.matter("salt", "#9fc6cc", "#e2f2f0", 0.7, 0.42, 0.25, lines=("#ffffff", 0.62, 0.022, 0))
    wet = s.matter("wet", "#1f4a4e", "#3a6b6a", 0.5, 0.07, 0.03, lines=("#e8e6da", 0.30, 0.012, 0))
    crust = s.matter("crust", "#b9b6a8", "#f3eee0", 3, 0.8, 0.6)
    stone, snow = s.matter("stone", "#26393c", "#5d6f6c", 0.8, 0.9, 0.7), s.matter("snow", "#c9d6d2", "#fbf6ea", 0.5, 0.8, 0.25)
    other, bright = s.matter("other", "#7a4a2c", "#d08a52", 0.8, 0.9, 0.7), s.matter("bright", "#ffc58a", "#fff0cf", 0.5, 0.8, 0.25, glow=0.16)
    red, white = s.matter("red", "#7e2113", "#c9482a", 3.5, 0.55, 0.25, stretch=(3, 3, 0.35)), s.matter("white", "#cfc8b6", "#f6f0e0", 3, 0.6, 0.2)
    ochre, blue = s.matter("ochre", "#8a5a16", "#d99a35", 3.5, 0.55, 0.25, stretch=(3, 3, 0.35)), s.matter("blue", "#12383f", "#1f6a70", 3.5, 0.55, 0.25, stretch=(3, 3, 0.35))
    brass = s.matter("brass", "#8a5e1c", "#f2c56a", 4, 0.3, 0.1, metal=0.8)
    noon, dawn = "noon", "dawn"
    hours = dict(noon=[(s.light("n0", "#8fd6e6", 1.0), 0), (s.light("n1", "#fff6d8", 1.6), None), (s.light("n2", "#9fcbb4", 0.95), 1.02), (s.light("n3", "#c9cf6a", 0.95), 0.78), (s.light("n4", "#f0c552", 1.0), 0.50)],
                 dawn=[(s.light("d0", "#ffb48a", 1.0), 0), (s.light("d1", "#fff0c4", 1.6), None), (s.light("d2", "#d9778a", 0.9), 1.02), (s.light("d3", "#96507e", 0.85), 0.78), (s.light("d4", "#4c3264", 0.8), 0.50)])
    r = rng(17)
    floor(s, salt, plain, 11.0, bumps=0.018, seed=3)
    s.put("ground", land(9.6, 170, lambda x, y: np.full(len(x), -0.03), 260, 60, 2.2), wet, smooth=True)
    # Rims of salt round the plates, and small cones of it.
    for i, p in enumerate(scatter(64, 4.7, 10.0, 21)):
        if abs(math.degrees(math.atan2(p[0], p[1]))) < 24 and np.hypot(*p[:2]) < 6:
            continue
        s.put("crust", rock((r.uniform(0.10, 0.34), r.uniform(0.08, 0.2), r.uniform(0.04, 0.13)), i, 0.32, 11), crust, p, z=r.uniform(0, 180))
    s.real("crust")

    def door(node, b, d, turn, ajar, paint, size=1.0, z=0.0, over=0.0, shows=None, real=True, float_=None):
        """One door at azimuth b: `turn` from facing the middle, `over` 180 when it hangs head down, `shows` the light of what lies behind."""
        o = at(b, d, z)
        for k, shape in doorway(ajar).items():
            v = turned(shape[0] - (0, 0, 1.1 if over else 0), 0, 0, over) + (0, 0, 1.1 if over else 0)
            s.put(node, (v, shape[1]), dict(frame=white, leaf=paint, gold=brass)[k], o, size, z=turn - b)
        if shows:
            for j, (tone, line) in enumerate(hours[shows]):                             # another hour: sky, sun, hills one before the other, a field
                y = 0.07 - 0.008 * j
                if line is None:
                    pts = [(0.17 + 0.13 * math.cos(q), y, 1.30 + 0.13 * math.sin(q)) for q in np.arange(24) / 24 * math.tau]
                else:
                    x = np.linspace(-0.5, 0.5, 25)
                    top = np.full(25, 2.05) if line == 0 else line + 0.11 * np.sin(x * 5 + 2.1 * j) + 0.05 * np.sin(x * 13 + j)
                    pts = [(-0.5, y, 0.07), (0.5, y, 0.07), *((u, y, v) for u, v in zip(x[::-1], top[::-1]))]
                s.put(node, (np.array(pts), [tuple(range(len(pts)))]), tone, o, size, z=turn - b)
            s.lamp("#ffd69a" if shows == noon else "#ff9d6c", 26 * size, o + turned([[0, -0.75, 1.0]], turn - b)[0] * size, 0.3)
        if real:
            s.real(node, about=o + (0, 0, 1.1 * size), **(dict(float_=float_) if float_ else {}))

    door("door_open", 33, 6.0, -16, -104, red, 1.06, shows=noon)
    door("door_shut", -36, 6.6, 20, 0, blue, 1.0)
    door("door_fly", -14.5, 10.5, 8, -62, ochre, 0.80, z=0.75, over=180, shows=dawn, float_=(0.10, 6.0))
    door("door_side", 96, 5.2, -14, -40, ochre, 1.0, shows=dawn)
    door("door_far", -112, 5.6, 14, 0, red, 1.0)
    door("door_back", 168, 5.8, 8, -70, blue, 1.0, shows=noon)
    # Steps that climb to nothing, beside the open door; the last ones have no more need of the ones below.
    o = at(50, 5.9)
    for j in range(8):
        p = o + turned([[0.36 * j - 0.4, 0.10 * j, 0.20 * j + (0.05 * max(0, j - 3) ** 1.4)]], -50)[0]
        s.put(f"step{j}", box(0.44, 0.95 - 0.05 * j, 0.15, 0.015), white if j % 2 else crust, p, z=-50 + 5 * max(0, j - 4))
        s.real(f"step{j}", about=p, **(dict(float_=(0.03 + 0.012 * j, 4.2 + 0.4 * j)) if j > 3 else {}))
    # Doors as far as one sees: a whole people of them, each its own way.
    for i in range(46):
        b, d = r.uniform(-180, 180), r.uniform(12, 60)
        if abs(b - 3) < 9:
            continue
        up = r.uniform() < 0.28
        door("doors", b, d, r.normal() * 38, r.choice([0, -50, -95]), (red, ochre, blue)[i % 3], 1.0 + d / 45, z=r.uniform(1.0, 3.6) * d / 22 if up else -0.02, over=180 if up else 0, shows=(noon, dawn)[i % 2] if r.uniform() < 0.45 else None, real=False)
    # The mountain, and the one it dreams of.
    o = at(4, 34, -0.1)
    low, hang = peak(3.75, 9.0, 4), peak(7.6, 11.5, 11, snow=0.42)
    s.put("peak", low[0], stone, o)
    s.put("peak", low[1], snow, o)
    for k, m in enumerate((other, bright)):
        v, f = hang[k]
        s.put("dream", (v * (1, 1, -1) + (0, 0, 7.6 + 3.95), f), m, o, z=70)
    for i in range(26):                                                                  # what has already begun to fall upwards
        b, d = 4 + r.normal() * 13, r.uniform(24, 33)
        s.put("crumbs", rock((1, 0.8, 0.7), 60 + i, 0.3, 12), (stone, other)[i % 2], at(b, d, r.uniform(2.6, 6.0)), r.uniform(0.07, 0.30), z=r.uniform(0, 180), x=r.uniform(0, 60))
    for k, (b0, w0) in enumerate(((-52, 6), (38, 5), (75, 7), (-95, 8), (130, 6), (-150, 7))):
        q = peak(r.uniform(2.6, 4.6), w0 * 1.5, 20 + k, 120, 50)
        s.put("range", q[0], stone, at(b0, 62, -0.2), 1.3)
        s.put("range", q[1], snow, at(b0, 62, -0.2), 1.3)
    s.put("range", ridge(130, 5, 9, sharp=1.2, base=-1), stone, smooth=True)
    s.sun("#ffbd80", 3.2, -26, 17, 2)
    s.lamp("#fff0dc", 95, (1.5, -3, 4.5), 1.4)
    s.lamp("#ffb066", 900, at(4, 30, 2.0), 2.0)
    s.particles("rise", "#ffdca6", 55, 0.05, 0.011, 0.3, 1.6)
    return s


def jack():
    """A roof above the clouds where the dream starts: a city of lit windows, a great clock, stars that hang (no photograph: his powers are time, a dream and a word)."""
    s = Set("jack", haze="#44508c", mist=(10, 85, 0.78), lamps=dict(key="#fff4e4", rim="#ffc46a", back="#7fa4ff"))
    s.sky([(-0.2, "#2a2f5c"), (0.0, "#f0a07a"), (0.07, "#b8708c"), (0.22, "#5a4c8c"), (0.5, "#232a62"), (1.0, "#0c1033")], 0.95, clouds=("#ffb796", 0.42, 0.9, "#54468a"), stars=2.2, sun=(-15, 3, "#ffb070", 1, 1.0))
    deck = s.matter("deck", "#2f3344", "#666c80", 1.0, 0.75, 0.4, lines=("#1b1e2b", 0.55, 0.010, 0))
    brick = s.matter("brick", "#5a2f2a", "#94564a", 3, 0.9, 0.5)
    stone, steel = s.matter("stone", "#5a5a68", "#9a98a4", 2, 0.8, 0.4), s.matter("steel", "#23252f", "#4c505f", 5, 0.45, 0.1, metal=0.5)
    tower = s.matter("tower", "#1a1f3c", "#343c66", 0.5, 0.6, 0.2)
    gold, warm, cool = s.light("gold", "#ffc45a", 5), s.light("warm", "#ffb765", 3), s.light("cool", "#a9c8ff", 2.4)
    face, hand = s.light("face", "#ffe9bd", 1.5), s.matter("hand", "#14131a", "#2a2832", 5, 0.5, 0.1)
    cloud = s.matter("cloud", "#8a78b4", "#ffd2bc", 0.25, 1.0, 0.5)
    r = rng(15)
    floor(s, deck, plain, 7.6)
    for j in range(4):
        a = turned([[-6.6, 6.0, 0], [6.6, 6.0, 0]], 90 * j)
        c = (a[0] + a[1]) / 2
        s.put("parapet", box(13.4, 0.34, 0.42, 0.02), brick, c, z=90 * j)
        s.put("parapet", box(13.6, 0.46, 0.08, 0.02), stone, c + (0, 0, 0.42), z=90 * j)
    s.real("parapet")
    # Strings of bulbs, a water tank, a skylight, chimneys.
    line = [at(-40, 6.6, 1.9), at(-20, 6.3, 2.35), at(20, 6.3, 2.35), at(40, 6.6, 1.9)]
    for i, (p, q) in enumerate(zip(line, line[1:])):
        wire = [p + (q - p) * k - (0, 0, 1.4 * k * (1 - k)) for k in np.linspace(0, 1, 25)]
        s.put("bulbs", tube(wire, 0.008, 4), steel)
        for w in wire[1::3]:
            s.put("bulbs", ball(10, 7), gold, w - (0, 0, 0.07), 0.05, smooth=True)
            s.lamp("#ffb95a", 1.6, w - (0, 0.1, 0.12), 0.06)
    for p in line:
        s.put("bulbs", tube([p * (1, 1, 0), p], 0.026, 6), steel)
    s.real("bulbs", about=at(0, 6.3))
    o = at(39, 5.2)
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s.put("tank", tube([o + (x * 0.5, y * 0.5, 0), o + (x * 0.42, y * 0.42, 0.95)], 0.035, 6), steel)
        s.put("tank", tube([o + (x * 0.5, y * 0.5, 0.1), o + (-y * 0.44, x * 0.44, 0.85)], 0.014, 4), steel)
    s.put("tank", lathe([(0.62, 0.95), (0.60, 1.5), (0.62, 2.05)], 30), s.matter("staves", "#4a3022", "#8a6042", 4, 0.85, 0.5, stretch=(3, 3, 0.2)), o, smooth=True)
    for h in (1.08, 1.4, 1.72, 1.98):
        s.put("tank", tube([o + (math.cos(a) * 0.625, math.sin(a) * 0.625, h) for a in np.linspace(0, math.tau, 41)], 0.012, 4), steel)
    s.put("tank", lathe([(0.70, 2.04), (0.05, 2.45)], 30), steel, o, smooth=True)
    s.real("tank", about=o)
    o = at(-41, 5.0)
    s.put("hut", box(1.5, 1.2, 0.95, 0.02), brick, o, z=36)
    s.put("hut", box(1.66, 1.36, 0.10, 0.02), stone, o + (0, 0, 0.95), z=36)
    s.put("hut", box(0.50, 0.05, 0.74), steel, o + turned([[0.30, -0.61, 0]], 36)[0], z=36)
    s.put("hut", box(0.42, 0.05, 0.34), warm, o + turned([[-0.35, -0.61, 0.38]], 36)[0], z=36)
    for x in (-0.4, 0.05):
        s.put("hut", lathe([(0.13, 1.0), (0.11, 1.55), (0.15, 1.57), (0.15, 1.65), (0.02, 1.70)], 12), stone, o + turned([[x, 0.2, 0]], 36)[0], smooth=False)
    s.lamp("#ffb765", 12, o + turned([[-0.35, -1.0, 0.6]], 36)[0], 0.15)
    s.real("hut", about=o)
    star = join(*[rows(np.array([[(math.cos(a) * k, y, math.sin(a) * k) for a, k in ((math.pi / 2 + math.pi / 5 * j, 1 if j % 2 == 0 else 0.45) for j in range(10))], [(0, y * 3, 0)] * 10])) for y in (-0.08, 0.08)])
    for i, (b, d, z, k) in enumerate([(-17, 6.6, 1.75, 0.16), (13, 7.0, 2.5, 0.20), (52, 4.6, 2.2, 0.17), (-58, 4.4, 2.0, 0.17), (30, 6.2, 1.5, 0.12), (100, 5, 2.1, 0.2), (-120, 5, 2.2, 0.2)]):
        s.put(f"star{i}", star, gold, at(b, d, z), k, z=-b)
        s.real(f"star{i}", float_=(0.08, 3.6 + 0.5 * i), about=at(b, d, z))
    # The clock, larger than everything.
    o = at(-11, 27, -9)
    s.put("clock", box(6.0, 6.0, 13.5), stone, o, z=11)
    s.put("clock", box(6.8, 6.8, 0.6), stone, o + (0, 0, 7.4), z=11)
    s.put("clock", box(6.8, 6.8, 0.6), stone, o + (0, 0, 13.4), z=11)
    s.put("clock", rows(np.array([[(x * w, y * w, h) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, h in ((3.2, 0), (2.5, 1.2), (1.0, 4.4), (0.02, 6.4))])), tower, o + (0, 0, 14), z=11)
    front = lambda v, a=11: turned(np.asarray(v, float) + (0, -3.05, 10.7), a) + o
    disc = [(math.cos(a) * 2.35, 0, math.sin(a) * 2.35) for a in np.arange(60) / 60 * math.tau]
    s.put("clock", (front(disc), [tuple(range(60))]), face)
    s.put("clock", (lambda t: (front(t[0]), t[1]))(tube([(math.cos(a) * 2.42, 0, math.sin(a) * 2.42) for a in np.linspace(0, math.tau, 61)], 0.12, 6)), hand)
    for j in range(12):
        a = math.tau * j / 12
        c = np.array([math.cos(a), 0, math.sin(a)])
        s.put("clock", (lambda t: (front(t[0]), t[1]))(tube([c * (1.75 if j % 3 else 1.6) - (0, 0.05, 0), c * 2.15 - (0, 0.05, 0)], 0.07 if j % 3 else 0.11, 4)), hand)
    for a, long, w in ((62, 1.25, 0.12), (128, 1.95, 0.08)):
        c = np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))])
        s.put("clock", (lambda t: (front(t[0]), t[1]))(tube([-c * 0.3 - (0, 0.08, 0), c * long - (0, 0.08, 0)], [w, w * 0.5], 4)), hand)
    # The city, up to the horizon, its feet in the clouds.
    for i in range(230):
        b, d = r.uniform(-180, 180), 17 + 62 * r.uniform() ** 1.05
        if abs(b + 11) < 9 and d < 30:
            continue
        x, y, h = r.uniform(2, 4.4), r.uniform(2, 4.4), 9 + r.uniform(-4, 6) + (d > 45) * r.uniform(0, 8)
        p, turn = at(b, d, -9), r.normal() * 6
        s.put("city", box(x, y, h), tower, p, z=turn)
        if r.uniform() < 0.35:
            s.put("city", box(x * 0.6, y * 0.6, 1.4), tower, p + (0, 0, h), z=turn)
        win = []
        for face_ in range(4):
            wide, deep = (x, y) if face_ % 2 == 0 else (y, x)
            for u in np.arange(-wide / 2 + 0.3, wide / 2 - 0.1, 0.46):
                for z in np.arange(1.5, h - 0.4, 0.62):
                    if r.uniform() < 0.34:
                        q = turned([[u - 0.12, -deep / 2 - 0.02, z], [u + 0.12, -deep / 2 - 0.02, z], [u + 0.12, -deep / 2 - 0.02, z + 0.32], [u - 0.12, -deep / 2 - 0.02, z + 0.32]], 90 * face_)
                        win.append((q, [(0, 1, 2, 3)]))
        if win:
            s.put("city", join(*win), (warm, warm, cool)[i % 3], p, z=turn)
    for q in scatter(260, 12, 110, 9):
        k = r.uniform(2.4, 5) * (0.7 + np.hypot(*q[:2]) / 80)
        v, f = ball(18, 12)
        s.put("clouds", (v * (1 + 0.28 * noise(v, 1.6, int(k * 100), 4))[:, None] * (k, k, k * 0.40), f), cloud, q + (0, 0, -7.6), smooth=True)
    s.put("clouds", land(9, 170, lambda x, y: np.full(len(x), -7.4) + 0.9 * noise(np.stack([x, y, y * 0], 1), 0.14, 4, 4), 200, 70), cloud, smooth=True)
    s.sun("#ffb98a", 2.4, -15, 16, 3)
    s.lamp("#fff0dc", 75, (1.5, -3, 4.5), 1.4)
    s.particles("rise", "#ffd98a", 55, 0.08, 0.011, 0.35, 2.0)
    return s


ALL = ("marteau", "jack", "ondin", "ravinala", "feo", "voninafo", "fanilo", "lokanga", "jiro", "rivotra", "vavahady", "sakamanga", "landy", "tany", "nofy")
