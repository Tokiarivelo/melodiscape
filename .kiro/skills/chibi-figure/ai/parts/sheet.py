"""The measurement sheet every part modeller reads: the face and profile panels measured on one grid.

measure(face_cut, profile_cut, back=None) -> g (a namespace). Rows: g.S (profile shares from the hair top, one per
profile row), the face panel mapped on them by its landmarks (g.p2f). Per row: the face panel's half-width g.W (ears
bridged, jaw from the face skin), the profile's back g.fb, front g.ff, its smooth base g.plane and the detail g.ridge
(nose, lips, chin) with its width g.ridge_sig; the neck (g.nb, g.nf, g.neck_w), the jaw underside (g.jaw_x), the
collar (g.torso, g.CW), the ear outline (g.ear_sd), the hairline and hair thickness (hair.py), the eyes and lips
(eyes.py, mouth.py). Depth x = (ear column - profile column) / head height: the ear is x = 0.
"""
import os
from types import SimpleNamespace

import numpy as np

from .util import FA, load, clean_mask, classes, runs, smooth1, smooth_top, opening1
import grid_sheet as GS  # noqa: E402  (util put ai/ on the path)


def measure(face, profile, back=None, neck_to=1.3, ridge_window=0.24):
    # ---- panels and landmarks
    fr, fa = load(face)
    pr, pa = load(profile)
    fm, pm = clean_mask(fa), clean_mask(pa)
    fk, fL = classes(fr)
    pk, pL = classes(pr)
    F = GS.measure("face", fr)
    P = GS.measure("profile", pr)
    f_top, f_chin = F["top"], F["chin"]
    p_top, p_chin = P["top"], P["chin"]
    fhh, phh = f_chin - f_top, p_chin - p_top
    fs = lambda r: (r - f_top) / fhh          # noqa: E731  share from the hair top
    ps = lambda r: (r - p_top) / phh          # noqa: E731
    # warp: profile share -> face share (hair top, eye, mouth, chin; slope 1 outside)
    knots_p = [0.0, ps(P["eye"]), ps(P["mouth"]), 1.0]
    knots_f = [0.0, fs(F["eye"]), fs(F["mouth"]), 1.0]

    def p2f(s):
        s = np.asarray(s, float)
        out = np.interp(s, knots_p, knots_f)
        return np.where(s > 1, s, np.where(s < 0, s, out))

    cx = float(F["centre"])
    ear_top_f, ear_bot_f = fs(F["ear top"]), fs(F["ear bottom"])

    # ---- profile ear: skin blob behind the cheek, in the ear rows
    from scipy import ndimage as ndi
    nose_col = float(P["centre"])
    er0 = int(p_top + np.interp(ear_top_f - 0.04, knots_f, knots_p) * phh)
    er1 = int(p_top + np.interp(ear_bot_f + 0.04, knots_f, knots_p) * phh)
    sk = (pk == FA.SKIN) & pm
    sk[:er0] = False
    sk[er1:] = False
    sk[:, :int(nose_col + 0.36 * phh)] = False
    sk = ndi.binary_opening(sk, iterations=1)
    lab, n = ndi.label(sk)
    if n == 0:
        raise SystemExit("no ear found on the profile panel")
    sizes = ndi.sum(sk, lab, range(1, n + 1))
    ear_m = ndi.binary_fill_holes(lab == 1 + int(np.argmax(sizes)))
    ear_m = ndi.binary_closing(ear_m, iterations=2)
    eys, exs = np.nonzero(ear_m)
    ear_col = float(exs.mean())
    # depth axis: x = (ear column - column) / head  (forward = image left)
    px = lambda c: (ear_col - c) / phh        # noqa: E731
    pcol = lambda x: ear_col - x * phh        # noqa: E731

    # ---- per profile row: the head's back and front (s <= 1), cloth removed
    rows = np.arange(int(p_top), min(pm.shape[0], int(p_top + neck_to * phh) + 1))
    S = ps(rows)
    below = np.arange(pm.shape[0])[:, None] > p_chin
    head_m = pm & ~(((pk == FA.CLOTH) | (pk == FA.RED)) & below)
    head_m = ndi.binary_opening(head_m, iterations=1)
    face_run = np.full((len(rows), 2), np.nan)    # (back, front) in x
    sil = np.full((len(rows), 2), np.nan)
    for i, r in enumerate(rows):
        c = np.flatnonzero(head_m[r])
        if len(c):
            sil[i] = (px(c[-1] + 1), px(c[0]))
    face_run[S <= 1.0] = sil[S <= 1.0]
    # throat: the most backward front column in the rows just under the chin, until the collar reaches the front
    thr = []
    for r in range(int(p_chin), int(p_chin + 0.15 * phh)):
        c = np.flatnonzero(pm[r])
        if not len(c):
            break
        edge = pk[r, c[0] + 1:c[0] + 5]
        if np.mean((edge == FA.CLOTH) | (edge == FA.RED)) > 0.5:
            break
        thr.append((c[0], r))
    throat_col, throat_row = max(thr) if thr else (nose_col + 0.3 * phh, p_chin)
    # jaw angle: under the ear lobe, at the ear's front edge
    ja_col, ja_row = float(exs.min()) + 0.02 * phh, float(eys.max()) + 0.03 * phh
    s_ja = ps(ja_row)
    # nape: lowest hair row behind the ear
    hair_back = (pk == FA.HAIR) & pm & (np.arange(pm.shape[1])[None, :] > ear_col)
    hair_back[int(p_chin):] = False
    hb = np.nonzero(hair_back)
    nape_row = float(np.percentile(hb[0], 99.5)) if len(hb[0]) else ja_row
    s_nape = ps(nape_row)

    def jaw_x(s):
        """x of the jaw underside at share s (behind it: no face), from the jaw angle down to the throat."""
        r = p_top + s * phh
        if r < ja_row:                                  # above the jaw angle the cut comes in from the nape, smoothly
            t = np.clip((r - (ja_row - 0.06 * phh)) / (0.06 * phh), 0, 1)
            t = 3 * t ** 2 - 2 * t ** 3
            return (1 - t) * px(neck_back_col) + t * px(ja_col)
        t = np.clip((r - ja_row) / max(throat_row - ja_row, 1), 0, 1)
        return px(ja_col + (throat_col - ja_col) * t)

    # neck: an elliptic cylinder, its front through the throat, its back through the nape skin between the hair
    # and the back collar (the last figure column of those rows)
    backs = []
    for r in range(int(nape_row) + 1, int(p_chin + 0.1 * phh)):
        c = np.flatnonzero(pm[r])
        if not len(c) or pk[r, c[-1] - 1] in (FA.CLOTH, FA.RED):
            break
        backs.append(c[-1] + 1)
    neck_back_col = float(np.median(backs)) if backs else ear_col + 0.1 * phh
    # ---- face panel: half-width per face row, ears bridged; neck half-width
    fw = np.full(fm.shape[0], np.nan)
    for r in range(int(f_top), fm.shape[0]):
        cols = np.flatnonzero(fm[r])
        if len(cols):
            fw[r] = max(cx - cols[0], cols[-1] + 1 - cx) / fhh
    fr_idx = np.arange(fm.shape[0])
    # under the ears the head's side is the face skin (the collar beside the chin is not the head)
    jm = FA.measure_face(fk, fL, f_top, f_chin)
    jx, jy = np.array(jm["xs"]), np.array([np.nan if v is None else v for v in jm["jaw"]], float)
    for r in range(int(f_top + ear_bot_f * fhh), int(f_chin) + 1):
        under = np.isfinite(jy) & (jy >= r)
        if under.any():
            jw = np.abs(jx[under] - cx).max() / fhh
            fw[r] = min(fw[r], jw) if np.isfinite(fw[r]) else jw
    # the ears are bridged: under the hair, the head's side is the cheek skin next to the ear (the skin run through the
    # face centre, gaps of a shadow line closed), stepping in from the temple hair at the ear top
    band = (fs(fr_idx) > ear_top_f - 0.01) & (fs(fr_idx) < ear_bot_f + 0.015)
    i0, i1 = np.flatnonzero(band)[[0, -1]]
    cheek = np.full(i1 - i0 + 1, np.nan)
    for k_, r in enumerate(range(i0, i1 + 1)):
        rr = runs(fk[r] == FA.SKIN, gap=3)
        c = [t for t in rr if t[0] <= cx <= t[1]]
        if c:
            cheek[k_] = max(cx - c[0][0], c[0][1] - cx) / fhh
    # the eyes break the skin run at their rows: one cheek width for the band (its upper fifth of the measures)
    cheek = float(np.clip(np.nanpercentile(cheek, 80), 0.8 * fw[i1 + 1], fw[i1 + 1] + 0.02))
    j0 = max(int(i0 - 0.06 * fhh), 1)
    t = np.linspace(0, 1, i1 - j0 + 1)
    t = 3 * t ** 2 - 2 * t ** 3
    t = np.clip(t * 1.6, 0, 1)
    fw[j0:i1 + 1] = (1 - t) * fw[j0 - 1] + t * cheek
    fw[fr_idx > f_chin] = np.nan                    # under the chin: the neck, not the head (no collar flange)
    # curls make the outline bumpy: smooth the hair rows more than the face rows
    hair_rows = fs(fr_idx) < ear_top_f
    fw = np.where(hair_rows, smooth_top(fw, fs(fr_idx), 16.0), smooth1(fw, 4.0))
    neck_rows = (fs(fr_idx) > 1.02) & (fs(fr_idx) < 1.08)
    nw = []
    for r in np.flatnonzero(neck_rows):
        rr = runs(fk[r] == FA.SKIN, gap=2)
        c = [t for t in rr if t[0] <= cx <= t[1]]
        if c:
            nw.append((c[0][1] - c[0][0]) / 2 / fhh)
    neck_w = float(np.median(nw)) if nw else 0.15

    def width_at(s):
        sf = p2f(s)
        return np.interp(f_top + sf * fhh, fr_idx, np.nan_to_num(fw, nan=0.0))

    W = width_at(S)
    # the face rows (from under the eyes to the chin): the ears' cheek bridge ends at the ear's bottom with a kink
    # (flat 0.325, then -0.05 in 0.03 head), a line across the cheek: smoothed over 0.03 head there
    t_f = np.clip((S - 0.6) / 0.06, 0, 1) * np.clip((1.0 - S) / 0.04, 0, 1)
    W = (1 - t_f) * W + t_f * smooth1(W, 0.03 * phh)
    # collar and chest (cloth): width from the face panel's cloth, depth from the profile's cloth front to its back
    cw = np.full(fm.shape[0], np.nan)
    for r in range(int(f_chin), fm.shape[0]):
        c = np.flatnonzero(fm[r] & ((fk[r] == FA.CLOTH) | (fk[r] == FA.RED)))
        if len(c) > 3:
            cw[r] = max(cx - c[0], c[-1] + 1 - cx) / fhh
    cw = smooth1(cw, 2.0)
    CW = np.interp(f_top + p2f(S) * fhh, fr_idx, np.nan_to_num(cw, nan=0.0))
    torso = np.full((len(rows), 2), np.nan)
    for i, r in enumerate(rows):
        if S[i] < 0.95:
            continue
        cl = np.flatnonzero(pm[r] & ((pk[r] == FA.CLOTH) | (pk[r] == FA.RED)))
        c = np.flatnonzero(pm[r])
        if len(cl) > 3:
            torso[i] = (px(c[-1] + 1), px(cl[0]))
    ok_t = np.isfinite(torso[:, 0])
    t_start = S[ok_t][0] if ok_t.any() else 9
    collar_f = fs(F["collar"]) if F.get("collar") else 1.1
    torso[:, 0], torso[:, 1] = smooth1(torso[:, 0], 2.0), smooth1(torso[:, 1], 2.0)
    # ear out (from the face panel): the widest ear pixel, head units
    ear_out = max(e["out"] for e in FA.measure_face(fk, fL, f_top, f_chin)["ears"].values()) / fhh

    # ---- profile fronts: face plane (nose and lips opened away) + ridge
    fb = face_run[:, 0].copy()
    ff = face_run[:, 1].copy()
    valid = np.isfinite(ff)
    t_h = np.clip((S - 0.36) / 0.18, 0, 1)            # hair rows smoothed hard, the face lightly, blended
    ffs = (1 - t_h) * smooth_top(ff, S, 14.0) + t_h * smooth1(ff, 1.5)
    win = max(3, int(ridge_window * phh))
    # base front: the front line with the nose and lips opened away, smoothed hard; detail = front - base, added on
    # the centre line only (a gaussian across), so a curl fringe or a nose does not move the whole slice's front
    plane = opening1(np.where(valid, ffs, -9), win)
    plane = smooth1(np.where(valid, plane, np.nan), 10.0)
    ridge = np.where(valid, np.clip(ffs - plane, -0.03, None), 0)
    # the forehead's detail smoothed hard, the nose and lips lightly, blended (a switch drew a line across the face)
    t_r = np.clip((S - 0.5) / 0.14, 0, 1)
    t_r = t_r * t_r * (3 - 2 * t_r)
    ridge = (1 - t_r) * smooth1(ridge, 6.0) + t_r * smooth1(ridge, 1.2)
    ridge[S > 1.0] = 0
    ridge_sig = np.interp(S, [0.0, 0.45, 0.6, 0.66, 0.82, 0.86, 0.93, 1.0],
                          [0.24, 0.22, 0.15, 0.075, 0.075, 0.10, 0.12, 0.15])
    # curls make the back and the top bumpy: those bumps would become rings around the head (they come back as colour)
    fb = np.where(S < 0.8, smooth_top(fb, S, 16.0), smooth1(fb, 4.0))

    # the crown: the curls make the top rows' width, back and front step from row to row (stripes on the crown); they
    # are smoothed as squares (a sphere's half-width squared is close to linear in s there), so the dome stays a dome
    def crown_smooth(v, ref, sign, sig=12.0):
        q = np.where(np.isfinite(v), (v - ref) ** 2, np.nan)
        q = np.interp(np.arange(len(q)), np.flatnonzero(np.isfinite(q)), q[np.isfinite(q)])
        k = int(3 * sig)                                   # point-reflected above the top row: a slope stays a slope
        ext = np.concatenate([2 * q[0] - q[1:k + 1][::-1], q])
        sm = ref + sign * np.sqrt(np.clip(smooth1(ext, sig)[k:], 0, None))
        wt = np.clip((0.32 - S) / 0.12, 0, 1)
        wt = wt * wt * (3 - 2 * wt)
        return np.where(np.isfinite(v), wt * sm + (1 - wt) * v, v)
    ok0 = np.flatnonzero(np.isfinite(fb) & np.isfinite(plane))
    if len(ok0):
        x_top = float((fb[ok0[0]] + plane[ok0[0]]) / 2)
        W = crown_smooth(W, 0.0, 1.0)
        fb = crown_smooth(fb, x_top, -1.0)
        plane = crown_smooth(plane, x_top, 1.0)

    # slice centre (depth of the widest point): the ear for the skull, forward over the lower face
    t_low = np.clip((S - 0.55) / 0.40, 0, 1)
    xc = (1 - t_low) * 0.0 + t_low * 0.45 * np.nan_to_num(plane)
    xc = np.minimum(xc, np.nan_to_num(plane) - 0.05)
    nb = np.full(len(rows), px(neck_back_col))
    nf = np.full(len(rows), px(throat_col))
    ear_front = px(exs.min())
    ear_back = px(exs.max())
    from scipy import ndimage as ndi
    ear_sd = (ndi.distance_transform_edt(ear_m) - ndi.distance_transform_edt(~ear_m)) / phh
    zrow = 1 - S
    hairline_f = fs(F["hairline"]) if F.get("hairline") else 0.43
    f2p = lambda sf: float(np.interp(sf, knots_f, knots_p))   # noqa: E731
    if back:
        path, rc = back.split("@")
        b_top, b_chin = map(float, rc.split(","))
        br, ba = load(path)
        bm = clean_mask(ba)
        bhh = b_chin - b_top
        bc = np.flatnonzero(bm[int(b_top + 0.5 * bhh)])
        bcx = (bc[0] + bc[-1] + 1) / 2.0
    g = SimpleNamespace(**{k: v for k, v in locals().items() if not k.startswith("__")})
    return g


def sample_rows(g, v, z):
    """A per-row profile value at height z (head units)."""
    return np.interp(-z, -g.zrow, v)
