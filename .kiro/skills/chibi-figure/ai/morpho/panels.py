"""Before any 3D: do the sheet's drawings agree with each other? Measures every head on one ruler, reconciles them, redraws the sheet.

An image generator draws each view on its own: chins, eyes and ears land at other heights from one panel to the next. A model fitted
to one of them is wrong on the others, whatever the care. This step reads the same landmarks on every view (rows along the head's own
axis, eyes = 0, hair top = +1), prints where the drawings contradict each other, takes one weighted middle, and redraws each panel on it.
The redrawn panels are what the boards compare with; the table is what `head.py`'s rows are set from.

~/.venvs/bpy/bin/python -m morpho.panels VIEWS.json OUT_DIR        (from ai/)
VIEWS.json: {"sheet": "sheet.png", "views": {"hero": {"box": [x0, y0, x1, y1], "kind": "front", "weight": 3}, "face": {...},
             "side": {"kind": "side"}, "back": {"kind": "back"}, "quarter": {"kind": "front"}}}; a view may carry "set": {"chin": row}
             (sheet pixels of its own box) when a landmark cannot be read (a clean-shaven chin has no dark edge).
Writes OUT_DIR/panels.json (rows, contradictions, consensus) and OUT_DIR/aligned.png (raw above, reconciled below, same rulers).
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

ROWS = ("top", "eye", "nose", "lip_top", "mouth", "lip_low", "chin")
LIMIT = 0.02                 # share of the head height above which two drawings contradict each other


def colours(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum, chroma = a.mean(-1), a.max(-1) - a.min(-1)
    return dict(lum=lum, dark=(lum < 85) & (chroma < 75), skin=(r > 105) & (r - b > 45) & (r > g), pale=(lum > 150) & (chroma < 62),
                lips=(r > 110) & (r - g > 38) & (b / np.maximum(g, 1) > 0.74) & (b < 175))


def blobs(m, least):
    """Connected parts of a mask above a size: [(area, x mean, y mean, slices)], the largest first."""
    from scipy import ndimage as nd
    lab, n = nd.label(m)
    if not n:
        return []
    area = nd.sum(m, lab, range(1, n + 1))
    cen = nd.center_of_mass(m, lab, range(1, n + 1))
    box = nd.find_objects(lab)
    out = [(s, c[1], c[0], b) for s, c, b in zip(area, cen, box) if s >= least]
    return sorted(out, key=lambda q: -q[0])


def inside(m):
    """The parts of a mask that do not touch the picture's edge."""
    from scipy import ndimage as nd
    lab, _ = nd.label(m)
    e = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    return m & ~np.isin(lab, e[e > 0])


def eyes(c):
    """Irises [(radius, x, y)]: the largest circle inside a dark blob that is flanked by eye white. The lashes, the lid's line and a
    brow drawn against the eye are thinner than the iris: the circle does not feel them, a centre of mass does."""
    from scipy import ndimage as nd
    h, w = c["lum"].shape
    white = inside(c["pale"])
    white[: int(0.25 * h)] = white[int(0.75 * h):] = False
    near, dark = nd.binary_dilation(white, iterations=max(2, w // 90)), c["lum"] < 95
    out = []
    for s, x, y, b in blobs(nd.binary_opening(dark, iterations=max(1, w // 260)), (w * 0.022) ** 2):
        bh, bw = b[0].stop - b[0].start, b[1].stop - b[1].start
        if bw < 0.26 * w and bh < 0.16 * h and (near[b] & dark[b]).sum() / s > 0.06:
            d = nd.distance_transform_edt(nd.binary_fill_holes(np.pad(dark[b], 1)))
            r = d.max()
            ys, xs = np.nonzero(d > 0.93 * r)
            if r > 0.014 * w:
                out.append((float(r), b[1].start + xs.mean() - 1, b[0].start + ys.mean() - 1))
    out = sorted(out, key=lambda q: -q[0])
    pairs = [(abs(p[0] - q[0]) / p[0] + abs(p[2] - q[2]) / (0.3 * w) - p[0] / (0.05 * w), p, q) for i, p in enumerate(out) for q in out[i + 1:]
             if abs(p[1] - q[1]) > 0.12 * w]
    return list(min(pairs, key=lambda q: q[0])[1:]) if pairs else out[:1]


def landmarks(im, kind, given=None):
    """Rows of one panel (pixels along the head's own axis), its lean and its eyes."""
    from scipy import ndimage as nd
    a = nd.gaussian_filter(np.asarray(im.convert("RGB"), float), (1, 1, 0))
    c = colours(a)
    h, w = c["lum"].shape
    out, roll = {}, 0.0
    fig = ~c["pale"] | inside(c["pale"])
    lab, _ = nd.label(fig)
    fig = lab == np.bincount(lab[lab > 0]).argmax()
    if kind != "back":
        e = eyes(c)
        if kind == "front" and len(e) == 2:
            (_, xa, ya), (_, xb, yb) = sorted(e, key=lambda q: q[1])
            roll = math.degrees(math.atan2(ya - yb, xb - xa))
            out["pupils"] = math.hypot(xb - xa, yb - ya)
            mid = ((xa + xb) / 2, (ya + yb) / 2)
        elif e:
            mid = max(e)[1:]
        else:
            raise SystemExit("no eye found: give the rows with \"set\"")
    else:
        mid = (np.flatnonzero(fig.any(0)).mean(), h * 0.5)
    t = math.radians(roll)
    X, Y = np.meshgrid(np.arange(w) - mid[0], np.arange(h) - mid[1])
    u, v = math.cos(t) * X - math.sin(t) * Y, math.sin(t) * X + math.cos(t) * Y          # the head's own right and down
    size = out.get("pupils", 0) or 0.30 * np.ptp(np.flatnonzero(fig.any(0)))
    out["eye"] = 0.0
    out["top"] = float(np.quantile(v[fig & (np.abs(u) < 1.2 * size)], 0.0015))
    if kind != "back":
        reach = 0.85 * size if kind == "front" else 1.6 * size
        low = (v > 0.45 * size) & (v < 1.35 * size) & (np.abs(u) < reach)
        lips = [q for q in blobs(nd.binary_opening(c["lips"] & low), (0.08 * size) ** 2)]
        if lips:
            s, x, y, b = max(lips, key=lambda q: q[0] * (1 + (b_width(q) > 0.4 * size)))
            m = np.zeros((h, w), bool)
            m[b] = (c["lips"] & low)[b]
            m |= c["lips"] & low & (np.abs(v - np.median(v[m])) < 0.14 * size)            # both halves of a mouth drawn in two tones
            out["lip_top"], out["lip_low"] = [float(q) for q in np.quantile(v[m], (0.01, 0.99))]
            strip = (v > out["lip_top"]) & (v < out["lip_low"]) & (np.abs(u - np.median(u[m])) < 0.22 * size)
            r = np.round(v[strip]).astype(int)
            lum = np.bincount(r - r.min(), c["lum"][strip]) / np.maximum(np.bincount(r - r.min()), 1)
            k = slice(int(0.2 * len(lum)), int(0.8 * len(lum)))
            out["mouth"] = float(r.min() + k.start + np.argmin(lum[k]))
            beard = c["dark"] & (v > out["lip_low"]) & (v < out["lip_low"] + 0.66 * size) & (np.abs(u - np.median(u[m])) < 0.5 * size)
            q = blobs(beard, (0.12 * size) ** 2)
            if q:
                m = np.zeros((h, w), bool)
                m[q[0][3]] = beard[q[0][3]]
                out["chin"] = float(np.quantile(v[m], 0.985))
            holes = c["lum"] < np.median(c["lum"][c["skin"]]) * 0.62
            q = blobs(holes & (v > 0.30 * size) & (v < out["lip_top"] - 0.05 * size) & (np.abs(u) < reach), 4)
            if q and kind == "front":
                out["nose"] = float(max(q, key=lambda q: q[0])[2] - mid[1])
    for k, y in (given or {}).items():
        out[k] = float(y - mid[1])
    return dict(rows={k: out[k] for k in ROWS if k in out}, pupils=out.get("pupils"), roll=roll, mid=mid)


def hair_width(im, m):
    """The hair's widest run over the eyes, pixels: what a back view shares with a front view (it has no eye to be scaled on)."""
    a = np.asarray(im.convert("RGB"), float)
    d = colours(a)["dark"][int(max(m["mid"][1] + m["rows"]["top"], 0)):int(m["mid"][1])]
    x = np.flatnonzero(d.sum(0) > 0.04 * d.shape[0])
    return x[-1] - x[0]


def b_width(q):
    return q[3][1].stop - q[3][1].start


def reconcile(marks, weight):
    """One ruler: every panel scaled on hair top to eyes, the weighted mean of each row, the gaps to it (shares of that height)."""
    rel = {n: {k: v / -m["rows"]["top"] for k, v in m["rows"].items()} for n, m in marks.items() if "chin" in m["rows"]}
    want = {}
    for k in ROWS:
        q = [(r[k], weight[n]) for n, r in rel.items() if k in r]
        if q:
            want[k] = sum(a * b for a, b in q) / sum(b for _, b in q)
    gaps = {n: {k: r[k] - want[k] for k in r} for n, r in rel.items()}
    return rel, want, gaps


def redraw(im, m, want, size):
    """The panel upright, eyes and hair top on the shared rows, every row in between carried to the middle; widths keep the scale."""
    from PIL import Image
    from scipy.ndimage import map_coordinates
    k = -m["rows"]["top"]
    rows = sorted((want[n], m["rows"][n] / k) for n in m["rows"] if n in want)
    W, Hu, Hd = int(2.4 * size), int(1.12 * size), int(1.15 * size)
    y, x = np.mgrid[-Hu:Hd, -W // 2:W // 2] / size
    a, b = np.array(rows).T
    yy = np.interp(y, a, b)
    yy = np.where(y < a[0], y - a[0] + b[0], np.where(y > a[-1], y - a[-1] + b[-1], yy))
    t = math.radians(m["roll"])
    px, py = x * k, yy * k
    u, v = math.cos(t) * px + math.sin(t) * py + m["mid"][0], -math.sin(t) * px + math.cos(t) * py + m["mid"][1]
    src = np.asarray(im.convert("RGB"), float)
    out = np.stack([map_coordinates(src[..., i], [v, u], order=1, mode="constant", cval=255) for i in range(3)], -1)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def ruled(im, rows, size, colour=(0, 90, 255)):
    from PIL import ImageDraw
    im = im.copy()
    d = ImageDraw.Draw(im)
    for n, y in rows.items():
        p = int(1.12 * size) + y * size
        d.line([(0, p), (im.width, p)], fill=colour)
        d.text((3, p - 11), "%s %.2f" % (n, y), fill=(200, 0, 0))
    return im


def run(spec, root, out, size=480):
    from PIL import Image
    sheet = Image.open(root / spec["sheet"]).convert("RGB")
    crop = {n: sheet.crop(v["box"]) for n, v in spec["views"].items()}
    zoom = {n: max(1.0, 700 / c.height) for n, c in crop.items()}
    crop = {n: c.resize((round(c.width * zoom[n]), round(c.height * zoom[n])), Image.LANCZOS) for n, c in crop.items()}
    marks = {n: landmarks(crop[n], v.get("kind", "front"), {k: y * zoom[n] for k, y in v.get("set", {}).items()}) for n, v in spec["views"].items()}
    front = next((n for n, v in spec["views"].items() if n != "hero" and v.get("kind", "front") == "front" and marks[n]["pupils"]), None)
    for n, v in spec["views"].items():
        if v.get("kind") == "back" and front:                      # same hair width and same hair top as the front panel
            m = marks[n]
            top = m["mid"][1] + m["rows"]["top"]
            k = -marks[front]["rows"]["top"] * hair_width(crop[n], m) / hair_width(crop[front], marks[front])
            m["mid"], m["rows"] = (m["mid"][0], top + k), {"top": -k, "eye": 0.0}
    rel, want, gaps = reconcile(marks, {n: v.get("weight", 1) for n, v in spec["views"].items()})
    bad = [(n, k, g) for n, r in gaps.items() for k, g in r.items() if abs(g) > LIMIT]
    out.mkdir(parents=True, exist_ok=True)
    up, down = [], []
    for n, m in marks.items():
        up.append(ruled(redraw(crop[n], m, rel.get(n, want), size), want, size))
        im = redraw(crop[n], m, want, size)
        im.save(out / ("%s.png" % n))
        down.append(ruled(im, want, size))
    o = Image.new("RGB", (sum(i.width for i in up), up[0].height * 2), "white")
    for y, line in enumerate((up, down)):
        x = 0
        for i in line:
            o.paste(i, (x, y * i.height))
            x += i.width
    o.save(out / "aligned.png")
    eye = {n: [spec["views"][n]["box"][i] + m["mid"][i] / zoom[n] for i in (0, 1)] for n, m in marks.items()}
    span = {n: dict(pupils=m["pupils"] / zoom[n], chin=m["rows"].get("chin", 0) / zoom[n]) for n, m in marks.items() if m["pupils"]}       # sheet pixels, for posefit
    res = dict(size=size, consensus=want, eyes=eye, span=span, views={n: dict(rows=rel[n], gaps=gaps[n], roll=marks[n]["roll"], pupils=marks[n]["pupils"] and marks[n]["pupils"] / -marks[n]["rows"]["top"]) for n in rel},
               contradictions=[dict(view=n, row=k, gap=g) for n, k, g in bad])
    (out / "panels.json").write_text(json.dumps(res, indent=1))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("views")
    ap.add_argument("out")
    a = ap.parse_args()
    p = Path(a.views)
    r = run(json.loads(p.read_text()), p.parent, Path(a.out))
    names = list(r["views"])
    print("%-9s%s   middle" % ("row", "".join("%9s" % n for n in names)))
    for k in ROWS:
        if k in r["consensus"]:
            print("%-9s%s %8.3f" % (k, "".join("%9.3f" % r["views"][n]["rows"][k] if k in r["views"][n]["rows"] else "        -" for n in names), r["consensus"][k]))
    print("pupils   %s" % "".join("%9.3f" % r["views"][n]["pupils"] if r["views"][n]["pupils"] else "        -" for n in names))
    print("roll     %s" % "".join("%9.1f" % r["views"][n]["roll"] for n in names))
    for q in sorted(r["contradictions"], key=lambda q: -abs(q["gap"])):
        print("CONTRADICTION %s: %s is %+.1f %% of the head from the middle" % (q["view"], q["row"], 100 * q["gap"]))


if __name__ == "__main__":
    main()
