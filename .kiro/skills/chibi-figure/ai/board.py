"""Reference board: front and both sides, reference and model, at one head height (hair top to chin).
Horizontal lines: the reference's eye / nose / mouth / chin rows. Vertical lines: the reference's widths and depths
(front: hair, cheeks, eyes; side: forehead, nose tip, chin, back of the head), drawn over every panel of the same
view, so both axes can be compared and refined. Model views are level orthographic renders at one scale
(`front_o`, `side_o`, `side_or` from inspect_mesh.py). Prints the deviations in head heights and writes OUT.json.

usage: board.py INSPECT_DIR OUT.png --ref-front CUT.png --profile PROFILE.png --profile-top ROW --nose-row ROW
(CUT.png: the front reference cut-out with alpha; PROFILE.png: the side reference, face on the left, white ground;
--profile-top: its hair-top row; --nose-row: the nose-tip row on the front cut-out)"""
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageOps
from landmarks import rows
import argparse
ap = argparse.ArgumentParser()
ap.add_argument("inspect_dir"); ap.add_argument("out")
ap.add_argument("--ref-front", required=True); ap.add_argument("--profile", required=True)
ap.add_argument("--profile-top", type=int, required=True); ap.add_argument("--nose-row", type=int, required=True)
args = ap.parse_args()
d, out = args.inspect_dir, args.out
HH = 400
ref = Image.open(args.ref_front); ra = np.array(ref)[..., 3]
rw = Image.new("RGB", ref.size, "white"); rw.paste(ref, (0, 0), ref)
lr = rows(rw, ra)
RT, RC = lr["top"], lr["chin_row"]
NOSE = (args.nose_row - RT) / (RC - RT)
LINES = {"eye": lr["eye"], "nose": NOSE, "mouth": lr["mouth"], "chin": 1.0}

def front_x(al, top, chin):
    """widths in head heights, about the face centre: hair half-width, cheek half-width (mouth row)"""
    a = al > 128; H = chin - top
    r_eye = int(top + LINES["eye"] * H); r_m = int(top + LINES["mouth"] * H)
    xs = np.nonzero(a[r_eye])[0]
    cx = (xs.min() + xs.max()) / 2
    hair = max(np.abs(np.nonzero(a[y])[0] - cx).max() for y in range(int(top + 0.1 * H), r_eye))
    xs_m = np.nonzero(a[r_m])[0]
    cheek = (xs_m.max() - xs_m.min()) / 2
    return cx, {"hair": hair / H, "cheek": cheek / H}

def side_x(al, top, chin):
    """depths in head heights from the back of the head: forehead, nose tip, chin front (face on the left)"""
    a = al > 128; H = chin - top
    rr = lambda f: int(top + f * H)
    back = max(np.nonzero(a[y])[0].max() for y in range(rr(0.1), rr(0.8)))
    front = lambda f0, f1: min(np.nonzero(a[y])[0].min() for y in range(rr(f0), rr(f1)))
    xf = {"forehead": front(0.45, 0.55), "nose": front(NOSE - 0.06, NOSE + 0.04),
          "chin": front(0.93, 1.0)}
    return back, {k: (back - v) / H for k, v in xf.items()}

def panel(img, alpha, top, chin, kind, flip=False, refx=None):
    if flip:
        img, alpha = ImageOps.mirror(img), np.ascontiguousarray(alpha[:, ::-1])
    s = HH / (chin - top)
    im = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))))
    al = np.array(Image.fromarray(alpha).resize(im.size))
    t = top * s
    if kind == "front":
        anchor, meas = front_x(al, t, t + HH)
        x0 = anchor - 250
    else:
        anchor, meas = side_x(al, t, t + HH)
        x0 = anchor - 430
    box = (int(x0), int(t - 30), int(x0 + 500), int(t + HH * 1.3))
    big = Image.new("RGB", (im.width + 1200, im.height + 1200), "white"); big.paste(im, (600, 600))
    c = big.crop(tuple(v + 600 for v in box))
    dr = ImageDraw.Draw(c)
    ax = anchor - x0
    rx = refx or meas
    if kind == "front":
        for k, col in (("hair", (230, 120, 0)), ("cheek", (200, 0, 160))):
            for sg in (-1, 1):
                x = ax + sg * rx[k] * HH
                dr.line([(x, 0), (x, c.height)], fill=col, width=1)
    else:
        for k, col in (("forehead", (230, 120, 0)), ("nose", (200, 0, 160)), ("chin", (0, 150, 60))):
            x = ax - rx[k] * HH
            dr.line([(x, 0), (x, c.height)], fill=col, width=1)
        dr.line([(ax, 0), (ax, c.height)], fill=(120, 120, 120), width=1)
    return c, meas
pr = Image.open(args.profile).convert("RGB")
pa = (np.linalg.norm(np.array(pr).astype(float) - 255, axis=2) > 30).astype(np.uint8) * 255
def load(v):
    from scipy import ndimage as ndi
    al = np.array(Image.open("%s/%s_rgba.png" % (d, v)))[..., 3]
    lb, n = ndi.label(al > 128)                 # stray render pixels (shadow catcher, fireflies) are not the figure
    keep = lb == 1 + np.argmax(ndi.sum(al > 128, lb, range(1, n + 1)))
    return Image.open("%s/%s.png" % (d, v)).convert("RGB"), np.where(keep, al, 0).astype(np.uint8)
def geo_chin(al, f0, f1):
    """chin row of a side silhouette (face on the left): where the front edge recedes fastest toward the neck"""
    a = al > 128
    ys = np.nonzero(a.any(1))[0]; t, b = ys.min(), ys.max()
    y0, y1 = int(t + f0 * (b - t)), int(t + f1 * (b - t))
    fx = np.array([np.nonzero(a[y])[0].min() if a[y].any() else 0 for y in range(y0, y1 + 6)], float)
    rec = fx[6:] - fx[:-6]
    return y0 + int(np.argmax(rec[: y1 - y0])) + 3
fi, fa = load("front_o")
lm = rows(fi, fa)
si, sa = load("side_o")
mt = int(np.nonzero((sa > 128).any(1))[0].min())
mc = geo_chin(sa, 0.22, 0.45)                 # same rows in front_o and side_o (level orthographic, one scale)
lm = rows(fi, fa, chin_row=mc)
pf_ref, mf_ref = panel(rw, ra, RT, RC, "front")
pf_mod, mf_mod = panel(fi, fa, mt, mc, "front", refx=mf_ref)
PC = geo_chin(pa, 0.6, 0.95)
ps_ref, ms_ref = panel(pr, pa, args.profile_top, PC, "side")
panels = [pf_ref, pf_mod, ps_ref]
report = {"eye": lm["eye"] - lr["eye"], "mouth": lm["mouth"] - lr["mouth"]}
report.update({"front_" + k: mf_mod[k] - mf_ref[k] for k in mf_ref})
for v, fl in (("side_o", False), ("side_or", True)):
    im, al = load(v)
    p_, m_ = panel(im, al, mt, mc, "side", flip=fl, refx=ms_ref)
    panels.append(p_)
    report.update({"%s_%s" % (v, k): m_[k] - ms_ref[k] for k in ms_ref})
W = sum(q.width for q in panels) + 10 * len(panels)
o = Image.new("RGB", (W, panels[0].height), "white"); x = 0
for q in panels:
    o.paste(q, (x, 0)); x += q.width + 10
dr = ImageDraw.Draw(o)
for nm, f in LINES.items():
    y = 30 + f * HH
    dr.line([(0, y), (W, y)], fill=(0, 160, 255), width=1)
    dr.text((4, y - 12), nm, fill=(0, 120, 220))
o.save(out)
report = {k: round(float(v), 3) for k, v in report.items()}
report["worst"] = max(abs(v) for v in report.values())
print("board", out, json.dumps(report))
json.dump(report, open(out.replace(".png", ".json"), "w"))
