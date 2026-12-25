"""A head drawn from its own outlines: smooth by construction, no volume to swell where no drawing looked.

Every row (height z) is one closed curve: half an ellipse in front, straight sides, half an ellipse behind. Its half width comes from the face, its
front from the profile set back to its true angle (`morpho.angles`), its back from the skull or, below the ears, from the underside of the jaw. What
stands on the middle line (forehead, muzzle, chin) is a push of that surface which dies away sideways; only the nose is a volume of its own.
A cast module fills ROWS, LINE and the lips, then sets `head.SHAPE = oval.shape`.
"""
import numpy as np

from . import head
from .kit import bump, cone, ell, pchip, smooth01, ssub, sun

# z: half width, front (without nose, lips, chin), where the front's curve ends, where the back's begins, back
ROWS = {}                     # and "square": 2, the front is an ellipse; more, fuller cheeks between the front and the side
LINE = []                     # the middle line's front, without the nose: z, y, how far sideways it is felt
CROWN = ((0, 108, 78), (119, 136, 138), 78, 140)      # the skull's top is an ellipsoid (centre, radii): from which row it comes in, where it rules alone
NOSE = {}                     # bridge ((a), (b), ra, rb), tip (centre, radii), wing (centre, radii), nostril (centre, radii); "soft": how far bridge, wings and nose melt into what is under them
CHEEK = ()                    # soft apples between the front and the side, where no outline of the sheet looks: ((x, z), (reach x, z), how far out)
LIPS = {}                     # curves x -> z: "top", "seam", "low"; "bulge" (upper, lower)
NECK = ((0, 110, -60), (0, 106, -262), 57, 59)
NECK_FLAT = 1.0               # over 1: the neck is narrower from the side than from the front
CHEST = ((0, 112, -240), (108, 62, 66))
FOLD = ()                     # the line from the nose's wing to beside the mouth: points (x, z), depth
RELIEF = {}                   # what image-to-3D heads agree on between the outlines (morpho.prior --teach): x0, z0, step, rows of y offsets, + = forward
FLAT = 90.0                    # the widest half width whose flat side still measures true distances: under it, whatever grows on the side comes out too thick
_T = {}


def table(name):
    """A row table read finely once: np.interp of it is fast and as smooth as the pchip it samples."""
    src = ROWS[name] if name in ROWS else [(q[0], q[1 if name == "line" else 2]) for q in LINE]
    key = (name, tuple(map(tuple, src)))
    if key not in _T:
        a = np.array(sorted(src), float)
        z = np.unique(np.r_[np.arange(a[0, 0], a[-1, 0], 0.5), a[-1, 0]])
        _T[key] = z, pchip(a[:, 0], a[:, 1], z)
    return _T[key]


def row(name, z):
    return np.interp(z, *table(name))


def section(x, y, z):
    """1 on the surface, less inside."""
    w, f, yf, yb, b = [row(n, z) for n in ("width", "front", "from", "to", "back")]
    e, n = np.maximum(yf - y, 0) / np.maximum(yf - f, 0.5), row("square", z)
    u = np.abs(x) / np.maximum(w, 0.5)
    return np.where(y < yf, (u ** n + e ** n + 1e-12) ** (1 / n), np.hypot(u, np.maximum(y - yb, 0) / np.maximum(b - yb, 0.5)))


def base(x, y, z):
    """The bare oval as a distance (first order), with the middle line's push."""
    push = lambda y, z: y + (row("front", z) - row("line", z)) * np.exp(-(x / row("reach", z)) ** 2) * smooth01((95 - y) / 70)
    lo, hi = table("width")[0][[0, -1]]
    c = np.clip(z, lo + 0.6, hi - 0.6)
    h = 1.0
    s = section(x, push(y, c), c)
    gx = (section(x + h, push(y, c), c) - s) / h
    gy = (section(x, push(y + h, c), c) - s) / h
    gz = (section(x, push(y, np.minimum(c + h, hi)), np.minimum(c + h, hi)) - section(x, push(y, c - h), c - h)) / (np.minimum(c + h, hi) - c + h)
    d = (s - 1) / np.maximum(np.sqrt(gx ** 2 + gy ** 2 + gz ** 2), 1 / FLAT)
    pole = 0.5 * (np.hypot(x, y - 9) - 6 - 10 * np.sqrt(np.maximum(z - lo, 0)))                                              # first order is wrong far beside it
    d += smooth01((lo + 40 - z) / 30) * (np.maximum(d, pole) - d)                                                            # faded: a step here is a crease on the throat
    d = np.where(z < lo, np.hypot(np.maximum(d, 0), z - c), d)
    w = smooth01((z - CROWN[2]) / (CROWN[3] - CROWN[2]))                       # the hair is the skull grown by a distance: its top must be a true one
    return d if not np.any(w) else d + w * (ell(np.stack([x, y, z], 1), *CROWN[:2]) - d)


def lips(x, z):
    """How far the lips stand out of the skin, from their drawn outline; the seam between them and the pits at its ends."""
    at = lambda k: np.interp(x, *_curve(k))
    top, seam, low = at("top"), at("seam"), at("low")
    end = LIPS["seam"][-1][0]
    fade = np.sqrt(np.clip(1 - (x / end) ** 2, 0, 1))
    roll = lambda t: np.where((t > 0) & (t < 1), (4 * np.clip(t, 0, 1) * (1 - np.clip(t, 0, 1))) ** 0.95, 0)
    up, lo = LIPS["bulge"]
    h = up * roll((z - seam) / np.maximum(top - seam, 0.5)) * (z >= seam) + lo * roll((seam - z) / np.maximum(seam - low, 0.5)) * (z < seam)
    h = h * fade + 0.35 * bump(z - top - 0.6, 1.8) * fade                                        # the fine ridge round the upper lip
    h -= 1.7 * bump(z - seam, 1.5) * smooth01((end + 1 - x) / 6) + 1.7 * bump(np.hypot(x - end, z - seam), 4.5)
    return h


def _curve(k):
    key = (k, tuple(LIPS[k]))
    if key not in _T:
        a = np.array(LIPS[k], float)
        x = np.linspace(0, a[-1, 0], 200)
        _T[key] = x, pchip(a[:, 0], a[:, 1], x)
    return _T[key]


def ground(x, z):
    """The learnt relief at (|x|, z), smooth."""
    from scipy.ndimage import map_coordinates, zoom
    g = np.array(RELIEF["rows"], float)
    key = ("relief", hash(g.tobytes()))
    if key not in _T:
        _T[key] = zoom(np.pad(g, 1, mode="edge"), 6, order=3, grid_mode=True, mode="nearest")
    q = [(v - v0) / RELIEF["step"] for v, v0 in ((z, RELIEF["z0"]), (x, RELIEF["x0"]))]
    return map_coordinates(_T[key], [(v + 1.5) * 6 - 0.5 for v in q], order=1, mode="nearest")


def shape(P, detail=True, lids=True):
    """The whole head but the ears."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    Q = np.stack([x, y, z], 1)
    d = base(x, y, z)
    for (cx, cz), (rx, rz), out in CHEEK:
        d -= out * np.exp(-((x - cx) / rx) ** 2 - ((z - cz) / rz) ** 2) * smooth01((70 - y) / 50)
    a, b, c, e = NOSE["bridge"]
    k = NOSE.get("soft", (22, 13, 9))
    d = sun(d, cone(Q, a, b, c, e), k[0])
    n = sun(ell(Q, *NOSE["tip"]), ell(Q, *NOSE["wing"]), k[1])
    d = sun(d, n, k[2])
    y0 = NECK[0][1]
    d = sun(d, cone(np.stack([x, y0 + (y - y0) * NECK_FLAT, z], 1), *NECK), 14)
    d = sun(d, ell(Q, *CHEST), 30)
    if RELIEF:
        near = (y < 60) & (z > -140) & (z < 110) & (x < 115)
        d[near] -= ground(x[near], z[near]) * smooth01((60 - y[near]) / 30)
    if detail:
        d = ssub(d, ell(Q, *NOSE["nostril"]), 2.5)
        d = ssub(d, cone(Q, (0, row("line", -73) - 6.0, -73), (0, row("line", -84) - 6.6, -84), 5.5, 6.5), 4)     # philtrum
        near = (x < LIPS["seam"][-1][0] + 8) & (z > -125) & (z < -75) & (y < 25)
        d[near] -= lips(x[near], z[near])
        if FOLD:
            near = (y < 40) & (z < -45) & (z > -125) & (x < 95)
            a, k = np.array(FOLD[0], float), FOLD[1]
            fx = np.interp(-z[near], -a[:, 1], a[:, 0])
            d[near] += k * bump(x[near] - fx, 7) * smooth01((a[0, 1] + 3 - z[near]) / 8) * smooth01((z[near] - a[-1, 1] + 3) / 10)
    return head.open_lids(d, Q, detail) if lids else d
