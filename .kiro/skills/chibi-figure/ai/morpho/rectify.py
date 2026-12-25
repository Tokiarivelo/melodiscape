"""The sheet's head drawn again at the angles it should have had: true front, quarter, profile and back, before the head is modelled.

An image generator's "profile" is often turned by 20 or 30 degrees less (its far brow shows); a nose or an ear copied from it lands at the wrong
depth. The angles are solved on landmarks (morpho.angles), a first head comes from an image-to-3D model laid on every drawing (morpho.prior), then
the drawings are laid on that head, each from its own angle and on both sides, and the head is turned to where it should be.

~/.venvs/bpy/bin/python -m morpho.rectify PRIOR_DIR|face=DIR,quarter=DIR,side=DIR PANELS_DIR OUT_DIR --marks MARKS.json [--who gen8] [--az 0,-45,90,180]     (from ai/)
OUT_DIR/sheet.png: above, the drawing with its solved angle; below, the same view at the right one. OUT_DIR is itself a PANELS_DIR of straight views. A picture to look at and to measure depths on, not a texture.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from . import boards
from .boards import drawn, iou, look
from .tilt import SLACK, views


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


def distance(az, drawn_at):
    """How far a drawing is from a view; of two as far, the one that shows more of the face."""
    return abs(abs(az) - abs(drawn_at)) + 0.15 * abs(drawn_at)


def flow(a, b, rounds=((3.2, 10), (1.6, 6), (0.8, 3)), far=7):
    """The smooth shift (dy, dx) that lays picture b (h, w, channels) on picture a: an eye drawn 9 units beside the head's eye still lands on it."""
    from scipy.ndimage import gaussian_filter as g, map_coordinates
    y, x = np.mgrid[:a.shape[0], :a.shape[1]].astype(float)
    dy, dx = np.zeros(a.shape[:2]), np.zeros(a.shape[:2])
    blur = lambda im, t: np.stack([g(im[..., c], t) for c in range(im.shape[2])], -1)
    for fine, wide in rounds:
        A, B = blur(a, fine), blur(b, fine)
        for _ in range(8):
            w = np.stack([map_coordinates(B[..., c], [y + dy, x + dx], order=1, mode="nearest") for c in range(B.shape[2])], -1)
            gy, gx = np.gradient(w, axis=(0, 1))
            r = A - w
            m = [g((p * q).sum(-1), wide) for p, q in ((gy, gy), (gx, gx), (gy, gx), (gy, r), (gx, r))]
            e = 1e-6 + 0.02 * (m[0] + m[1]).max()
            det = (m[0] + e) * (m[1] + e) - m[2] ** 2
            dy += g(np.clip(((m[1] + e) * m[3] - m[2] * m[4]) / det, -1.5, 1.5), 1.2)
            dx += g(np.clip(((m[0] + e) * m[4] - m[2] * m[3]) / det, -1.5, 1.5), 1.2)
    return np.clip(dy, -far, far), np.clip(dx, -far, far)


def marks_of(rgb, on):
    """What the shift is judged on: skin, hair, and the skin's own dark features (eyes, nostrils, lips, the ear's hollows)."""
    from scipy.ndimage import gaussian_filter as g
    c = np.where(on, boards.label(rgb), 0)
    skin, lum = (c == 1).astype(float), rgb.mean(-1) / 255
    near = g(skin * lum, 14) / np.maximum(g(skin, 14), 0.05)
    return np.stack([skin * 0.6, (c > 1) * 0.6, np.where(on, np.clip(near - lum, -0.3, 0.6), 0) * (g(skin, 8) > 0.35) * 1.6], -1)


def paint(p, n, col, panels, angles, targets, k=1.0):
    """Colours of the points for each target view: every drawing that sees them serves both sides, the one drawn nearest to that view rules, others only
    fill what it does not see. Mixed evenly, two drawings that disagree give ghost eyes and double ears."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter, map_coordinates, zoom
    meta = json.loads((Path(panels) / "panels.json").read_text())
    s = meta["size"] / boards.H
    out = {q: [col * 1e-12, np.full(len(p), 1e-12)] for q in targets}
    x0, z1, shape = -230.0, 1.12 * boards.H, (round(460 * k), round(460 * k))
    dark = boards.label(col) > 1
    # one drawing rules each view, the next ones fill; two at the same distance: the one that shows more of the face
    rank = {q: sorted(angles, key=lambda h: distance(q, angles[h])) for q in targets}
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
                j0, t = solid.shape[1] / 2, slice(0, int((1.12 + meta["consensus"]["chin"]) * boards.H))
                pic = lambda du: np.histogram2d(z1 - z[see], u[see] + du + j0, bins=(np.arange(solid.shape[0] + 1), np.arange(solid.shape[1] + 1)))[0] > 0
                best = max(range(-90, 91, 3), key=lambda du: iou(pic(du)[t], solid[t]))
            y, x = z1 - z, u + best + solid.shape[1] / 2
            at = nearest(x, -y, d, 1.0, solid.shape, 0, 0)
            on = at >= 0
            t = 2.5                                                              # units a pixel: the shift is smooth, a small picture is enough
            a_, b_ = (zoom(marks_of(q_, o_), (1 / t, 1 / t, 1), order=1) for q_, o_ in ((np.where(on[..., None], col[at], 255), on), (np.asarray(small, float), solid)))
            sh = [map_coordinates(q_, [y / t, x / t], order=1, mode="nearest") * t for q_ in flow(a_, b_)]
            y, x = y + sh[0], x + sh[1]
            ok = map_coordinates(inside, [y, x], order=1, mode="constant")
            g = np.clip(f, 0, 1) ** 4 * see * np.clip((ok - 0.80) / 0.2, 0, 1) * (1 if m == 1 else 0.02)              # the mirrored drawing only fills
            rgb = np.stack([map_coordinates(im[..., i], [y * s, x * s], order=1, mode="nearest") for i in range(3)], 1)
            g = g * np.where(dark & (rgb.min(1) > 95), 0.0, 1.0)                       # the page seen between two curls is not a highlight
            for target, o in out.items():
                e = g * 0.02 ** rank[target].index(name)
                o[0] = o[0] + e[:, None] * rgb
                o[1] = o[1] + e
    return {q: c / w[:, None] for q, (c, w) in out.items()}


def _views(job):
    """All the views that stand on one head."""
    folder, jobs, panels, ang, points, k, boards.H = job
    q = np.load(Path(folder) / "prior.npz")
    v, f, c = q["v"].astype(float), q["f"], q["c"].astype(float) * 255
    p, n, i, w = scatter(v, f, points)
    chin = json.loads((Path(panels) / "panels.json").read_text())["consensus"]["chin"]
    cols = paint(p, n, np.einsum("ij,ijk->ik", w, c[f[i]]), panels, ang, [az for _, az in jobs])
    return {name: view(p, cols[az], az, k, (-215, 235, -(chin + 0.10) * boards.H, 1.12 * boards.H))[0] for name, az in jobs}


def view(p, col, az, k=2.4, box=None):
    """The coloured head from az, on white."""
    from scipy import ndimage as nd
    box = box or (-215, 215, -205, 1.12 * boards.H)
    u, z, d = look(p - [0, 60, 0], az, 0, 0)
    shape = (round((box[3] - box[2]) * k), round((box[1] - box[0]) * k))
    at = nearest(u, z, d, k, shape, box[0], box[3])
    near = nd.percentile_filter(np.where(at >= 0, d[at], 1e6), 12, 9)                     # between two points one sees the far side: such pixels take their neighbours' colour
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
    ap.add_argument("--who", default="")
    ap.add_argument("--az", default="0,-45,90,180")
    ap.add_argument("--points", type=int, default=1600000)
    a = ap.parse_args()
    from PIL import Image, ImageDraw
    ang, axis = views(a.panels, a.marks)
    if a.who:
        import importlib
        boards.use(importlib.import_module(".cast." + a.who, __package__))
    heads = dict(q.split("=") for q in a.prior.split(",")) if "=" in a.prior else {"face": a.prior}
    meta = json.loads((Path(a.panels) / "panels.json").read_text())
    top, low, new, k = [], [], {}, 2.4
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    want, by = list(zip(("face", "quarter", "side", "back"), map(float, a.az.split(",")))), {}
    for name, az in want:                                                                  # the head made from the nearest drawing has the best line there
        near = min(heads, key=lambda h: abs(ang[h])) if name == "back" else min(heads, key=lambda h: distance(az, ang[h]))
        by.setdefault(near, []).append((name, az))
    from multiprocessing import get_context
    done = {}
    straight = [n for n, az in want if abs(abs(az) - abs(ang[n])) <= SLACK]                      # a drawing that is right is not drawn again
    by = {h: [q for q in j if q[0] not in straight] for h, j in by.items()}
    by = {h: j for h, j in by.items() if j}
    with get_context("fork").Pool(min(3, len(by) or 1)) as pool:
        for d in pool.map(_views, [(heads[h], j, a.panels, ang, a.points, k, boards.H) for h, j in by.items()]):
            done.update(d)
    for name, az in want:
        s = meta["size"] / boards.H
        d = Image.open(Path(a.panels) / (name + ".png")).convert("RGB")
        d = d.resize((round(d.width / s * k), round(d.height / s * k)), Image.LANCZOS)
        o = Image.new("RGB", (round(450 * k), round((1.22 + meta["consensus"]["chin"]) * boards.H * k)), "white")
        o.paste(d, ((o.width - d.width) // 2 - round(10 * k), 0))
        im = done.get(name, np.asarray(o))
        im = np.vstack([im, np.full((max(o.height - len(im), 0), im.shape[1], 3), 255, np.uint8)])[:o.height, :o.width]
        Image.fromarray(im).save(out / (name + ".png"))
        new[name] = dict(turn=az if name in done else round(ang[name], 1), verdict="straight", drawn_at=round(ang[name], 1),
                         axis=round(-10 - (60 * float(np.sin(np.radians(az))) if name in done else -axis.get(name, 0.0)), 1))
        for t, pic, text in ((top, o, "%s: drawn at %+.0f" % (name, ang[name])), (low, Image.fromarray(im), ("redrawn at %+.0f" if name in done else "straight: kept, %+.0f") % az)):
            ImageDraw.Draw(pic).text((14, 10), text, fill=(200, 0, 0), font_size=30)
            t.append(np.asarray(pic))
    Image.fromarray(np.vstack([np.hstack(top), np.hstack(low)])).save(out / "sheet.png")
    (out / "angles.json").write_text(json.dumps(new, indent=1))
    (out / "panels.json").write_text(json.dumps({**meta, "size": k * boards.H}, indent=1))
    note = Path(a.panels) / "angles.json"
    if note.exists():
        q = json.loads(note.read_text())
        for name in q:
            q[name]["redrawn"] = str(out / (name + ".png"))
        note.write_text(json.dumps(q, indent=1))
    print("drawn at " + ", ".join("%s %+.1f" % q for q in ang.items()))


if __name__ == "__main__":
    main()
