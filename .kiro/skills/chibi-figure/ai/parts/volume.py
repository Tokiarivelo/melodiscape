"""Margin fields -> meshes, and the panels' colours projected on them.

Occupancy = clip(margin x res + 0.5): anti-aliased, so the surface lands between voxels; marching cubes, outward
winding, Taubin smoothing (no shrink). Colours: each panel projected orthographically (face along +X, profile along
Y on both sides, back along -X), weighted by facing^6 (the face panel x2: the sharpest view of the face); a vertex no
panel sees takes its nearest coloured neighbour.
"""
import numpy as np


class Grid:
    def __init__(self, res, lo=(-0.62, -0.62), z0=-0.34, z1=1.04, hi=None):
        """hi: the box's upper corner (x, y); centred on the axis (-lo) when not given. A box off the axis is a
        local grid, finer than the figure's, for a small part (a hand: fingers 2 voxels thick fused into a mitten)."""
        self.R = res
        hi = (-lo[0], -lo[1]) if hi is None else hi
        self.xs = np.arange(lo[0], hi[0], 1.0 / res)
        self.ys = np.arange(lo[1], hi[1], 1.0 / res)
        self.zs = np.arange(z0, z1, 1.0 / res)
        self.X, self.Y = np.meshgrid(self.xs, self.ys, indexing="ij")

    def empty(self):
        return np.zeros((len(self.xs), len(self.ys), len(self.zs)), np.float32)

    def occ(self, margin):
        return np.clip(margin * self.R + 0.5, 0, 1)


def to_mesh(grid, occ, taubin=30, blur=1.0):
    from scipy.ndimage import gaussian_filter
    from skimage import measure
    import scipy.sparse as sp
    if occ.max() < 0.5:
        return None, None, None
    occ = np.pad(gaussian_filter(occ, blur), 2)
    verts, faces, _, _ = measure.marching_cubes(occ, 0.5)
    R = grid.R
    verts = np.column_stack([grid.xs[0] + (verts[:, 0] - 2) / R, grid.ys[0] + (verts[:, 1] - 2) / R,
                             grid.zs[0] + (verts[:, 2] - 2) / R])
    nv = len(verts)
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr()
    A = ((A + A.T) > 0).astype(float)
    M = sp.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(taubin):
        verts = verts + 0.5 * (M @ verts - verts)
        verts = verts - 0.53 * (M @ verts - verts)
    nrm = normals(verts, faces)
    # outward: the occupancy falls along the normal
    probe = verts + nrm * (1.5 / R)
    ii = np.clip(((probe - [grid.xs[0], grid.ys[0], grid.zs[0]]) * R).astype(int) + 2, 0,
                 np.array(occ.shape) - 1)
    if np.mean(occ[ii[:, 0], ii[:, 1], ii[:, 2]]) > 0.5:
        faces = faces[:, ::-1]
        nrm = -nrm
    return verts, faces, nrm


def front_warp(g):
    """Height warp profile shares -> face shares (s -> s'), smooth and monotone (PCHIP through the hair top, eye, mouth
    and chin knots, slope 1 outside): every part is built on the profile's rows (the profile gives the depth), then its
    vertices move to the face panel's rows, so the front view matches the face panel row for row. The two panels can
    disagree (generation 8: mouth 0.870 on the profile, 0.892 on the face): unwarped, the lower face was 0.02 too long
    and so too narrow at each height (the cheek-to-chin line read straight)."""
    from scipy.interpolate import PchipInterpolator
    kp, kf = list(g.knots_p), list(g.knots_f)
    f = PchipInterpolator([-0.5] + kp + [1.5], [-0.5] + kf + [1.5])
    return lambda s: f(np.asarray(s, float))


def refine(verts, faces, region, levels=1):
    """Conforming refinement: every face with a vertex in region(verts) (a bool per vertex) is split 1-to-4 at its
    edges' midpoints; a neighbour with one split edge is cut in two, one with two is split 1-to-4 as well (red-green):
    no T-junction, a closed mesh stays closed and keeps its winding. Midpoints lie on the flat faces: displace them."""
    verts, faces = np.asarray(verts, float), np.asarray(faces, np.int64)
    for _ in range(levels):
        fsel = region(verts)[faces].any(1)
        nf = len(faces)
        e = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
        ue, inv = np.unique(e, axis=0, return_inverse=True)
        inv = np.asarray(inv).ravel().reshape(3, nf).T          # per face: edges (0,1), (1,2), (2,0)
        split = np.zeros(len(ue), bool)
        split[inv[fsel].ravel()] = True
        while True:
            two = split[inv].sum(1) == 2
            if not two.any():
                break
            split[inv[two].ravel()] = True
        mid = -np.ones(len(ue), np.int64)
        mid[split] = len(verts) + np.arange(int(split.sum()))
        verts = np.vstack([verts, (verts[ue[split, 0]] + verts[ue[split, 1]]) / 2])
        cnt = split[inv].sum(1)
        out = [faces[cnt == 0]]
        a, b, c = faces[cnt == 3].T
        ab, bc, ca = mid[inv[cnt == 3]].T
        out += [np.c_[a, ab, ca], np.c_[ab, b, bc], np.c_[ca, bc, c], np.c_[ab, bc, ca]]
        f1, k = faces[cnt == 1], np.argmax(split[inv[cnt == 1]], 1)
        i = np.arange(len(f1))
        p, q, r, m = f1[i, k], f1[i, (k + 1) % 3], f1[i, (k + 2) % 3], mid[inv[cnt == 1]][i, k]
        out += [np.c_[p, m, r], np.c_[m, q, r]]
        faces = np.vstack(out)
    return verts, faces


def smooth_normals(verts, faces, nrm, iters=80):
    """Normals averaged over the mesh (80 passes: about 0.045 head at res 200), for choosing which panel paints a
    point: a small crease (the temple's narrowing) flipped the choice back and forth and drew seams in the colour."""
    import scipy.sparse as sp
    nv = len(verts)
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr()
    A = ((A + A.T) > 0).astype(float)
    M = sp.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    n = nrm.copy()
    for _ in range(iters):
        n = M @ n
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def normals(verts, faces):
    fn = np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]])
    vn = np.zeros_like(verts)
    for c in range(3):
        np.add.at(vn, faces[:, c], fn)
    return vn / (np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12)


def _sample(img, m, rr, cc):
    from scipy import ndimage as ndi
    H, Wd = m.shape
    ok_ = (rr >= 0) & (rr < H - 1) & (cc >= 0) & (cc < Wd - 1)
    r0 = np.clip(np.floor(rr).astype(int), 0, H - 2)
    c0 = np.clip(np.floor(cc).astype(int), 0, Wd - 2)
    fr_, fc_ = np.clip(rr - r0, 0, 1), np.clip(cc - c0, 0, 1)
    out = 0
    for dr, dc, wgt in ((0, 0, (1 - fr_) * (1 - fc_)), (1, 0, fr_ * (1 - fc_)), (0, 1, (1 - fr_) * fc_),
                        (1, 1, fr_ * fc_)):
        out = out + img[r0 + dr, c0 + dc] * wgt[:, None]
    er = ndi.binary_erosion(m, iterations=1)
    return out, ok_ & er[r0, c0] & er[r0 + 1, c0 + 1]


_SOFT = {}


def _wanted_at(k, wanted, rr, cc, sig=1.5):
    """How much the panel shows a wanted class at (rr, cc), 0..1, from the class map blurred over `sig` pixels and
    sampled bilinearly: a binary pixel test switched panels on the pixel grid and drew jagged dark outlines (inside the
    ears, along the hair's edge)."""
    from scipy.ndimage import gaussian_filter
    key = (id(k), tuple(int(x) for x in np.atleast_1d(wanted)), sig)
    if key not in _SOFT:
        _SOFT[key] = gaussian_filter(np.isin(k, wanted).astype(float), sig)
    s = _SOFT[key]
    H, Wd = s.shape
    r0 = np.clip(np.floor(rr).astype(int), 0, H - 2)
    c0 = np.clip(np.floor(cc).astype(int), 0, Wd - 2)
    fr_, fc_ = np.clip(rr - r0, 0, 1), np.clip(cc - c0, 0, 1)
    v = (s[r0, c0] * (1 - fr_) * (1 - fc_) + s[r0 + 1, c0] * fr_ * (1 - fc_) + s[r0, c0 + 1] * (1 - fr_) * fc_
         + s[r0 + 1, c0 + 1] * fr_ * fc_)
    return np.clip((v - 0.2) / 0.6, 0, 1)


def delight(img, k, m, classes, sig, lo=0.75, hi=1.35):
    """The photo's lighting taken out of the given material classes: per class, its shading (its own luminance blurred
    over `sig` pixels, inside the class only) is brought to the class's median luminance, every channel scaled alike
    (the hue kept). The model's colour is the material; the renderer's light makes the shadows. Painted, the photo's
    shadows (under the chin, the neck's creases, the cloth's folds) stood on the model as stains and wrinkles."""
    from scipy.ndimage import gaussian_filter
    out = img.astype(float).copy()
    lum = out[..., :3].mean(2)
    for c in classes:
        mask = (k == c) & m
        if mask.sum() < 50:
            continue
        num = gaussian_filter(lum * mask, sig)
        den = gaussian_filter(mask.astype(float), sig)
        shade = num / np.maximum(den, 1e-6)
        target = float(np.median(lum[mask]))
        fac = np.clip(target / np.maximum(shade, 1.0), lo, hi)
        out[..., :3][mask] *= fac[mask][:, None]
    return np.clip(out, 0, 255).astype(img.dtype)


def delight_panels(g):
    """The head sheet's panels without the photo's lighting on skin and cloth (once): see `delight`. Hair keeps its
    own (the strands' light and dark are its texture); eyes, brows and lips are other classes and stay as drawn."""
    if getattr(g, "_dl_done", False):
        return
    from .util import classes, FA
    sig = 0.04 * float(getattr(g, "phh", 400))
    for img_n, msk_n in (("fr", "fm"), ("pr", "pm"), ("br", "bm")):
        img = getattr(g, img_n, None)
        if img is None:
            continue
        k = classes(img)[0]
        # skin and shirt only: the lips are of the red class too, and brought to the vest's brightness they faded
        setattr(g, img_n, delight(img, k, getattr(g, msk_n), (FA.SKIN, FA.CLOTH), sig))
    g._dl_done = True


def match_back(g):
    """The back panel's skin brought to the profile's exposure (once, in g.br): photographed in shadow, its skin was
    0.79 as bright, and wherever it painted the neck, the nape or the jaw under the ear it left dark stains. A gain per
    channel (profile skin median / back skin median) on everything that is not hair, faded over 3 pixels."""
    if getattr(g, "_mb_done", False) or not getattr(g, "back", False):
        return
    from scipy.ndimage import gaussian_filter
    from .util import classes, FA
    kb, kp = classes(g.br)[0], classes(g.pr)[0]
    sb, sp = (kb == FA.SKIN) & g.bm, (kp == FA.SKIN) & g.pm
    if sb.sum() > 200 and sp.sum() > 200:
        gain = np.median(g.pr[sp][:, :3].astype(float), 0) / np.maximum(np.median(g.br[sb][:, :3].astype(float), 0), 1)
        gain = np.clip(gain, 0.7, 1.5)
        a = gaussian_filter((kb != FA.HAIR).astype(float), 3.0)[..., None]
        img = g.br.astype(float)
        img[..., :3] = img[..., :3] * (1 + (gain[None, None, :] - 1) * a)
        g.br = np.clip(img, 0, 255).astype(g.br.dtype)
        g.back_gain = [round(float(x), 3) for x in gain]
    g._mb_done = True


def ear_backs(verts, faces, nrm, col):
    """The ear's back (facing the head) and its rim from behind: the ear's own skin, plain. The profile panel paints
    through the ear, so its back took the front's folds and creases mirrored, dark lines seen from behind."""
    out = nrm[:, 1] * np.sign(verts[:, 1] + 1e-9)
    front = out > 0.5
    if front.sum() < 10:
        return col
    skin = np.median(col[front], 0) * 0.93
    b = np.clip((0.55 - out) / 0.4, 0, 1)
    c = col * (1 - b[:, None]) + skin[None, :] * b[:, None]
    return smooth_colours(verts, faces, c, b > 0.05, iters=12)


def _class_at(k, rr, cc):
    r = np.clip(np.round(rr).astype(int), 0, k.shape[0] - 1)
    c = np.clip(np.round(cc).astype(int), 0, k.shape[1] - 1)
    return k[r, c]


def project(g, verts, nrm, side_power=6, front_gain=1.0, want=None, fallback=None, free_front=False, sharp=1.0):
    """Colour per vertex from the panels, each weighted by how squarely it sees the vertex. want: a class (FA.HAIR,
    FA.SKIN) or a tuple of classes; a panel's sample counts only where the panel shows that class there, so a part
    never takes another part's colour (the profile's temple skin on the hair, the hair's edge on an ear). Vertices no
    panel paints with the right class take `fallback` (the class's median colour). free_front: the face panel is not
    filtered (the skull's face: eyes and brows are dark like hair but belong to it)."""
    from .util import classes
    # the profile's drawn eye sits further back than the face panel's: seen from the front it landed beside the
    # real eye as a pale wedge toward the ear. It is painted over with the skin around it (once, in g.pr)
    erase_profile_eye(g)
    match_back(g)
    delight_panels(g)
    sv = 1 - verts[:, 2]
    rF, cF_ = g.f_top + g.p2f(sv) * g.fhh, g.cx + verts[:, 1] * g.fhh
    rP, cP_ = g.p_top + sv * g.phh, g.pcol(verts[:, 0])
    cF, vF = _sample(g.fr, g.fm, rF, cF_)
    cP, vP = _sample(g.pr, g.pm, rP, cP_)
    cols = [cF, cP]
    wts = [front_gain * np.clip(nrm[:, 0], 0, None) ** 6 * vF, np.abs(nrm[:, 1]) ** side_power * vP]
    kinds = [(g.fk, rF, cF_), (g.pk, rP, cP_)]
    if g.back:
        rB, cB_ = g.b_top + sv * g.bhh, g.bcx - verts[:, 1] * g.bhh
        cB, vB = _sample(g.br, g.bm, rB, cB_)
        cols.append(cB)
        wts.append(np.clip(-nrm[:, 0], 0, None) ** 6 * vB)
        if not hasattr(g, "bk"):
            g.bk = classes(g.br)[0]
        kinds.append((g.bk, rB, cB_))
    if want is not None:
        wanted = np.atleast_1d(want)
        wts = [w if (i == 0 and free_front) else w * _wanted_at(k, wanted, r, c)
               for i, (w, (k, r, c)) in enumerate(zip(wts, kinds))]
    wsum = sum(wts)
    # the blend: each panel's share squared, so one drawing wins over most of the surface (two drawings averaged
    # across the cheek read as a smeared double image); wsum (how well the panels see the point) is kept
    sh = [w / np.maximum(wsum, 1e-9) for w in wts]
    sh = [x ** sharp for x in sh]
    ssum = np.maximum(sum(sh), 1e-9)
    col = sum(c * (x / ssum)[:, None] for c, x in zip(cols, sh))
    weak = wsum < 0.02
    if want is not None and fallback is not None:
        # no panel shows the wanted class squarely: the class colour, blended in as the weight fades
        a = np.clip(wsum / 0.05, 0, 1)[:, None]
        col = col * a + np.asarray(fallback, float)[None, :] * (1 - a)
    elif weak.any() and (~weak).any():
        from scipy.spatial import cKDTree
        _, j = cKDTree(verts[~weak]).query(verts[weak])
        col[weak] = col[~weak][j]
    return np.clip(col, 0, 255)


def erase_profile_eye(g):
    """Replace the profile panel's drawn eye with the skin around it (Laplace fill from its border, coarse to fine,
    plus the grain of the skin below it): the face panel's eye is the model's only eye; a weight switch there drew the
    zone's outline on the temple, and a blurred (Gaussian) fill showed as a light band across the cheek."""
    if getattr(g, "_pe_done", False):
        return
    from scipy.ndimage import gaussian_filter
    m = profile_eye_mask(g)
    if m.any():
        img = g.pr.astype(float)
        out = _harmonic_fill(img, m, g.pm)
        # the skin's grain back on the smooth fill: the high-pass of the skin just below the hole (a blurred patch
        # read as a light horizontal band across the cheek in profile)
        hp = img - gaussian_filter(img, (3, 3, 0))
        ys, xs = np.nonzero(m)
        dy = int(ys.max() - ys.min() + 4)
        src = np.roll(hp, -dy, axis=0)
        ok = np.roll(g.pm, -dy, axis=0)
        out[m & ok] += src[m & ok]
        a = np.clip(gaussian_filter(m.astype(float), 2.0) * 2, 0, 1)[..., None]
        g.pr = np.clip(img * (1 - a) + out * a, 0, 255).astype(g.pr.dtype)
    g._pe_done = True


def _harmonic_fill(img, m, inside, iters=400):
    """The hole m filled by its border (a Laplace fill, coarse to fine): smooth, with no step at its edge."""
    from scipy.ndimage import zoom
    out = img.copy()
    known = ~m & inside
    if known.any():
        out[m] = img[known].mean(0)
    wt_full = (inside | m).astype(float)          # the background never bleeds in (white at the face's front)
    for f in (4, 2, 1):
        if f > 1:
            sm = out[::f, ::f].copy()
            mm, wt = m[::f, ::f], wt_full[::f, ::f]
        else:
            sm, mm, wt = out, m, wt_full
        sw = sm * wt[..., None]
        nb = lambda a: np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)
        den = np.maximum(nb(wt), 1e-6)[..., None]
        for _ in range(iters // f):
            av = nb(sw) / den
            sm[mm] = av[mm]
            sw[mm] = sm[mm]
        if f > 1:
            up = zoom(sm, (f, f, 1), order=1)[:out.shape[0], :out.shape[1]]
            hh, ww = up.shape[:2]
            out[:hh, :ww][m[:hh, :ww]] = up[m[:hh, :ww]]
    return out


def profile_eye_mask(g):
    """The eye drawn on the profile panel (white and iris near the face's front, around each eye's row), dilated."""
    if getattr(g, "_pe", None) is not None:
        return g._pe
    from scipy import ndimage as ndi
    img = g.pr.astype(float)
    L = img.mean(-1)
    ch = img.max(-1) - img.min(-1)
    m = np.zeros(L.shape, bool)
    for e in getattr(g, "eyes", [])[:1]:
        r0, r1 = int(g.p_top + (e["s"] - 1.6 * e["rz"]) * g.phh), int(g.p_top + (e["s"] + 1.6 * e["rz"]) * g.phh)
        ri = np.clip((r0 + r1) // 2, 0, len(g.S) - 1)
        front = g.pcol(float(np.interp(e["s"], g.S, g.ff)))
        c0, c1 = sorted((int(front), int(g.pcol(float(np.interp(e["s"], g.S, g.ff)) - 0.25))))
        sub = np.zeros_like(m)
        sub[max(r0, 0):r1, max(c0, 0):c1] = True
        eye = sub & g.pm & (((L > 175) & (ch < 40)) | (L < 60))
        lab, n = ndi.label(ndi.binary_closing(eye, iterations=2))
        if n:
            k = 1 + int(np.argmax(ndi.sum(eye, lab, range(1, n + 1))))
            m |= ndi.binary_dilation(lab == k, iterations=7)   # the lash stroke past the eye too
    g._pe = m
    return m


def class_tone(g, cls):
    """Median colour of a class on the face panel (the profile panel if the face shows none)."""
    cls = np.atleast_1d(cls)
    for img, k, m in ((g.fr, g.fk, g.fm), (g.pr, g.pk, g.pm)):
        sel = np.isin(k, cls) & m
        if sel.any():
            return np.median(img[sel], axis=0)
    return np.array([128.0, 128.0, 128.0])


def skin_tone(g):
    from .util import FA
    sk = (g.fk == FA.SKIN) & g.fm
    return np.median(g.fr[sk], axis=0)


def smooth_colours(verts, faces, col, region, iters=40):
    """Vertex colours averaged with their mesh neighbours inside `region` (bool per vertex), the rest fixed: where two
    panels meet on a surface neither sees square on (the nape: the back panel paints the neck, the profile the jaw
    beside it), the switch drew a light column."""
    from scipy.sparse import coo_matrix
    n = len(verts)
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
    c = col.astype(float)
    for _ in range(iters):
        c[region] = (A @ c)[region] / deg[region]
    return c

