"""An image-to-3D head (TripoSR on one head-only cut-out) brought into the modeller's frame: measured on the same boards, then compared as relief.

TripoSR sees one drawing: its outline there is right and everything else is its guess, but a guess learnt on many heads. The modeller knows every
outline and guesses what lies between them (cheeks, eye sockets, the way to the nose). So: outlines from the drawings, the ground between from here.

~/.venvs/bpy/bin/python -m morpho.prior RAW.obj PANELS_DIR OUT_DIR --who gen5 --marks MARKS.json [--az 0]     (from ai/)
`morpho.prior --cut PANELS_DIR OUT_DIR [share kept under the chin]` makes the cut-outs, run_tripo.py (its own venv) RAW.obj; --az is the solved angle of the drawing it was made from. Writes prior.npz (vertices, faces, colours in the head frame),
board.png and relief.png (model | prior | gap), and prints the overlaps with every drawing and, region by region, how the two reliefs agree. Then `morpho.prior --teach morpho/cast/gen5.json DIR [DIR ...]` keeps what several runs agree on.
"""
import argparse
import importlib
import json
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

from . import boards
from .boards import SKIN, drawn, fit, head_board, iou, label, look, splat, srgb

REGIONS = {"forehead": (-70, 70, 35, 80), "brow": (-85, 85, 14, 34), "eyes": (-90, 90, -14, 13), "nose": (-42, 42, -75, -15), "cheeks": (42, 100, -80, -18),
           "muzzle": (-50, 50, -118, -78), "chin": (-45, 45, -160, -122), "jaw": (50, 95, -130, -82)}


def load(path):
    """Vertices, triangles, colours (0..1, as drawn). TripoSR looks along +x with z up; the head frame has the face at -y."""
    v, f = [], []
    for line in Path(path).read_text().splitlines():
        if line.startswith("v "):
            v.append(line.split()[1:7])
        elif line.startswith("f "):
            f.append([int(q.split("/")[0]) - 1 for q in line.split()[1:4]])
    v = np.array(v, float)
    return np.c_[v[:, 1], -v[:, 0], v[:, 2]], np.array(f), v[:, 3:6]


def turn(p, yaw, pitch, about=(0, 95, 0)):
    a, b = np.radians([yaw, pitch])
    q = p - about
    q = np.c_[np.cos(a) * q[:, 0] - np.sin(a) * q[:, 1], np.sin(a) * q[:, 0] + np.cos(a) * q[:, 1], q[:, 2]]
    return np.c_[q[:, 0], np.cos(b) * q[:, 1] - np.sin(b) * q[:, 2], np.sin(b) * q[:, 1] + np.cos(b) * q[:, 2]] + about


def register(p, col, panels, angles, use=("face", "side", "quarter")):
    """Size, turn, nod and place that lay it on the drawings at their true angles: skin and outline, all views at once."""
    from PIL import Image
    meta = json.loads((Path(panels) / "panels.json").read_text())
    k, s = 0.5, meta["size"] / boards.H / 0.5
    ref = {}
    for n in use:
        im = Image.open(Path(panels) / (n + ".png")).convert("RGB")
        r = drawn(im.resize((round(im.width / s), round(im.height / s)), Image.LANCZOS))
        ref[n] = r[:int((1.12 + meta["consensus"]["chin"]) * boards.H * k)]
    lab = label(srgb(np.asarray(col) ** 2.2))
    few = np.random.default_rng(0).choice(len(p), min(len(p), 60000), replace=False)
    lo, hi = p.min(0), p.max(0)
    c = (lo + hi) / 2
    size = 430 / (hi[2] - lo[2])
    q0 = (p - c) * size + [0, 95, 30]

    def put(x):
        return turn((q0[few] - [0, 95, 30]) * x[0] + [x[1], 95 + x[2], 30 + x[3]], x[4], x[5])

    slide = {n: 0.0 for n in use}

    def score(x, full=False):
        t = 0
        q = put(x)
        for n in use:
            u, z, d = look(q - [0, 60, 0], angles[n], 0, 0)
            r, best = ref[n], 9
            for du in slide[n] + np.array([-8, -4, 0, 4, 8]):                                    # a panel's sideways place on its page means nothing
                m = splat(np.c_[r.shape[1] / 2 + (u + du) * k, 1.12 * boards.H * k - z * k], d, lab[few], r.shape)
                g = 2 - iou(m == SKIN, r == SKIN) - iou(m > 0, r > 0)
                if g < best:
                    best, at = g, du
            slide[n] = at
            t += best
        return -t / len(use)                                  # `fit` climbs
    for n in use:                                             # first the sideways places
        slide[n] = min(range(-80, 81, 16), key=lambda du: _slide(put([1, 0, 0, 0, 0, 0]), lab[few], ref[n], angles[n], du, k))
    x, s_ = fit(score, [1.0, 0, 0, 0, 0, 0], (0.06, 0, 16, 16, 4, 4), 4)
    q = turn((q0 - [0, 95, 30]) * x[0] + [x[1], 95 + x[2], 30 + x[3]], x[4], x[5])
    return q, x, s_


def _slide(q, lab, r, az, du, k):
    u, z, d = look(q - [0, 60, 0], az, 0, 0)
    m = splat(np.c_[r.shape[1] / 2 + (u + du) * k, 1.12 * boards.H * k - z * k], d, lab, r.shape)
    return -iou(m > 0, r > 0)


def depth(v, f, box=(-125, 125, -175, 100), step=1.0):
    """The front surface as a map y(x, z): the nearest point of every column."""
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    rng = np.random.default_rng(0)
    i = np.repeat(np.arange(len(f)), rng.poisson(a * 6 / step ** 2))
    p = np.einsum("ij,ijk->ik", rng.dirichlet((1, 1, 1), len(i)), v[f[i]])
    h, w = int((box[3] - box[2]) / step), int((box[1] - box[0]) / step)
    j, r = ((p[:, 0] - box[0]) / step).astype(int), ((box[3] - p[:, 2]) / step).astype(int)
    ok = (j >= 0) & (j < w) & (r >= 0) & (r < h) & (p[:, 1] < 90)
    z = np.full(h * w, np.nan)
    o = np.flatnonzero(ok)[np.argsort(-p[ok, 1])]
    z[r[o] * w + j[o]] = p[o, 1]
    z = z.reshape(h, w)
    from scipy import ndimage as nd
    miss = np.isnan(z)
    idx = nd.distance_transform_edt(miss, return_distances=False, return_indices=True)
    return np.where(nd.binary_closing(~miss, iterations=2), nd.median_filter(z[idx[0], idx[1]], 3), np.nan)


def relief(z, sigma=22):
    """What stands out of the smooth face: the map minus itself blurred (holes ignored)."""
    from scipy.ndimage import gaussian_filter as g
    ok = np.isfinite(z)
    m = g(np.where(ok, z, 0), sigma) / np.maximum(g(ok.astype(float), sigma), 1e-3)
    return np.where(ok, m - z, np.nan)


def agree(a, b, box=(-125, 125, -175, 100)):
    """Region by region: correlation of the reliefs, mean and rms gap of the surfaces (units, + = the second is further forward)."""
    out, ra, rb = {}, relief(a), relief(b)
    for n, (x0, x1, z0, z1) in REGIONS.items():
        sides = [(x0, x1)] if x0 < 0 else [(x0, x1), (-x1, -x0)]
        A, B, D = [], [], []
        for u0, u1 in sides:
            w = (slice(int(box[3] - z1), int(box[3] - z0)), slice(int(u0 - box[0]), int(u1 - box[0])))
            ok = np.isfinite(ra[w]) & np.isfinite(rb[w])
            A, B, D = A + [ra[w][ok]], B + [rb[w][ok]], D + [(a - b)[w][ok]]
        A, B, D = map(np.concatenate, (A, B, D))
        out[n] = (float(np.corrcoef(A, B)[0, 1]), float(D.mean()), float(np.sqrt(((D - D.mean()) ** 2).mean())))
    return out


def trust(x, z):
    """Where the outlines say nothing: brow, sockets, root of the nose, top of the cheeks. Nose, lips, lids, chin and hair keep their own measures;
    lower and further out the generated heads carry noise and the drawing's shading."""
    s = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    x = np.abs(x)
    w = s((104 - x) / 34) * s((72 - z) / 40) * s((z + 84) / 46)                                                     # the hair, the side, the beard
    w = w * (1 - s((54 - x) / 18) * s((-22 - z) / 20))                                                                # nose and mouth
    w = w * (1 - s((20 - x) / 12) * s((8 - z) / 12))                                                                  # the bridge: the profile measured it
    return w * (1 - 0.65 * s(2.0 - np.hypot((x - 60) / 29, (z - 0) / 14)))                                             # the lids


def teach(folders, step=6.0, gain=0.8, cap=4.5):
    """The relief several image-to-3D heads agree on, minus the model's: a coarse, even table for oval.RELIEF. What only one of them shows is dropped."""
    from scipy.ndimage import gaussian_filter as g
    box = (-125, 125, -175, 100)
    fine, broad = [lambda z, q=q: g(np.nan_to_num(relief(z, 30)), q) for q in (3.5, 9.0)]
    y = np.arange(box[3], box[2], -1.0)[:, None]
    k = np.clip((np.abs(y - 14) - 22) / 26, 0, 1)                                   # sharp on the brow and the sockets only
    band = lambda z: fine(z) * (1 - k) + broad(z) * k
    D = []
    for f in folders:
        q = np.load(Path(f) / "depth.npz")
        d = band(q["prior"]) - band(q["model"])
        D += [d, d[:, ::-1]]
    D = np.array(D)
    m, sd = np.median(D, 0), D.std(0)
    m = np.clip(m * m ** 2 / (m ** 2 + 0.5 * sd ** 2 + 0.05), -cap, cap) * gain
    x, z = np.arange(0, 121, step), np.arange(-138, 109, step)
    X, Z = np.meshgrid(x, z)
    r, c = np.clip(np.round(box[3] - Z).astype(int), 0, m.shape[0] - 1), np.clip(np.round(X - box[0]).astype(int), 0, m.shape[1] - 1)
    return dict(x0=0.0, z0=-138.0, step=step, rows=np.round(m[r, c] * trust(X, Z), 1).tolist()), m


def cut(panels, out, low=0.0):
    """Each head drawing alone on a transparent ground: TripoSR gives a head alone its whole grid, and a head on a figure a quarter of it.
    low: share of the head height kept under the chin (0: all of the panel); white knitwear on a white page tears the cut, so leave it out."""
    from PIL import Image
    from scipy import ndimage as nd
    Path(out).mkdir(parents=True, exist_ok=True)
    for n in ("face", "quarter", "side"):
        im = Image.open(Path(panels) / (n + ".png")).convert("RGB")
        m = nd.binary_fill_holes(nd.binary_opening(drawn(im) > 0))
        lab, _ = nd.label(m)
        m = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
        p = np.asarray(im, float)
        page = (p.min(-1) > 190) & (np.ptp(p, axis=-1) < 30)                        # the page seen through the outer curls
        page &= ~nd.binary_dilation((p[..., 0] > 105) & (p[..., 0] - p[..., 2] > 38), iterations=9)      # an eye near the outline is no page
        m &= ~(nd.binary_dilation(page) & (nd.distance_transform_edt(m) < 0.035 * im.height))
        if low:
            meta = json.loads((Path(panels) / "panels.json").read_text())
            m[int((1.12 + meta["consensus"]["chin"] + low) * meta["size"]):] = False
        a = np.clip(nd.gaussian_filter(nd.binary_erosion(m).astype(float), 1.0) * 255, 0, 255).astype(np.uint8)
        Image.fromarray(np.dstack([np.asarray(im), a])).crop(Image.fromarray(a).getbbox()).save(Path(out) / (n + ".png"))


def main():
    if "--cut" in sys.argv:                                   # morpho.prior --cut PANELS_DIR OUT_DIR [0.2]
        i = sys.argv.index("--cut")
        cut(*sys.argv[i + 1:i + 3], *map(float, sys.argv[i + 3:i + 4]))
        return
    if "--teach" in sys.argv:                                 # morpho.prior --teach CAST.json DIR [DIR ...]
        i = sys.argv.index("--teach")
        path, table = Path(sys.argv[i + 1]), teach(sys.argv[i + 2:])[0]
        path.write_text(json.dumps({**json.loads(path.read_text()), "relief": table}))
        a = np.array(table["rows"])
        print("relief learnt: %d x %d, from %+.1f to %+.1f units" % (*a.shape, a.min(), a.max()))
        return
    ap = argparse.ArgumentParser()
    for n in ("raw", "panels", "out"):
        ap.add_argument(n)
    ap.add_argument("--who", default="gen5")
    ap.add_argument("--marks", required=True)
    ap.add_argument("--az", type=float, default=0.0)
    a = ap.parse_args()
    from PIL import Image
    from . import oval
    from .angles import solve
    from .turn import clay
    who = importlib.import_module(".cast." + a.who, __package__)
    boards.use(who)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ang = {"back": 180.0, **solve(json.loads(Path(a.marks).read_text()))[0]}
    v, f, c = load(a.raw)
    v = turn(v, a.az, 0, (0, 0, 0))
    v, x, s = register(v, c, a.panels, ang)
    print("size, x, y, z, turn, nod", np.round(x, 2), "misfit %.3f" % -s)
    np.savez_compressed(out / "prior.npz", v=v.astype(np.float32), f=f.astype(np.int32), c=c.astype(np.float32))
    rng = np.random.default_rng(0)
    i = rng.integers(0, len(f), 1500000)
    w = rng.dirichlet((1, 1, 1), len(i))
    p, q = np.einsum("ij,ijk->ik", w, v[f[i]]), np.einsum("ij,ijk->ik", w, c[f[i]])
    meta, ims, tot = json.loads((Path(a.panels) / "panels.json").read_text()), [], []
    for n in ("face", "side", "back", "quarter"):
        r = head_board(who, n, Path(a.panels) / (n + ".png"), meta, who.place(p), q ** 2.2, np.zeros(len(p), bool), angles=ang)
        ims.append(np.concatenate(r[1], 1))
        tot.append((r[0]["skin"], r[0]["outline"]))
        print("%-8s skin %.3f  outline %.3f" % (n, *tot[-1]))
    print("mean     skin %.3f  outline %.3f" % tuple(np.mean(tot, 0)))
    w = max(i.shape[1] for i in ims)
    Image.fromarray(np.concatenate([np.pad(i, ((0, 0), (0, w - i.shape[1]), (0, 0)), constant_values=255) for i in ims])).save(out / "board.png")
    oval.RELIEF = {}                                          # the model as measured, without what an earlier run lent it
    m, t, _ = clay(who, 2.2)
    A, B = depth(m, t), depth(v, f)
    B = B + np.nanmedian((A - B)[20:120, 60:190])                  # the drawings' sideways place is free, so its own depth is too: laid on the forehead
    np.savez_compressed(out / "depth.npz", model=A, prior=B)
    for n, q in agree(A, B).items():
        print("%-9s relief r %+.2f   prior forward by %+.1f   rms %.1f" % ((n,) + q))
    pic = [np.clip(128 + relief(z) * 6, 0, 255) for z in (A, B)] + [np.clip(128 + (A - B) * 6, 0, 255)]
    Image.fromarray(np.nan_to_num(np.hstack(pic), nan=255).astype(np.uint8)).resize((1500, 550)).save(out / "relief.png")


if __name__ == "__main__":
    main()
