"""Margin fields -> meshes, and the panels' colours projected on them.

Occupancy = clip(margin x res + 0.5): anti-aliased, so the surface lands between voxels; marching cubes, outward
winding, Taubin smoothing (no shrink). Colours: each panel projected orthographically (face along +X, profile along
Y on both sides, back along -X), weighted by facing^6 (the face panel x2: the sharpest view of the face); a vertex no
panel sees takes its nearest coloured neighbour.
"""
import numpy as np


class Grid:
    def __init__(self, res, lo=(-0.62, -0.62), z0=-0.34, z1=1.04):
        self.R = res
        self.xs = np.arange(lo[0], -lo[0], 1.0 / res)
        self.ys = np.arange(lo[1], -lo[1], 1.0 / res)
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


def project(g, verts, nrm, side_power=6, front_gain=2.0):
    sv = 1 - verts[:, 2]
    cF, vF = _sample(g.fr, g.fm, g.f_top + g.p2f(sv) * g.fhh, g.cx + verts[:, 1] * g.fhh)
    cP, vP = _sample(g.pr, g.pm, g.p_top + sv * g.phh, g.pcol(verts[:, 0]))
    cols = [cF, cP]
    wts = [front_gain * np.clip(nrm[:, 0], 0, None) ** 6 * vF, np.abs(nrm[:, 1]) ** side_power * vP]
    if g.back:
        cB, vB = _sample(g.br, g.bm, g.b_top + sv * g.bhh, g.bcx - verts[:, 1] * g.bhh)
        cols.append(cB)
        wts.append(np.clip(-nrm[:, 0], 0, None) ** 6 * vB)
    wsum = sum(wts)
    col = sum(c * w[:, None] for c, w in zip(cols, wts)) / np.maximum(wsum, 1e-6)[:, None]
    weak = wsum < 0.02
    if weak.any() and (~weak).any():
        from scipy.spatial import cKDTree
        _, j = cKDTree(verts[~weak]).query(verts[weak])
        col[weak] = col[~weak][j]
    return np.clip(col, 0, 255)


def skin_tone(g):
    from .util import FA
    sk = (g.fk == FA.SKIN) & g.fm
    return np.median(g.fr[sk], axis=0)
