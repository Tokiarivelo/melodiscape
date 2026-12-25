"""The figure over every view of its sheet at once: the whole hero picture and the head's panels (face, profile, back, three-quarter).

A splat of the meshes (no light, about a second a view) gives the class of every pixel: skin, dark (hair, cloth), pale. The cameras are fitted
to the drawing, so a gap is a gap of shape, not of angle. The panels are the ones `panels.py` redrew on one ruler.

~/.venvs/bpy/bin/python -m morpho.boards FIGURE.blend PANELS_DIR OUT.png --who gen5 [--hero FIGURE.png] [--views face,side,back,quarter]     (from ai/)
Prints, per view, the overlap of the skin and of the whole outline, and the largest gaps row by row (head units, + = model wider).
"""
import argparse
import importlib
import json
from pathlib import Path

import bpy  # noqa: I001
import numpy as np

GROUND, SKIN, DARK, PALE = 0, 1, 2, 3
PAINT = np.array([(255, 255, 255), (226, 140, 92), (46, 40, 44), (205, 215, 235)], np.uint8)
FEW = 250000                  # points a camera is fitted with, at half size
CENTRE = (0, 95, 95)          # the middle of the hair, head frame
H = 231.4                     # head units from the eyes to the hair's top (120 units between the pupils)


def cloud(density=1.0, seed=0, only=None):
    """Points on every mesh, with their colour: large faces are sampled, so a plinth's flat top is not a hole."""
    rng = np.random.default_rng(seed)
    P, C, hair = [], [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or (only and not only(o.name)):
            continue
        me = o.data
        me.calc_loop_triangles()
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        c = np.empty(len(v) * 4, np.float32)
        me.color_attributes["Col"].data.foreach_get("color", c)
        c = c.reshape(-1, 4)[:, :3]
        t = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", t)
        t = t.reshape(-1, 3)
        a = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2
        n = rng.poisson(np.minimum(a * density, 4e5))
        i = np.repeat(np.arange(len(t)), n)
        w = rng.dirichlet((1, 1, 1), len(i)).astype(np.float32)
        P.append(np.einsum("ij,ijk->ik", w, v[t[i]]))
        C.append(np.einsum("ij,ijk->ik", w, c[t[i]]))
        hair.append(np.full(len(i), o.name in ("curls", "hair_mass") or o.name.startswith("lashes")))
    return np.concatenate(P), np.concatenate(C), np.concatenate(hair)


def label(rgb, hair=None):
    """Classes of sRGB colours 0..255."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    out = np.full(rgb.shape[:-1], DARK)
    out[(r > 105) & (r - b > 38) & (r > g)] = SKIN
    out[(rgb.mean(-1) > 135) & (rgb.max(-1) - rgb.min(-1) < 62)] = PALE
    if hair is not None:
        out[hair] = DARK
    return out


def splat(uv, depth, lab, shape, thick=14.0):
    """Nearest point per pixel; a pixel that saw through a pinhole to something far behind its neighbours takes their class."""
    from scipy import ndimage as nd
    h, w = shape
    i, j = np.floor(uv[:, 1]).astype(int), np.floor(uv[:, 0]).astype(int)
    ok = (i >= 0) & (i < h) & (j >= 0) & (j < w)
    k, d, l = i[ok] * w + j[ok], depth[ok], lab[ok]
    o = np.argsort(-d, kind="stable")                      # far first: the last written is the nearest
    im = np.zeros(h * w, int)
    im[k[o]] = l[o]
    z = np.full(h * w, 1e6)
    z[k[o]] = d[o]
    im, z = im.reshape(h, w), z.reshape(h, w)
    full = nd.binary_closing(np.pad(im > 0, 3), iterations=2)[3:-3, 3:-3]
    front = nd.percentile_filter(z, 25, size=5)
    good = (im > 0) & (z < front + thick)
    idx = nd.distance_transform_edt(~good, return_distances=False, return_indices=True)
    return np.where(full, im[idx[0], idx[1]], 0)


def drawn(im):
    """Classes of a drawing: the backdrop is what is pale and touches the edge."""
    from scipy import ndimage as nd
    a = nd.gaussian_filter(np.asarray(im.convert("RGB"), float), (0.8, 0.8, 0))
    c = label(a)
    lab, _ = nd.label((a.min(-1) > 212))
    e = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    size = np.bincount(lab.ravel())
    c[np.isin(lab, e[e > 0]) | (lab > 0) & (size[lab] > 0.004 * lab.size)] = GROUND        # also the white seen between the legs
    c[(c == PALE) & nd.binary_dilation(c == GROUND, iterations=2)] = GROUND
    return c


def iou(a, b):
    return (a & b).sum() / max((a | b).sum(), 1)


def look(q, az, el, roll, far=0.0):
    """Points seen from az, el (degrees): right, up, depth; far > 0: a lens at that distance."""
    a, e, r = np.radians([az, el, roll])
    x, y = np.cos(a) * q[:, 0] + np.sin(a) * q[:, 1], -np.sin(a) * q[:, 0] + np.cos(a) * q[:, 1]
    z, y = np.cos(e) * q[:, 2] + np.sin(e) * y, np.cos(e) * y - np.sin(e) * q[:, 2]
    x, z = np.cos(r) * x - np.sin(r) * z, np.sin(r) * x + np.cos(r) * z
    if far:
        k = far / (far + y)
        x, z = x * k, z * k
    return x, z, y


def fit(score, x0, step, rounds=5):
    """Coordinate search: small, robust to a stepped score."""
    x, s = list(x0), score(x0)
    step = list(step)
    for _ in range(rounds):
        for i in range(len(x)):
            if not step[i]:
                continue
            for d in (step[i], -step[i]):
                while True:
                    y = list(x)
                    y[i] += d
                    t = score(y)
                    if t <= s + 1e-5:
                        break
                    x, s = y, t
        step = [q / 2 for q in step]
    return x, s


def gaps(ref, mod, k, top=6):
    """Row bands where an outline's left or right edge is off: (row z, side, model minus drawing in units, + = the model sticks out)."""
    out = []
    n = max(1, int(8 * k))
    for i in range(0, ref.shape[0] - n, n):
        a, b = ref[i:i + n].mean(0) > 0.5, mod[i:i + n].mean(0) > 0.5
        if a.any() and b.any():
            xa, xb = np.flatnonzero(a), np.flatnonzero(b)
            out += [(i + n / 2, "L", (xa[0] - xb[0]) / k), (i + n / 2, "R", (xb[-1] - xa[-1]) / k)]
    return sorted(out, key=lambda q: -abs(q[2]))[:top]


def rays(ref, mod, c, az, k):
    """The hair's edge seen from its centre, every 6 degrees: (3D direction in the head frame, drawing minus model, units)."""
    out, a = [], np.radians(az)
    for t in np.radians(np.arange(-60, 241, 6)):
        r = np.arange(20 * k, 260 * k, 0.5)
        i, j = np.round(c[1] - np.sin(t) * r).astype(int), np.round(c[0] + np.cos(t) * r).astype(int)
        ok = (i >= 0) & (i < ref.shape[0]) & (j >= 0) & (j < ref.shape[1])
        e = []
        for m in (ref, mod):
            q = np.where(ok, m[np.clip(i, 0, m.shape[0] - 1), np.clip(j, 0, m.shape[1] - 1)], 0)
            n = np.flatnonzero(q > 0)
            e.append((r[n[-1]] / k, q[max(0, n[-1] - int(9 * k)):n[-1] + 1]) if len(n) else (0, np.zeros(1)))
        if (e[0][1] == DARK).mean() > 0.7 and (e[1][1] == DARK).mean() > 0.7:
            out.append((np.cos(t) * np.cos(a), np.cos(t) * np.sin(a), np.sin(t), e[0][0] - e[1][0]))
    return [[round(float(v), 3) for v in q] for q in out]


def edges(ref, mod, y0, k, side):
    """Row by row, drawing minus model: the face's front line on a profile, the skin's half width on a face (below the ears)."""
    out = []
    for z in range(-165 if side else -150, 90 if side else -86, 3):
        i = int(round(y0 - z * k))
        e = []
        for m in (ref, mod):
            q = m[max(0, i - 1):i + 2]
            n = np.flatnonzero((q > 0).mean(0) > 0.5) if side else np.flatnonzero(((q > 0)).mean(0) > 0.5)
            e.append((n[0] / k if side else (n[-1] - n[0]) / 2 / k) if len(n) else np.nan)
        out.append((z, round(float(e[0] - e[1]), 2)))
    return [q for q in out if np.isfinite(q[1])]


def difference(a, b):
    d = np.full(a.shape + (3,), 255, np.uint8)
    d[(a == b) & (a > 0)] = (205, 205, 205)
    d[(a == b) & (a == DARK)] = (140, 140, 140)
    d[(a != b) & (a > 0) & (b > 0)] = (250, 190, 60)          # both there, another material
    d[(a > 0) & (b == 0)] = (222, 60, 60)                     # missing on the model
    d[(a == 0) & (b > 0)] = (60, 90, 222)                     # the model sticks out
    return d


def head_board(who, name, png, meta, pts, col, hair, k=1.0, angles=None):
    from PIL import Image
    im = Image.open(png)
    s, chin = meta["size"] / H, meta["consensus"]["chin"]
    im = im.resize((round(im.width * k / s), round(im.height * k / s)), Image.LANCZOS)
    ref = drawn(im)
    h, w = ref.shape
    y0, cut = 1.12 * H * k, int((1.12 * H + chin * H - 12) * k)              # below the chin the neck and the shirt are the hero's matter
    o, *e = who.pose(np.vstack([np.zeros(3), np.eye(3)]))
    q = (pts - o) @ np.stack([(i - o) / np.linalg.norm(i - o) for i in e], 1) / who.K
    q = q - [0, 60, 0]
    keep = q[:, 2] > -chin * H - 40
    q, lab = q[keep], label(srgb(col[keep]), hair[keep])

    few = slice(None, None, max(1, len(q) // FEW))
    small = ref[::2, ::2]

    def view(p, at=slice(None), z2=1):
        x, z, d = look(q[at], p[0], p[1], 0)
        return splat(np.c_[w / 2 + (x + p[2]) * k, y0 - (z + p[3]) * k] / z2, d, lab[at], ref.shape if z2 == 1 else small.shape)

    def score(p):
        b, c = view(p, few, 2)[:cut // 2], small[:cut // 2]
        return iou(c == SKIN, b == SKIN) + iou(c > 0, b > 0)
    az = {"face": 0, "side": 90, "back": 180}.get(name)
    if angles and name in angles:                             # solved on all drawings at once (angles.py): a "profile" is rarely at 90 degrees
        az = angles[name]
    if az is None:                                            # how much closer the pupils stand than on the face panel is how far the head turned
        q_ = meta["views"][name]["pupils"] / meta["views"]["face"]["pupils"]
        az = -np.degrees(np.arccos(min(q_, 1)))
    p, _ = fit(score, (az, 0, 0 if name != "side" else -55, 0), (0, 0, 8, 4), 4)
    mod = view(p)
    res = dict(view=name, camera=[round(float(i), 1) for i in p], skin=iou(ref[:cut] == SKIN, mod[:cut] == SKIN), outline=iou(ref[:cut] > 0, mod[:cut] > 0),
               gaps=[(round((y0 - r) / k), s, round(g, 1)) for r, s, g in gaps(ref[:cut] > 0, mod[:cut] > 0, k)])
    cx, cz = np.cos(np.radians(p[0])) * CENTRE[0] + np.sin(np.radians(p[0])) * (CENTRE[1] - 60), CENTRE[2]
    res["rays"] = rays(ref, mod, (w / 2 + (cx + p[2]) * k, y0 - (cz + p[3]) * k), p[0], k)
    if name in ("face", "side"):
        res["rows"] = edges(ref, mod, y0, k, name == "side")
    return res, (np.asarray(im.convert("RGB")), PAINT[ref], PAINT[mod], difference(ref, mod))


def srgb(c):
    c = np.clip(c, 0, 1)
    return 255 * np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def hero_board(who, png, pts, col, hair, k=0.8):
    """The whole figure. It is modelled in the sheet's own pixels, so the camera is known (who.X0, Z0, EL), never fitted: a fitted
    scale hides a head that is too small behind a plinth that is too tall."""
    from PIL import Image
    im = Image.open(png).convert("RGB")
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    ref = drawn(im)
    ref[0], ref[-1] = GROUND, GROUND
    x, z, d = look(pts, 0, who.EL, 0)
    mod = splat(np.c_[(who.X0 + x) * k, (who.Z0 - z) * k], d, label(srgb(col), hair), ref.shape)
    res = dict(view="hero", camera=[0, who.EL], skin=iou(ref == SKIN, mod == SKIN), outline=iou(ref > 0, mod > 0),
               gaps=[(round(who.Z0 - r / k), s, round(g, 1)) for r, s, g in gaps(ref > 0, mod > 0, k, 14)])
    return res, (np.asarray(im), PAINT[ref], PAINT[mod], difference(ref, mod))


def use(who):
    """A cast module with its own H (a child's head: other proportions, other units) sets the ruler of every tool."""
    global H
    H = getattr(who, "H", 231.4)


def call(q):
    return one(q)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("panels")
    ap.add_argument("out")
    ap.add_argument("--who", required=True)
    ap.add_argument("--hero", default="", help="the whole figure cropped from the sheet at its origin (0, 0), same scale")
    ap.add_argument("--views", default="face,side,back,quarter")
    ap.add_argument("--marks", default="", help="landmarks of the drawings: each is then compared at its true angle")
    a = ap.parse_args()
    from .tilt import require
    require(a.panels)
    from PIL import Image
    who = importlib.import_module(".cast." + a.who, __package__)
    use(who)
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    pts, col, hair = cloud(0.7)
    meta = json.loads((Path(a.panels) / "panels.json").read_text())
    angles = None
    if a.marks:
        from .angles import solve
        angles = solve(json.loads(Path(a.marks).read_text()))[0]
    todo = [("hero", None)] if a.hero else []
    todo += [(v, Path(a.panels) / (v + ".png")) for v in a.views.split(",") if v]
    rows, out = [], []
    global one                                                # the pool's children inherit the points: nothing is copied

    def one(q):
        return hero_board(who, a.hero, pts, col, hair) if q[0] == "hero" else head_board(who, *q, meta, pts, col, hair, angles=angles)
    from multiprocessing import get_context
    with get_context("fork").Pool(min(4, len(todo))) as pool:
        done = pool.map(call, todo, 1)
    for (name, _), (res, ims) in zip(todo, done):
        print("%-8s skin %.3f  outline %.3f  camera %s" % (name, res["skin"], res["outline"], res["camera"]))
        print("         gaps " + "  ".join("z%d %s %+.0f" % q for q in res["gaps"]), flush=True)
        out.append(res)
        rows.append(np.concatenate(ims, 1))
    W = max(r.shape[1] for r in rows)
    Image.fromarray(np.concatenate([np.pad(r, ((0, 6), (0, W - r.shape[1]), (0, 0)), constant_values=255) for r in rows])).save(a.out)
    Path(a.out).with_suffix(".json").write_text(json.dumps(out, indent=1, default=float))
    print("mean     skin %.3f  outline %.3f" % tuple(np.mean([[r["skin"], r["outline"]] for r in out], 0)))


if __name__ == "__main__":
    main()
