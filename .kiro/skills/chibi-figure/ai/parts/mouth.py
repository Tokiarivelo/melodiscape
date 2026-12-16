"""Mouth modeller: the lips as their own volume plus their sub-voxel detail, measured on both panels.

1. lines(): the lip line on each panel, for the warp profile -> face (sheet.measure): on the profile, the dent between
   the two lips' fronts (the grid's mouth landmark can sit on the lower lip: a lip line 0.02 head off put the profile's
   lips above the face's); on the face, the darkest row inside the lips.
2. measure(g): on the profile's front line, the subnasale (deepest point between the nose and the upper lip), the
   upper and lower lips' fronts and the mentolabial sulcus (deepest point under the chord lower lip -> chin). The skin
   under the lips is the chord subnasale -> sulcus: it replaces the ridge there (the ridge carried the lips as a
   gaussian across the face: a blob, no lip shape), and the profile's lips over that chord become the protrusion per
   row. On the face panel: the lips' mask (redder than the skin, dark corners, closed, made symmetric), per column its top, line and bottom, per row
   its half-width, all in profile shares.
3. relief(): the lips' volume in the margin field, protrusion(s) x (1 - (|y| / 1.5 half-width(s))^2)^2: the profile's
   lips come forward across the face's lips, rounding off past the corners without a wall.
4. detail_mesh(): what the voxels cannot hold (a groove under 0.01 head is blurred away at res 200): the skull mesh is
   refined around the mouth (conforming 1-to-4 splits, volume.refine) and displaced along its normals by the
   vermilion border's roll, the mouth-line groove (the face's line per column) with pits at the corners, and the
   philtrum's groove.
"""
import numpy as np

from .util import FA, smooth1


# ---------------------------------------------------------------- 1. lip lines (before the warp)
def profile_line(pm, P, phh):
    """Row of the dent between the two lips on the profile panel (face toward the image's left), or P["mouth"]."""
    r0, r1 = int(P["mouth"] - 0.09 * phh), int(P["mouth"] + 0.05 * phh)
    rows, fx = [], []
    for r in range(max(r0, 0), min(r1, pm.shape[0])):
        c = np.flatnonzero(pm[r])
        if len(c):
            rows.append(r)
            fx.append(-float(c[0]))                  # forward = to the image's left
    if len(rows) < 8:
        return float(P["mouth"])
    rows, fx = np.array(rows), smooth1(np.array(fx), 1.0)
    k, w = max(2, int(0.012 * phh)), max(4, int(0.05 * phh))
    best = None
    for i in range(k, len(rows) - k):
        if fx[i] > fx[i - k:i + k + 1].min() + 1e-6:
            continue
        up, dn = fx[max(0, i - w):i].max(), fx[i + 1:i + 1 + w].max()
        prom = min(up, dn) - fx[i]
        if prom >= 1.5 and (best is None or prom > best[0] + 0.5
                            or (abs(prom - best[0]) <= 0.5 and abs(rows[i] - P["mouth"]) < abs(best[1] - P["mouth"]))):
            best = (prom, rows[i])
    if best is None:
        return float(P["mouth"])
    # a flat dent: its middle row
    i = int(np.flatnonzero(rows == best[1])[0])
    j = i
    while j + 1 < len(rows) and fx[j + 1] <= fx[i] + 0.5:
        j += 1
    return float((rows[i] + rows[j]) / 2)


def face_mask(fr, fk, fm, F, cx, fhh):
    """The lips on the face panel, made symmetric about the centre column (mean of the mask and its mirror, > 0.5).

    Lips = redder than the face's skin (Lab a* > the skin's median + 5.5), plus the dark corners on the mouth line's
    rows (L < the skin's median - 22): the vest's red class missed the lips' ends (a lip half as wide as drawn), and
    the corners are shadow, not red. Closed, holes filled, the component on the centre line nearest the mouth row."""
    from scipy import ndimage as ndi
    from skimage.color import rgb2lab
    r0, r1 = int(F["mouth"] - 0.09 * fhh), int(F["mouth"] + 0.09 * fhh)
    c0, c1 = int(cx - 0.25 * fhh), int(cx + 0.25 * fhh)
    lab = rgb2lab(np.asarray(fr, float)[r0:r1, c0:c1, :3] / 255.0)
    box = fm[r0:r1, c0:c1]
    sk = (fk[r0:r1, c0:c1] == FA.SKIN) & box
    a_sk = float(np.median(lab[..., 1][sk])) if sk.any() else 25.0
    L_sk = float(np.median(lab[..., 0][sk])) if sk.any() else 60.0
    lip = (lab[..., 1] > a_sk + 5.5) & box
    near = np.abs(np.arange(r0, r1) - F["mouth"])[:, None] < 0.025 * fhh
    lip |= (lab[..., 0] < L_sk - 22) & near & box
    m = np.zeros(fk.shape, bool)
    m[r0:r1, c0:c1] = lip
    m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=2))
    lab, n = ndi.label(m)
    if n == 0:
        return m
    # the component crossing the centre column closest to the mouth row
    on = [(abs(np.flatnonzero(lab[:, int(round(cx))] == i).mean() - F["mouth"]), i)
          for i in range(1, n + 1) if (lab[:, int(round(cx))] == i).any()]
    keep = min(on)[1] if on else 1 + int(np.argmax(ndi.sum(m, lab, range(1, n + 1))))
    m = lab == keep
    cols = np.arange(m.shape[1])
    mir = np.clip(np.round(2 * cx - cols).astype(int), 0, m.shape[1] - 1)
    return (m.astype(float) + m[:, mir]) / 2 > 0.5


def face_line(fr, fk, fm, fL, F, cx, fhh):
    """Row of the mouth line on the face panel: the darkest row inside the lips over their middle half, or F["mouth"]."""
    m = face_mask(fr, fk, fm, F, cx, fhh)
    rr = np.flatnonzero(m[:, int(round(cx))])
    if len(rr) < 4:
        return float(F["mouth"])
    row = np.flatnonzero(m[int(F["mouth"])])
    hw = max(2, int(0.25 * (np.ptp(row) if len(row) else 8)))
    c0, c1 = int(cx - hw), int(cx + hw + 1)
    L = np.array([fL[r, c0:c1].mean() for r in rr])
    L = smooth1(L, 0.8)
    inner = slice(1, len(rr) - 1)                     # not the lips' outer rim
    return float(rr[inner][int(np.argmin(L[inner]))])


# ---------------------------------------------------------------- 2. measure
def measure(g):
    S, ffs = g.S, g.ffs
    ok = np.isfinite(ffs)

    def argext(lo, hi, fn):
        sel = np.flatnonzero(ok & (S >= lo) & (S <= hi))
        return int(sel[fn(ffs[sel])]) if len(sel) else None

    s_line = g.ps(g.P["mouth"])
    i_ul = argext(s_line - 0.06, s_line - 0.004, np.argmax)
    i_ll = argext(s_line + 0.004, s_line + 0.05, np.argmax)
    s_nose = g.ps(g.P["nose"]) if g.P.get("nose") else s_line - 0.15
    i_sn = argext(s_nose + 0.01, S[i_ul] - 0.005, np.argmin) if i_ul is not None else None
    # sulcus: deepest under the chord from the lower lip's front to the chin's front (s = 0.97)
    i_su = None
    if i_ll is not None:
        sel = np.flatnonzero(ok & (S > S[i_ll]) & (S <= 0.97))
        if len(sel):
            x0, x1 = ffs[i_ll], np.interp(0.97, S[ok], ffs[ok])
            chord = x0 + (x1 - x0) * (S[sel] - S[i_ll]) / (0.97 - S[i_ll])
            i_su = int(sel[np.argmax(chord - ffs[sel])])
    prot = np.zeros(len(S))
    if None not in (i_ul, i_ll, i_sn, i_su):
        a, b = i_sn, i_su
        base = ffs[a] + (ffs[b] - ffs[a]) * (S[a:b + 1] - S[a]) / (S[b] - S[a])
        prot[a:b + 1] = np.clip(ffs[a:b + 1] - base, 0, None)
        # the skin under the lips: the chord replaces the ridge (plane + ridge = front line)
        g.ridge = g.ridge.copy()
        g.ridge[a:b + 1] = base - g.plane[a:b + 1]
    g.lip_prot = prot

    # ---- the face panel's lips in profile shares
    m = face_mask(g.fr, g.fk, g.fm, g.F, g.cx, g.fhh)
    f2p = lambda r: np.interp((np.asarray(r, float) - g.f_top) / g.fhh, g.knots_f, g.knots_p)   # noqa: E731
    cols = np.flatnonzero(m.any(0))
    if len(cols) < 4:
        raise SystemExit("no lips found on the face panel (red around the mouth row)")
    ys = (cols - g.cx) / g.fhh
    top = np.array([np.flatnonzero(m[:, c])[0] for c in cols], float)
    bot = np.array([np.flatnonzero(m[:, c])[-1] + 1 for c in cols], float)
    line = []
    for c, t, b_ in zip(cols, top, bot):
        rr = np.arange(int(t), int(b_))
        if len(rr) >= 4:
            L = smooth1(g.fL[rr, c].astype(float), 0.8)
            line.append(rr[1 + int(np.argmin(L[1:-1]))])
        else:
            line.append((t + b_) / 2)
    line = np.array(line, float)
    # symmetric and smooth: mean with the mirrored column, then over 1.5 columns
    def sym(v):
        return smooth1((v + np.interp(-ys, ys, v)) / 2, 1.5)
    top, bot, line = sym(top), sym(bot), sym(line)
    half = float(np.abs(ys).max())
    # the line ends inside the corners (the last columns' darkest row is the corner's shadow): its centre row there
    tl = np.clip((np.abs(ys) - 0.75 * half) / (0.25 * half), 0, 1)
    line = (1 - tl) * line + tl * (top + bot) / 2
    rows = np.flatnonzero(m.any(1))
    hw_r = np.array([(np.flatnonzero(m[r])[-1] + 1 - np.flatnonzero(m[r])[0]) / 2 / g.fhh for r in rows])
    g.lips = {
        "half_width": half, "line": float(np.interp(0.0, ys, f2p(line))),
        "s_subnasale": float(S[i_sn]) if i_sn is not None else None,
        "s_upper": float(S[i_ul]) if i_ul is not None else None,
        "s_lower": float(S[i_ll]) if i_ll is not None else None,
        "s_sulcus": float(S[i_su]) if i_su is not None else None,
        "protrusion": [float(prot.max())],
        "ys": ys, "top": f2p(top), "bot": f2p(bot), "line_s": f2p(line),
        "row_s": f2p(rows + 0.5), "row_hw": smooth1(hw_r, 1.0),
    }
    g.lip_hw = _hw_rows(g, g.lips)
    return g.lips


def _hw_rows(g, lp):
    """Lips' half-width per profile row (g.S): the face's lips over their rows, at least 0.6 x the widest, 0.9 x the
    widest above and below (the upper lip's skin and the chin's ball, which the protrusion also carries), smoothed
    over 0.008 head: a switch at the lips' top row drew a line across the upper lip."""
    S = g.S
    w = np.interp(S, lp["row_s"], lp["row_hw"], left=np.nan, right=np.nan)
    w = np.where(np.isfinite(w), np.maximum(w, 0.6 * lp["half_width"]), 0.9 * lp["half_width"])
    return smooth1(w, 0.008 * g.phh)


# ---------------------------------------------------------------- 3. volume
def relief(g, X, Y, s, z):
    lp = g.lips
    p = float(np.interp(s, g.S, g.lip_prot))
    if p <= 1e-4:
        return np.zeros(X.shape)
    # (1 - (y/W)^2)^2 with W = 1.5 x the half-width: no wall at the side (a power < 1 stood the lips out as a box),
    # still 0.3 of the protrusion at the corners, where the corner pits take the lips back into the cheeks
    hw = float(np.interp(s, g.S, g.lip_hw)) * 1.5
    u = np.clip(1 - (Y / hw) ** 2, 0, 1) ** 2
    front = np.clip((X - float(np.interp(s, g.S, g.xc))) / 0.05, 0, 1)
    return p * u * front


# ---------------------------------------------------------------- 4. detail on the mesh
def detail(g, x, y, s, rim=0.0025, groove=0.009, pit=0.006, philtrum=0.003):
    """Displacement (head units, along the outward normal) at points of the face's front, 0 elsewhere."""
    lp = g.lips
    ys, top, bot, ln = lp["ys"], lp["top"], lp["bot"], lp["line_s"]
    half = lp["half_width"]
    ay = np.abs(y)
    t = np.interp(ay, ys[ys >= 0], top[ys >= 0])
    b = np.interp(ay, ys[ys >= 0], bot[ys >= 0])
    l_ = np.interp(ay, ys[ys >= 0], ln[ys >= 0])
    fade = np.clip((half - ay) / 0.006, 0, 1)          # the outline fades out at the corners
    d = np.zeros(len(x))
    # vermilion border: a rolled rim just outside the outline, top and bottom
    d += rim * fade * (np.exp(-((s - (t - 0.002)) / 0.0035) ** 2) + 0.6 * np.exp(-((s - (b + 0.002)) / 0.004) ** 2))
    # the mouth line, a little past the corners, deepest in the middle third
    wl = np.clip((half * 1.06 - ay) / (0.25 * half), 0, 1)
    d -= groove * wl * (0.75 + 0.25 * np.clip(1 - ay / half, 0, 1)) * np.exp(-((s - l_) / 0.0045) ** 2)
    # corner pits (commissures)
    lc = float(np.interp(half, ys[ys >= 0], ln[ys >= 0]))
    d -= pit * np.exp(-(((ay - half) / 0.007) ** 2 + ((s - lc) / 0.007) ** 2))
    # philtrum groove from the subnasale to the bow
    if lp["s_subnasale"] is not None:
        t0 = float(np.interp(0.0, ys, top))
        w = np.clip((s - lp["s_subnasale"] - 0.004) / 0.01, 0, 1) * np.clip((t0 - 0.004 - s) / 0.006, 0, 1)
        d -= philtrum * w * np.exp(-(y / 0.011) ** 2)
    front = np.clip((x - np.interp(s, g.S, g.xc) - 0.15) / 0.05, 0, 1)
    return d * front


def detail_mesh(g, verts, faces, levels=2):
    """Refine the skull mesh around the mouth, then displace it by detail(): (verts, faces)."""
    from . import volume
    lp = g.lips
    s_hi = (lp["s_subnasale"] or float(lp["top"].min()) - 0.03) - 0.01
    s_lo = max(float(lp["bot"].max()) + 0.03, (lp["s_sulcus"] or 0) + 0.01)
    xc_max = float(np.max(g.xc))

    def region(v):
        s = 1 - v[:, 2]
        return (s > s_hi) & (s < s_lo) & (np.abs(v[:, 1]) < lp["half_width"] * 1.5) & (v[:, 0] > xc_max + 0.1)
    verts, faces = volume.refine(verts, faces, region, levels=levels)
    nrm = volume.normals(verts, faces)
    sel = region(verts)
    d = detail(g, verts[sel, 0], verts[sel, 1], 1 - verts[sel, 2])
    verts = verts.copy()
    verts[sel] += nrm[sel] * d[:, None]
    return verts, faces
