"""Face landmarks on both image axes, from a Lab image of a head panel or of the model rendered at its framing.

Pure numpy (no bpy), shared by axis_board.py and the tests. Rows grow downward; every result is in pixels, and
compare() turns them into head heights (hair top -> chin = 1).

Classes (Lab, measured on generation 8's sheet and renders): 0 background, 1 hair or dark, 2 skin (hue 40-68),
3 red cloth, 4 olive or beige cloth (hue >= 68).
"""
import numpy as np

BG, HAIR, SKIN, RED, CLOTH = 0, 1, 2, 3, 4


def classify(lab):
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    h = np.degrees(np.arctan2(b, a))
    k = np.zeros(L.shape, np.uint8)
    k[(L < 38) & (C < 22)] = HAIR
    k[(C >= 18) & (h >= 40) & (h < 68) & (L >= 30)] = SKIN
    k[(C >= 50) & (h < 40)] = RED
    k[(C >= 12) & (h >= 68) & (L >= 30) & (L < 92)] = CLOTH
    k[(L > 92) & (C < 10)] = BG
    return k


def _runs(mask):
    """(start, end) of the True runs of a 1-D mask, end exclusive."""
    m = np.concatenate([[False], mask, [False]]).astype(np.int8)
    d = np.diff(m)
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def _face_box(k, top, chin):
    """Face centre column and inner half-width: the widest skin run at 55-70 % of the head, its centre."""
    best = None
    for y in range(int(top + 0.55 * (chin - top)), int(top + 0.70 * (chin - top))):
        for s, e in _runs(k[y] == SKIN):
            if best is None or e - s > best[1] - best[0]:
                best = (s, e)
    if best is None:
        raise ValueError("no skin found at 55-70 % of the head: check TOP and CHIN")
    return (best[0] + best[1]) / 2.0, (best[1] - best[0]) / 2.0


def _blob_row(mask, y0, y1, x0, x1):
    sub = mask[int(y0):int(y1), int(x0):int(x1)]
    ys = np.nonzero(sub)[0]
    return None if len(ys) < 4 else float(np.median(ys) + y0)


def measure_face(k, L, top, chin):
    """Landmarks of a front (face) view: rows of the hairline, eyes, mouth, chin; ear box per side; per column the
    jaw contour (last face-skin row) and the collar top (first cloth row below it)."""
    H, W = k.shape
    hh = chin - top
    cx, half = _face_box(k, top, chin)
    out = {"cx": cx, "half": half}
    # hairline at the centre column: first skin row from the top
    col = k[:, int(cx)]
    sk = np.flatnonzero(col[int(top):int(chin)] == SKIN)
    out["hairline"] = float(sk[0] + top) if len(sk) else None
    # eyes: dark pixels inside the face, between the hairline and the mouth zone
    dark = (L < 30) & (k != BG)
    y_hl = out["hairline"] or top + 0.35 * hh
    eyes = []
    for side in (-1, 1):
        x0, x1 = (cx - 0.8 * half, cx - 0.1 * half) if side < 0 else (cx + 0.1 * half, cx + 0.8 * half)
        eyes.append(_blob_row(dark, y_hl + 0.05 * hh, top + 0.85 * hh, x0, x1))
    out["eye"] = float(np.mean([e for e in eyes if e is not None])) if any(e is not None for e in eyes) else None
    # mouth: red pixels near the centre column below the eyes
    ey = out["eye"] or top + 0.6 * hh
    out["mouth"] = _blob_row(k == RED, ey + 0.08 * hh, top + 1.05 * hh, cx - 0.4 * half, cx + 0.4 * half)
    # jaw contour per column: the face is the skin component holding the face centre, lips and eyes filled in,
    # without the shadow under the jaw (lightness 15 below the cheeks' median); the jaw is its last row per column
    from scipy import ndimage as ndi
    face_l = np.median(L[int(ey):int(ey + 0.2 * hh), int(cx - 0.6 * half):int(cx + 0.6 * half)])
    lit = ((k == SKIN) & (L > face_l - 15)) | (k == RED)
    lit[:int(ey)] |= k[:int(ey)] != BG            # above the eyes everything counts (eyes, brows, hair holes)
    lit = ndi.binary_opening(lit, iterations=1)
    lab_, _ = ndi.label(lit)
    face = lab_ == lab_[int(ey), int(cx)]
    face &= ~((k == RED) & (np.arange(H)[:, None] > (out["mouth"] or H) + 0.06 * hh))   # not the vest
    face = ndi.binary_fill_holes(face)
    xs = np.arange(int(cx - 1.3 * half), int(cx + 1.3 * half) + 1)
    jaw, collar = [], []
    for x in xs:
        ys = np.flatnonzero(face[int(ey):, x]) if 0 <= x < W else []
        if len(ys) == 0:
            jaw.append(None); collar.append(None); continue
        # the contiguous run from the eye row down
        run = np.split(ys, np.flatnonzero(np.diff(ys) > 1) + 1)[0]
        y = int(run[-1] + ey)
        jaw.append(float(y))
        c = y + 1
        while c < H and k[c, x] not in (RED, CLOTH):
            c += 1
        collar.append(float(c) if c < H else None)
    out["xs"] = [float(x) for x in xs]
    out["jaw"], out["collar"] = jaw, collar
    i0 = int(np.argmin([abs(x - cx) for x in xs]))
    out["chin_row"] = jaw[i0]
    # ears: per side, rows where the outermost skin pixel stands out beyond the cheek line by 4 % of the head
    out["ears"] = {}
    for side, name in ((-1, "left"), (1, "right")):
        ext = []
        for y in range(int(top + 0.3 * hh), int(top + 1.0 * hh)):
            xsk = np.flatnonzero(k[y] == SKIN)
            xsk = xsk[(xsk < cx) if side < 0 else (xsk > cx)]
            ext.append((y, float(abs(xsk - cx).max()) if len(xsk) else 0.0))
        rows = [y for y, e in ext if e > half + 0.04 * hh]
        if rows:
            out["ears"][name] = {"top": float(min(rows)), "bottom": float(max(rows)),
                                 "out": max(e for _, e in ext)}
    return out


def compare(ref, mod, hh, top=None):
    """Deviations in head heights: rows (from the hair top), ears, and per column the jaw and collar rows and the
    neck gap between them. Columns are offsets from each face's own centre, in the panel's half-widths."""
    top = 0.0 if top is None else top
    rows = {}
    for k in ("hairline", "eye", "mouth", "chin_row"):
        r, m = ref.get(k), mod.get(k)
        if r is not None and m is not None:
            rows[k] = ((r - top) / hh, (m - top) / hh, (m - r) / hh)
    ears = {}
    for side in ("left", "right"):
        er, em = ref["ears"].get(side), mod["ears"].get(side)
        if er and em:
            for k in ("top", "bottom"):
                ears["%s %s" % (side, k)] = ((er[k] - top) / hh, (em[k] - top) / hh, (em[k] - er[k]) / hh)
            ears["%s out" % side] = (er["out"] / hh, em["out"] / hh, (em["out"] - er["out"]) / hh)
    cols = []
    for u in np.linspace(-1.2, 1.2, 13):
        vals = []
        for m in (ref, mod):
            x = m["cx"] + u * ref["half"]   # same framing, same pixel scale
            i = int(np.argmin([abs(xx - x) for xx in m["xs"]]))
            vals.append((m["jaw"][i], m["collar"][i]))
        (jr, cr), (jm, cm) = vals
        f = lambda v: None if v is None else (v - top) / hh  # noqa: E731
        d = lambda p, q: None if p is None or q is None else (q - p) / hh  # noqa: E731
        neck = lambda j, c: None if j is None or c is None else (c - j) / hh  # noqa: E731
        cols.append((float(u * ref["half"] / hh), f(jr), f(jm), d(jr, jm), f(cr), f(cm), d(cr, cm),
                     neck(jr, cr), neck(jm, cm)))
    cand = [(k, v[2]) for k, v in rows.items()] + [(k, v[2]) for k, v in ears.items()]
    cand += [("jaw at %+.2f" % c[0], c[3]) for c in cols if c[3] is not None]
    cand += [("collar at %+.2f" % c[0], c[6]) for c in cols if c[6] is not None]
    worst = max(cand, key=lambda t: abs(t[1])) if cand else ("none", 0.0)
    return {"rows": rows, "ears": ears, "columns": cols, "worst": worst}


def draw(dr, m, x0, col):
    """Draw a measurement's contours (jaw, collar, landmark rows, ear boxes) onto a PIL ImageDraw at offset x0."""
    pts = [(x0 + x, y) for x, y in zip(m["xs"], m["jaw"]) if y is not None]
    if len(pts) > 1:
        dr.line(pts, fill=col, width=2)
    pts = [(x0 + x, y) for x, y in zip(m["xs"], m["collar"]) if y is not None]
    if len(pts) > 1:
        dr.line(pts, fill=col, width=1)
    for k in ("eye", "mouth", "hairline"):
        if m.get(k) is not None:
            y = m[k]
            dr.line([(x0 + m["cx"] - m["half"], y), (x0 + m["cx"] + m["half"], y)], fill=col, width=1)
    for side, e in m["ears"].items():
        s = -1 if side == "left" else 1
        xo = m["cx"] + s * e["out"]
        xi = m["cx"] + s * m["half"]
        dr.rectangle([x0 + min(xo, xi), e["top"], x0 + max(xo, xi), e["bottom"]], outline=col, width=1)


def measure_profile(k, L, top, chin):
    """Landmarks of a profile view with the face on the image left: rows of the eye, nose tip, mouth, chin;
    per row (X axis) the front column from the eye to the collar; per column (Y axis) the jaw underside, from the chin's
    front to the ear: the last row of the face skin component, so a shelf or a fin under the chin shows as a step."""
    from scipy import ndimage as ndi
    H, W = k.shape
    hh = chin - top
    fig = ndi.binary_fill_holes(k != BG)
    out = {}
    # front column per row
    fr = []
    for y in range(H):
        xs = np.flatnonzero(fig[y])
        fr.append(float(xs[0]) if len(xs) else None)
    out["front"] = fr
    # the nose tip: the most forward SKIN pixel (curls hanging over the forehead stand further forward)
    band = []
    for y in range(int(top + 0.5 * hh), int(top + 0.95 * hh)):
        xs = np.flatnonzero(k[y] == SKIN)
        if len(xs):
            band.append((y, float(xs[0])))
    yn, xn = min(band, key=lambda t: t[1])
    out["nose"] = (float(yn), float(xn))
    # eye: dark pixels enclosed by the skin (a hole of the skin mask), above the nose tip, behind it
    skin_f = ndi.binary_fill_holes(ndi.binary_closing(k == SKIN, iterations=2))
    eye_m = (L < 35) & skin_f & (k != SKIN)
    eye_m[int(yn):] = False
    eye_m[:, :int(xn + 0.05 * hh)] = False
    eye_m[:, int(xn + 0.45 * hh):] = False
    lab_e, n_e = ndi.label(eye_m)
    if n_e:
        big = 1 + int(np.argmax(ndi.sum(eye_m, lab_e, range(1, n_e + 1))))
        ys_e, xs_e = np.nonzero(lab_e == big)
        out["eye"], out["eye_col"] = float(np.median(ys_e)), float(np.median(xs_e))
    else:
        out["eye"], out["eye_col"] = None, None
    out["mouth"] = _blob_row(k == RED, yn, top + 1.1 * hh, xn - 0.05 * hh, xn + 0.15 * hh)
    # face skin component (lips filled), its last row per column = jaw underside
    lit = (k == SKIN) | ((k == RED) & (np.arange(H)[:, None] < (out["mouth"] or yn) + 0.06 * hh))
    lab_, _ = ndi.label(ndi.binary_opening(lit, iterations=1))
    face = ndi.binary_fill_holes(lab_ == lab_[int(yn), int(xn + 0.05 * hh)])
    xs = np.arange(int(xn), int(xn + 0.6 * hh))
    jaw = []
    for x in xs:
        ys = np.flatnonzero(face[int(yn):, x]) if x < W else []
        if len(ys) == 0:
            jaw.append(None); continue
        run = np.split(ys, np.flatnonzero(np.diff(ys) > 1) + 1)[0]
        jaw.append(float(run[-1] + yn))
    out["xs"], out["jaw"] = [float(x) for x in xs], jaw
    out["chin_row"] = max((j for j in jaw[: int(0.15 * hh)] if j is not None), default=None)
    return out


def compare_profile(ref, mod, hh, top):
    """Profile deviations in head heights: landmark rows (+ = model lower), the eye's depth behind the nose tip,
    the front column per row relative to the nose tip (+ = model further back), and the jaw underside per column
    behind the nose tip (+ = model lower)."""
    rows = {}
    for kk, r, m in (("eye", ref["eye"], mod["eye"]), ("nose tip", ref["nose"][0], mod["nose"][0]),
                     ("mouth", ref["mouth"], mod["mouth"]), ("chin_row", ref["chin_row"], mod["chin_row"])):
        if r is not None and m is not None:
            rows[kk] = ((r - top) / hh, (m - top) / hh, (m - r) / hh)
    if ref["eye_col"] is not None and mod["eye_col"] is not None:
        r, m = (ref["eye_col"] - ref["nose"][1]) / hh, (mod["eye_col"] - mod["nose"][1]) / hh
        rows["eye depth"] = (r, m, m - r)
    front = []
    for t in np.arange(-0.25, 0.36, 0.05):           # rows relative to each one's nose tip
        vals = []
        for m in (ref, mod):
            y = int(round(m["nose"][0] + t * hh))
            f = m["front"][y] if 0 <= y < len(m["front"]) else None
            vals.append(None if f is None else (f - m["nose"][1]) / hh)
        front.append((float(t), vals[0], vals[1], None if None in vals else vals[1] - vals[0]))
    jaw = []
    for t in np.arange(0.0, 0.45, 0.05):             # columns behind each one's nose tip
        vals = []
        for m in (ref, mod):
            i = int(round(t * hh))
            j = m["jaw"][i] if i < len(m["jaw"]) else None
            vals.append(None if j is None else (j - m["nose"][0]) / hh)
        jaw.append((float(t), vals[0], vals[1], None if None in vals else vals[1] - vals[0]))
    cand = [(kk, v[2]) for kk, v in rows.items()]
    cand += [("front at %+.2f" % f[0], f[3]) for f in front if f[3] is not None]
    cand += [("jaw at %.2f" % j[0], j[3]) for j in jaw if j[3] is not None]
    return {"rows": rows, "front": front, "jaw": jaw, "worst": max(cand, key=lambda c: abs(c[1]))}


def draw_profile(dr, m, x0, col):
    pts = [(x0 + x, y) for x, y in zip(m["xs"], m["jaw"]) if y is not None]
    if len(pts) > 1:
        dr.line(pts, fill=col, width=2)
    pts = [(x0 + f, y) for y, f in enumerate(m["front"]) if f is not None]
    if len(pts) > 1:
        dr.line(pts, fill=col, width=1)
    yn, xn = m["nose"]
    for kk in ("eye", "mouth"):
        if m.get(kk) is not None:
            dr.line([(x0 + xn - 10, m[kk]), (x0 + xn + 80, m[kk])], fill=col, width=1)
    if m.get("eye_col") is not None and m.get("eye") is not None:
        dr.ellipse([x0 + m["eye_col"] - 4, m["eye"] - 4, x0 + m["eye_col"] + 4, m["eye"] + 4], outline=col)
