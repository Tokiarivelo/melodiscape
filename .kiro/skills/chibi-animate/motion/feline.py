"""Cats with bones, drawn as Japanese animation draws them: one smooth skin in two tones with its black line, painted eyes with a slit, tufts of inked fur, a jaw that opens. A cat here is not a shape that slides through the
air: it has a skeleton of its own, its paws are put on the ground by reach, and its gallop is counted on the way it has really gone, so that no paw slides.

    k = feline.Cat(t0, t1)                              it lives from t0 to t1
    k.at(t, (x, y, z), yaw, size[, ease][, pitch, roll])      where it stands: the ground under its middle; size 1 = nose to rump about 1.1, 0.5 at the shoulder
    k.gallop(ta, tb[, stride])                          between those times it runs, one stride for `stride` body lengths gone (`trot` the same, for a slow cat)
    k.pose(t, ease, **feline.CROUCH)                    or it holds a pose; what a pose does not name comes back to standing
    k.go(c, feline.skin("snow"))                        puts it in the clip c

How it was learnt: photographs of walking, creeping, leaping and yawning cats (`references/gen14-sakamanga/src/photos/`), and the two pictures every drawn gallop has: gathered, back round, hind paws ahead of the fore ones;
stretched, nothing on the ground. The coats are our own: no mark of a known cat (a crescent on the forehead belongs to one)."""
import numpy as np
from scipy.interpolate import CubicSpline

from .dragon import blade, cel, inked, shut
from .fx import fade, join, lin, mix, moved, once, part, tube
from .glb import Part
from .pose import EASE, frame_turn, leg_frame, square
from .shapes import spline
from .skeleton import four, spread
from .turns import about, euler, mul, nlerp, smooth_signs, spin, unit

FPS = 30
INK = np.array([0.006, 0.008, 0.026, 1.0])
SIDES = (("l", 1), ("r", -1))

# --- the skeleton: standing, y up, looking to +z ---------------------------------------------------------------------------------------------------------------------------

BONES = [("hips", (0, 0.485, -0.27)), ("spine", (0, 0.495, -0.10)), ("chest", (0, 0.480, 0.08)), ("neck", (0, 0.510, 0.27)), ("head", (0, 0.655, 0.375)), ("jaw", (0, 0.600, 0.440))]
for _n, _s in SIDES:
    BONES += [("ear_" + _n, (0.100 * _s, 0.780, 0.385)), ("eye_" + _n, (0.074 * _s, 0.672, 0.530)), ("brow_" + _n, (0.074 * _s, 0.725, 0.520))]
    BONES += [("arm_" + _n, (0.078 * _s, 0.425, 0.255)), ("fore_" + _n, (0.092 * _s, 0.275, 0.175)), ("paw_" + _n, (0.088 * _s, 0.095, 0.220))]
    BONES += [("thigh_" + _n, (0.074 * _s, 0.440, -0.275)), ("shin_" + _n, (0.100 * _s, 0.285, -0.165)), ("hock_" + _n, (0.095 * _s, 0.140, -0.350)), ("toe_" + _n, (0.095 * _s, 0.040, -0.315))]
TAIL = np.array([(0, 0.535, -0.365), (0, 0.560, -0.470), (0, 0.560, -0.580), (0, 0.550, -0.690), (0, 0.550, -0.800), (0, 0.560, -0.910), (0, 0.575, -1.010)])
BONES += [("tail%d" % k, tuple(TAIL[k])) for k in range(6)] + [("maw", (0, 0.565, 0.500))]                       # the inside of the mouth: it grows as the jaw opens
NAMES = [n for n, _ in BONES]
REST = np.array([p for _, p in BONES], float)
J = {n: i for i, n in enumerate(NAMES)}
FACE = REST[J["head"]] + [0, 0.045, 0.065]                                              # the middle of the skull


# --- the skin: a field of rounded bones that melt into each other, one closed surface --------------------------------------------------------------------------------------


def rod(p, a, b, ra, rb, wide=1.0):
    """Distance to a bone with a round end at a (radius ra) and at b (rb); wide: it is that much wider than deep."""
    q = p / [wide, 1, 1]
    a, b = np.array(a, float) / [wide, 1, 1], np.array(b, float) / [wide, 1, 1]
    d = b - a
    t = np.clip((q - a) @ d / (d @ d + 1e-12), 0, 1)
    return np.linalg.norm(q - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)


def egg(p, c, r):
    q = (p - c) / r
    n = np.linalg.norm(q, axis=1)
    return n * (n - 1) / (np.linalg.norm(q / r, axis=1) + 1e-9)


def melt(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def bones(big):
    """[(joint, field, how softly it melts into the rest)]. big: the great one, heavier in the paw, the chest and the cheek."""
    f = 1.22 if big else 1.0
    out = [("hips", lambda p: rod(p, (0, 0.470, -0.285), (0, 0.480, -0.12), 0.122 * f, 0.104 * f, 0.92), 0.05), ("spine", lambda p: rod(p, (0, 0.480, -0.12), (0, 0.462, 0.05), 0.104 * f, 0.118 * f, 0.92), 0.05),
           ("chest", lambda p: rod(p, (0, 0.462, 0.05), (0, 0.468, 0.235), 0.124 * f, 0.112 * f, 0.90), 0.05), ("neck", lambda p: rod(p, (0, 0.500, 0.250), (0, 0.640, 0.370), 0.098 * f, 0.086 * f), 0.05)]
    C = FACE
    out += [("head", lambda p: egg(p, C, np.array([0.168, 0.142, 0.148])), 0.04)]
    for s in (1, -1):
        out += [("head", lambda p, s=s: egg(p, C + [0.088 * s, -0.052, 0.030], np.array([0.082, 0.070, 0.085]) * (1.12 if big else 1)), 0.035),
                ("head", lambda p, s=s: egg(p, C + [0.029 * s, -0.066, 0.122], np.array([0.044, 0.032, 0.040])), 0.018)]
    out += [("head", lambda p: rod(p, C + [0, 0.010, 0.095], C + [0, -0.042, 0.136], 0.046, 0.024), 0.025)]
    for n, s in SIDES:
        x = lambda q, s=s: (q[0] * s, q[1], q[2])
        out += [("arm_" + n, lambda p, x=x: rod(p, x((0.066, 0.440, 0.235)), x((0.090, 0.285, 0.180)), 0.082 * f, 0.049 * f), 0.04), ("fore_" + n, lambda p, x=x: rod(p, x((0.090, 0.285, 0.178)), x((0.088, 0.100, 0.222)), 0.047 * f, 0.036 * f), 0.02),
                ("paw_" + n, lambda p, x=x: rod(p, x((0.088, 0.095, 0.222)), x((0.088, 0.043, 0.262)), 0.036 * f, 0.043 * f, 1.12), 0.018),
                ("thigh_" + n, lambda p, x=x: rod(p, x((0.066, 0.430, -0.280)), x((0.100, 0.290, -0.175)), 0.106 * f, 0.064 * f, 0.85), 0.04), ("shin_" + n, lambda p, x=x: rod(p, x((0.100, 0.285, -0.170)), x((0.095, 0.145, -0.345)), 0.060 * f, 0.034 * f), 0.02),
                ("hock_" + n, lambda p, x=x: rod(p, x((0.095, 0.140, -0.350)), x((0.095, 0.050, -0.320)), 0.034 * f, 0.034 * f), 0.018), ("toe_" + n, lambda p, x=x: rod(p, x((0.095, 0.042, -0.315)), x((0.095, 0.040, -0.262)), 0.036 * f, 0.043 * f, 1.12), 0.018)]
        for k in (-1, 0, 1):                                                            # toes, that the line of ink can find
            out += [("paw_" + n, lambda p, x=x, k=k: egg(p, np.array(x((0.088 + 0.030 * f * k, 0.032, 0.292 - 0.010 * abs(k)))), np.array([0.019, 0.028, 0.026]) * f), 0.006), ("toe_" + n, lambda p, x=x, k=k: egg(p, np.array(x((0.095 + 0.030 * f * k, 0.032, -0.230 - 0.010 * abs(k)))), np.array([0.019, 0.028, 0.026]) * f), 0.006)]
    if not big:
        w = [0.034, 0.042, 0.052, 0.062, 0.066, 0.052, 0.016]
        out += [("tail%d" % k, lambda p, k=k: rod(p, TAIL[k], TAIL[k + 1], w[k], w[k + 1]), 0.02) for k in range(6)]
    return out


def march(field, lo, hi, step):
    """The surface where the field is nought, its normals from the field itself."""
    from skimage.measure import marching_cubes
    ax = [np.arange(a, b + step, step) for a, b in zip(lo, hi)]
    g = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    v, f, _, _ = marching_cubes(field(g).reshape([len(a) for a in ax]), 0.0, spacing=(step,) * 3)
    v = v + lo
    e = 0.004
    n = unit(np.stack([field(v + d) - field(v - d) for d in e * np.eye(3)], 1))
    a, b, c = (v[f[:, i]] for i in range(3))
    if (np.cross(b - a, c - a) * n[f[:, 0]]).sum() < 0:
        f = f[:, ::-1]
    return v, n, f


COATS = dict(                                                                           # back, belly, stripes, the ear's inside, eye above, eye below
    snow=(lin(226, 238, 255), lin(250, 252, 255), lin(82, 136, 226), lin(255, 172, 190), lin(20, 84, 190), lin(120, 226, 255)),
    night=(lin(70, 112, 206), lin(214, 230, 255), lin(30, 52, 134), lin(255, 160, 190), lin(206, 118, 8), lin(255, 226, 96)),
    great=(lin(222, 236, 255), lin(250, 252, 255), lin(66, 112, 222), lin(255, 150, 176), lin(206, 112, 8), lin(255, 226, 84)))


def coat(v, n, joint, tones, big):
    """Where each colour lies: flat fields with hard borders, as on a painted cel."""
    back, belly, dark, *_ = tones
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    name = np.array(NAMES)[joint]
    c = np.tile(back, (len(v), 1))
    h = v - FACE
    trunk = np.isin(name, ["hips", "spine", "chest", "neck"])
    limb = np.array([q[:3] in ("arm", "for", "paw", "thi", "shi", "hoc", "toe") for q in name])
    head, tail = name == "head", np.array([q[:4] == "tail" for q in name])
    c[trunk & ((y < 0.405) | ((z > 0.24) & (n[:, 2] > 0.45)))] = belly
    c[limb & (y < 0.125)] = belly
    c[head & (h[:, 1] < -0.012 - 0.05 * np.clip((0.10 - h[:, 2]) / 0.1, 0, 1.6) + 0.10 * np.clip(0.032 - np.abs(h[:, 0]), 0, 1) / 0.032)] = belly
    c[tail & (z < -0.86 + 0.02 * np.sin(40 * x))] = dark if not big else back
    return c


def on_head(field, at, way, lift):
    """Points of a flat drawing pushed along `way` until they lie on the head."""
    p = np.array(at, float)
    for _ in range(40):
        p = p - way * field(p)[:, None] * 0.7
    return p + lift * unit(way)


def on_skin(field, p, lift):
    """Points brought to the nearest skin, wherever they are."""
    p = np.array(p, float)
    slope = lambda q: unit(np.stack([field(q + d) - field(q - d) for d in 0.004 * np.eye(3)], 1))
    for _ in range(12):
        p = p - 0.8 * field(p)[:, None] * slope(p)
    return p + lift * slope(p)


def painted(field, ring, middle, colour, lift, joint, rows=5):
    """A flat patch of paint on the face: the outline `ring` (K, 2) in x and y about the skull's middle, filled to `middle`; colour: one, or (above, below)."""
    ring, middle = np.asarray(ring, float), np.asarray(middle, float)
    r = np.linspace(0, 1, rows)
    flat = np.concatenate([[middle]] + [middle + (ring - middle) * q for q in r[1:]])
    p = on_head(field, np.c_[flat, np.full(len(flat), 0.24)] + FACE, np.array([0.0, 0, 1.0]), lift)
    K = len(ring)
    f = [(0, 1 + k, 1 + (k + 1) % K) for k in range(K)]
    for q in range(rows - 2):
        a, b = 1 + q * K, 1 + (q + 1) * K
        f += [t for k in range(K) for t in ((a + k, b + k, b + (k + 1) % K), (a + k, b + (k + 1) % K, a + (k + 1) % K))]
    if isinstance(colour, tuple):
        y = flat[:, 1]
        k = np.clip((y - y.min()) / np.ptp(y), 0, 1)[:, None]
        c = colour[1] * (1 - k) + colour[0] * k
    else:
        c = np.tile(colour, (len(p), 1))
    q = part(p, np.array(f), c, cel(0.0))
    if (q.n[:, 2]).sum() < 0:
        q.f = q.f[:, ::-1]
        q.n = -q.n
    q.flow[:] = (0.5, 0.5, 1, 0)                                                         # third mark up: paint, no shadow falls on it
    return bound(q, joint)


def bound(q, *joints, weights=None):
    """A piece that follows one joint, or several with a row of weights a point."""
    W = np.zeros((len(q.v), len(NAMES)))
    if weights is None:
        W[:, J[joints[0]]] = 1
    else:
        for k, n in enumerate(joints):
            W[:, J[n]] = weights[:, k]
    q.joints, q.weights = four(W)
    return q


def stroke(field, W, v, pts, w, colour, lift=0.0, n=14):
    """One stroke of the brush laid on the coat, near the points given; it follows the bones of the skin under it."""
    from scipy.spatial import cKDTree
    p = on_skin(field, spline(np.array(pts, float), n), lift)
    t = np.linspace(0, 1, n)
    q = tube(p, w * np.sin(np.pi * (0.06 + 0.90 * t)) ** 0.7, [colour] * n, 6, cel(0.0))
    q.flow[:, 2:] = 0
    q = shut(q)
    q.joints, q.weights = four(W[cKDTree(v).query(q.v)[1]])
    q.look[:, 0] = 0
    return q


def oval(cx, cy, rx, ry, n=22, pinch=0.0, lean=0.0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x, y = rx * np.cos(a), ry * np.sin(a) * (1 - pinch * np.cos(a) ** 2)
    k = np.radians(lean)
    return np.c_[cx + x * np.cos(k) - y * np.sin(k), cy + x * np.sin(k) + y * np.cos(k)]


def lines(field, pts, w, colour, joint, lift=0.004, n=12):
    p = spline(np.c_[np.array(pts, float), np.zeros(len(pts))], n)[:, :2]
    p = on_head(field, np.c_[p, np.full(n, 0.24)] + FACE, np.array([0.0, 0, 1.0]), lift)
    t = np.linspace(0, 1, n)
    q = tube(p, w * np.sin(np.pi * (0.08 + 0.84 * t)) ** 0.6, [colour] * n, 6, cel(0.0))
    q.flow[:, 2:] = (1, 0)
    return bound(shut(q), joint)


@once
def skin(kind="snow"):
    """The whole cat on its bones. kind: a coat of COATS; "great" has the fur, the two tails and the fangs of an old spirit."""
    big = kind == "great"
    tones = COATS[kind]
    back, belly, dark, pink, eye1, eye0 = tones
    parts = bones(big)

    def field(p, only=None):
        d = np.full(len(p), 9.0)
        for n, f, k in parts:
            if only is None or n in only:
                d = melt(d, f(p), k)
        return d
    head = lambda p: field(p, ("head",))
    step = 0.0125 if big else 0.0165
    hollow = lambda p: rod(p, FACE + [0, -0.118, 0.045], FACE + [0, -0.114, 0.19], 0.032, 0.028, 1.5)                     # the roof of the mouth: the jaw closes it
    whole = lambda p: -melt(-field(p), hollow(p), 0.010)
    v, n, f = march(whole, (-0.30, -0.02, -0.45 if big else -1.08), (0.30, 0.90, 0.66), step)
    D = np.stack([np.min([g(v) for m, g, _ in parts if m == name] or [np.full(len(v), 9.0)], 0) for name in NAMES], 1)
    near = D.argmin(1)
    W = np.exp(-(D - D.min(1, keepdims=True)) / 0.016)
    W = spread(W / W.sum(1, keepdims=True), v, f, 0.030)
    c = coat(v, n, near, tones, big)
    c[(hollow(v) < 0.006) & (near == J["head"]) & (n[:, 1] < -0.3) & (v[:, 2] < FACE[2] + 0.132) & (np.abs(v[:, 0]) < 0.034)] = lin(150, 32, 58)
    body = part(v, f, c, cel(0.30), n=n)
    body.flow[:, 2:] = 0
    body.joints, body.weights = four(W)
    out, strokes = [body], []
    for z in (-0.25, -0.15, -0.05, 0.05, 0.14):                                          # the back
        for s in (1, -1):
            strokes.append(stroke(whole, W, v, [(0.010 * s, 0.60, z + 0.02), (0.060 * s, 0.585, z - 0.010), (0.110 * s, 0.52, z + 0.008), (0.120 * s, 0.475, z + 0.022)], 0.0125, dark))
    for s in (1, -1):
        for y in (0.33, 0.265):
            strokes.append(stroke(whole, W, v, [(0.12 * s, y, 0.245), (0.15 * s, y + 0.008, 0.205), (0.13 * s, y - 0.006, 0.155)], 0.0090, dark))
        for y, z in ((0.44, -0.30), (0.375, -0.275)):
            strokes.append(stroke(whole, W, v, [(0.12 * s, y + 0.02, z - 0.07), (0.17 * s, y, z), (0.15 * s, y + 0.012, z + 0.08)], 0.0110, dark))
        for x, top, low in ((0.0, 0.118, 0.040), (0.034, 0.108, 0.052)):                   # the brow
            strokes.append(stroke(whole, W, v, [FACE + [1.25 * x * s, top, 0.085], FACE + [1.1 * x * s, 0.5 * (top + low), 0.12], FACE + [x * s, low, 0.14]], 0.0080, dark))

    C = FACE
    chin = lambda p: melt(rod(p, C + [0, -0.108, 0.030], C + [0, -0.104, 0.118], 0.052, 0.032, 1.25), egg(p, C + [0, -0.100, 0.122], np.array([0.036, 0.026, 0.030])), 0.02)
    cut = lambda p: np.maximum(chin(p), p[:, 1] - (C[1] - 0.088))
    jv, jn, jf = march(cut, C + [-0.11, -0.19, -0.05], C + [0.11, -0.05, 0.22], 0.010 if big else 0.013)
    top = (jn[:, 1] > 0.75) & (np.hypot(jv[:, 0], jv[:, 2] - C[2] - 0.03) < 0.105)
    jaw = part(jv, jf, np.where(top[:, None], lin(150, 32, 58), belly), cel(0.2), n=jn)
    jaw.flow[:, 2:] = 0
    out.append(bound(jaw, "jaw"))
    tongue = moved(ball_(lin(255, 118, 138)), (0.034 if big else 0.028, 0.012, 0.062), C + [0, -0.089, 0.070])
    out.append(bound(tongue, "jaw"))
    maw = moved(ball_(lin(112, 20, 44)), (0.047, 0.066, 0.042), REST[J["maw"]])
    maw.flow[:, 2:] = [1, 0]
    out.append(bound(maw, "maw"))
    bone = lin(255, 250, 236)
    for s in (1, -1):
        h = 1.25 if big else 0.7
        out.append(bound(blade([C + [0.034 * s, -0.078, 0.128], C + [0.035 * s, -0.096, 0.134], C + [0.033 * s, -0.082 - 0.040 * h, 0.130]], 0.0105 * h, bone, bone, 0.9, (1, 0, 0), 1.0, 5, 0.0), "head"))
        out.append(bound(blade([C + [0.026 * s, -0.096, 0.122], C + [0.027 * s, -0.084, 0.126], C + [0.025 * s, -0.094 + 0.026 * h, 0.122]], 0.0085 * h, bone, bone, 0.9, (1, 0, 0), 1.0, 5, 0.0), "jaw"))
    # ears: a tall leaf, hollow in front, its inside painted
    for nme, s in SIDES:
        base = REST[J["ear_" + nme]] + [0, -0.030, 0]
        tall = 0.200
        u = np.linspace(0, 1, 9)
        a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        w = 0.084 * (1 - u ** 1.25) ** 0.9 + 0.002
        mid = base + np.c_[s * (0.046 * u + 0.010 * u ** 2), tall * u, -0.014 * u]
        rows = np.stack([mid + np.c_[w * np.cos(q), 0 * u, w * (0.34 * np.sin(q) - (0.40 * np.sin(q) if np.sin(q) > 0 else 0))] for q in a], 1)
        tip = (u > 0.72)[:, None]
        cols = np.where(tip[..., None], dark, back) * np.ones((9, 16, 1))
        from .fx import grid
        q = grid(rows, cols, cel(0.25))
        q.flow[:, 2:] = 0
        e = shut(q)
        inner = mid + [0, 0.010, 0.004]
        k = np.linspace(0, 0.80, 7)
        im = np.stack([np.interp(k, u, inner[:, i]) for i in range(3)], 1)
        iw = 0.66 * np.interp(k, u, w)
        pin = grid(np.stack([im + np.c_[x * iw, 0 * k, 0.014 - 0.010 * x * x + 0 * k] for x in np.linspace(-1, 1, 7)], 1), [pink] * 7, cel(0.0), closed=False)
        if pin.n[:, 2].sum() < 0:
            pin.f, pin.n = pin.f[:, ::-1], -pin.n
        pin.flow[:, 2:] = (0.6, 0)
        out += [bound(e, "ear_" + nme), bound(pin, "ear_" + nme)]
        for m in range(2):                                                               # the pale hairs that cross it
            r0 = base + [(-0.030 + 0.020 * m) * s, 0.035, 0.024]
            out.append(bound(blade([r0, r0 + [0.018 * s, 0.040, 0.012], r0 + [0.034 * s, 0.085 - 0.02 * m, 0.006]], 0.013, belly, belly, 0.4, (0, 0, 1), 0.9, 5, 0.0), "ear_" + nme))
        # eyes: ink, iris from dark above to light below, slit, two lights
        ex, ey = 0.081 * s, -0.026
        E = dict(rx=0.044, ry=0.053) if not big else dict(rx=0.046, ry=0.036)
        lean = (6 if not big else 17) * s
        J_ = "eye_" + nme
        out += [painted(head, oval(ex, ey, E["rx"] + 0.0060, E["ry"] + 0.0060, 26, 0.10, lean), (ex, ey), INK, 0.0030, J_), painted(head, oval(ex, ey - 0.002, E["rx"], E["ry"], 26, 0.10, lean), (ex, ey), (eye1, eye0), 0.0050, J_),
                painted(head, oval(ex - 0.004 * s, ey - 0.001, 0.0120 if big else 0.0235, (0.86 if big else 0.74) * E["ry"], 18, 0.0), (ex - 0.004 * s, ey), INK if big else (INK, mix(INK, eye1, 0.35)), 0.0068, J_, 4),
                painted(head, oval(ex + 0.014, ey + 0.020, 0.0125, 0.0135, 14), (ex + 0.014, ey + 0.020), lin(255, 255, 255), 0.0084, J_, 3), painted(head, oval(ex - 0.016, ey - 0.024, 0.0065, 0.0065, 10), (ex - 0.016, ey - 0.024), lin(255, 255, 255), 0.0084, J_, 3)]
        out.append(lines(head, [(ex - 0.050 * s, ey + 0.018), (ex - 0.020 * s, ey + E["ry"] + 0.007), (ex + 0.026 * s, ey + E["ry"] + 0.010), (ex + 0.062 * s, ey + 0.034)], 0.0075 if big else 0.0062, INK, J_, 0.006))        # the lid's heavy line, with its flick
        if big:
            out.append(lines(head, [(ex - 0.046 * s, ey + 0.050), (ex - 0.004 * s, ey + 0.066), (ex + 0.050 * s, ey + 0.088)], 0.0125, dark, "brow_" + nme, 0.006))
        for m in range(3):                                                              # whiskers
            b = [C + [(0.062 if big else 0.050) * s, -0.066 - 0.011 * m, 0.140], C + [0.150 * s, (-0.066 if big else -0.044) - 0.026 * m, 0.155], C + [0.250 * s, -0.050 - 0.050 * m, 0.110]]
            q = tube(spline(b, 9), np.linspace(0.0042, 0.0012, 9), [lin(255, 255, 255)] * 9, 5, cel(0.0))
            q.flow[:, 2:] = (1, 0)
            out.append(bound(shut(q), "head"))
        n_ = 4 if big else 2
        for m in range(n_):                                                             # the cheek's fur
            y = -0.012 - (0.030 if big else 0.040) * m
            far = (0.130 if big else 0.068) * (1.0 - 0.10 * abs(m - 1))
            r0 = C + [0.128 * s, y, 0.010]
            out.append(bound(blade([r0, r0 + [0.62 * far * s, -0.012 - 0.008 * m, -0.018], r0 + [far * s, -0.030 - 0.016 * m, -0.055]], 0.034 if big else 0.026, back if m == 0 else belly, belly, 0.5, (0, 0.3, 1), 0.95, 7), "head"))
        if big:
            for jn_, r0, d in (("thigh_" + nme, (0.128, 0.340, -0.350), (0.02, -0.070, -0.080)), ("fore_" + nme, (0.100, 0.270, 0.135), (0.01, -0.070, -0.075))):
                for m in range(2):
                    r0_, d_ = np.array(r0) * [s, 1, 1] + [0, -0.050 * m, 0.01 * m], np.array(d) * [s, 1, 1]
                    out.append(bound(blade([r0_ - 0.45 * d_, r0_ + 0.45 * d_ + [0, 0.006, -0.014], r0_ + 1.15 * d_], 0.044, back, belly, 0.5, (s, 0, 0), 1.0, 7), jn_))
    nose = C + [0, -0.038, 0.156]
    out += [bound(moved(ball_(pink), (0.0175, 0.0105, 0.010), nose), "head")]
    mouth = [[(0, -0.056), (0.012 * s, -0.073), (0.032 * s, -0.079), (0.054 * s, -0.068)] for s in (1, -1)]
    out += [lines(head, m, 0.0042, INK, "head", 0.0025) for m in mouth]
    for m in range(3 if not big else 5):                                                 # a lock between the ears
        x = 0.026 * (m - (1 if not big else 2))
        r0 = C + [x, 0.128 - 0.5 * abs(x), 0.045]
        out.append(bound(blade([r0, r0 + [0.8 * x, 0.045, 0.026], r0 + [1.8 * x + 0.004, 0.066, 0.064]], 0.022, back, belly, 0.5, (0, 0, 1), 0.9, 6), "head"))
    rng = np.random.default_rng(3)
    if big:                                                                             # the mane: three collars of blades from the throat to the breast
        for row, (y, z, r, count, length, wide) in enumerate(((0.575, 0.325, 0.100, 11, 0.150, 0.060), (0.520, 0.285, 0.128, 10, 0.170, 0.070))):
            for m in range(count):
                a = np.radians(-160 + 320 * (m + 0.5 * (row % 2)) / (count - 0.5))
                o = np.array([np.sin(a), 0.0, np.cos(a)])
                e = np.array([np.cos(a), 0, -np.sin(a)]) * (0.35 if m % 2 else -0.15) * np.sign(np.sin(a) + 1e-6)
                L = length * rng.uniform(0.9, 1.12) * (0.78 if abs(np.sin(a)) < 0.4 and np.cos(a) > 0 else 1)
                r0 = np.array([0, y + 0.03 * np.cos(a), z]) + 0.86 * r * o * [1, 1, 0.8]
                out.append(bound(blade([r0, r0 + 0.62 * L * o + [0, -0.22 * L, 0] + 0.2 * L * e, r0 + 0.60 * L * o + [0, -0.72 * L, 0] + 0.5 * L * e, r0 + 0.86 * L * o + [0, -1.10 * L, 0] + 0.8 * L * e], wide, back, belly, 0.42, o, 1.0, 9), "neck" if row == 0 else "chest"))
        for side in (1, -1):                                                            # two tails, each a flame of fur
            P = spline(TAIL * [1, 1, 1.25] + np.c_[np.linspace(0, 0.32, 7) ** 1.2 * side, np.linspace(0, 0.10, 7), np.zeros(7)], 26)
            u = np.linspace(0, 1, 26)
            r = np.interp(u, [0, 0.15, 0.50, 0.80, 1], [0.045, 0.062, 0.100, 0.078, 0.020])
            q = tube(P, r, [dark if k > 0.80 else back for k in u], 16, cel(0.3))
            q.flow[:, 2:] = 0
            q = shut(q)
            s_ = np.repeat(u, 16) * 5
            w = np.stack([np.clip(1 - np.abs(s_ - k), 0, 1) for k in range(6)], 1)
            out.append(bound(q, *["tail%d" % k for k in range(6)], weights=w))
            d = unit(P[-1] - P[-5])
            for m in range(7):                                                           # its end is a flame; a few locks leave it on the way
                a = 2 * np.pi * m / 6
                o = unit(np.cross(d, [np.sin(a), np.cos(a), 0.2])) * (m < 6)
                out.append(bound(blade([P[-6] + 0.70 * r[-6] * o, P[-3] + 1.10 * r[-6] * o, P[-1] + 0.75 * r[-6] * o + 0.06 * d, P[-1] + 0.25 * r[-6] * o + (0.24 + 0.08 * (m % 2)) * d], 0.050, dark, dark, 0.6, o + [0, 0, 1e-3], 1.0, 9), "tail5"))
            for m, (k, a) in enumerate(((9, 0.4), (12, 2.6), (15, 4.4), (17, 1.4), (19, 3.4))):
                d = unit(P[k + 1] - P[k - 1])
                o = unit(np.cross(d, [np.sin(a), np.cos(a), 0.2]))
                W_ = np.clip(1 - np.abs(u[k] * 5 - np.arange(6)), 0, 1)
                b = blade([P[k] + 0.80 * r[k] * o, P[k] + 1.16 * r[k] * o + 0.08 * d, P[k] + 1.42 * r[k] * o + 0.21 * d], 0.055, back, belly, 0.5, o, 1.0, 7)
                out.append(bound(b, *["tail%d" % j for j in range(6)], weights=np.tile(W_, (len(b.v), 1))))
    else:
        for m in range(5):                                                               # the breast
            a = np.radians(-50 + 25 * m)
            r0 = np.array([0.075 * np.sin(a), 0.500 - 0.02 * (m % 2), 0.270 + 0.075 * np.cos(a)])
            out.append(bound(blade([r0, r0 + [0.03 * np.sin(a), -0.045, 0.030], r0 + [0.03 * np.sin(a), -0.105, 0.018]], 0.030, belly, belly, 0.5, (0, 0, 1), 0.95, 6), "chest"))
    return tied(out, 0.0075 if big else 0.0100, strokes)


@once
def paw(kind="great"):
    """The paw of the great one, larger than somebody: pads down on y = 0, about 1.2 wide, its toes to +z; its foreleg goes up and ends in locks of fur, as if the sky had closed on it."""
    tones = COATS[kind]
    back, belly, dark, pink, *_ = tones
    toes = [(-0.40, 0.30), (-0.145, 0.47), (0.145, 0.47), (0.40, 0.30)]

    def field(p):
        d = melt(egg(p, np.array([0, 0.30, 0.02]), np.array([0.50, 0.28, 0.48])), rod(p, (0, 0.42, -0.06), (0, 1.55, -0.42), 0.36, 0.47, 1.05), 0.16)
        for x, z in toes:
            d = melt(d, egg(p, np.array([x, 0.225, z]), np.array([0.172, 0.215, 0.235])), 0.035)
        return np.maximum(d, 0.03 - p[:, 1])
    v, n, f = march(field, (-0.72, -0.05, -1.05), (0.72, 2.10, 0.80), 0.042)
    c = np.where((v[:, 1] < 0.52 + 0.04 * np.sin(14 * v[:, 0]))[:, None], belly, back)
    skin_ = part(v, f, c, cel(0.3), n=n)
    skin_.flow[:, 2:] = 0
    out, bare = [skin_], []
    for x, z in toes:
        claw = [(x, 0.20, z + 0.17), (1.02 * x, 0.19, z + 0.30), (1.03 * x, 0.02, z + 0.38)]
        out.append(blade(claw, 0.040, lin(255, 250, 236), lin(255, 250, 236), 0.9, (1, 0, 0), 1.0, 8, 0.1))
        out.append(moved(ball_(pink), (0.105, 0.05, 0.125), (x, 0.035, z + 0.02)))
    out.append(moved(ball_(pink), (0.27, 0.06, 0.20), (0, 0.035, 0.00)))
    for y, z, w in ((0.86, 0.12, 0.30), (1.12, 0.03, 0.34), (1.38, -0.07, 0.36)):
        for s in (1, -1):
            q = tube(on_skin(field, spline([(0.08 * s, y - 0.05, z + 0.1), (w * s, y + 0.02, z - 0.02), (1.35 * w * s, y + 0.12, z - 0.35)], 14), 0.0), 0.034 * np.sin(np.pi * np.linspace(0.06, 0.96, 14)) ** 0.7, [dark] * 14, 6, cel(0.0))
            q.flow[:, 2:] = 0
            bare.append(shut(q))
    rng = np.random.default_rng(7)
    for row, (y, z, r, L) in enumerate(((1.45, -0.38, 0.40, 0.62), (1.72, -0.46, 0.36, 0.70), (1.86, -0.50, 0.18, 0.72))):       # the locks it ends in, swept upwards
        for m in range(12 - 3 * row):
            a = 2 * np.pi * (m + 0.5 * (row % 2)) / (12 - 3 * row)
            o = np.array([np.sin(a), 0, np.cos(a)])
            l = L * rng.uniform(0.8, 1.2)
            r0 = np.array([0, y, z]) + r * o
            out.append(blade([r0 - [0, 0.12, 0], r0 + 0.16 * o + [0, 0.42 * l, -0.05], r0 + 0.10 * o + [0, l, -0.20 * l]], 0.16, back, dark if m % 3 == 0 else back, 0.45, o, 0.9, 9))
    return tied(out, 0.017, bare)


def ball_(c):
    from .fx import ball
    q = ball(fade(c, 1), cel(0.2), 14, 9)
    q.flow[:, 2:] = 0
    return q


def tied(parts, w, bare=()):
    """All the pieces in one mesh with their black line; the line follows the same bones. Paint (third mark up) has none."""
    thin = lambda q: q.flow[0, 2] > 0.5 or any(q is b for b in bare)
    parts = parts + list(bare)
    out, J4, W4 = [], [], []
    for q in parts:
        for k, m in enumerate([q] if thin(q) else inked([q], w)):
            if k:
                m.flow[:, 2] = -1                                                       # its line stands a little behind it: ink on the outline, none in the folds
            out.append(m)
            J4.append(q.joints)
            W4.append(q.weights)
    one = join(out)
    if parts[0].joints is not None:
        one.joints, one.weights, one.rest = np.concatenate(J4), np.concatenate(W4), REST
        one.bones = NAMES
    return one


# --- how it moves -------------------------------------------------------------------------------------------------------------------------------------------------------------
# hip (x, y, z): the hips moved; pitch: the whole spine, nose down +; bend: the back made round +, hollow -; side: the spine bent to its left; twist: the breast rolled on the hips
# head (pitch, yaw, roll) in the frame of the ground: a cat's head stays level whatever its body does; jaw, ears (0 up, 1 flat on the neck, -0.4 pricked), lids (0 open, 1 shut), brow (+ a frown)
# fl fr hl hr (x, y, z, pitch): each paw from its place, on the ground's frame; tail (lift, curl, sway), degrees a joint
SIZE = dict(hip=3, pitch=1, bend=1, side=1, twist=1, head=3, jaw=1, ears=1, lids=1, brow=1, fl=4, fr=4, hl=4, hr=4, tail=3)
STAND = {k: (0,) * n for k, n in SIZE.items()}
CROUCH = dict(hip=(0, -0.175, 0.02), pitch=(9,), bend=(9,), head=(4, 0, 0), ears=(-0.2,), fl=(0.01, 0, 0.09, 0), fr=(-0.01, 0, 0.05, 0), hl=(0.02, 0, 0.03, 0), hr=(-0.02, 0, 0.05, 0), tail=(-14, 6, 0))
PUSH = dict(hip=(0, 0.02, 0.10), pitch=(-34,), bend=(-12,), head=(-14, 0, 0), ears=(0.2,), fl=(0, 0.26, 0.16, -20), fr=(0, 0.24, 0.12, -20), hl=(0, 0.03, -0.20, 46), hr=(0, 0.02, -0.16, 46), tail=(-22, -4, 0))
FLY = dict(hip=(0, 0.04, -0.02), pitch=(-6,), bend=(-16,), head=(-4, 0, 0), ears=(0.35,), fl=(0, 0.30, 0.26, -30), fr=(0, 0.25, 0.22, -30), hl=(0, 0.26, -0.34, 80), hr=(0, 0.20, -0.36, 80), tail=(4, 4, 0))
STRIKE = dict(hip=(0, 0.05, -0.02), pitch=(-20,), bend=(16,), head=(12, 0, 0), jaw=(0.75,), ears=(0.9,), brow=(1,), fl=(0.04, 0.42, 0.20, -50), fr=(-0.04, 0.34, 0.24, -40), hl=(0.02, 0.18, 0.20, 10), hr=(-0.02, 0.14, 0.16, 10), tail=(10, 12, 0))
REACH = dict(hip=(0, 0.21, -0.04), pitch=(26,), bend=(-6,), head=(-8, 0, 0), ears=(0.1,), fl=(0, 0.02, 0.10, 0), fr=(0, 0.05, 0.13, 0), hl=(0, 0.34, -0.16, 70), hr=(0, 0.30, -0.12, 70), tail=(26, -6, 0))        # the fore paws first
GATHER = dict(hip=(0, -0.06, 0.10), pitch=(8,), bend=(30,), head=(0, 0, 0), fl=(0, 0, -0.02, 0), fr=(0, 0, 0.02, 0), hl=(0.03, 0, 0.26, 0), hr=(-0.03, 0, 0.22, 0), tail=(-6, 10, 0))
SIT = dict(hip=(0, -0.300, 0.015), pitch=(-52,), bend=(14,), head=(4, 0, 0), fl=(-0.02, 0, -0.245, 0), fr=(0.02, 0, -0.245, 0), hl=(0.045, 0, 0.155, 0), hr=(-0.045, 0, 0.155, 0), tail=(-34, 16, 26))
ARCH = dict(hip=(0, 0.07, 0.05), pitch=(0,), bend=(42,), head=(14, 0, 0), jaw=(0.6,), ears=(1.0,), lids=(0.25,), brow=(1,), fl=(0, 0, -0.08, 0), fr=(0, 0, -0.05, 0), hl=(0, 0, 0.12, 0), hr=(0, 0, 0.09, 0), tail=(46, 2, 0))


def paw_way(rows):
    """(phase, z, y, pitch) rows of one paw's round -> a smooth closed way."""
    p = np.array(rows, float)
    p = np.r_[p, [[p[0, 0] + 1, *p[0, 1:]]]]
    return CubicSpline(p[:, 0], p[:, 1:], bc_type="periodic")


DUTY = 0.24                                                                             # the share of a stride a paw is on the ground


def running(phase, stride):
    """The gallop at each phase (0-1 a stride): fore paws down one after the other, the back rounds, hind paws land ahead of where the fore ones left, a push, and nothing touches the ground."""
    T = len(phase)
    half = 0.5 * DUTY * stride
    fore = paw_way([(0.0, half, 0, 0), (0.5 * DUTY, 0, 0, 0), (DUTY, -half, 0, 18), (DUTY + 0.09, -half - 0.07, 0.085, 62), (0.52, -0.06, 0.17, 74), (0.72, half + 0.03, 0.20, 10), (0.90, half + 0.09, 0.085, -14)])
    hind = paw_way([(0.0, half, 0, 0), (0.5 * DUTY, 0, 0, 0), (DUTY, -half, 0, 28), (DUTY + 0.09, -half - 0.10, 0.085, 74), (0.46, -half - 0.04, 0.150, 84), (0.66, 0.0, 0.120, 40), (0.86, half + 0.07, 0.10, 0)])
    c = {k: np.tile(np.array(v, float), (T, 1)) for k, v in STAND.items()}
    down = lambda q: np.mod(q, 1) < DUTY
    for n, way, start, z0 in (("fl", fore, 0.00, 0.0), ("fr", fore, 0.10, 0.0), ("hl", hind, 0.47, 0.07), ("hr", hind, 0.55, 0.07)):
        w = way(np.mod(phase - start, 1))
        q = np.mod(phase - start, 1)
        on = down(phase - start)
        z = np.where(on, half - q * stride, w[:, 0])                                     # on the ground it stays where it was put
        c[n] = np.c_[0 * z, np.where(on, 0, np.maximum(w[:, 1], 0)), z + z0, w[:, 2] * np.where(on, 0.6, 1)]
    a = 2 * np.pi * phase
    bend = 9 + 25 * np.cos(a - 2 * np.pi * 0.42)
    c["bend"][:, 0] = bend
    c["pitch"][:, 0] = 9 * np.cos(a - 2 * np.pi * 0.14) + 1
    c["hip"][:, 1] = -0.050 + 0.030 * np.cos(2 * a - 4 * np.pi * 0.90) + 0.035 * np.cos(a - 2 * np.pi * 0.20)
    c["hip"][:, 2] = 0.055 * np.cos(a - 2 * np.pi * 0.46)
    c["head"][:, 0] = 5 + 5 * np.cos(a - 2 * np.pi * 0.20)
    c["ears"][:, 0] = 0.30
    c["tail"] = np.c_[2 + 7 * np.sin(a - 0.6), 5 * np.cos(a - 0.9), 0 * a]
    return c


def trotting(phase, stride):
    """A walk that hurries: opposite paws together, the shoulders roll, the head low and still."""
    T = len(phase)
    duty = 0.56
    half = 0.5 * duty * stride
    way = paw_way([(0.0, half, 0, 0), (0.5 * duty, 0, 0, 0), (duty, -half, 0, 24), (duty + 0.12, -half + 0.02, 0.075, 58), (0.84, 0.35 * half, 0.085, 18)])
    c = {k: np.tile(np.array(v, float), (T, 1)) for k, v in STAND.items()}
    for n, start in (("fl", 0.0), ("hr", 0.06), ("fr", 0.5), ("hl", 0.56)):
        q = np.mod(phase - start, 1)
        w, on = way(q), q < duty
        c[n] = np.c_[0 * q, np.where(on, 0, np.maximum(w[:, 1], 0)), np.where(on, half - q * stride, w[:, 0]), w[:, 2] * np.where(on, 0.6, 1)]
    a = 2 * np.pi * phase
    c["hip"][:, 1] = -0.035 + 0.010 * np.cos(2 * a)
    c["side"][:, 0], c["twist"][:, 0] = 5 * np.sin(a), 4 * np.cos(a)
    c["head"][:, 0] = 6
    c["tail"] = np.c_[14 + 0 * a, 5 + 0 * a, 9 * np.sin(a)]
    return c


def solve(c, t):
    """Places (T, J, 3) and turns (T, J, 4) of the bones in the frame of the ground under the cat."""
    T = len(t)
    X, Q = np.tile(REST, (T, 1, 1)), np.zeros((T, len(NAMES), 4))
    Q[..., 3] = 1
    o = np.zeros(T)
    P, b, sd, tw = (c[k][:, 0] for k in ("pitch", "bend", "side", "twist"))
    off = lambda a, d: REST[J[a]] - REST[J[d]]
    j = J["hips"]
    X[:, j] = REST[j] + c["hip"]
    Q[:, j] = euler(np.stack([P - b, -0.5 * sd, o], 1))
    for n, up, q in (("spine", "hips", np.stack([P - 0.15 * b, 0.1 * sd, 0.4 * tw], 1)), ("chest", "spine", np.stack([P + 0.80 * b, 0.7 * sd, tw], 1))):
        X[:, J[n]] = X[:, J[up]] + spin(Q[:, J[up]], off(n, up))
        Q[:, J[n]] = euler(q)
    H = euler(c["head"])
    X[:, J["neck"]] = X[:, J["chest"]] + spin(Q[:, J["chest"]], off("neck", "chest"))
    Q[:, J["neck"]] = nlerp(Q[:, J["chest"]], H, 0.55)
    X[:, J["head"]] = X[:, J["neck"]] + spin(Q[:, J["neck"]], off("head", "neck"))
    Q[:, J["head"]] = H
    h = J["head"]
    one = np.ones((T, 3))
    S = {}
    X[:, J["jaw"]] = X[:, h] + spin(H, off("jaw", "head"))
    Q[:, J["jaw"]] = mul(H, about((1, 0, 0), 54 * c["jaw"][:, 0]))
    S["jaw"] = one * (1 + 0.30 * np.clip(c["jaw"], 0, 1))                                 # drawn animation: a mouth that roars is larger than the one it had
    wide = np.clip(c["jaw"][:, 0], 0, 1)
    X[:, J["maw"]] = X[:, h] + spin(H, off("maw", "head") + np.c_[o, -0.014 * wide, 0.014 * wide])
    Q[:, J["maw"]] = mul(H, about((1, 0, 0), 27 * wide))
    S["maw"] = one * (0.02 + 1.15 * np.clip(2.2 * wide, 0, 1))[:, None]
    for n, s in SIDES:
        flat = c["ears"][:, 0]
        i = J["ear_" + n]
        X[:, i] = X[:, h] + spin(H, off("ear_" + n, "head"))
        Q[:, i] = mul(H, euler(np.stack([-62 * flat, 34 * np.maximum(flat, 0) * s, 26 * flat * s], 1)))
        i = J["eye_" + n]
        X[:, i] = X[:, h] + spin(H, off("eye_" + n, "head") + np.c_[o, -0.010 * c["lids"][:, 0], o])
        Q[:, i] = H
        S["eye_" + n] = one * np.stack([1 + 0 * o, 1 - 0.90 * np.clip(c["lids"][:, 0], 0, 1), 1 + 0 * o], 1)
        i = J["brow_" + n]
        X[:, i] = X[:, h] + spin(H, off("brow_" + n, "head") + np.c_[o, -0.016 * c["brow"][:, 0], 0.004 + o])
        Q[:, i] = mul(H, about((0, 0, 1), 12 * c["brow"][:, 0] * s))
        for paw, (top, mid, low, end), up, knee in (("f" + n, ("arm_", "fore_", "paw_", None), "chest", -1), ("h" + n, ("thigh_", "shin_", "hock_", "toe_"), "hips", 1)):
            a, m, e = J[top + n], J[mid + n], J[low + n]
            w = c[paw]
            root = X[:, J[up]] + spin(Q[:, J[up]], off(top + n, up))
            tip = REST[J[end + n]] if end else REST[e] + [0, -0.055, 0.045]
            back = REST[e] - tip
            goal_tip = tip + w[:, :3]
            turn = about((1, 0, 0), w[:, 3])
            goal = goal_tip + spin(turn, back)
            if paw[0] == "f":                                                            # the shoulder blade slides on the ribs: half of a cat's reach
                way = goal - root
                n_ = np.linalg.norm(way, axis=1, keepdims=True)
                full = np.linalg.norm(REST[m] - REST[a]) + np.linalg.norm(REST[e] - REST[m])
                root = root + way / n_ * np.clip(n_ - 0.96 * full, 0, 0.075) + spin(Q[:, J[up]], np.c_[o, o, 0.12 * w[:, 2]])
            A, B = np.linalg.norm(REST[m] - REST[a]), np.linalg.norm(REST[e] - REST[m])
            pole = np.array([0.10 * s, -0.35 if knee > 0 else 0.0, knee])
            k0, e0, p0 = leg_frame(REST[a][None], REST[e][None], A, B, pole[None])
            k1, e1, p1 = leg_frame(root, goal, A, B, spin(Q[:, J[up]], np.tile(pole, (T, 1))))
            d0, d1 = unit(k0 - REST[a]), unit(k1 - root)
            X[:, a], Q[:, a] = root, frame_turn(d0[0], square(p0, d0)[0], d1, square(p1, d1))
            d0, d1 = unit(e0 - k0), unit(e1 - k1)
            X[:, m], Q[:, m] = k1, frame_turn(d0[0], square(p0, d0)[0], d1, square(p1, d1))
            X[:, e], Q[:, e] = e1, turn
            if end:
                X[:, J[end + n]] = e1 - spin(turn, back)
                Q[:, J[end + n]] = about((1, 0, 0), 0.35 * w[:, 3])
    up, q = "hips", Q[:, J["hips"]]
    lift, curl, sway = c["tail"].T
    late = lambda x, k: np.interp(t - 0.035 * k, t, x)                                   # each joint a little after the one before: a tail follows
    base = -0.55 * (P - b)
    for k in range(6):
        n = "tail%d" % k
        X[:, J[n]] = X[:, J[up]] + spin(q, off(n, up))
        q = mul(q, euler(np.stack([(late(lift, k) + base if k == 0 else 0) + late(curl, k) * (0.6 + 0.25 * k) + 0.25 * late(lift, k) * (k in (1, 2)), late(sway, k), o], 1)))
        Q[:, J[n]] = q
        up = n
    return X, Q, S


class Cat:
    def __init__(self, t0, t1, tail=0.35):
        """tail: how lively the tail is beside what the poses say."""
        self.t0, self.t1, self.wag = t0, t1, tail
        self.keys, self.places, self.runs = [], [], []

    def at(self, t, place, yaw=0.0, size=0.4, ease="lin", pitch=0.0, roll=0.0):
        self.places.append((t, np.r_[np.array(place, float), yaw, pitch, roll, size], ease))
        return self

    def hop(self, ta, tb, a, b, high, yaw, size, lean=16.0):
        """A leap from a to b, as high as `high`: the body follows the curve it flies."""
        a, b = np.array(a, float), np.array(b, float)
        for k in range(9):
            q = k / 8
            slope = (b[1] - a[1] + 4 * high * (1 - 2 * q)) / (np.linalg.norm((b - a)[[0, 2]]) + 1e-6)
            self.at(ta + (tb - ta) * q, a + (b - a) * q + [0, 4 * high * q * (1 - q), 0], yaw, size, "lin", -lean * np.tanh(slope) * np.sin(np.pi * min(1, 0.12 + q * 0.95)) ** 0.5)
        return self

    def pose(self, t, ease="io", **pose):
        self.keys.append((t, {k: np.atleast_1d(np.array(pose.get(k, STAND[k]), float)) for k in SIZE}, ease))
        return self

    def run(self, ta, tb, points, size, stride=1.9, ease="lin", how=running, soft=0.07):
        """At a gallop along the points (on the ground), its nose where it goes."""
        P = spline(np.array(points, float), 13)
        d = np.gradient(P, axis=0)
        yaw = np.degrees(np.unwrap(np.arctan2(d[:, 0], d[:, 2])))
        for q, p, w in zip(np.linspace(0, 1, 13), P, yaw):
            self.at(ta + (tb - ta) * float(q if ease == "lin" else EASE[ease](1 - q) * -1 + 1), p, w, size)
        return self.gallop(ta, tb, stride, soft, how)

    def where(self, t, bone="jaw", off=(0, 0, 0)):
        """The place on the stage of a point of a bone at time t: for what comes out of its mouth."""
        i0, place, X, Q, _ = self.solved()
        i = int(np.clip(round(t * FPS) - i0, 0, len(place) - 1))
        j = J[bone]
        p = X[i, j] + spin(Q[i, j], np.array(off, float))
        return place[i, :3] + spin(euler(place[i, [4, 3, 5]]), p * place[i, 6])

    def gallop(self, ta, tb, stride=1.9, mix_=0.07, how=running, phase=0.0):
        self.runs.append((ta, tb, stride, mix_, how, phase))
        return self

    def trot(self, ta, tb, stride=0.9, mix_=0.12):
        return self.gallop(ta, tb, stride, mix_, trotting)

    def solved(self, fps=FPS):
        """(first frame, places of the ground (T, 7), bones' places, turns, scales)."""
        i0, i1 = int(np.floor(self.t0 * fps)), int(np.ceil(self.t1 * fps))
        t = np.arange(i0, i1 + 1) / fps

        def way(rows):
            rows = sorted(rows, key=lambda r: r[0])
            x = np.repeat(rows[0][1][None], len(t), 0)
            for (a, u, _), (b, v, e) in zip(rows[:-1], rows[1:]):
                r = EASE[e](np.clip((t - a) / max(b - a, 1e-9), 0, 1))[:, None]
                x = np.where((t >= a)[:, None], u + (v - u) * r, x)
            return x
        place = way(self.places)
        keys = self.keys or [(self.t0, {k: np.array(v, float) for k, v in STAND.items()}, "io")]
        c = {k: way([(a, p[k], e) for a, p, e in keys]) for k in SIZE}
        for ta, tb, stride, soft, how, first in self.runs:
            step = np.linalg.norm(np.diff(place[:, [0, 2]], axis=0), axis=1) / place[1:, 6]
            gone = np.r_[0, np.cumsum(step)]
            gone = gone - np.interp(ta, t, gone)
            r = how(first + gone / stride, stride)
            k = np.clip(np.minimum((t - ta) / soft + (ta <= self.t0), (tb - t) / soft + (tb >= self.t1)), 0, 1)[:, None]
            k = k * k * (3 - 2 * k)
            c = {n: c[n] * (1 - k) + r[n] * k for n in c}
        c["tail"] = c["tail"] + self.wag * np.stack([3 * np.sin(5.1 * t), 4 * np.sin(4.2 * t + 1), 9 * np.sin(3.4 * t)], 1)
        return i0, place, *solve(c, t)

    def go(self, c, mesh, fade=None, shade=0.55):
        """Into the clip; shade: the soft shadow it throws on the floor (0 none)."""
        i0, place, X, Q, S = self.solved()
        c.puppet(mesh, i0, place[:, :3], euler(place[:, [4, 3, 5]]), place[:, 6], X, smooth_all(Q), S, fade or [(self.t0, 1), (self.t1, 1)])
        if shade:
            from . import fx
            floor = place[:, 1].min()
            t = (i0 + np.arange(0, len(place), 2)) / FPS
            rows = [(float(a), (float(p[0]), float(floor + 0.004), float(p[2])), (0.26 * p[6] * (1 + 0.5 * (p[1] - floor)), 1, 0.52 * p[6] * (1 + 0.5 * (p[1] - floor))), (0, float(p[3]), 0), "lin") for a, p in zip(t, place[::2])]
            dim = [(float(a), float(shade * np.clip(1 - 1.4 * (p[1] - floor) / max(p[6], 0.1), 0, 1) * np.interp(a, [k[0] for k in (fade or [(0, 1)])], [k[1] for k in (fade or [(0, 1)])]))) for a, p in zip(t, place[::2])]
            c.fx(shadow(), *rows, fade=dim)
        return self


@once
def shadow():
    """A soft dark round on the floor, radius 1."""
    from .fx import lathe
    r = np.linspace(0.001, 1, 8)
    return lathe(np.c_[r, 0 * r], [np.r_[0.0, 0.002, 0.010, 0.9 * (1 - x * x) ** 1.5] for x in r], (0, 0, 0, 0.5), 28)


def smooth_all(Q):
    return np.stack([smooth_signs(Q[:, j]) for j in range(Q.shape[1])], 1)


__all__ = ["ARCH", "COATS", "CROUCH", "Cat", "FLY", "GATHER", "PUSH", "Part", "REACH", "SIT", "STAND", "STRIKE", "paw", "skin"]
