"""The comparison sheet of a generation: the drawing, the model and TripoSR's mesh at the same angles, drawn by the same small renderer, with the two numbers of the log.

python -m morpho.deliver MODEL.glb CUT.png RAW.obj OUT.jpg [--el 4] [--title NAME]    (about 40 s; CUT = the drawing on a transparent background)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "chibi-animate"))
PAPER = 246
ANGLES = (0, 45, 90, 180)


def obj(path):
    """TripoSR's own file: x to the front, y to the right, z up, colours on the points."""
    V, F = [], []
    for line in open(path):
        if line[:2] == "v ":
            V.append([float(x) for x in line.split()[1:7]])
        elif line[:2] == "f ":
            F.append([int(x.split("/")[0]) - 1 for x in line.split()[1:4]])
    V = np.array(V)
    return np.c_[V[:, 1], -V[:, 0], V[:, 2]], np.array(F), V[:, 3:]


def model(path):
    from motion import glb
    m = glb.read(path)
    v, f, c, part, n = [], [], [], [], 0
    for p in m.parts:
        v.append(np.c_[p.v[:, 0], -p.v[:, 2], p.v[:, 1]])
        f.append(p.f + n)
        part.append(np.full(len(p.f), len(part)))
        x = np.clip(p.c[:, :3], 0, 1)
        c.append(np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055))
        n += len(p.v)
    return np.concatenate(v), np.concatenate(f), np.concatenate(c), np.concatenate(part)


def view(v, f, c, part=None, az=0.0, el=0.0, size=640, span=None, points=3_000_000):
    """Points spread on the faces that look at the camera, nearest one wins. The figure looks at -y, z up; az turns the camera towards its left. part: a number a face; hair made of
    a thousand strands does not take the points of the face."""
    t, e = np.radians([az, el])
    d = np.array([np.sin(t) * np.cos(e), -np.cos(t) * np.cos(e), np.sin(e)])
    r = np.random.default_rng(0)
    T = v[f]
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    A = np.linalg.norm(N, axis=1)
    N /= A[:, None] + 1e-12
    A = A * (N @ d > -0.05)
    if part is not None:
        A = A / np.sqrt(np.bincount(part, A) + 1e-12)[part]
    k = r.choice(len(f), points, p=A / A.sum())
    a, b = r.random((2, points))
    m = a + b > 1
    a[m], b[m] = 1 - a[m], 1 - b[m]
    w = np.c_[1 - a - b, a, b]
    P, C, N = (T[k] * w[:, :, None]).sum(1), (c[f][k] * w[:, :, None]).sum(1), N[k]
    R = np.array([np.cos(t), np.sin(t), 0])
    U = np.cross(d, R)
    span = span or np.ptp(v, 0).max() * 1.05
    q = P - (v.min(0) + v.max(0)) / 2
    x, y, z = size / 2 + q @ R * size / span, size / 2 - q @ U * size / span, q @ d
    light = np.clip(N @ (-0.4 * R + 0.55 * U + 0.73 * d), 0, 1) * 0.45 + 0.6
    col = np.clip(C * light[:, None], 0, 1) * 255
    im, Z = np.full((size, size, 3), float(PAPER)), np.full((size, size), -1e9)
    step = max(0.6, size / 1000)
    for dx in (-step, 0, step):
        for dy in (-step, 0, step):
            i, j = np.floor(x + dx).astype(int), np.floor(y + dy).astype(int)
            ok = np.flatnonzero((i >= 0) & (i < size) & (j >= 0) & (j < size))
            ok = ok[np.argsort(z[ok])]
            J = np.full((size, size), -1)
            J[j[ok], i[ok]] = ok
            depth = np.where(J >= 0, z[J], -1e9) - 1e-4 * (abs(dx) + abs(dy))
            m = depth > Z
            Z[m], im[m] = depth[m], col[J[m]]
    return Image.fromarray(im.astype(np.uint8)), Z > -1e8


def lab(im):
    x = np.asarray(im.convert("RGB"), float) / 255
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / [0.9505, 1, 1.089]
    x = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * x[..., 1] - 16, 500 * (x[..., 0] - x[..., 1]), 200 * (x[..., 1] - x[..., 2])], -1)


def box(m):
    y, x = np.where(m)
    return x.min(), y.min(), x.max() + 1, y.max() + 1


def fitted(im, mask, onto):
    """The picture brought to the height and the middle of another outline."""
    a, b = box(mask), box(onto)
    k = (b[3] - b[1]) / (a[3] - a[1])
    size = (round((a[2] - a[0]) * k), b[3] - b[1])
    out, m = Image.new("RGB", onto.shape[::-1], (PAPER,) * 3), np.zeros(onto.shape, bool)
    at = ((b[0] + b[2] - size[0]) // 2, b[1])
    out.paste(im.crop(a).resize(size, Image.LANCZOS), at)
    full = Image.new("L", onto.shape[::-1])
    full.paste(Image.fromarray((mask * 255).astype(np.uint8)).crop(a).resize(size), at)
    return out, np.asarray(full) > 127


def scores(ref, A, im, B):
    """Overlap of the outlines (best of small shifts) and mean colour distance where both are."""
    best = max(((A & S).sum() / (A | S).sum(), dy, dx) for dy in range(-16, 17, 4) for dx in range(-16, 17, 4) for S in [np.roll(B, (dy, dx), (0, 1))])
    both = A & np.roll(B, best[1:], (0, 1))
    return best[0], np.linalg.norm(lab(ref) - np.roll(lab(im), best[1:], (0, 1)), axis=-1)[both].mean()


def sheet(glb_path, cut, raw, out, el=0.0, title=""):
    q = Image.open(cut).convert("RGBA")
    if max(q.size) > 1280:
        q.thumbnail((1280, 1280), Image.LANCZOS)
    paper = Image.new("RGBA", q.size, (PAPER,) * 3 + (255,))
    paper.alpha_composite(q)
    ref, A = paper.convert("RGB"), nd.binary_fill_holes(np.asarray(q)[..., 3] > 127)
    rows, told = [], {}
    for name, mesh in (("model", model(glb_path)), ("TripoSR", obj(raw))):
        big, m = view(*mesh, az=0, el=el, size=1100)
        im, B = fitted(big, nd.binary_fill_holes(m), A)
        told[name] = scores(ref, A, im, B)
        rows.append((name, im, [view(*mesh, az=a, size=560, points=2_000_000)[0] for a in ANGLES]))
        print("%-8s outline %.3f  colour %.1f" % (name, *told[name]))
    h, font = 640, ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    w = round(q.size[0] * h / q.size[1])
    o = Image.new("RGB", (w + 560 * 4, 2 * h), (PAPER,) * 3)
    D = ImageDraw.Draw(o)
    f = box(A)
    head = (f[0], f[1], f[2], f[1] + round((f[3] - f[1]) * 0.55))
    for j, (name, im, turned) in enumerate(rows):
        for i, x in enumerate(turned):
            o.paste(x, (w + 560 * i, h * j + 50))
        D.text((w + 14, h * j + 10), "%s   outline %.3f, colour distance %.1f" % (name, *told[name]), fill=(50, 50, 60), font=font)
    o.paste(ref.resize((w, h), Image.LANCZOS), (0, 0))
    D.text((12, 10), title or "drawing", fill=(50, 50, 60), font=font)
    k = min(w / 2 / (head[2] - head[0]), (h - 60) / 2 / (head[3] - head[1]))
    for i, im in enumerate((ref, rows[0][1], rows[1][1])):
        x = im.crop(head)
        o.paste(x.resize((round(x.size[0] * k), round(x.size[1] * k)), Image.LANCZOS), (w // 2 * (i % 2), h + 30 + (h - 30) // 2 * (i // 2)))
        D.text((w // 2 * (i % 2) + 6, h + 6 + (h - 30) // 2 * (i // 2)), ("drawing", "model", "TripoSR")[i], fill=(50, 50, 60), font=font)
    o.save(out, quality=90)
    return told


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for n in ("model", "cut", "raw", "out"):
        ap.add_argument(n)
    ap.add_argument("--el", type=float, default=0.0)
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    sheet(a.model, a.cut, a.raw, a.out, a.el, a.title)
