"""A face that lives: lids that close and a mouth that opens, laid on the modelled head and driven by morph weights (three.js and every glTF player know them).

Nothing is given by hand but the mouth of a head that has it painted (`FACE = dict(mouth=(x, y, width), brows={side: box}, lids=(high, low))`, lids: the two colours of an eye shadow): the opening of an eye is where the eyeball is seen in front of the
skin, the lid takes the skin's own colour from the edge it closes, and every step of its way lies on the eyeball."""
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, label, maximum_filter

from .glb import Part

STEPS = 3                                                                               # shapes between open and closed: a lid slides on a ball, a straight line would cut it
CELL = 0.0012
PROUD = 0.0022                                                                          # how far the lid lies in front of what it covers
INSIDE, TONGUE, TEETH = np.array([0.050, 0.006, 0.008]), np.array([0.60, 0.10, 0.10]), np.array([0.90, 0.86, 0.80])


class Front:
    """The head seen from its own front: u along the line of the eyes, w up, d towards the one who looks."""

    def __init__(self, eyes):
        a, b = (e.v[e.v[:, 2] > np.quantile(e.v[:, 2], 0.3)].mean(0) for e in eyes)      # right, left
        self.u = (b - a) / np.linalg.norm(b - a)                                        # a head that leans keeps its lean: lids and mouth follow the line of the eyes
        d = np.cross(self.u, [0, 1, 0])
        self.d = d / np.linalg.norm(d)
        self.w = np.cross(self.d, self.u)

    def flat(self, v):
        return np.stack([v @ self.u, v @ self.w, v @ self.d], -1)

    def back(self, p):
        return p[..., :1] * self.u + p[..., 1:2] * self.w + p[..., 2:] * self.d


def relief(parts, front, lo, hi):
    """Depth of the nearest surface on a grid of cells between two corners (u, w); -inf where there is none."""
    n = np.ceil((np.array(hi) - lo) / CELL).astype(int) + 1
    Z = np.full(n, -np.inf)
    for p in parts:
        q = front.flat(p.v)
        near = ((q[:, :2] > np.array(lo) - 0.02) & (q[:, :2] < np.array(hi) + 0.02)).all(1)
        T = q[p.f[near[p.f].all(1)]]
        for a in np.linspace(0, 1, 6):
            for b in np.linspace(0, 1 - a, 6):
                x = T[:, 0] * (1 - a - b) + T[:, 1] * a + T[:, 2] * b
                k = np.round((x[:, :2] - lo) / CELL).astype(int)
                ok = ((k >= 0) & (k < n)).all(1)
                np.maximum.at(Z, tuple(k[ok].T), x[ok, 2])
    return Z


def smooth(Z, reach=2, sigma=1.6):
    """A surface that lies on or in front of the relief, without its holes and steps."""
    hole = ~np.isfinite(Z)
    if hole.any():
        Z = Z[tuple(distance_transform_edt(hole, return_distances=False, return_indices=True))]
    return gaussian_filter(maximum_filter(Z, 2 * reach + 1), sigma)


def on(Z, lo, u, w):
    """The relief under the points (u, w), between cells."""
    x, y = (np.clip((q - o) / CELL, 0, m - 1.001) for q, o, m in ((u, lo[0], Z.shape[0]), (w, lo[1], Z.shape[1])))
    i, j = x.astype(int), y.astype(int)
    a, b = x - i, y - j
    return (Z[i, j] * (1 - a) + Z[i + 1, j] * a) * (1 - b) + (Z[i, j + 1] * (1 - a) + Z[i + 1, j + 1] * a) * b


def patch(name, front, Z, lo, u, shapes, colours, material):
    """A sheet of rows of points (u, w) laid on the relief: its first shape, and what the others add to it."""
    R, K = shapes[0].shape
    P = [front.back(np.stack([np.repeat(u[None], R, 0), w, on(Z, lo, np.repeat(u[None], R, 0), w) + PROUD], -1)).reshape(-1, 3) for w in shapes]
    i, k = (x.ravel() for x in np.meshgrid(np.arange(R - 1), np.arange(K - 1), indexing="ij"))
    f = np.concatenate([np.c_[i * K + k, (i + 1) * K + k, (i + 1) * K + k + 1], np.c_[i * K + k, (i + 1) * K + k + 1, i * K + k + 1]])
    last = P[-1].reshape(R, K, 3)
    n = np.cross(np.gradient(last, axis=1), np.gradient(last, axis=0)).reshape(-1, 3)
    out = 1 if np.median(n @ front.d) > 0 else -1
    n = n * out
    n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
    t = P[-1][f]
    if np.median(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) @ front.d) < 0:
        f = f[:, ::-1]
    p = Part(name, P[0], n, np.c_[colours.reshape(-1, 3), np.ones(R * K)], f, material)
    p.shapes = [q - P[0] for q in P[1:]]
    return p


def skin_round(head, others, front, u, w, a, b):
    """The colour of the skin that is seen all round an eye (centre u, w, half sizes a, b): not the skin under a helmet or a fringe, not the back of the head."""
    q = front.flat(head.v)
    r = np.hypot((q[:, 0] - u) / a, (q[:, 1] - w) / b)
    ring = np.flatnonzero((r > 1.2) & (r < 1.55))
    lo, hi = np.array([u - 1.6 * a, w - 1.6 * b]), np.array([u + 1.6 * a, w + 1.6 * b])
    Z = smooth(relief([head, *others], front, lo, hi), 1, 0.8)
    seen = ring[q[ring, 2] > on(Z, lo, q[ring, 0], q[ring, 1]) - 0.004]
    return np.median(head.c[seen if len(seen) > 50 else ring, :3], 0)


def lid(side, head, eye, near, others, front, lash, made_up=None):
    q = front.flat(eye.v)
    lo, hi = q[:, :2].min(0) - 0.012, q[:, :2].max(0) + 0.012
    ball, skin = relief([eye], front, lo, hi), relief([head], front, lo, hi)
    seen = np.isfinite(ball) & (ball > np.where(np.isfinite(skin), skin, -9))
    for p in near:                                                                      # the upper lashes go down with the lid: it starts above them
        if p.name.startswith("lash"):
            seen |= np.isfinite(relief([p], front, lo, hi))
    spots = label(seen)[0]
    seen = spots == np.bincount(spots[spots > 0]).argmax()                                # the eye itself, not a speck beside the nose
    columns = np.flatnonzero(seen.sum(1) > 3)
    a, b = columns[0], columns[-1]
    at = np.arange(a, b + 1)
    top = np.array([np.flatnonzero(seen[i])[-1] if seen[i].any() else np.nan for i in at], float)
    low = np.array([np.flatnonzero(seen[i])[0] if seen[i].any() else np.nan for i in at], float)
    top, low = (gaussian_filter1d(np.interp(at, at[np.isfinite(x)], x[np.isfinite(x)]), 2.5, mode="nearest") * CELL + lo[1] for x in (top, low))
    u = np.linspace(a - 1.5, b + 1.5, 40)
    under = max(0.0022, 0.045 * np.median(top - low))                                   # a large eye has a wide white rim: the closed lid covers it too
    top, low = (np.interp(u, at, x) for x in (top + 0.0022, low - under))
    u = u * CELL + lo[0]
    v = np.r_[np.linspace(0, 1, 15) ** 0.9, 1.035, 1.07][:, None] / 1.07
    ways = [top + (low - top) * v * s for s in np.linspace(0, 1, STEPS + 1)]
    Z = smooth(relief([head, eye, *near], front, lo, hi))
    c = np.repeat(np.repeat(skin_round(head, others, front, (u.min() + u.max()) / 2, (top.max() + low.min()) / 2, np.ptp(u) / 2, (top.max() - low.min()) / 2)[None, None], len(v), 0), len(u), 1)
    c *= (0.90 + 0.10 * np.sin(np.pi * np.clip(v[:, :, None], 0, 1)))                   # a little darker where it meets the face
    if made_up is not None:                                                             # eye make-up: a shut lid shows more of it, not bare skin
        c = np.stack([np.interp(v[:, 0], (0, 0.45, 1), (a_, a_, b_)) for a_, b_ in zip(*made_up)], -1)[:, None] * np.ones((1, len(u), 1))
    c[-3:] = lash                                                                       # the lashes of a closed eye: a dark line at its lower edge
    return patch("face_lid_" + side, front, Z, lo, u, ways, c, head.material)


def mouth(head, near, front, at, wide):
    u0, w0 = at
    half = 0.5 * wide
    lo, hi = np.array([u0 - half - 0.02, w0 - 1.7 * wide]), np.array([u0 + half + 0.02, w0 + 0.7 * wide])
    Z = smooth(relief([head, *near], front, lo, hi), 3, 2.5)
    x = np.linspace(-1, 1, 49)
    round_ = np.sqrt(np.clip(1 - x * x, 0, 1))
    top, low = w0 + 0.12 * wide * round_ ** 0.8, w0 - 0.62 * wide * round_ ** 0.75
    v = np.linspace(0, 1, 27)[:, None]
    ways = [w0 + (top - w0 + (low - top) * v) * s for s in np.linspace(0, 1, STEPS + 1)]
    r = np.hypot(x[None] / 0.62, (v - 1.05) / 0.44)
    c = np.repeat(np.repeat(INSIDE[None, None], 27, 0), 49, 1)
    blend = lambda c, k, paint: c + (paint - c) * np.clip(k, 0, 1)[:, :, None]
    c = blend(c, (1 - r) * 5, TONGUE)
    c = blend(c, np.minimum((0.21 - v) * 25, (0.72 - np.abs(x[None])) * 12), TEETH)
    c = blend(c, np.maximum(np.abs(x[None]) ** 24, np.maximum((0.035 - v) * 60, (v - 0.965) * 60)), INSIDE * 0.7)
    return patch("face_mouth", front, Z, lo, u0 + half * x, ways, c, head.material)


def brow(p, side, head, front):
    """A brow that is a part of its own learns two shapes: a frown (its inner end down and in) and a surprise (all of it up), both kept on the forehead."""
    q = front.flat(p.v)
    a, b = q[:, 0].min(), q[:, 0].max()
    L = b - a
    s = (b - q[:, 0]) / L if side == "r" else (q[:, 0] - a) / L                          # 0 beside the nose, 1 at the temple
    lo, hi = q[:, :2].min(0) - 0.4 * L, q[:, :2].max(0) + 0.4 * L
    Z = smooth(relief([head], front, lo, hi), 2, 2.0)
    inwards = 1 if side == "r" else -1
    p.shapes = []
    for du, dw in ((0.07 * inwards * (1 - s), -0.17 * (1 - s) ** 1.3 + 0.05 * s), (0 * s, 0.17 * (1 - 0.35 * np.abs(2 * s - 0.9)))):
        u, w = q[:, 0] + du * L, q[:, 1] + dw * L
        r = np.stack([u, w, q[:, 2] + on(Z, lo, u, w) - on(Z, lo, q[:, 0], q[:, 1])], -1)
        p.shapes.append(front.back(r) - p.v)
    p.name = "face_brow_" + side
    return p


def painted_brow(head, side, box, front):
    """A brow that is only colour on the head: the skin it is painted on becomes a sheet of its own, a hair in front of the head, that slides inside and is still at its edge.
    box: (x0, y0, x1, y1) round the brow, read on the file."""
    at = np.array([(x, y) for x in box[::2] for y in box[1::2]], float)
    near = head.v[:, 2] > np.quantile(head.v[:, 2], 0.6)
    p = np.array([head.v[near][np.linalg.norm(head.v[near][:, :2] - a, axis=1).argmin()] for a in at])
    c = front.flat(p)
    lo, hi = c[:, :2].min(0), c[:, :2].max(0)
    L = hi[0] - lo[0]
    soft = np.array([0.22 * L, 0.26 * L])
    q = front.flat(head.v)
    out = np.max(np.maximum(lo - q[:, :2], q[:, :2] - hi) / soft, 1)                     # 0 on the brow's box, 1 at the end of the sheet
    k = (out < 1.0) & (q[:, 2] > c[:, 2].min() - 0.02)
    keep = k[head.f].all(1)
    f = head.f[keep]
    ids, f = np.unique(f, return_inverse=True)
    v, n, q, w = head.v[ids], head.n[ids], q[ids], np.clip(1 - np.maximum(out[ids], 0), 0, 1)
    w = w * w * (3 - 2 * w)
    s = np.clip((hi[0] - q[:, 0]) / L if side == "r" else (q[:, 0] - lo[0]) / L, 0, 1)
    sheet = Part("face_brow_" + side, v + 0.0008 * n, n, head.c[ids], f.reshape(-1, 3), head.material)
    m = 0.06 * L
    Z = smooth(relief([head], front, lo - soft - m, hi + soft + m), 1, 1.0)
    lo = lo - soft - m
    inwards = 1 if side == "r" else -1
    sheet.shapes = []
    for du, dw in ((0.05 * inwards * (1 - s), -0.15 * (1 - s) ** 1.3 + 0.03 * s), (0 * s, 0.13 * (1 - 0.35 * np.abs(2 * s - 0.9)))):
        u, y = q[:, 0] + w * du * L, q[:, 1] + w * dw * L
        r = np.stack([u, y, q[:, 2] + on(Z, lo, u, y) - on(Z, lo, q[:, 0], q[:, 1])], -1)
        sheet.shapes.append(front.back(r) - v)
    return sheet


def brow_weights(b):
    """b: -1 a frown, 1 surprise."""
    return np.clip(np.stack([-b, b], 1), 0, 1.3)


def parts(model, given):
    """Lids, brows and mouth of a model; none when its eyes are not parts of their own."""
    named = {p.name: p for p in model.parts}
    if not {"head", "eye_l", "eye_r"} <= set(named):
        return []
    head, eyes = named["head"], [named["eye_r"], named["eye_l"]]
    front = Front(eyes)
    others = [p for p in model.parts if p.name not in ("head", "eye_l", "eye_r") and p.v[:, 1].max() > np.median(eyes[0].v[:, 1])]
    out = []
    for side, eye in zip("rl", eyes):
        near = [named[k + side] for k in ("lash_", "lashes_", "crease_") if k + side in named]
        lash = np.median(near[0].c[:, :3], 0) if near and near[0].name.startswith("lash") else np.array([0.012, 0.006, 0.005])
        out.append(lid(side, head, eye, near, others, front, lash, given.get("lids")))
    for side in "rl":
        if "brow_" + side in named:                                                     # it leaves the figure's own parts: the head carries it
            model.parts.remove(named["brow_" + side])
            out.append(brow(named["brow_" + side], side, head, front))
        elif side in given.get("brows", {}):
            out.append(painted_brow(head, side, given["brows"][side], front))
    if "mouth" in given:
        x, y, wide = given["mouth"]
        k = np.linalg.norm(head.v[:, :2] - [x, y], axis=1) + (head.v[:, 2] < 0)
        at = front.flat(head.v[[k.argmin()]])[0, :2]
        out.append(mouth(head, [], front, at, wide))
    elif "mouth" in named:
        q = front.flat(named["mouth"].v)
        out.append(mouth(head, [named["mouth"]], front, ((q[:, 0].min() + q[:, 0].max()) / 2, np.median(q[:, 1])), 1.02 * np.ptp(q[:, 0])))
    return out


def weights(s):
    """How much of each shape when the thing is closed (or opened) to s, 0-1."""
    s = np.clip(np.asarray(s, float), 0, 1)[:, None] * STEPS
    return np.clip(1 - np.abs(s - np.arange(1, STEPS + 1)), 0, 1)


def acting(c, t):
    """(lids, mouth, brows) of a clip, a frame, from what it already says: eyes narrow and brows draw together at the sign, a shout on every blow, eyes shut and brows up when
    struck. Lids also blink by themselves. Lids and mouth 0-1; brows -1 a frown, 1 surprise."""
    lids, voice, brows = np.zeros(len(t)), np.zeros(len(t)), np.zeros(len(t))
    to = lambda x, goal, *keys: x + (goal - x) * np.interp(t, [k[0] for k in keys], [k[1] for k in keys])
    on_ = lambda x, *keys: np.maximum(x, np.interp(t, [k[0] for k in keys], [k[1] for k in keys]))
    for i, (a, b) in enumerate(c.active):
        big = 1.0 if i == len(c.active) - 1 else 0.6
        b = min(b, a + 0.9)
        lids = on_(lids, (a - 0.40, 0), (a - 0.15, 0.34), (b, 0.34), (b + 0.35, 0))
        voice = on_(voice, (a - 0.10, 0), (a + 0.03, big), (b + 0.08, big), (b + 0.32, 0))
        brows = to(brows, -big, (a - 0.45, 0), (a - 0.15, 0.8), (a, 1), (b, 1), (b + 0.45, 0))
    if c.kind in ("hit", "down"):
        brows = to(brows, 1.0, (0, 0), (0.06, 1), (0.40, 1), (0.60, 0))
        brows = to(brows, -0.7, (0.55, 0), (0.70, 1), (c.length - 0.45, 1), (c.length - 0.15, 0))
        lids, voice = on_(lids, (0, 0), (0.07, 1), (0.36, 1), (0.55, 0)), on_(voice, (0, 0), (0.07, 0.75), (0.30, 0.6), (0.50, 0))
    if c.kind == "victory" and c.events:
        a = c.events[0]["t"]
        brows = to(brows, 0.9, (a - 0.1, 0), (a + 0.1, 1), (a + 1.0, 1), (a + 1.4, 0))
        lids, voice = on_(lids, (a, 0), (a + 0.12, 0.30), (a + 1.0, 0.30), (a + 1.3, 0)), on_(voice, (a - 0.05, 0), (a + 0.12, 0.8), (a + 0.9, 0.7), (a + 1.2, 0))
    landed = [e for e in c.events if e["kind"] == "land" and e["power"] >= 0.5]
    if c.kind == "entrance" and landed:
        a = max(landed, key=lambda e: e["power"])["t"]
        lids = on_(lids, (a - 0.3, 0.3), (a, 1), (a + 0.45, 1), (a + 0.60, 0.25), (a + 1.2, 0))                  # lands with closed eyes, opens them on the public
    if c.loop:                                                                          # a thought now and then
        brows = to(brows, 0.45, (2.0, 0), (2.25, 1), (2.8, 1), (3.1, 0))
    for a in (1.3, 3.55) if c.loop else (c.length - 0.55,):
        lids = on_(lids, (a, 0), (a + 0.07, 1), (a + 0.11, 1), (a + 0.22, 0))
    way = lambda n: np.interp(t, [k[0] for k in c.looks[n]], [k[1] for k in c.looks[n]]) if n in c.looks else 0 * t
    lids, voice, brows = np.maximum(lids, way("lids")), np.maximum(voice, way("mouth")), np.clip(brows + way("brows"), -1, 1)
    ends = np.clip(np.minimum(t, t[-1] - t) / 0.12, 0, 1) if c.kind != "entrance" else np.clip((t[-1] - t) / 0.12, 0, 1)
    return lids * ends, voice * ends, brows * ends
