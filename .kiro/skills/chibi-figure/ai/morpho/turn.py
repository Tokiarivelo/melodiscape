"""The head in clay, seen from every angle, in seconds: what a colour render hides (a bump on a cheek, a dent, a flat side).

Only the skin is meshed (no hair, no colour, no renderer), then lit by its own normals. Every row of the sheet starts with the drawing when one
is known at that angle, at the same scale and on the same rows.

~/.venvs/bpy/bin/python -m morpho.turn gen5 OUT.png [--panels DIR] [--az -80,-60,...] [--el 0] [--step 2.6]     (from ai/)
Prints, for every angle, where the far outline swells: how far it stands out of the smooth line between the brow and the jaw (head units).
"""
import argparse
import importlib
import json
from pathlib import Path

import numpy as np

from . import head
from .kit import mesh, relax

H = 231.4                     # head units from the eyes to the hair's top, as in boards.py
KEY = np.array([-0.45, -0.62, 0.64])


def clay(who, step=2.6):
    """The bald head in the grown head's own units, eyes closed by their balls: vertices, faces, normals."""
    head.residue.cache_clear()
    parts = [mesh(head.skin, (-185, -80, -235), (185, 255, 235), step)]
    parts += [mesh(lambda P: head.eyeball(P, s), (s * 60 - 42, -30, -42), (s * 60 + 42, 70, 42), 2.0) for s in (-1, 1)]
    V_, F_, N_ = [], [], []
    for i, (v, f) in enumerate(parts):
        if not i:
            v = relax(v, f, 3)
        g = who.grow(v) / who.K
        f = np.asarray(f)
        if i:
            f = f[(head.lid_distance(np.abs(v[:, 0]), v[:, 2]) < 2)[f].all(1) & (v[f[:, 0], 1] < 20)]
        t = f[:, [0, 1, 2]] if f.shape[1] == 3 else np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]]
        n = np.cross(g[t[:, 1]] - g[t[:, 0]], g[t[:, 2]] - g[t[:, 0]])
        m = np.zeros_like(g)
        for k in range(3):
            np.add.at(m, t[:, k], n)
        m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
        if ((g - g.mean(0)) * m).sum(1).mean() < 0:
            m = -m
        F_.append(t + sum(map(len, V_)))
        V_.append(g)
        N_.append(m)
    return np.concatenate(V_), np.concatenate(F_), np.concatenate(N_)


def points(v, f, n, density=5.0, seed=1):
    """Points spread on the faces, with their normals."""
    rng = np.random.default_rng(seed)
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    i = np.repeat(np.arange(len(f)), rng.poisson(a * density))
    w = rng.dirichlet((1, 1, 1), len(i))
    return np.einsum("ij,ijk->ik", w, v[f[i]]), np.einsum("ij,ijk->ik", w, n[f[i]])


def view(p, n, az, el=0.0, k=1.0, box=(-190, 190, -190, 170)):
    """Lit picture and mask from az, el (degrees); k pixels a unit; the head turns about its own axis (y = 60)."""
    a, e = np.radians([az, el])
    R = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
    R = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]]) @ R
    q, m = (p - [0, 60, 0]) @ R.T, n @ R.T
    x0, x1, z0, z1 = box
    w, h = round((x1 - x0) * k), round((z1 - z0) * k)
    j, i = ((q[:, 0] - x0) * k).astype(int), ((z1 - q[:, 2]) * k).astype(int)
    ok = (i >= 0) & (i < h) & (j >= 0) & (j < w) & (m[:, 1] < 0.15)
    o = np.flatnonzero(ok)[np.argsort(-q[ok, 1], kind="stable")]
    im = np.full(h * w, np.nan)
    light = np.clip(m @ (KEY / np.linalg.norm(KEY)), 0, 1) * 0.62 + 0.20 + 0.16 * np.clip(m[:, 0], 0, 1) + 0.10 * np.clip(-m[:, 1], 0, 1)
    im[i[o] * w + j[o]] = light[o]
    im = im.reshape(h, w)
    from scipy import ndimage as nd
    miss = np.isnan(im)
    full = nd.binary_closing(~miss, iterations=2)
    idx = nd.distance_transform_edt(miss, return_distances=False, return_indices=True)
    return nd.gaussian_filter(np.where(full, im[idx[0], idx[1]], 0.97), 0.6), full


def swell(mask, side, k, box, lo=-150, hi=60):
    """How far the outline stands out of a smooth line (its own, blurred over a cheek's height): [(z, units)], + = a bump, - = a hollow."""
    from scipy.ndimage import gaussian_filter1d
    z1 = box[3]
    zs = np.arange(lo, hi, 2.0)
    i = ((z1 - zs) * k).astype(int)
    x = np.array([np.flatnonzero(mask[r])[-1 if side > 0 else 0] if mask[r].any() else np.nan for r in i]) * side / k
    x = gaussian_filter1d(np.nan_to_num(x, nan=np.nanmean(x)), 1.5)
    # against the chord of a window: 80 units of height
    out = []
    for c in range(len(zs)):
        a, b = max(0, c - 20), min(len(zs) - 1, c + 20)
        t = (c - a) / (b - a)
        out.append(x[c] - (x[a] * (1 - t) + x[b] * t))
    return zs, np.array(out)


def over(panels, marks, p, n, k=2.4):
    """Each drawing at its true angle (morpho.angles) with the model's outline and creases drawn on it, and the same view in clay beside it.
    -> pictures, {view: [(z, drawing minus model on the far or front side, near side)]} in units."""
    from PIL import Image
    from scipy import ndimage as nd
    from .angles import solve
    from .boards import drawn
    ang, y, _, off = solve(marks)
    tip = marks.get("tip", -60.0)                                       # where the model's own nose ends: the drawings only give depths from it
    meta = json.loads((Path(panels) / "panels.json").read_text())
    box, out, gap = (-165, 165, -195, 110), [], {}
    for name, a in ang.items():
        im = Image.open(Path(panels) / (name + ".png")).convert("RGB")
        s = meta["size"] / H
        u0 = off[name] - np.sin(np.radians(a)) * (tip - y["nose_tip"]) + np.sin(np.radians(a)) * 60            # the view turns about y = 60
        w, h = round((box[1] - box[0]) * k), round((box[3] - box[2]) * k)
        x, z = im.width / 2 + (box[0] + u0) * s, 1.12 * meta["size"] - box[3] * s
        ref = im.transform((w, h), Image.AFFINE, (s / k, 0, x, 0, s / k, z), Image.BICUBIC, fillcolor=(255, 255, 255))
        lit, mask = view(p, n, a, 0, k, box)
        c = drawn(ref)
        rows = []
        for z_ in range(-160, 80, 5):
            i = round((box[3] - z_) * k)
            q, m = np.flatnonzero((c[i - 2:i + 3] == 1).mean(0) > 0.5), np.flatnonzero(mask[i])
            if len(q) and len(m):
                rows.append((z_, round((q[0] - m[0]) / k, 1), round((q[-1] - m[-1]) / k, 1)))
        gap[name] = rows
        edge = mask ^ nd.binary_erosion(mask, iterations=2)
        cr = np.abs(nd.gaussian_laplace(np.where(mask, lit, 0.5), 2.0)) > 0.035
        a_ = np.asarray(ref).copy()
        a_[cr & nd.binary_erosion(mask, iterations=5)] = (0, 200, 90)
        a_[edge] = (0, 60, 255)
        cl = np.repeat((np.clip(lit, 0, 1) * 255).astype(np.uint8)[..., None], 3, 2)
        out.append(np.concatenate([np.asarray(ref), a_, cl], 1))
    return out, gap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who")
    ap.add_argument("out")
    ap.add_argument("--panels", default="")
    ap.add_argument("--marks", default="", help="landmarks of the drawings: also writes OUT_over.png, each drawing under the model's outline")
    ap.add_argument("--az", default="-75,-60,-45,-32,-20,-10,0,10,20,32,45,60,75,90")
    ap.add_argument("--el", type=float, default=0)
    ap.add_argument("--step", type=float, default=2.6)
    ap.add_argument("--cols", type=int, default=5)
    a = ap.parse_args()
    from PIL import Image, ImageDraw
    who = importlib.import_module(".cast." + a.who, __package__)
    p, n = points(*clay(who, a.step))
    box, k = (-190, 190, -190, 170), 1.3
    ims = []
    if a.marks:
        im, gap = over(a.panels, json.loads(Path(a.marks).read_text()), p, n)
        Image.fromarray(np.concatenate(im)).save(a.out.replace(".png", "_over.png"))
        for v, g in gap.items():
            print(v, "drawing minus model (left, right): " + " ".join("%d:%+.0f,%+.0f" % q for q in g))
    if a.panels:
        meta = json.loads((Path(a.panels) / "panels.json").read_text())
        for name in ("quarter", "face", "side"):
            im = Image.open(Path(a.panels) / (name + ".png")).convert("RGB")
            s = meta["size"] / H / k
            im = im.resize((round(im.width / s), round(im.height / s)), Image.LANCZOS)
            y, x = round((1.12 * H - box[3]) * k), im.width // 2 + round(box[0] * k)
            ims.append((name, im.crop((x, y, x + round(380 * k), y + round(360 * k)))))
    for az in map(float, a.az.split(",")):
        im, m = view(p, n, az, a.el, k, box)
        side = -1 if az > 0 else 1
        zs, q = swell(m, side, k, box)
        i, j = np.argmax(q), np.argmin(q)
        print("az %4d  far outline: +%.1f at z %d, %.1f at z %d" % (az, q[i], zs[i], q[j], zs[j]))
        ims.append(("%d" % az, Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).convert("RGB")))
    w, h = round(380 * k), round(360 * k)
    out = Image.new("RGB", (w * a.cols, h * -(-len(ims) // a.cols)), "white")
    for i, (t, im) in enumerate(ims):
        out.paste(im, (i % a.cols * w, i // a.cols * h))
        ImageDraw.Draw(out).text((i % a.cols * w + 8, i // a.cols * h + 6), t, fill=(200, 0, 0))
    out.save(a.out)


if __name__ == "__main__":
    main()
