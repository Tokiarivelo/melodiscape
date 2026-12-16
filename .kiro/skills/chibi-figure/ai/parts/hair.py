"""Hair modeller: where the hair covers the skull (the hairline all around) and how thick it stands.

measure(g): the hairline as a head share at the front (face panel hairline), the sides (ear top) and the back (the
profile's nape); the thickness at the sides (temple hair minus the cheek line, face panel) and at the front (fringe
front minus forehead, profile), clipped to 0.03-0.10 head. split(): skull = outer - thickness x cover; hair = the
shell between them, a part of its own (its own mesh, colour and, later, curls).
"""
import numpy as np

from .util import smoothstep


def measure(g):
    fr_ = int(g.f_top + (g.ear_top_f - 0.03) * g.fhh)
    c = np.flatnonzero(g.fm[fr_])
    sil = max(g.cx - c[0], c[-1] + 1 - g.cx) / g.fhh
    t_side = float(np.clip(sil - g.cheek, 0.03, 0.10))
    s_hl = g.f2p(g.hairline_f)
    f_hair = float(np.interp(s_hl - 0.03, g.S, g.ffs))
    f_skin = float(np.interp(s_hl + 0.05, g.S, g.ffs))
    t_front = float(np.clip(f_hair - f_skin, 0.02, 0.08))
    s_eye = g.ps(g.P["eye"])
    brow = s_eye - 0.07
    x_f = float(np.interp(brow, g.S, g.ffs))
    mid = (g.S > 0.25) & (g.S < 0.6)
    x_b = float(np.nanmin(g.fb[mid])) + t_side
    w_t = float(np.interp(brow, g.S, g.W))                  # head half-width at the brow (temple skin there)
    s_w = g.S[(g.S > 0.2) & (g.S < brow)]
    w_max = float(np.max(np.interp(s_w, g.S, g.W))) - t_side if len(s_w) else w_t
    cr = {"x0": (x_f + x_b) / 2, "rx": (x_f - x_b) / 2 + 0.01, "ry": max(w_max, w_t - 0.01),
          "z0": 1 - brow, "rz": (1 - t_front) - (1 - brow)}
    # the forehead's skin under the fringe: the profile's front where it shows skin (below the fringe), above it the
    # cranium's front (the profile's front there is the fringe, standing off by its thickness)
    from .util import FA, smooth1
    skin_f = np.full(len(g.S), np.nan)
    for i, r in enumerate(g.rows):
        if g.S[i] < brow:
            c = np.flatnonzero((g.pk[r] == FA.SKIN) & g.pm[r])
            if len(c) and abs(g.px(c[0]) - g.ffs[i]) < 0.01:
                skin_f[i] = g.ffs[i]                             # the profile's front is skin here
    ok = np.flatnonzero(np.isfinite(skin_f))
    s_sk = float(g.S[ok[0]]) if len(ok) else brow               # the highest row whose front is skin
    zc = ((1 - g.S) - cr["z0"]) / cr["rz"]
    crf = cr["x0"] + cr["rx"] * np.clip(1 - np.abs(zc) ** 2.3, 0, 1) ** (1 / 2.3)
    k_ = float(np.interp(s_sk, g.S, g.plane)) - float(np.interp(s_sk, g.S, crf))   # cranium met without a step
    above = smoothstep((s_sk - g.S) / 0.06)
    g.plane_skin = smooth1(np.where(g.S < s_sk + 0.06, (1 - above) * g.plane + above * np.minimum(g.plane, crf + k_),
                                    g.plane), 2.0)
    g.plane_skin[g.S >= s_sk + 0.06] = g.plane[g.S >= s_sk + 0.06]
    g.hair = {"brow": brow, "cr": cr, "skin_top": s_sk, "line_front": s_hl, "line_side": g.f2p(g.ear_top_f) - 0.01, "line_back": g.s_nape,
              "t_front": t_front, "t_side": t_side, "t_back": t_side, "soft": 0.02}
    return g.hair


def _azimuth(X, Y):
    return np.degrees(np.arctan2(np.abs(Y), X))                 # 0 front, 90 side (the ear), 180 back


def line(g, X, Y, front=None, s=None):
    """Where the skin can be trusted on the outer surface, as a share by azimuth: in front the brow (the fringe hangs
    over the forehead down to it), the hairline over the temple to the ear top, over the ear, then down behind it
    to the nape (the back hair covers the whole back of the head). With the measured hairlines (hairline.py) and s
    given: in front the face panel's hairline column by column, on the sides the profile panel's hair mask itself,
    behind the nape; returned as the equivalent line (s + the hair margin)."""
    h = g.hair
    th = _azimuth(X, Y)
    f = h["brow"] if front is None else front
    knots = [0, 30, 80, 100, 120, 180]
    vals = [f, f + 0.5 * (h["line_side"] - f), h["line_side"],
            h["line_side"], h["line_back"], h["line_back"]]
    base = np.interp(th, knots, vals)
    if s is None or getattr(g, "hair_sd_p", None) is None:
        return base
    from .hairline import side_margin
    a_front = (np.interp(np.abs(Y), h["hl_y"], h["hl_s"]) if (front is not None and h.get("hl_y")) else f) - s
    a_side = side_margin(g, X, s)
    a_back = h["line_back"] - s
    wf = smoothstep((55.0 - th) / 30.0)
    wb = smoothstep((th - 125.0) / 30.0)
    a = wf * a_front + wb * a_back + (1 - wf - wb) * a_side
    return s + a


def cover(g, X, Y, s, hair_line=False, inset=0.0):
    """0..1: how much the hair covers the skull here (hair_line: the hair's own edge, not the skin line)."""
    ln = line(g, X, Y, front=g.hair["line_front"] if hair_line else None, s=s)
    return smoothstep((ln - inset - s) / g.hair["soft"] + 0.5)


def thickness(g, X, Y, s, front=None):
    """The hair's thickness: front, side and back measures by azimuth, from nothing at the skin line to the full
    measure 0.10 head above it."""
    h = g.hair
    th = _azimuth(X, Y)
    full = np.interp(th, [0, 90, 180], [h["t_front"], h["t_side"], h["t_back"]])
    return full * smoothstep((line(g, X, Y, front=front, s=s) - s) / 0.10)


def cranium(g, X, Y, s):
    """The bald cranium imagined under the hair: a superellipsoid (n 2.3); front = the face's front at the brow,
    back = the back of the hair minus its thickness, half-width = the temple skin (cheek line), top = the hair top
    minus the front thickness, centre height = the eye row."""
    c = g.hair["cr"]
    n = 2.3
    r = (np.abs((X - c["x0"]) / c["rx"]) ** n + np.abs(Y / c["ry"]) ** n
         + np.abs(((1 - s) - c["z0"]) / c["rz"]) ** n) ** (1 / n)
    return (1 - r) * min(c["rx"], c["ry"], c["rz"])


def _curl_seeds(g, cell, seed=8):
    """One curl centre per cell of a jittered lattice over the head (fixed seed: the same curls every build)."""
    key = (cell, seed)
    if getattr(g, "_curls", (None,))[0] != key:
        from scipy.spatial import cKDTree
        rng = np.random.default_rng(seed)
        ax = [np.arange(lo, hi + cell, cell) for lo, hi in ((-0.6, 0.6), (-0.55, 0.55), (-0.1, 1.1))]
        P = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
        P = P + rng.uniform(-0.35, 0.35, P.shape) * cell
        g._curls = (key, P, cKDTree(P))
    return g._curls[1], g._curls[2]


CURL_AMP = 0.026      # a curl's height, head units (the reference's ring curls stand 0.02-0.03 proud)
CURL_CELL = 0.078     # a curl's spacing (the reference's curls are 0.06-0.09 head across)


def curls(g, X, Y, s, amp=None, cell=None):
    """Sculpted curls, a relief in head units (mean about 0) on the hair's surface: each curl a rounded dome (its own
    volume, highest at its centre, a round dome of 0.6 cell radius over the nearest seed), with a
    ring groove wound round its centre (a ring curl seen end on), faded out toward the hairline. Domes, not a bumpy
    cap: at 0.014 head with a linear edge the hair read as a smooth helmet and its outline never broke into curls."""
    amp = CURL_AMP if amp is None else amp
    cell = CURL_CELL if cell is None else cell
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    s = np.broadcast_to(np.asarray(s, float), X.shape)
    q = np.stack([X.ravel(), Y.ravel(), 1 - s.ravel()], 1)
    P, tree = _curl_seeds(g, cell)
    d, j = tree.query(q, k=2)
    f1, f2 = d[:, 0], d[:, 1]
    c = P[j[:, 0]]
    n0 = c - np.array([0.0, 0.0, 0.45])                       # the head's outward direction at the curl
    n0 /= np.maximum(np.linalg.norm(n0, axis=1, keepdims=True), 1e-9)
    e1 = np.cross(n0, [0.0, 0.0, 1.0])
    e1 /= np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-9)
    e2 = np.cross(n0, e1)
    v = q - c
    th = np.arctan2((v * e2).sum(1), (v * e1).sum(1))
    # a round dome of a fixed radius (0.6 cell): a dome falling to the Voronoi edge drew polygons (cobblestones)
    rel = f1 / (0.6 * cell)
    dome = np.sqrt(np.clip(1 - rel ** 2, 0, 1))
    ring = 0.5 + 0.5 * np.cos(2 * np.pi * f1 / (0.3 * cell) - th)    # the strand wound round the centre
    r = amp * (dome * (0.7 + 0.3 * ring) - 0.5)               # mean about 0 over a cell
    lh = line(g, X, Y, front=g.hair["line_front"], s=s)
    # faded out over 0.025 head above the hairline in front (over 0.06 the fringe's edge was a smooth band, a
    # headband round the forehead), 0.015 on the sides: the hair's edge breaks into curls, not a smooth shelf
    fade = np.interp(_azimuth(X, Y), [0, 40, 70, 120, 150, 180], [0.025, 0.025, 0.015, 0.015, 0.03, 0.03])
    return (r.reshape(X.shape)) * smoothstep((lh - s) / fade)


def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return a * h + b * (1 - h) + k * h * (1 - h)


def split(g, m_outer, X, Y, s, m_skin=None, curl=True):
    """(skull margin, hair margin). Skull = the cranium smoothly united with the skin surface (m_skin, the outer head
    narrowed at the temples; m_outer if not given) below the skin line (face, temples, neck); hair = what the outer
    surface holds beyond the skull above the skin line."""
    if m_skin is None:
        m_skin = m_outer
    # the skin is trusted down from the face panel's hairline (the forehead under the fringe is m_skin's skin plane;
    # trusted only from the brow, the cranium made the forehead a hollow between the temples)
    lh = line(g, X, Y, front=g.hair["line_front"], s=s)
    m_lower = np.minimum(m_skin, (s - lh) * 0.25)
    H = cover(g, X, Y, s, hair_line=True)
    t = np.maximum(thickness(g, X, Y, s, front=g.hair["line_front"]), 0.004) * H
    # wherever the hair covers the skull, the skull stays at least t_min under the outer surface, so the hair shell is
    # never too thin to mesh and no bare scalp shows through it ("skin in the hair")
    # (faded in over 0.06 head above the hairline: at full depth right at the edge it left a 0.02 cliff round the face)
    Hh = smoothstep((lh - s) / 0.06)
    m_skull = np.minimum(smax(cranium(g, X, Y, s), m_lower, 0.06),
                         np.minimum(m_skin, m_outer - np.maximum(np.maximum(t, 0.004), g.hair.get("t_min", 0.022) * Hh)))
    # the hair: beyond the skull, above the skin line, and only where it is thicker than 0.012 (a thinner shell
    # meshes as a ragged fringe; the photo paints the skull there)
    # the hair stops at the face panel's hairline in front: between it and the brow, the profile's fringe overhangs
    # a forehead the face panel shows bare, so that overhang is dropped and the cranium is the forehead
    m_hair = np.minimum(np.minimum(m_outer, 0.006 - m_skull), (lh + 0.02 - s) * 0.5)
    m_hair = np.minimum(m_hair, m_outer - m_skull - 0.008)
    # the hair thins toward its edge (0.012 at the hairline, its full thickness 0.08 head above it): no shelf
    th = _azimuth(X, Y)
    full = np.interp(th, [0, 90, 180], [g.hair["t_front"], g.hair["t_side"], g.hair["t_back"]])
    # far from the edge the cap grows away (it bound where the cranium sits deep: the hair's surface switched between
    # the outer head and skull + T, two almost parallel surfaces, and drew rings above the ear and a ledge on top)
    # on the sides (the side hair beside the temples, 0.1 thick) the hair starts 0.018 thick at its edge and ramps over
    # 0.11 head: from 0.008 (thinner than a voxel, not meshed) the side hair in front of the ear was the skull painted
    # dark, smooth, under a ledge where the hair became thick enough; over 0.08 its underside stood as a square shelf
    ramp = np.interp(th, [0, 45, 70, 120, 150, 180], [0.08, 0.08, 0.11, 0.11, 0.08, 0.08])
    t0 = np.interp(th, [0, 45, 70, 120, 150, 180], [0.008, 0.008, 0.018, 0.018, 0.012, 0.012])
    T = t0 + (full + 0.02 - t0) * smoothstep((lh - s) / ramp) + 0.5 * np.maximum(lh - s - ramp, 0)
    m_hair = np.minimum(m_hair, T + m_skull)
    if curl:
        # the curls on the hair's own surface (outer head or thin edge alike), scaled down where the hair is thin:
        # put on the outer head only, the thin side hair in front of the ear stayed smooth and met the curls at a step
        near = np.abs(m_hair) < 0.045
        if near.any():
            Tn = T[near] if np.ndim(T) else np.full(int(near.sum()), float(T))
            k = np.clip(Tn / 0.05, 0.3, 1.0)
            rel = curls(g, X[near], Y[near], s)
            # where the hair is thin (the fringe's edge) only the curls' domes, not their dips: the dips punched holes
            # through it to the skull
            w = np.clip((Tn - 0.015) / 0.03, 0, 1)
            rel = w * rel + (1 - w) * np.maximum(rel, 0)
            m_hair = m_hair.copy()
            m_hair[near] = m_hair[near] + rel * k
    return m_skull, m_hair
