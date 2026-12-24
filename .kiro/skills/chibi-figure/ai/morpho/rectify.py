"""The sheet's head drawn again at the angles it should have had: true front, quarter, profile and back, before the head is modelled.

An image generator's "profile" is often turned by 20 or 30 degrees less (its far brow shows); a nose or an ear copied from it lands at the wrong
depth. The angles are solved on landmarks (morpho.angles), a first head comes from an image-to-3D model laid on every drawing (morpho.prior), then
the drawings are laid on that head, each from its own angle and on both sides, and the head is turned to where it should be.

~/.venvs/bpy/bin/python -m morpho.rectify PRIOR_DIR PANELS_DIR OUT.png --marks MARKS.json [--az 0,-45,90,180]     (from ai/)
Above, the drawing with its solved angle; below, the same view at the right one. A picture to look at and to measure depths on, not a texture.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from .angles import solve
from .boards import H, drawn, iou, look


def scatter(v, f, n, seed=0):
    """Even points on a mesh and their normals (outward)."""
    rng = np.random.default_rng(seed)
    m = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    a = np.linalg.norm(m, axis=1) + 1e-12
    vn = np.zeros_like(v)
    for i in range(3):
        np.add.at(vn, f[:, i], m)
    i = rng.choice(len(f), n, p=a / a.sum())
    w = rng.dirichlet((1, 1, 1), n)
    p, q = np.einsum("ij,ijk->ik", w, v[f[i]]), np.einsum("ij,ijk->ik", w, vn[f[i]])
    q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-12
    if ((p - p.mean(0)) * q).sum(1).mean() < 0:
        q = -q
    return p, q, i, w


def nearest(u, z, d, k, shape, x0, z1):
    """Index of the nearest point in every pixel (-1: none) and its depth."""
    h, w = shape
    j, i = ((u - x0) * k).astype(int), ((z1 - z) * k).astype(int)
    o = np.flatnonzero((i >= 0) & (i < h) & (j >= 0) & (j < w))
    o = o[np.argsort(-d[o], kind="stable")]
    at = np.full(h * w, -1)
    at[i[o] * w + j[o]] = o
    return at.reshape(h, w)


def visible(u, z, d, k, x0, z1, shape, slack=5.0):
    from scipy import ndimage as nd
    at = nearest(u, z, d, k, shape, x0, z1)
    near = np.where(at >= 0, d[at], 1e6)
    near = nd.minimum_filter(near, 3)
    j, i = np.clip(((u - x0) * k).astype(int), 0, shape[1] - 1), np.clip(((z1 - z) * k).astype(int), 0, shape[0] - 1)
    return d < near[i, j] + slack


def paint(p, n, col, panels, angles, k=1.0):
    """Colours of the points from every drawing that sees them, the most frontal first; a drawing serves both sides."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter, map_coordinates
    meta = json.loads((Path(panels) / "panels.json").read_text())
    s = meta["size"] / H
    c, w = col * 0.02, np.full(len(p), 0.02)
    x0, z1, shape = -230.0, 1.12 * H, (round(460 * k), round(460 * k))
    for name, a in angles.items():
        im = np.asarray(Image.open(Path(panels) / (name + ".png")).convert("RGB"), float)
        small = Image.fromarray(im.astype(np.uint8)).resize((round(im.shape[1] / s), round(im.shape[0] / s)), Image.LANCZOS)
        solid = drawn(small) > 0
        inside = gaussian_filter(solid.astype(float), 1.5)                       # the backdrop never paints
        best = None
        for m in (1, -1):
            q, r = p * [m, 1, 1], n * [m, 1, 1]
            u, z, d = look(q - [0, 60, 0], a, 0, 0)
            f = -look(r, a, 0, 0)[2]
            see = visible(u, z, d, k, x0, z1, shape)
            if best is None:                                                     # the head's sideways place on its panel
                j0, t = solid.shape[1] / 2, slice(0, int((1.12 + meta["consensus"]["chin"]) * H))
                pic = lambda du: np.histogram2d(z1 - z[see], u[see] + du + j0, bins=(np.arange(solid.shape[0] + 1), np.arange(solid.shape[1] + 1)))[0] > 0
                best = max(range(-90, 91, 3), key=lambda du: iou(pic(du)[t], solid[t]))
            y, x = z1 - z, u + best + solid.shape[1] / 2
            ok = map_coordinates(inside, [y, x], order=1, mode="constant")
            g = np.clip(f, 0, 1) ** 4 * see * np.clip((ok - 0.80) / 0.2, 0, 1) * (1 if m == 1 else 0.35)
            c = c + g[:, None] * np.stack([map_coordinates(im[..., i], [y * s, x * s], order=1, mode="nearest") for i in range(3)], 1)
            w = w + g
    return c / w[:, None]


def view(p, col, az, k=2.4, box=(-215, 215, -205, 1.12 * H)):
    """The coloured head from az, on white."""
    from scipy import ndimage as nd
    u, z, d = look(p - [0, 60, 0], az, 0, 0)
    shape = (round((box[3] - box[2]) * k), round((box[1] - box[0]) * k))
    at = nearest(u, z, d, k, shape, box[0], box[3])
    near = nd.percentile_filter(np.where(at >= 0, d[at], 1e6), 30, 5)
    good = (at >= 0) & (np.where(at >= 0, d[at], 1e6) < near + 8)
    full = nd.binary_closing(at >= 0, iterations=3)
    i = nd.distance_transform_edt(~good, return_distances=False, return_indices=True)
    im = col[at[i[0], i[1]]]
    im = np.stack([nd.gaussian_filter(im[..., c], 0.7) for c in range(3)], -1)
    return np.where(full[..., None], im, 255).clip(0, 255).astype(np.uint8), full


def main():
    ap = argparse.ArgumentParser()
    for n in ("prior", "panels", "out"):
        ap.add_argument(n)
    ap.add_argument("--marks", required=True)
    ap.add_argument("--az", default="0,-45,90,180")
    ap.add_argument("--points", type=int, default=3000000)
    a = ap.parse_args()
    from PIL import Image, ImageDraw
    ang = {**solve(json.loads(Path(a.marks).read_text()))[0], "back": 180.0}
    q = np.load(Path(a.prior) / "prior.npz")
    v, f, c = q["v"].astype(float), q["f"], q["c"].astype(float) * 255
    p, n, i, w = scatter(v, f, a.points)
    col = paint(p, n, np.einsum("ij,ijk->ik", w, c[f[i]]), a.panels, ang)
    meta = json.loads((Path(a.panels) / "panels.json").read_text())
    top, low, k = [], [], 2.4
    for name, az in zip(("face", "quarter", "side", "back"), map(float, a.az.split(","))):
        im, _ = view(p, col, az, k)
        Image.fromarray(im).save(Path(a.out).with_name("true_%s.png" % name))
        s = meta["size"] / H
        d = Image.open(Path(a.panels) / (name + ".png")).convert("RGB")
        d = d.resize((round(d.width / s * k), round(d.height / s * k)), Image.LANCZOS)
        o = Image.new("RGB", (im.shape[1], im.shape[0]), "white")
        o.paste(d, ((o.width - d.width) // 2, 0))
        for t, pic, text in ((top, o, "%s: drawn at %+.0f" % (name, ang[name])), (low, Image.fromarray(im), "redrawn at %+.0f" % az)):
            ImageDraw.Draw(pic).text((14, 10), text, fill=(200, 0, 0), font_size=30)
            t.append(np.asarray(pic))
    Image.fromarray(np.vstack([np.hstack(top), np.hstack(low)])).save(a.out)
    print("drawn at " + ", ".join("%s %+.1f" % q for q in ang.items()))


if __name__ == "__main__":
    main()
