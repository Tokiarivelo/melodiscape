"""Hairline modeller: where the hair ends on the face, measured column by column on the face panel, and the check that
no bare scalp shows through the hair.

measure(g): for every face column within 0.36 head of the centre line, the first row (from the top) where three skin
rows follow hair: the hairline row, as a profile share (mapped by the panels' landmarks), folded on |y| (both sides
averaged where both exist) and smoothed. The curve carries the forehead's arc, the temple recession and the
sideburns down to the ear top; `hair.line(front=...)` follows it for azimuths up to 50 degrees and blends to the
side / back hairline by 80.
temples(g): where the head's side is skin and where it is hair, on both panels. Per row, the profile panel gives
the frontmost hair column (hx: in front of it the side of the head is bare temple skin) and the face panel the
skin's half-width from the outside in (ws: the first skin pixel inside the hair outline). The head is as wide as the
hair outline only behind hx; in front of it the temple skin stays inside ws. Without it the temple skin was as wide
as the side hair and the profile painted it skin: skin wedges in the hair above the ears.
exposed(...): share of the skull's surface that should be under hair (cover > 0.9, 0.03 inside the hairline) with
no hair within 0.03 head: bare scalp through the hair ("skin in the hair"). Target 0 (gen 8: 0).
"""
import numpy as np

from .util import FA, smooth1


def measure(g, reach=0.36, need=3):
    eye_row = g.F["eye"]
    cols = np.arange(int(g.cx - reach * g.fhh), int(g.cx + reach * g.fhh) + 1)
    ys, rows = [], []
    for c in cols:
        if c < 0 or c >= g.fk.shape[1]:
            continue
        col = g.fk[:, c]
        seen_hair = False
        for r in range(int(g.f_top), int(eye_row) - 2):
            if col[r] == FA.HAIR:
                seen_hair = True
            elif seen_hair and np.all(col[r:r + need] == FA.SKIN):
                ys.append((c - g.cx) / g.fhh)
                rows.append(r)
                break
    if len(ys) < 5:
        return None
    ys, rows = np.abs(np.array(ys)), np.array(rows, float)
    bins = np.arange(0, reach + 0.01, 0.01)
    yb, sb = [], []
    for a, b in zip(bins[:-1], bins[1:]):
        sel = (ys >= a) & (ys < b)
        if sel.any():
            yb.append((a + b) / 2)
            sb.append(g.f2p(g.fs(float(np.median(rows[sel])))))
    yb, sb = np.array(yb), smooth1(np.array(sb), 1.5)
    g.hair["hl_y"], g.hair["hl_s"] = yb.tolist(), sb.tolist()
    # the side: the profile panel's own hair mask as a signed distance (head units, > 0 in the hair), smoothed so the
    # curls' gaps do not fray the edge
    from scipy import ndimage as ndi
    # hair = what is not skin inside the head outline, in the component holding the head's top: the curls' light
    # brown highlights are not dark enough for the HAIR class, while eyes, brows and lips are separate islands
    rows = np.arange(g.pm.shape[0])[:, None]
    nh = g.pm & (g.pk != FA.SKIN) & (g.pk != FA.RED) & (g.pk != FA.CLOTH) & (rows < g.p_top + 1.0 * g.phh)
    nh = ndi.binary_opening(ndi.binary_closing(nh, iterations=3), iterations=2)
    lab, n = ndi.label(nh)
    if n:
        top = [ndi.find_objects(lab)[i][0].start for i in range(n)]
        nh = lab == 1 + int(np.argmin(top))
    hm = ndi.binary_fill_holes(nh) & ~g.ear_m
    # the background next to the hair counts as hair: the head's outline is not a hairline (as an edge it thinned the
    # hair toward the crown and the back, so the skull came through at the top and in rings above the ear)
    near = ndi.binary_dilation(hm, iterations=max(1, int(0.08 * g.phh)))
    hm_d = hm | (near & ~g.pm)
    g.hair_sd_p = ndi.gaussian_filter((ndi.distance_transform_edt(hm_d) - ndi.distance_transform_edt(~hm_d)) / g.phh,
                                      0.006 * g.phh)
    return yb, sb


def side_margin(g, X, s):
    """> 0 where the profile panel shows hair at (X, s), head units."""
    from scipy.ndimage import map_coordinates
    X = np.asarray(X, float)
    r = np.broadcast_to(g.p_top + np.asarray(s, float) * g.phh, X.shape)
    c = g.pcol(X)
    # bilinear: the nearest pixel stepped the hair's thinning edge into rings above the ear
    return map_coordinates(g.hair_sd_p, [r.ravel(), c.ravel()], order=1, mode="nearest").reshape(X.shape)


def exposed(g, skull_verts, hair_verts, cover_fn, inset=0.03, gap=0.03):
    """Share of skull vertices meant to be under hair (cover > 0.9, `inset` inside the hairline: the hair's own edge
    thins to nothing on purpose) with no hair vertex within `gap` head: bare scalp through the hair."""
    from scipy.spatial import cKDTree
    H = cover_fn(g, skull_verts[:, 0], skull_verts[:, 1], 1 - skull_verts[:, 2], inset)
    want = H > 0.9
    if hair_verts is None or not len(hair_verts) or not want.any():
        return 0.0, np.zeros(len(skull_verts), bool)
    d, _ = cKDTree(hair_verts).query(skull_verts[want])
    bare = np.zeros(len(skull_verts), bool)
    bare[np.flatnonzero(want)[d > gap]] = True
    return float(bare.sum() / want.sum()), bare


def temples(g):
    rows_s = g.S
    hx = np.full(len(rows_s), np.nan)
    ws = np.full(len(rows_s), np.nan)
    for i, s in enumerate(rows_s):
        rp = int(round(g.p_top + s * g.phh))
        if 0 <= rp < g.pk.shape[0]:
            # the side hair's front edge: from the ear forward, the last hair column before the temple skin (a fringe
            # hanging in front of the forehead further forward does not count)
            row = g.hair_sd_p[rp] > 0
            c0 = int(round(g.ear_col))
            if 0 <= c0 < len(row):
                seg = row[:c0 + 1][::-1]                       # from the ear column toward the face
                gap = np.flatnonzero(~seg)
                hx[i] = (gap[0] if len(gap) else len(seg)) / g.phh
        rf = int(round(g.f_top + g.f2p_inv(s) * g.fhh)) if hasattr(g, "f2p_inv") else None
        if rf is None:
            sf = float(np.interp(s, g.knots_p, g.knots_f))
            rf = int(round(g.f_top + sf * g.fhh))
        if 0 <= rf < g.fk.shape[0]:
            row = g.fk[rf]
            sk = np.flatnonzero((row == FA.SKIN) & g.fm[rf])
            hr = np.flatnonzero((row == FA.HAIR) & g.fm[rf])
            if len(sk) > 3 and len(hr) > 3:
                left, right = g.cx - sk[0], sk[-1] + 1 - g.cx
                ws[i] = max(left, right) / g.fhh
    # rows where the profile shows bare temple skin in front of the side hair (its hair starts > 0.1 behind the face
    # front; under the fringe the hair reaches the front and the head keeps its width). One side hairline depth (the
    # median of those rows) and a smooth narrowing d(s) = W - ws, faded in and out over 0.04 head: per-row values
    # stepped the head into terraces
    bare = np.isfinite(hx) & np.isfinite(ws) & (hx < g.ffs - 0.06) & (ws < g.W - 0.02)
    if bare.sum() < 3:
        g.temple_hx, g.temple_d = None, None
        return None
    from .util import smooth1, smoothstep
    s0, s1 = g.S[bare].min(), g.S[bare].max()
    act = smoothstep((g.S - s0) / 0.06 + 0.5) * smoothstep((s1 - g.S) / 0.10 + 0.5)
    d = np.interp(g.S, g.S[bare], (g.W - ws)[bare])
    k = 0.03 / float(np.median(np.diff(g.S)))                 # 0.03 head, in rows
    g.temple_hx = smooth1(np.interp(g.S, g.S[bare], hx[bare]), k)
    g.temple_d = smooth1(d * act, k)
    return g.temple_hx, g.temple_d
