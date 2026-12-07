"""Build realistic city cars headlessly with Blender (bpy 5), from side-profile photographs of real cars
(`docs/reference/05_car/real`, Wikimedia Commons, read for proportions and colours only).

    ~/.venvs/bpy/bin/python scripts/blender/build_cars.py [--out apps/web/public/models] [--only car_sedan]

Models (all in metres, nose toward -Y, ground at z = 0, then scaled like the other cars):
- `car`       five-door compact hatchback (Volkswagen Golf VII): 4.26 x 1.80 x 1.45 m, wheelbase 2.62 m.
- `car_sedan` four-door saloon (Toyota Corolla E210): 4.63 x 1.78 x 1.43 m, wheelbase 2.70 m, fastback roof, short boot.
- `car_suv`   compact SUV (Toyota RAV4 XA50): 4.60 x 1.86 x 1.69 m, wheelbase 2.69 m, high bonnet, black arch cladding, roof rails.
- `car_city`  three-door city car (Fiat 500, 2007): 3.55 x 1.63 x 1.49 m, wheelbase 2.30 m, round nose, tall cabin.

The body is a loft through about sixty sections computed from the car's profile functions (roof line, belt line, plan
width, sill and the wheel arches cut round each wheel), so the silhouette follows the photo. Colours are a contract with
the runtime car shader (`apps/web/src/xr/shapes/polished-materials.ts`, `CAR_SHADER`):
  magenta `#ff00ff` body paint (the instance gives the real colour: white, black, silver, red, blue...),
  dark blue-black glass, near-black rubber and plastic, light grey alloy and chrome,
  pure yellow `#ffff00` headlamps and pure red `#ff0000` tail lamps (both glow).
"""

from __future__ import annotations

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_models as bm  # noqa: E402
from build_models import Builder, bpy, add_faces  # noqa: E402
from build_ocean import lin  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

PI = math.pi
CORNER = 11  # index in `Car.profile` of the point where the glass (or the roof) turns down into the side
CAR_SCALE = 0.45  # the same as `build_models.CAR_SCALE`: the app fits the model to the car footprint anyway
BUDGET = {"car": 45000, "car_sedan": 45000, "car_suv": 45000, "car_city": 45000}  # never decimated: the asset test caps a model

PAINT = lin("#ff00ff")
GLASS = lin("#0e141c")
TRIM = lin("#1b1c1f")
TYRE = lin("#111111")
ALLOY = lin("#c9cdd3")
CHROME = lin("#dfe3e8")
HEAD = lin("#ffff00")
TAIL = lin("#ff0000")
AMBER = lin("#ff8a1a")
PLATE = lin("#eee6cf")
INK = lin("#26282c")
DISC = lin("#3a3b3e")


_SLOPES: dict = {}


def _slopes(points) -> list:
    """Tangents of a monotone cubic (Fritsch-Carlson) through the key points: no overshoot, no flat spot at a key point."""
    key = id(points)
    hit = _SLOPES.get(key)
    if hit is not None and hit[0] is points:
        return hit[1]
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    d = [(ys[i + 1] - ys[i]) / max(1e-9, xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]] if n > 1 else [0.0]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        h = a * a + b * b
        if h > 9:
            t = 3 / math.sqrt(h)
            m[i], m[i + 1] = t * a * d[i], t * b * d[i]
    _SLOPES[key] = (points, m)
    return m


def interp(points, y: float) -> float:
    """Smooth interpolation of a list of (y, value) key points, sorted by y: a monotone cubic spline, so the roof, bonnet
    and belt lines flow through their key points (the cosine ease used before stopped flat at every key point, and the
    reflections showed ripples there)."""
    if y <= points[0][0]:
        return points[0][1]
    if y >= points[-1][0]:
        return points[-1][1]
    m = _slopes(points)
    for i, ((y0, v0), (y1, v1)) in enumerate(zip(points, points[1:])):
        if y <= y1:
            h = max(1e-9, y1 - y0)
            t = (y - y0) / h
            t2, t3 = t * t, t * t * t
            return (2 * t3 - 3 * t2 + 1) * v0 + (t3 - 2 * t2 + t) * h * m[i] + (-2 * t3 + 3 * t2) * v1 + (t3 - t2) * h * m[i + 1]
    return points[-1][1]


def chaikin(points, rounds: int = 1):
    """Corner cutting of an open polyline, ends kept: the section of the body turns smoothly instead of in facets."""
    for _ in range(rounds):
        out = [points[0]]
        for (x0, z0), (x1, z1) in zip(points, points[1:]):
            out.append((0.75 * x0 + 0.25 * x1, 0.75 * z0 + 0.25 * z1))
            out.append((0.25 * x0 + 0.75 * x1, 0.25 * z0 + 0.75 * z1))
        out.append(points[-1])
        points = out
    return points


class Car:
    """Profile functions of a car. Key points are (distance from the nose in metres, height in metres)."""

    def __init__(self, s: dict):
        self.s = s
        self.L, self.W = s["L"], s["W"]
        self.y0 = -self.L / 2
        self.wheels_y = [self.y0 + s["fo"], self.y0 + s["fo"] + s["wb"]]

    def u(self, y: float) -> float:
        return y - self.y0

    def top(self, y: float) -> float:
        return interp(self.s["top"], self.u(y))

    def belt(self, y: float) -> float:
        return min(interp(self.s["belt"], self.u(y)), self.top(y) - 0.03)

    def hw(self, y: float) -> float:
        t = min(1.0, abs((self.u(y) - self.L / 2) / (self.L / 2)))
        p = self.s.get("plan", 5.0)
        front = self.u(y) < self.L / 2
        p = self.s.get("plan_front", p) if front else self.s.get("plan_rear", p)
        # The ends keep a share `end` of the width: the nose and the tail are flat faces with rounded corners (a bumper
        # face), not a point where both sides meet like the nose of an aircraft.
        f = self.s.get("end_front", 0.8) if front else self.s.get("end_rear", 0.84)
        k = (1 - f ** p) ** (1 / p)
        return self.W / 2 * max(0.0, 1 - (t * k) ** p) ** (1 / p)

    def bottom(self, y: float) -> float:
        u = self.u(y)
        z = interp(self.s["bottom"], u)
        r, ra = self.s["r"], self.s["arch"]
        for wy in self.wheels_y:
            d = abs(y - wy)
            if d < ra:
                z = max(z, r + math.sqrt(ra * ra - d * d))
        return min(z, self.belt(y) - 0.05)

    def ring(self, y: float):
        right = self.profile(y)
        left = [(-x, z) for x, z in reversed(right[1:-1])]
        return [(x, y, z) for x, z in right + left]

    def profile(self, y: float):
        """Right half of the section at `y`, from the bottom centre to the roof centre, as (x, z) points: the control
        polygon (`control`) with its corners cut, so the sides, the shoulder and the roof edge are smooth."""
        return chaikin(self.control(y), 1)

    def control(self, y: float):
        """Control polygon of the section at `y` (13 points, `CORNER` is the roof or glass edge)."""
        hw = max(self.hw(y), 0.02)
        z0, zb, zt = self.bottom(y), self.belt(y), self.top(y)
        tumble = self.s.get("tumble", 0.16)
        glass_h = zt - zb
        rw = max(0.02, hw - tumble * min(1.0, glass_h / 0.3) - 0.04)  # glass top half-width (tumblehome)
        mid = (z0 + zb) / 2
        bulge = self.s.get("bulge", 1.012)
        right = [
            (0.0, z0),
            (hw * 0.82, z0),
            (hw * 0.95, z0 + 0.035),
            (hw * 0.995, z0 + min(0.12, (zb - z0) * 0.3)),
            (hw * bulge, mid - 0.02),
            (hw * 0.985, mid + (zb - mid) * 0.45),
            (hw * 1.004, zb - min(0.11, (zb - z0) * 0.22)),  # shoulder crease (the character line of the door)
            (hw * 0.972, zb - min(0.045, (zb - z0) * 0.1)),
            (hw * 0.958, zb),
            (hw * 0.955, zb + 0.012),
            (rw + 0.55 * (hw * 0.955 - rw), zb + 0.45 * glass_h),
            (rw + 0.08 * (hw - rw), zt - 0.12 * glass_h),
            (rw * 0.93, zt - 0.03),
            (rw * 0.55, zt - 0.006),
            (0.0, zt),
        ]
        return right

    def stations(self, n: int = 100):
        # Denser at the nose and the tail, where the shape turns fastest.
        ys = []
        for i in range(n):
            t = i / (n - 1)
            ys.append(self.y0 + self.L * (0.5 - 0.5 * math.cos(PI * t)))
        return ys

    def nose_y(self, x: float) -> float:
        """Distance along y of the body surface at half-width x, at the front (first station that is wide enough)."""
        for y in self.stations(200):
            if self.hw(y) >= abs(x):
                return y
        return self.y0

    def tail_y(self, x: float) -> float:
        for y in reversed(self.stations(200)):
            if self.hw(y) >= abs(x):
                return y
        return -self.y0

    # --- Points on the body surface (metres, before CAR_SCALE), used to lay glass, lamps and shut lines flush on it ---

    def side_x(self, y: float, z: float) -> float:
        """Half-width of the body at height z of the section at y (0 above the roof)."""
        pts = self.profile(y)
        if z <= pts[0][1]:
            return pts[1][0]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            if z1 > z0 and z0 <= z <= z1:
                return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
        return 0.0

    def top_z(self, y: float, x: float) -> float:
        """Height of the upper surface (roof, glass, bonnet, boot) at lateral offset x of the section at y."""
        pts = self.profile(y)
        k = max(range(len(pts)), key=lambda i: pts[i][0])
        up = pts[k:]
        x = abs(x)
        if x >= up[0][0]:
            return up[0][1]
        for (x0, z0), (x1, z1) in zip(up, up[1:]):
            if x0 > x1 and x1 <= x <= x0:
                return z0 + (z1 - z0) * (x0 - x) / (x0 - x1)
        return up[-1][1]

    def corner_x(self, y: float) -> float:
        """Half-width where the roof or the glass turns down into the side (the edge of the windscreen)."""
        return self.control(y)[CORNER][0]

    def end_y(self, x: float, z: float, rear: bool = False) -> float:
        """Distance along y of the nose (or tail) surface at (x, z): the first section from the end that contains the
        point. The sill line (not the wheel-arch cut-out) bounds a section from below, so the search never walks past the
        nose into the arch."""
        xmax = self.side_x(self.y0 + self.L * (0.62 if rear else 0.38), z) * 0.985
        x = min(abs(x), xmax)
        sign = -1 if rear else 1
        start = -self.y0 if rear else self.y0

        def inside(y: float) -> bool:
            return self.side_x(y, z) >= x and interp(self.s["bottom"], self.u(y)) <= z <= self.top(y)

        step = 0.01
        prev = start
        y = start
        while abs(y - start) < self.L * 0.45:
            if inside(y):
                break
            prev, y = y, y + sign * step
        lo, hi = prev, y  # outside at lo (or the end itself), inside at hi
        for _ in range(12):
            m = (lo + hi) / 2
            lo, hi = (lo, m) if inside(m) else (m, hi)
        return hi

    def P_side(self, y: float, z: float, side: int = 1) -> Vector:
        return Vector((side * self.side_x(y, z), y, z))

    def P_top(self, y: float, x: float) -> Vector:
        return Vector((x, y, self.top_z(y, x)))

    def P_end(self, x: float, z: float, rear: bool = False) -> Vector:
        return Vector((x, self.end_y(x, z, rear), z))

    def a_line(self, z: float) -> float:
        """y of the windscreen's side edge at height z (from the base of the windscreen to the roof)."""
        y0, y1 = self.y0 + self.s["ws"][0], self.y0 + self.s["ws"][1]
        z0, z1 = self.belt(y0), self.top(y1)
        return y0 + (y1 - y0) * min(1.0, max(0.0, (z - z0) / max(0.05, z1 - z0)))

    def c_line(self, z: float) -> float:
        """y of the rear window's side edge at height z."""
        y0, y1 = self.y0 + self.s["rear"][0], self.y0 + self.s["rear"][1]
        z0, z1 = self.belt(y1), self.top(y0)
        return y1 - (y1 - y0) * min(1.0, max(0.0, (z - z0) / max(0.05, z1 - z0)))


def body_faces(car: Car, classify):
    """The lofted body as (coords, colour) faces, closed at both ends."""
    rings = [car.ring(y) for y in car.stations()]
    n = len(rings[0])
    faces = []
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            quad = [r0[i], r0[j], r1[j], r1[i]]
            faces.append(quad)
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        # Flat end face in concentric rings (an even mesh shades evenly; a fan of long slivers does not).
        c = (0.0, ring[0][1], sum(p[2] for p in ring) / n)
        steps = 5
        loops = [[(c[0] + (p[0] - c[0]) * (1 - m / steps), p[1], c[2] + (p[2] - c[2]) * (1 - m / steps)) for p in ring] for m in range(steps)]
        for outer, inner in zip(loops, loops[1:]):
            for i in range(n):
                j = (i + 1) % n
                quad = [outer[i], outer[j], inner[j], inner[i]]
                faces.append(list(reversed(quad)) if flip else quad)
        last = loops[-1]
        for i in range(n):
            j = (i + 1) % n
            faces.append([last[j], last[i], c] if flip else [last[i], last[j], c])
    out = []
    for f in faces:
        c = Vector([sum(p[k] for p in f) / len(f) for k in range(3)])
        a, b2, c2 = Vector(f[0]), Vector(f[1]), Vector(f[2])
        nrm = (b2 - a).cross(c2 - a)
        nrm = nrm.normalized() if nrm.length > 1e-9 else Vector((0, 0, 1))
        if nrm.dot(Vector((c.x, 0, c.z - 0.6))) < 0:  # outward (the loft winding is not guaranteed)
            nrm = -nrm
        out.append((f, classify(c, nrm)))
    return out


def body_classify(car: Car):
    """The body is paint everywhere; glass, lamps and grilles are laid over it (`patch`). Black sills and arch edges."""
    cladding = car.s.get("cladding", 0.0)

    def classify(c, n):
        y = c.y
        z0 = interp(car.s["bottom"], car.u(y))  # the sill line, not the arch cut-out above a wheel
        if c.z < z0 + 0.1 + cladding and abs(n.x) > 0.35:
            return TRIM  # sill (and the plastic cladding of an SUV)
        if c.z < z0 + 0.03:
            return TRIM
        return PAINT

    return classify


def patch(b: Builder, f, nu: int, nv: int, color, out, lift: float = 0.004, depth: float = 0.012) -> None:
    """A thin closed slab laid on the body: `f(u, v)` (u, v in 0..1) gives a point on the body surface; the slab stands
    `lift` above it and sinks `depth` below it, so its outline is a clean, crisp edge (glass, seal, lamp, shut line).
    `color` is a colour or a function of the cell centre (u, v). `out` is the outward direction (orients the normals)."""
    out = Vector(out).normalized()
    eps = 1e-3

    def at(u, v):
        p = f(u, v)
        du = f(min(1.0, u + eps), v) - f(max(0.0, u - eps), v)
        dv = f(u, min(1.0, v + eps)) - f(u, max(0.0, v - eps))
        n = du.cross(dv)
        n = n.normalized() if n.length > 1e-12 else out.copy()
        if n.dot(out) < 0:
            n = -n
        return p + n * lift, p - n * depth

    grid = [[at(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            col = color((i + 0.5) / nu, (j + 0.5) / nv) if callable(color) else color
            t = [grid[j][i][0], grid[j][i + 1][0], grid[j + 1][i + 1][0], grid[j + 1][i][0]]
            d = [grid[j][i][1], grid[j][i + 1][1], grid[j + 1][i + 1][1], grid[j + 1][i][1]]
            faces.append((t, col))
            faces.append((list(reversed(d)), TRIM))
    rim = [grid[0][i] for i in range(nu + 1)] + [grid[j][nu] for j in range(1, nv + 1)]
    rim += [grid[nv][i] for i in range(nu - 1, -1, -1)] + [grid[j][0] for j in range(nv - 1, 0, -1)]
    edge = color(0.0, 0.0) if callable(color) else color
    for a, c in zip(rim, rim[1:] + rim[:1]):
        faces.append(([a[1], c[1], c[0], a[0]], TRIM if edge in (GLASS,) else edge))
    add_faces(b, faces)


def line(b: Builder, g, n: int = 12, width: float = 0.008, color=INK, out=(1, 0, 0), lift: float = 0.003) -> None:
    """A shut line (panel gap) on the body: `g(a, t)` is the surface point at offset `a` (metres) across the line, `t` 0..1
    along it. Sampled finely (at least 24 points), so it follows the curved panel without kinks."""
    patch(b, lambda u, v: g((u - 0.5) * width, v), 1, max(n * 2, 24), color, out, lift=lift, depth=0.006)


def windows(b: Builder, car: Car) -> None:
    """Side glass between the A pillar, the pillars of `pillars` and the C (or D) pillar, each in a black rubber seal;
    black pillars are covered in black; the windscreen and the rear window, inset from the body edges."""
    s = car.s
    edges = [("A", None)]
    for pc, pw, col in sorted(s.get("pillars", [])):
        edges.append(("p", (car.y0 + pc - pw / 2, car.y0 + pc + pw / 2, col)))
    edges.append(("C", None))
    rake = s.get("b_rake", 0.08)  # the B pillar leans back a little toward the roof
    for side in (-1, 1):
        def opening(front, rear, inset, vinset=None):
            vi = inset if vinset is None else vinset  # the inset of the top and bottom edges

            def f(u, v):
                y = (front(0.0) + rear(0.0)) / 2
                for _ in range(2):
                    lo, hi = car.belt(y) + 0.016 + vi, car.top(y) - 0.055 - vi
                    z = lo + (hi - lo) * v
                    ya, yb = front(z) + inset, rear(z) - inset
                    y = ya + (yb - ya) * u
                return car.P_side(y, z, side)
            return f

        for k in range(len(edges) - 1):
            e0, e1 = edges[k], edges[k + 1]
            zb0 = car.belt(car.y0 + s["ws"][0])
            front = (lambda z: car.a_line(z) + 0.055) if e0[0] == "A" else (lambda z, e=e0: e[1][1] + rake * (z - zb0))
            rear = (lambda z: car.c_line(z) - 0.06) if e1[0] == "C" else (lambda z, e=e1: e[1][0] + rake * (z - zb0))
            if rear(1.0) - front(1.0) < 0.12:
                continue
            patch(b, opening(front, rear, -0.014), 14, 5, TRIM, (side, 0, 0.2), lift=0.004)  # rubber seal
            patch(b, opening(front, rear, 0.004), 14, 5, GLASS, (side, 0, 0.2), lift=0.008)
        for kind, e in edges:
            if kind == "p" and e[2] is TRIM:  # black B pillar
                p0 = lambda z, e=e: e[0] + rake * (z - car.belt(e[0]))
                p1 = lambda z, e=e: e[1] + rake * (z - car.belt(e[0]))
                patch(b, opening(p0, p1, -0.02, -0.014), 2, 5, TRIM, (side, 0, 0.2), lift=0.0045)  # no higher than the seal

    def screen(y0, y1, inset, rear=False):
        def f(u, v):
            y = y0 + inset + (y1 - y0 - 2 * inset) * v
            xw = car.corner_x(y) * 0.97 - inset
            return car.P_top(y, -xw + 2 * xw * u)
        return f

    ws0, ws1 = car.y0 + s["ws"][0], car.y0 + s["ws"][1]
    rg0, rg1 = car.y0 + s["rear"][0], car.y0 + s["rear"][1]
    for (y0, y1), out in (((ws0 + 0.02, ws1 - 0.01), (0, -0.6, 1)), ((rg0 + 0.01, rg1 - 0.02), (0, 0.6, 1))):
        patch(b, screen(y0, y1, -0.0), 14, 6, TRIM, out, lift=0.004)
        patch(b, screen(y0, y1, 0.03), 14, 6, GLASS, out, lift=0.008)


def lamp(b: Builder, car: Car, cx: float, cz: float, rx: float, rz: float, color_fn, rear: bool = False, power: float = 4.0,
         sweep: float = 0.0, nu: int = 22, nv: int = 4, lift: float = 0.007, frame: float = 0.012) -> None:
    """A lamp cluster flush on the nose (or tail), mirrored on both sides: a superellipse outline centred (cx, cz),
    radii (rx, rz), its outer side raised by `sweep` (swept lamps); a black frame round it, then the lens whose cells
    are painted by `color_fn(lx, lz)` (lx: -1 inboard .. 1 outboard, lz: -1 bottom .. 1 top)."""
    for side in (-1, 1):
        def shape(grow):
            def f(u, v):
                a = 2 * PI * u
                c, sn = math.cos(a), math.sin(a)
                lx = math.copysign(abs(c) ** (2 / power), c) * v
                lz = math.copysign(abs(sn) ** (2 / power), sn) * v
                x = side * (cx + (rx + grow) * lx)
                z = cz + (rz + grow) * lz + sweep * (lx * 0.5 + 0.5)
                return car.P_end(x, z, rear)
            return f

        def col(u, v):
            a = 2 * PI * u
            c, sn = math.cos(a), math.sin(a)
            return color_fn(math.copysign(abs(c) ** (2 / power), c) * v, math.copysign(abs(sn) ** (2 / power), sn) * v)

        out = (side * 0.3, 1 if rear else -1, 0.1)
        patch(b, shape(frame), nu, 2, TRIM, out, lift=lift * 0.6)
        patch(b, shape(0.0), nu, nv, col, out, lift=lift)


def grille(b: Builder, car: Car, cz: float, rx: float, rz: float, power: float = 6.0, slats: int = 4, bar=TRIM, gap=None,
           sweep: float = 0.0, rear: bool = False, lift: float = 0.006) -> None:
    """A grille or intake across the nose (one piece, centred): horizontal slats of `bar` over a darker `gap`."""
    gap = gap or lin("#0a0a0b")

    def f(u, v):
        a = 2 * PI * u
        c, sn = math.cos(a), math.sin(a)
        lx = math.copysign(abs(c) ** (2 / power), c) * v
        lz = math.copysign(abs(sn) ** (2 / power), sn) * v
        return car.P_end(rx * lx, cz + rz * lz - sweep * abs(lx), rear)

    def col(u, v):
        if v > 0.82:
            return bar
        sn = math.sin(2 * PI * u)
        lz = math.copysign(abs(sn) ** (2 / power), sn) * v
        return bar if int((lz + 1) * slats) % 2 == 0 else gap

    patch(b, f, 28, 5, col, (0, 1 if rear else -1, 0), lift=lift)


def front_shutlines(b: Builder, car: Car, cowl: float, front: float, k: float = 0.8) -> None:
    """Bonnet: across in front of the windscreen, along both wings, across above the grille."""
    yc, yf = car.y0 + cowl, car.y0 + front
    xs = lambda y: car.hw(y) * k
    line(b, lambda a, t: car.P_top(yc + a, -xs(yc) + 2 * xs(yc) * t), 16, out=(0, 0, 1))
    line(b, lambda a, t: car.P_top(yf + a, -xs(yf) + 2 * xs(yf) * t), 16, out=(0, -0.5, 1))
    for side in (-1, 1):
        line(b, lambda a, t, s_=side: car.P_top(yc + (yf - yc) * t, s_ * xs(yc + (yf - yc) * t) + a), 14, out=(0, 0, 1))


def boot_shutlines(b: Builder, car: Car, start: float, cut_z: float, k: float = 0.78) -> None:
    """Saloon boot lid: across behind the rear window, along both wings, down the tail and across above the bumper."""
    y0, y1 = car.y0 + start, car.y0 + car.L - 0.06
    xs = lambda y: car.hw(y) * k
    line(b, lambda a, t: car.P_top(y0 + a, -xs(y0) + 2 * xs(y0) * t), 16, out=(0, 0, 1))
    xr = xs(y1) * 0.95
    ztop = car.top_z(y1, xr) - 0.02
    for side in (-1, 1):
        line(b, lambda a, t, s_=side: car.P_top(y0 + (y1 - y0) * t, s_ * xs(y0 + (y1 - y0) * t) + a), 12, out=(0, 0, 1))
        line(b, lambda a, t, s_=side: car.P_end(s_ * (xr + a), cut_z + (ztop - cut_z) * t, True), 8, out=(0, 1, 0))
    line(b, lambda a, t: car.P_end(-xr + 2 * xr * t, cut_z + a, True), 16, out=(0, 1, 0))


def tailgate_shutlines(b: Builder, car: Car, roof: float, cut_z: float, k: float = 0.8) -> None:
    """Hatch or SUV tailgate: across the roof, down both sides of the tail, across above the bumper."""
    yt = car.y0 + roof
    xs = car.hw(yt) * k
    line(b, lambda a, t: car.P_top(yt + a, -xs + 2 * xs * t), 16, out=(0, 0, 1))
    zt = car.top_z(yt, xs) - 0.03
    xr = car.hw(car.y0 + car.L - 0.15) * k
    for side in (-1, 1):
        line(b, lambda a, t, s_=side: car.P_end(s_ * (xr + a), cut_z + (zt - cut_z) * t, True), 14, out=(0, 1, 0))
    line(b, lambda a, t: car.P_end(-xr + 2 * xr * t, cut_z + a, True), 16, out=(0, 1, 0))


def door_shutlines(b: Builder, car: Car, cuts, handles, chrome: bool = False, fuel=None) -> None:
    """Door gaps from the sill to the window seal, door handles, and a fuel flap on the right rear wing."""
    for side in (-1, 1):
        for yc in cuts:
            y = car.y0 + yc
            z0, zb = car.bottom(y) + 0.06, car.belt(y) + 0.01
            line(b, lambda a, t, y=y, z0=z0, zb=zb, s_=side: car.P_side(y + a, z0 + (zb - z0) * t, s_), 10, out=(side, 0, 0))
        for yc in handles:
            y = car.y0 + yc
            zb = car.belt(y) - 0.085
            patch(b, lambda u, v, y=y, zb=zb, s_=side: car.P_side(y - 0.075 + 0.15 * u, zb - 0.014 + 0.028 * v, s_), 3, 1,
                  CHROME if chrome else PAINT, (side, 0, 0), lift=0.012)
            patch(b, lambda u, v, y=y, zb=zb, s_=side: car.P_side(y - 0.06 + 0.12 * u, zb - 0.028 + 0.012 * v, s_), 2, 1,
                  INK, (side, 0, 0), lift=0.003)  # dark recess under the handle
    if fuel:
        y, z = car.y0 + fuel[0], fuel[1]
        for a0, a1, b0, b1 in ((0, 1, 0, 0), (0, 1, 1, 1), (0, 0, 0, 1), (1, 1, 0, 1)):
            line(b, lambda a, t, a0=a0, a1=a1, b0=b0, b1=b1: car.P_side(y + 0.16 * (a0 + (a1 - a0) * t) + (a if b0 == b1 else 0),
                 z + 0.16 * (b0 + (b1 - b0) * t) + (0 if b0 == b1 else a), 1), 3, width=0.006, out=(1, 0, 0))


def wheel(b: Builder, x: float, y: float, r: float, width: float, style: str) -> None:
    """Tyre with a rounded sidewall, a brake disc and caliper behind the rim, an alloy rim of `style` spokes, centre cap."""
    side = 1 if x > 0 else -1
    z = r
    hw = width / 2
    b.cylinder((x - hw * 0.8, y, z), (x + hw * 0.8, y, z), r, r, TYRE, seg=20)  # tread
    for s_ in (-1, 1):  # rounded shoulders and sidewalls
        b.cylinder((x + s_ * hw * 0.8, y, z), (x + s_ * hw, y, z), r * 0.985, r * 0.9, TYRE, seg=20)
    b.cylinder((x + side * hw, y, z), (x + side * (hw + 0.004), y, z), r * 0.9, r * 0.74, TYRE, seg=20)  # bead
    b.cylinder((x - side * hw * 0.2, y, z), (x + side * hw * 0.6, y, z), r * 0.5, r * 0.5, DISC, seg=14)  # brake disc
    b.box((x + side * hw * 0.55, y + r * 0.2, z + r * 0.28), (0.05, 0.1, 0.08), lin("#8a1c1c") if style == "sport" else DISC)  # caliper
    face = x + side * (hw + 0.006)
    b.cylinder((face - side * 0.03, y, z), (face, y, z), r * 0.74, r * 0.72, ALLOY, seg=20)  # rim lip
    b.cylinder((face - side * 0.031, y, z), (face - side * 0.029, y, z), r * 0.7, r * 0.7, TRIM, seg=18)  # dark rim well between spokes
    n = 10 if style in ("sport", "ten") else 5
    for k in range(n):
        a = k * 2 * PI / n
        w = r * (0.05 if n == 10 else 0.11)
        p0 = (face + side * 0.006, y + r * 0.14 * math.cos(a), z + r * 0.14 * math.sin(a))
        p1 = (face - side * 0.004, y + r * 0.7 * math.cos(a), z + r * 0.7 * math.sin(a))
        b.cylinder(p0, p1, w, w * 0.8, ALLOY, seg=4)
    b.cylinder((face, y, z), (face + side * 0.012, y, z), r * 0.16, r * 0.14, ALLOY, seg=12)  # hub
    b.cylinder((face + side * 0.012, y, z), (face + side * 0.016, y, z), r * 0.08, r * 0.08, CHROME, seg=10)  # centre cap


def arch_liners(b: Builder, car: Car) -> None:
    """Black wheel-arch liners: the dark recess seen above each tyre."""
    r, ra = car.s["r"], car.s["arch"]
    for wy in car.wheels_y:
        hw = car.hw(wy)
        for side in (-1, 1):
            b.cylinder((side * (hw - 0.32), wy, r), (side * (hw - 0.03), wy, r), ra - 0.005, ra - 0.005, TRIM, seg=20)


def arch_trims(b: Builder, car: Car, width: float = 0.03) -> None:
    """The edge round each wheel arch, laid on the wing as a clean arc: a thin dark lip (`width` 3 cm), or the wide black
    plastic cladding of an SUV."""
    r, ra = car.s["r"], car.s["arch"]
    for wy in car.wheels_y:
        for side in (-1, 1):
            def f(u, v, wy=wy, side=side):
                a = -0.2 + (PI + 0.4) * u
                rr = ra - 0.005 + width * v
                y = wy - rr * math.cos(a)
                z = max(car.bottom(y) + 0.01, r + rr * math.sin(a))
                return car.P_side(y, z, side)
            patch(b, f, 26, 2, TRIM, (side, 0, 0), lift=0.006)


def bumper(b: Builder, car: Car, top: float, rear: bool = False, lip: float = 0.06, fog=None, reflectors: bool = False) -> None:
    """A bumper that reads as its own part: the shut line where it meets the wing and the bonnet (across the face at
    height `top`, round the corner and along the wing to the wheel arch), a black lip along its bottom, and fog lamps
    (`fog` = (x, z, radius)) or red reflectors at the rear corners."""
    zb = car.bottom(car.y0 if not rear else -car.y0) + 0.015
    end = -car.y0 if rear else car.y0
    xr = car.side_x(end + (-0.02 if rear else 0.02), top) * 0.97
    out = (0, 1 if rear else -1, 0)
    line(b, lambda a, t: car.P_end(-xr + 2 * xr * t, top + a, rear), 24, out=out)
    arch = car.wheels_y[1 if rear else 0] + (1 if rear else -1) * (car.s["arch"] + 0.04)
    for side in (-1, 1):
        y0 = car.end_y(side * xr, top, rear)
        line(b, lambda a, t, s_=side, y0=y0: car.P_side(y0 + (arch - y0) * t, top + a, s_), 10, out=(side, 0, 0))
    # black lip (splitter or diffuser) along the bottom, wrapping a little round the corners
    xl = car.side_x(end + (-0.03 if rear else 0.03), zb + lip / 2) * 0.96
    patch(b, lambda u, v: car.P_end(-xl + 2 * xl * u, zb + lip * v, rear), 20, 2, TRIM, out, lift=0.007)
    if fog:
        fx, fz, fr = fog
        lamp(b, car, fx, fz, fr, fr, lambda lx, lz: HEAD if math.hypot(lx, lz) < 0.62 else CHROME, power=2.0, frame=0.02, nu=16, nv=3)
    if reflectors:
        for side in (-1, 1):
            patch(b, lambda u, v, s_=side: car.P_end(s_ * (xr * 0.8 + xr * 0.16 * u), zb + lip + 0.04 + 0.03 * v, True), 3, 1, TAIL, (0, 1, 0), lift=0.008)


def plate(b: Builder, car: Car, z: float, rear: bool, eu: bool = True) -> None:
    """Number plate flush on the bumper: white plate, blue EU band, dark characters."""
    facing = 1 if rear else -1
    w = 0.52 if eu else 0.31
    y = car.end_y(0.0, z, rear) + facing * 0.012
    b.box((0, y, z), (w, 0.012, 0.11 if eu else 0.155), PLATE)
    if eu:
        b.box((facing * (w / 2 - 0.025), y + facing * 0.007, z), (0.04, 0.004, 0.1), lin("#1f4fa8"))  # the band on the left as seen
    for k in range(6):
        b.box((-w * 0.32 + k * w * 0.12, y + facing * 0.008, z), (w * 0.07, 0.004, 0.06), INK)


def mirrors(b: Builder, car: Car, y: float) -> None:
    zb = car.belt(y)
    hw = car.side_x(y, zb + 0.02)
    for side in (-1, 1):
        b.box((side * (hw + 0.01), y + 0.03, zb + 0.05), (0.06, 0.12, 0.05), TRIM)  # sail on the door
        b.sphere((side * (hw + 0.1), y + 0.05, zb + 0.1), (0.11, 0.06, 0.07), PAINT, seg=12, rings=7)  # housing
        b.box((side * (hw + 0.1), y + 0.105, zb + 0.1), (0.17, 0.008, 0.09), GLASS)  # mirror glass
        b.box((side * (hw + 0.1), y - 0.005, zb + 0.065), (0.12, 0.012, 0.012), AMBER)  # repeater


def finish(b: Builder, name: str) -> bpy.types.Object:
    bmesh.ops.scale(b.bm, vec=(CAR_SCALE, CAR_SCALE, CAR_SCALE), verts=b.bm.verts)
    return b.finish(name, BUDGET[name], 0.3)


def common(b: Builder, car: Car, wheel_style: str, inset: float = 0.13) -> None:
    add_faces(b, body_faces(car, body_classify(car)))
    arch_liners(b, car)
    arch_trims(b, car, car.s.get("arch_trim", 0.03))
    windows(b, car)
    for wy in car.wheels_y:
        for side in (-1, 1):
            wheel(b, side * (car.hw(wy) - inset), wy, car.s["r"], car.s.get("tyre", 0.21), wheel_style)


def led_head(lx: float, lz: float):
    """A modern headlamp: a light bar (DRL) along the top, two projector lenses, chrome reflector round them."""
    if lz > 0.45:
        return HEAD
    if lz > -0.6 and (abs(lx + 0.45) < 0.28 or abs(lx - 0.2) < 0.28):
        return HEAD
    return CHROME


def led_tail(lx: float, lz: float):
    """A tail lamp: red lens, a light bar across, a white reversing lamp inboard and a darker band."""
    if lx < -0.55 and lz < 0.2:
        return lin("#f2f2f2")
    if -0.2 < lz < 0.05:
        return TRIM
    return TAIL


def hatchback() -> bpy.types.Object:
    """Volkswagen Golf VII: short bonnet rising into a raked windscreen, long flat roof, near-vertical hatch with a roof
    spoiler, thick C pillar, black B pillar, a crease along the doors, slim headlamps joined by the black grille."""
    car = Car(dict(
        L=4.26, W=1.80, fo=0.86, wb=2.62, r=0.32, arch=0.38, tumble=0.17, tyre=0.22,
        top=[(0.0, 0.55), (0.06, 0.76), (0.2, 0.86), (0.75, 0.96), (1.17, 1.03), (1.95, 1.44), (2.4, 1.46), (3.3, 1.45), (3.85, 1.40), (4.0, 1.18), (4.18, 1.0), (4.26, 0.62)],
        belt=[(0.0, 0.55), (0.2, 0.84), (1.17, 1.0), (3.8, 1.06), (4.26, 0.9)],
        bottom=[(0.0, 0.28), (0.35, 0.18), (3.9, 0.18), (4.26, 0.3)],
        ws=(1.17, 1.97), rear=(3.86, 4.08), pillars=[(2.72, 0.09, TRIM)], plan_front=4.5, plan_rear=6.0,
    ))
    b = Builder()
    common(b, car, "five")
    lamp(b, car, 0.6, 0.76, 0.2, 0.05, led_head, sweep=0.03)
    lamp(b, car, 0.66, 0.97, 0.15, 0.055, led_tail, rear=True, power=3.0, sweep=-0.02)
    grille(b, car, 0.76, 0.4, 0.04, slats=2, bar=CHROME, gap=TRIM)  # thin chrome bar between the lamps
    grille(b, car, 0.45, 0.5, 0.08, power=5.0, slats=3)  # lower intake in the bumper
    bumper(b, car, 0.64, fog=(0.62, 0.42, 0.05))
    bumper(b, car, 0.5, rear=True, reflectors=True)
    b.cylinder((0, car.end_y(0, 0.76) - 0.005, 0.76), (0, car.end_y(0, 0.76) - 0.02, 0.76), 0.055, 0.055, CHROME, seg=14)  # badge
    plate(b, car, 0.53, False)
    plate(b, car, 0.84, True)
    mirrors(b, car, car.y0 + 1.25)
    front_shutlines(b, car, cowl=1.12, front=0.16)
    tailgate_shutlines(b, car, roof=3.82, cut_z=0.68)
    door_shutlines(b, car, cuts=[1.28, 2.46, 3.4], handles=[2.1, 3.15], fuel=(3.55, 0.82))
    for side in (-1, 1):  # crease along the doors (tornado line)
        line(b, lambda a, t, s_=side: car.P_side(car.y0 + 0.9 + 3.1 * t, car.belt(car.y0 + 0.9 + 3.1 * t) - 0.12 + a, s_),
             20, width=0.012, color=PAINT, out=(side, 0, 0), lift=0.006)
    b.box((0, car.y0 + 3.86, 1.43), (1.2, 0.22, 0.04), PAINT, bevel=0.012)  # roof spoiler

    b.cylinder((0.45, car.y0 + 4.2, 0.27), (0.45, car.y0 + 4.27, 0.27), 0.04, 0.04, CHROME, seg=10)  # exhaust
    b.box((0, car.y0 + 1.2, 1.02), (1.0, 0.04, 0.015), TRIM)  # wipers
    b.box((0, car.y0 + 3.2, 1.47), (0.06, 0.16, 0.06), TRIM, bevel=0.02)  # shark-fin antenna
    return finish(b, "car")


def sedan() -> bpy.types.Object:
    """Toyota Corolla E210 saloon: long low bonnet, very raked windscreen, a fastback roof falling into a short high boot
    with a lip, six-light glasshouse (small quarter window), chrome window line, slim swept lamps, wide trapezoid grille."""
    car = Car(dict(
        L=4.63, W=1.78, fo=0.92, wb=2.70, r=0.31, arch=0.37, tumble=0.2, tyre=0.21,
        top=[(0.0, 0.5), (0.08, 0.72), (0.3, 0.82), (1.1, 0.92), (1.35, 0.98), (2.15, 1.40), (2.9, 1.43), (3.55, 1.30), (3.95, 1.05), (4.4, 1.0), (4.55, 0.95), (4.63, 0.62)],
        belt=[(0.0, 0.5), (0.3, 0.8), (1.35, 0.95), (3.9, 1.02), (4.63, 0.92)],
        bottom=[(0.0, 0.26), (0.4, 0.17), (4.2, 0.18), (4.63, 0.3)],
        ws=(1.35, 2.17), rear=(3.5, 3.97), pillars=[(2.83, 0.08, TRIM), (3.38, 0.06, PAINT)], plan_front=4.0, plan_rear=5.0,
    ))
    b = Builder()
    common(b, car, "ten", 0.12)
    lamp(b, car, 0.6, 0.71, 0.22, 0.042, led_head, sweep=0.04)
    lamp(b, car, 0.6, 0.92, 0.2, 0.045, led_tail, rear=True, power=3.0, sweep=-0.02)
    grille(b, car, 0.47, 0.5, 0.12, power=4.0, slats=4, sweep=0.04)  # wide trapezoid grille
    bumper(b, car, 0.62, fog=(0.64, 0.38, 0.045))
    bumper(b, car, 0.5, rear=True, reflectors=True)
    grille(b, car, 0.69, 0.32, 0.022, slats=1, bar=CHROME, gap=CHROME)  # chrome strip under the bonnet line
    b.cylinder((0, car.end_y(0, 0.66), 0.66), (0, car.end_y(0, 0.66) - 0.015, 0.66), 0.06, 0.06, CHROME, seg=14)
    plate(b, car, 0.46, False)
    plate(b, car, 0.74, True)
    mirrors(b, car, car.y0 + 1.42)
    front_shutlines(b, car, cowl=1.3, front=0.2)
    boot_shutlines(b, car, start=4.0, cut_z=0.8)
    door_shutlines(b, car, cuts=[1.4, 2.62, 3.62], handles=[2.25, 3.35], chrome=True, fuel=(3.85, 0.78))
    for side in (-1, 1):  # chrome window line along the belt
        line(b, lambda a, t, s_=side: car.P_side(car.y0 + 1.5 + 2.35 * t, car.belt(car.y0 + 1.5 + 2.35 * t) + 0.006 + a, s_),
             20, width=0.014, color=CHROME, out=(side, 0, 0), lift=0.005)
    b.box((0, car.y0 + 4.5, 1.0), (1.3, 0.06, 0.02), PAINT)  # boot lip
    b.cylinder((-0.5, car.y0 + 4.56, 0.28), (-0.5, car.y0 + 4.63, 0.28), 0.04, 0.04, CHROME, seg=10)
    b.box((0, car.y0 + 1.38, 0.97), (1.0, 0.04, 0.015), TRIM)
    return finish(b, "car_sedan")


def suv() -> bpy.types.Object:
    """Toyota RAV4 XA50: tall square bonnet, upright windscreen, long roof with rails, square D pillar, black plastic
    cladding round the arches and along the sills, chunky lamps, big hexagon grille, high ground clearance."""
    car = Car(dict(
        L=4.60, W=1.86, fo=0.93, wb=2.69, r=0.36, arch=0.43, tumble=0.12, cladding=0.06, tyre=0.24,
        top=[(0.0, 0.62), (0.08, 0.9), (0.3, 1.02), (1.2, 1.12), (1.35, 1.16), (2.05, 1.66), (3.9, 1.69), (4.35, 1.62), (4.5, 1.3), (4.6, 0.75)],
        belt=[(0.0, 0.62), (0.3, 1.0), (1.35, 1.14), (4.35, 1.2), (4.6, 1.05)],
        bottom=[(0.0, 0.36), (0.4, 0.22), (4.2, 0.22), (4.6, 0.38)],
        ws=(1.35, 2.07), rear=(4.32, 4.52), pillars=[(2.78, 0.1, TRIM), (3.7, 0.12, PAINT)], plan_front=6.0, plan_rear=7.0, bulge=1.008,
        arch_trim=0.085, end_front=0.84, end_rear=0.88,
    ))
    b = Builder()
    common(b, car, "five")
    lamp(b, car, 0.6, 0.88, 0.22, 0.06, led_head, power=3.0, sweep=0.03)
    lamp(b, car, 0.72, 1.12, 0.14, 0.07, led_tail, rear=True, power=3.0)
    grille(b, car, 0.86, 0.36, 0.05, power=6.0, slats=2)  # slim upper grille between the lamps
    grille(b, car, 0.6, 0.5, 0.13, power=3.0, slats=5, sweep=-0.03)  # big trapezoid lower grille
    grille(b, car, 0.38, 0.5, 0.035, slats=1, bar=lin("#8b8f96"), gap=lin("#8b8f96"))  # silver skid plate
    bumper(b, car, 0.76, lip=0.09, fog=(0.7, 0.5, 0.05))
    bumper(b, car, 0.62, rear=True, lip=0.1, reflectors=True)
    b.cylinder((0, car.end_y(0, 0.8) - 0.01, 0.8), (0, car.end_y(0, 0.8) - 0.03, 0.8), 0.065, 0.065, CHROME, seg=14)
    plate(b, car, 0.47, False)
    plate(b, car, 0.95, True)
    mirrors(b, car, car.y0 + 1.45)
    front_shutlines(b, car, cowl=1.3, front=0.22)
    tailgate_shutlines(b, car, roof=4.28, cut_z=0.75)
    door_shutlines(b, car, cuts=[1.45, 2.7, 3.72], handles=[2.35, 3.45], fuel=(3.95, 0.92))
    for side in (-1, 1):  # roof rails
        x = car.corner_x(car.y0 + 3.0) - 0.12
        for y0, y1 in ((2.2, 2.9), (2.9, 3.6), (3.6, 4.2)):
            b.box((side * x, car.y0 + (y0 + y1) / 2, 1.73), (0.04, y1 - y0, 0.035), TRIM)
        for yc in (2.2, 4.2):
            b.box((side * x, car.y0 + yc, 1.71), (0.05, 0.08, 0.05), TRIM)
    b.box((0, car.y0 + 4.52, 1.62), (1.3, 0.16, 0.04), PAINT, bevel=0.012)
    grille(b, car, 0.36, 0.5, 0.03, slats=1, bar=lin("#8b8f96"), gap=lin("#8b8f96"), rear=True)  # rear skid plate
    b.box((0, car.y0 + 1.4, 1.13), (1.1, 0.04, 0.015), TRIM)
    return finish(b, "car_suv")


def city() -> bpy.types.Object:
    """Fiat 500 (2007): a round nose with round lamps, a short dome bonnet, tall upright cabin, two doors, chrome
    handles and moustache badge, a rounded hatch, wheels at the corners."""
    car = Car(dict(
        L=3.55, W=1.63, fo=0.62, wb=2.30, r=0.3, arch=0.35, tumble=0.18, tyre=0.19,
        top=[(0.0, 0.62), (0.1, 0.84), (0.35, 0.94), (0.8, 1.02), (1.0, 1.06), (1.6, 1.47), (2.3, 1.49), (3.05, 1.45), (3.4, 1.2), (3.5, 1.0), (3.55, 0.7)],
        belt=[(0.0, 0.62), (0.35, 0.92), (1.0, 1.02), (3.1, 1.08), (3.55, 0.95)],
        bottom=[(0.0, 0.3), (0.3, 0.17), (3.2, 0.17), (3.55, 0.32)],
        ws=(1.0, 1.62), rear=(3.12, 3.42), pillars=[(2.5, 0.08, PAINT)], plan_front=3.0, plan_rear=4.0,
    ))
    b = Builder()
    common(b, car, "five", 0.12)

    def round_head(lx, lz):
        r = math.hypot(lx, lz)
        return HEAD if r < 0.45 else CHROME

    lamp(b, car, 0.5, 0.78, 0.1, 0.09, round_head, power=2.0, frame=0.016)  # round headlamps in chrome rings
    lamp(b, car, 0.55, 0.56, 0.075, 0.07, lambda lx, lz: HEAD, power=2.0, frame=0.012)  # round lamps in the bumper

    def tall_tail(lx, lz):
        if lz < -0.45:
            return lin("#f2f2f2")
        if abs(lx) < 0.45 and abs(lz) < 0.45:
            return PAINT  # the body-coloured centre of the Fiat 500 tail lamp
        return TAIL

    lamp(b, car, 0.6, 0.98, 0.07, 0.13, tall_tail, rear=True, power=3.0, frame=0.014)
    grille(b, car, 0.79, 0.2, 0.018, slats=1, bar=CHROME, gap=CHROME)  # moustache
    b.cylinder((0, car.end_y(0, 0.79) - 0.005, 0.79), (0, car.end_y(0, 0.79) - 0.02, 0.79), 0.05, 0.05, CHROME, seg=14)
    grille(b, car, 0.42, 0.34, 0.07, power=4.0, slats=3)
    bumper(b, car, 0.64, lip=0.05)
    bumper(b, car, 0.52, rear=True, lip=0.05, reflectors=True)
    plate(b, car, 0.42, False)
    plate(b, car, 0.66, True)
    mirrors(b, car, car.y0 + 1.08)
    front_shutlines(b, car, cowl=0.96, front=0.14, k=0.86)
    tailgate_shutlines(b, car, roof=3.08, cut_z=0.6)
    door_shutlines(b, car, cuts=[1.06, 2.42], handles=[2.2], chrome=True, fuel=(2.75, 0.84))
    grille(b, car, 0.78, 0.5, 0.02, slats=1, bar=CHROME, gap=CHROME, rear=True)  # chrome strip on the hatch
    b.box((0, car.y0 + 1.04, 1.03), (0.9, 0.04, 0.015), TRIM)
    return finish(b, "car_city")


CARS = {"car": hatchback, "car_sedan": sedan, "car_suv": suv, "car_city": city}


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="apps/web/public/models")
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    wanted = [n for n in args.only.split(",") if n] or list(CARS)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ok = True
    for name in wanted:
        obj = CARS[name]()
        obj.name = name
        tris, size = bm.export(obj, args.out)
        flag = "ok" if tris <= BUDGET[name] * 1.05 else "OVER BUDGET"
        ok &= flag == "ok"
        print(f"{name:10s} {tris:5d} triangles  {size / 1024:6.1f} KB  {flag}")
        bpy.data.objects.remove(obj)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
