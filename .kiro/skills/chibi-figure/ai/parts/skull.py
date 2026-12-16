"""Skull modeller: the head's skin surface (cranium, face, jaw) and the neck, as a margin field.

The outer head (`outer`) is fitted slice by slice to both panels: width from the face panel, depth from the profile,
a superellipse per slice whose centre moves from the ear (cranium) forward over the lower face; the profile's nose,
lips and chin come back as a ridge on the centre line (width g.ridge_sig, which mouth.py narrows to the lips); the
jaw's underside cuts the face from the jaw angle to the throat. Under the hair, the bald cranium is the outer head
inset by the hair's thickness (hair.split): the skull is built first, the hair is laid on it.
"""
import numpy as np

from .sheet import sample_rows


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def skin_width(g, margin=0.005, fade=0.03):
    """The head's whole width under the side hair's edge, down to the cheek band (g.Wsk).

    W there is the face panel's outline, which holds the side hair over the ear's top (0.38 at the eyes); the hair ends
    above (hairline side), so the model showed that width as skin: a shelf from the eyes to the ears in front view,
    0.06-0.10 outside the photo's skin (0.285). Under the side hair's edge the slice is as wide as the face panel's skin
    run through the centre (hair excluded, eyes and brows filled) + margin, down to the ear's top; from there it
    meets W (the cheek band at the ear's root) linearly. Faded in over `fade` head under the hair's edge. The same run
    from s 0.45 (g.Tskin) caps the face's front half (face_width)."""
    from scipy import ndimage as ndi
    from .util import FA, smooth1
    S, W = g.S, np.asarray(g.W, float)
    nh = g.fm & (g.fk != FA.HAIR)
    nh = ndi.binary_fill_holes(ndi.binary_closing(nh, np.ones((1, 9))))
    c = int(round(g.cx))
    s_side = float(g.hair.get("line_side", 1.0))
    s_et = float(np.interp(g.ear_top_f, g.knots_f, g.knots_p))
    T = np.full(len(S), np.nan)
    for i, s in enumerate(S):
        if not (0.45 <= s <= s_et + 0.02):
            continue
        r = int(round(g.f_top + g.p2f(s) * g.fhh))
        if not (0 <= r < nh.shape[0]) or not nh[r, c]:
            continue
        row = nh[r]
        l = c - int(np.argmin(row[c::-1])) if not row[c::-1].all() else 0
        rr = c + int(np.argmin(row[c:])) if not row[c:].all() else len(row)
        T[i] = (rr - l) / 2 / g.fhh + margin
    ok = np.isfinite(T)
    if not ok.any():
        g.Wsk = g.Wsk_skin = None
        return 0.0
    i_last = int(np.flatnonzero(ok)[-1])
    T[ok] = smooth1(T[ok], 2.0) if ok.sum() > 4 else T[ok]
    t_last = T[i_last]
    # from the ear's top down to the row where W reaches that width: a line to W
    below = np.flatnonzero((np.arange(len(S)) > i_last) & (W <= t_last + 1e-3))
    i_end = int(below[0]) if len(below) else i_last
    for i in range(i_last + 1, i_end):
        u = (S[i] - S[i_last]) / max(S[i_end] - S[i_last], 1e-6)
        T[i] = (1 - u) * t_last + u * W[i_end]
    i_first = int(np.flatnonzero(np.isfinite(T))[0])
    T[:i_first] = T[i_first]
    T[i_end:] = W[i_end:]
    t = np.clip((S - s_side) / fade, 0, 1)
    t = t * t * (3 - 2 * t)
    g.Wsk = np.minimum(W, (1 - t) * W + t * T)
    # the skin under the hair narrows from 0.05 higher (the outer head, which the hair takes, keeps W down to the
    # hair's edge): between the temple's hairline and the ear's top the skin stood 0.03 outside the photo (check_rows)
    t2 = np.clip((S - s_side + 0.05) / fade, 0, 1)
    t2 = t2 * t2 * (3 - 2 * t2)
    g.Wsk_skin = np.minimum(W, (1 - t2) * W + t2 * T)
    g.Tskin = np.where(S >= 0.45, np.minimum(W, T), np.inf)   # the photo's skin half-width (face_width's cap)
    return float(np.max(W - g.Wsk))


def face_width(g, sig=0.05, s0=0.4, s1=0.93):
    """The face skin's own width per row, for the front half of the skin head's slices (g.Wf).

    W is the head's width with the hair and the ears bridged (0.38 at the eyes); in front of the side hair the skin is
    narrowed by the temple skin (g.temple_d, 0.18 at the brow, 0 at the eyes). Their sum jumped from 0.25 at the brow
    to 0.35 at the eyes and back to 0.29 under them: a horizontal boss between the cheek and the face. The face is
    min(W - temple_d, g.Wsk) smoothed over sig head (from the side hair's edge to s1, faded in and out), never more
    than 0.015 inside it (a cap at the cheek's width opened a gap under the side hair's edge). The slice's widest point
    keeps W, or g.Wsk under the side hair's edge (skin_width)."""
    from .util import smooth1
    d = np.nan_to_num(np.asarray(getattr(g, "temple_d", np.zeros(len(g.S))), float))
    face = np.asarray(g.W, float) - d
    if getattr(g, "Wsk", None) is not None:
        # never wider than the face panel's skin at that row (temples and eyes: W - temple_d stood 0.02-0.04 outside)
        face = np.minimum(face, np.minimum(g.Wsk, g.Tskin))
    sm = smooth1(face, sig * g.phh)
    # never more than 0.015 inside the unsmoothed face (deeper, the side hair's edge stood off the skin: a gap)
    sm = np.maximum(sm, face - 0.015)
    # only 0.02 under the side hair's edge (faded in over 0.05 head; nearer, the temple hair painted from the face
    # panel landed off the narrowed skin and the temples looked bare): above it the temple skin is shaped with the side
    # hair (hairline.temples), and a smoothed width there broke the side hair into flaps over a hollow
    s0 = max(s0, float(g.hair.get("line_side", s0)) + 0.02)
    t = np.clip((g.S - s0) / 0.05, 0, 1) * np.clip((s1 - g.S) / 0.05, 0, 1)
    t = t * t * (3 - 2 * t)
    g.Wf = np.minimum((1 - t) * face + t * sm, g.W if getattr(g, "Wsk", None) is None else g.Wsk)
    return float(np.max(g.W - g.Wf))


def round_jaw(g, s0=0.70, sig=0.02):
    """The lower face's widths (W, Wsk, Wsk_skin, Wf, Tskin) smoothed over `sig` head from s0 down: the face panel's
    outline stays straight under the cheekbone to the earlobe's row and turns there at a corner (the lobe meets the
    cheek), and the model copied the corner between the cheek and the chin. Returns the largest change."""
    from scipy.ndimage import gaussian_filter1d
    ds = float(np.median(np.diff(g.S)))
    # faded out again toward the chin (from 0.93 to 0.97): the chin's tip keeps its width (a filter over its steep end
    # widened it into a flat bottom)
    t = smoothstep((g.S - s0) / 0.04) * smoothstep((0.97 - g.S) / 0.04)
    big = 0.0
    for name in ("W", "Wsk", "Wsk_skin", "Wf", "Tskin"):
        a = getattr(g, name, None)
        if a is None:
            continue
        a = np.asarray(a, float)
        ok = np.isfinite(a)
        if ok.sum() < 5:
            continue
        # only the rows from s0 down feed the filter (above it the ears widen the outline)
        a2 = a.copy()
        i0 = int(np.argmax(ok & (g.S >= s0)))
        a2[g.S < s0] = a[i0]
        b = a.copy()
        b[ok] = gaussian_filter1d(a2[ok], sig / ds, mode="nearest")
        new = np.where(ok, a + (np.nan_to_num(b) - np.nan_to_num(a)) * t, a)
        big = max(big, float(np.nanmax(np.abs(np.where(ok, new - a, 0.0)))))
        setattr(g, name, new)
    return big


def outer(g, X, Y, s, z, n=2.4, skin=False):
    """Margin of the head surface over skin and hair (s <= 1), -1 elsewhere. skin: the head under the side hair, as
    narrow at the temples as the face panel's temple skin (hairline.temples) in front of the side hair, widening behind
    it over 0.2 head, and with the forehead's skin under the fringe (g.plane_skin): a cut in front of the side hair
    stood as a vertical flap beside the eyes."""
    m = np.full(X.shape, -1.0)
    if s > 1.0:
        return m
    w0 = float(np.interp(s, g.S, g.W))
    # under the side hair's edge: the skin's own width, not the outline with the side hair (skin_width)
    wsk = getattr(g, "Wsk_skin", None) if skin else None
    wsk = getattr(g, "Wsk", None) if wsk is None else wsk
    w = float(np.interp(s, g.S, wsk)) if wsk is not None else w0
    wx = w
    if w < w0 and not skin:
        # behind the ear's front the outer head (the hair) keeps the outline (the side hair over the ear's top, painted from the
        # panels): narrowed everywhere, the ear's top stood free under a ledge, a white notch in front view. The skin
        # stays narrow there: at the outline's width it stood out as fins above the ears in front view
        te = np.clip((X - float(g.ear_front) + 0.04) / 0.12, 0, 1)
        wx = w0 + (w - w0) * te * te * (3 - 2 * te)
    if skin and getattr(g, "temple_d", None) is not None:
        d = max(float(np.interp(s, g.S, g.temple_d)) - (w0 - w), 0.0)   # the part not already taken by Wsk
        if d > 0.0:
            # narrower in front of the side hair's front edge (x forward), widening to the full width over 0.2 head
            # from 0.15 in front of it to 0.05 behind it
            t = np.clip((X - float(np.interp(s, g.S, g.temple_hx)) + 0.05) / 0.2, 0, 1)
            wx = wx - d * t * t * (3 - 2 * t)
    b_ = float(sample_rows(g, np.nan_to_num(g.fb, nan=0.0), z))
    plane = g.plane_skin if (skin and getattr(g, "plane_skin", None) is not None) else g.plane
    p_ = float(sample_rows(g, np.nan_to_num(plane, nan=0.0), z))
    c_ = float(sample_rows(g, g.xc, z))
    rd = float(sample_rows(g, g.ridge, z))
    sig = float(sample_rows(g, g.ridge_sig, z))
    if w <= 0.01 or p_ <= b_:
        return m
    skin_top = g.hair.get("skin_top") if (skin and getattr(g, "hair", None)) else None
    if skin_top is not None and s < skin_top:
        # above the profile's bare forehead the centre ridge (profile front - plane) is the fringe, not skin: added to
        # the skin, the forehead leaned forward into the hair by 0.02 head. The skin's centre front continues the bare
        # forehead's slope at its top and curves back (radius 0.3 head)
        zt = z - (skin_top - s)
        f0 = float(sample_rows(g, np.nan_to_num(plane, nan=0.0), zt)) + float(sample_rows(g, g.ridge, zt))
        f1 = (float(sample_rows(g, np.nan_to_num(plane, nan=0.0), zt + 0.03))
              + float(sample_rows(g, g.ridge, zt + 0.03)))
        d = skin_top - s
        cap = f0 + max((f0 - f1) / 0.03, 0.0) * d - d * d / 0.6
        excess = max(p_ + rd - cap, 0.0)
        rd_cut = min(excess, max(rd, 0.0))
        rd, p_ = rd - rd_cut, p_ - (excess - rd_cut)
    c_ = min(max(c_, b_ + 0.02), p_ - 0.02)
    # the slice as a superellipse radius r (r = 1 on the surface), front half deep to the profile's front plus the
    # ridge on the centre line, back half to the profile's back: the same surface as c + (front - c) x prof(|y| / w),
    # but a margin with a slope near 1 everywhere (the "front - x" form was almost vertical at the side of the head,
    # and the mesher cut it into terraces: rings above the ear)
    df = np.maximum((p_ - c_) + rd * np.exp(-(Y / sig) ** 2), 0.01)
    db = max(c_ - b_, 0.01)
    fwd = X >= c_
    dx = np.where(fwd, (X - c_) / df, (c_ - X) / db)
    if getattr(g, "Wf", None) is not None:
        # the front half takes the face's own width, reached 0.6 of the way to the front: the widest point (x = c,
        # the front view's outline) keeps the row's width. The outer head too: with the skin alone narrowed, the
        # hair filled the space between them and stood as a slab over a hollow at the temples
        wf = float(np.interp(s, g.S, g.Wf))
        tf = np.clip(dx / 0.6, 0, 1) * fwd
        wx = wx + (wf - wx) * tf * tf * (3 - 2 * tf)
    r = ((np.abs(Y) / wx) ** n + dx ** n) ** (1 / n)
    m = (1 - r) * np.minimum(wx, np.where(fwd, df, db))
    if s > g.s_ja - 0.06:
        keep = X - g.jaw_x(s)                                   # the face, above the jaw's underside
        if s < g.s_nape + 0.12:                                 # the back of the head down to the nape
            # its underside slopes back over the last 0.12 head into the neck (a level cut at the nape stood as a
            # shelf over the neck); smooth max (0.04 head): a plain max left a square notch under the ear
            # curved across (Y^2): a plane cut stood as a flat rectangular tab between the jaw's sides at the nape
            b = (float(np.interp(s, g.S, (g.nb + g.nf) / 2)) - X - 3.0 * max(0.0, s - (g.s_nape - 0.04))
                 - 2.5 * Y ** 2)
            h = np.clip(0.5 + 0.5 * (keep - b) / 0.04, 0, 1)
            keep = keep * h + b * (1 - h) + 0.04 * h * (1 - h)
        m = np.minimum(m, keep)
    return m


def neck(g, X, Y, s, z):
    """Margin of the neck: an elliptic cylinder from the throat to the nape skin."""
    if s <= g.s_ja - 0.05:
        return np.full(X.shape, -1.0)
    nb_, nf_ = float(np.interp(s, g.S, g.nb)), float(np.interp(s, g.S, g.nf))
    ncx, nd = (nb_ + nf_) / 2, max((nf_ - nb_) / 2, 0.02)
    # the top 0.06 head rounds off as a dome (inside the skull): a flat top cap stood behind the nape as a box
    top = max(0.0, (g.s_ja - 0.05 + 0.06) - s) / 0.06
    # the top flares across (behind the ear, under the head, to 0.18 head, from 0.11 head under the jaw's top): at the throat's width up to the head, the
    # neck left a deep pocket behind the jaw and under the ear (the jaw's back edge, the head's underside, the neck)
    t = smoothstep((g.s_ja + 0.11 - s) / 0.09)
    wy = g.neck_w + (max(0.18, g.neck_w) - g.neck_w) * t
    rn = np.sqrt(((X - ncx) / nd) ** 2 + (Y / wy) ** 2 + top ** 2)
    return (1 - rn) * min(nd, wy)


def check_rows(g, n=2.4, step=0.01, tol_w=0.015, tol_band=0.004):
    """Automatic per-row checks of the skin head against the face panel, before any render (the owner kept finding
    shelves and bands by eye: a check catches them first).

    width: per row from 0.45 to the chin, the model's visible skin half-width (the skin slice not under the hair) against
    the photo's skin half-width (the skin run through the centre where it is measured, g.Tskin, else W, the outline
    under the ears); flagged where the model stands wider than the photo by more than tol_w.
    bands: the skin's front depth on three fixed columns (0.35, 0.6, 0.8 of the face's median width) against a local quadratic over 0.08 head; flagged where a row
    stands proud of (or sunk below) its neighbours by more than tol_band: a horizontal band across the face.
    Returns {"width_excess_max", "width_rows", "band_max", "band_rows"} (rows as head shares)."""
    ss = np.arange(0.45, float(np.interp(g.knots_p[-1], g.knots_p, g.knots_p)) - 0.03, step)
    xs = np.arange(-0.6, 0.6, 0.0025)
    ys = np.arange(0.0, 0.6, 0.0025)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    ref = np.minimum(np.where(np.isfinite(getattr(g, "Tskin", np.full(len(g.S), np.inf))), g.Tskin, np.inf), g.W)
    mw, rw, fr = [], [], []
    fracs = (0.35, 0.6, 0.8)                         # of the face's median width: fixed columns, row to row
    r_med = float(np.median(np.interp(ss, g.S, ref)))
    s_e0 = float(g.hair.get("line_side", 0.6)) - 0.03 if getattr(g, "hair", None) else 9.0
    s_e1 = float(np.interp(g.ear_bot_f, g.knots_f, g.knots_p))
    for s in ss:
        m = outer(g, X, Y, s, 1 - s, n=n, skin=True)
        # the skin seen from the front: inside the skin slice and not under the hair (what the photo's skin run is)
        from .hair import cover
        inside = (m > 0) & (cover(g, X, Y, s, hair_line=True) < 0.5) if getattr(g, "hair", None) else (m > 0)
        if s_e0 <= s <= s_e1:
            inside &= X > float(g.ear_front)        # behind the ear's front the ear hides the head in front view
        mw.append(float(Y[inside].max()) if inside.any() else np.nan)
        r_ = float(np.interp(s, g.S, ref))
        rw.append(r_)
        row = []
        for f_ in fracs:                              # the front depth on three columns across the face
            col = m[:, min(int(round(f_ * r_med / 0.0025)), len(ys) - 1)] > 0
            row.append(float(xs[col].max()) if col.any() else np.nan)
        fr.append(row)
    mw, rw, fr = np.array(mw), np.array(rw), np.array(fr)
    ex = mw - rw
    band = np.zeros(len(ss))
    win = int(round(0.08 / step)) | 1
    from scipy.signal import savgol_filter         # a local quadratic: the face's own curvature is not a band
    for k in range(fr.shape[1]):
        # under 0.9 the chin's underside, not a front; and only where the column is inside the face (0.9 of the
        # row's width): at the outline the column measures the silhouette turning away, not a band
        okf = np.isfinite(fr[:, k]) & (ss < 0.9) & (fracs[k] * r_med < 0.9 * rw)
        if okf.sum() > win:
            b = np.zeros(len(ss))
            b[okf] = fr[okf, k] - savgol_filter(fr[okf, k], win, 2)
            band = np.where(np.abs(b) > np.abs(band), b, band)
    w_rows = [round(float(v), 3) for v in ss[np.nan_to_num(ex) > tol_w]]
    b_rows = [round(float(v), 3) for v in ss[np.abs(band) > tol_band]]
    return {"width_excess_max": round(float(np.nanmax(ex)), 4), "width_rows": w_rows,
            "band_max": round(float(np.abs(band).max()), 4), "band_rows": b_rows}

