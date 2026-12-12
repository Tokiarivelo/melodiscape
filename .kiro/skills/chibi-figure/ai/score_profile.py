"""Side-view match: head + neck silhouette IoU of the model's 90 deg profile against the reference profile.

usage: score_profile.py INSPECT_DIR PROFILE.png TOP_ROW CHIN_ROW CHIN_SHARE
  INSPECT_DIR  inspect_mesh.py output (profile_l_rgba.png); PROFILE.png the reference side view, face to the left
  TOP_ROW, CHIN_ROW  head top and chin rows in PROFILE.png (as --profile-rows)
  CHIN_SHARE   chin height share of the whole figure in the front cut-out: (front_chin - top) / (bottom - top)
Writes INSPECT_DIR/profile_match.png (green = reference only, red = model only) and prints the IoU per band.
"""
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
from skimage.color import rgb2lab
d, prof = sys.argv[1], sys.argv[2]
RT, RC, CS = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
pr = np.asarray(Image.open(prof).convert('RGB')).astype(float) / 255
pm = np.linalg.norm(rgb2lab(pr) - [100, 0, 0], axis=2) > 10
pm = ndimage.binary_opening(pm, np.ones((3, 3))); lb, n = ndimage.label(pm)
pm = ndimage.binary_fill_holes(lb == 1 + np.argmax(ndimage.sum(pm, lb, range(1, n + 1))))
a = np.array(Image.open(d + '/profile_l_rgba.png'))[..., 3] > 128
ys = np.nonzero(a.max(1))[0]; top, bot = ys.min(), ys.max()
chin = top + CS * (bot - top)
s = (RC - RT) / (chin - top)
H = int(round(a.shape[0] * s)); W = int(round(a.shape[1] * s))
m = np.array(Image.fromarray(a.astype(np.uint8) * 255).resize((W, H), Image.BILINEAR)) > 128
y0 = int(round(top * s - RT))
m = m[max(y0, 0):]
rows = min(pm.shape[0], m.shape[0])
ref = pm[:rows]; mm = m[:rows]
best = (-1, 0)
xs_r = np.nonzero(ref.any(0))[0]; xs_m = np.nonzero(mm.any(0))[0]
for dx in range(-60, 61):
    off = xs_m.min() - xs_r.min() + dx
    canvas = np.zeros_like(ref)
    src = mm[:, max(off, 0):max(off, 0) + ref.shape[1]]
    if off < 0:
        canvas[:, -off:-off + src.shape[1]] = src[:, :ref.shape[1] + off]
    else:
        canvas[:, :src.shape[1]] = src
    iou = (canvas & ref).sum() / (canvas | ref).sum()
    if iou > best[0]:
        best = (iou, dx, canvas)
iou, dx, c = best
# per-band breakdown (fractions of head height from the top)
hb = {}
for nm, (f0, f1) in {"cranium": (0, .45), "face": (.45, 1.0), "neck": (1.0, 1.29)}.items():
    r0, r1 = int(RT + f0 * (RC - RT)), int(RT + f1 * (RC - RT))
    r, q = ref[r0:r1], c[r0:r1]
    hb[nm] = round(float((r & q).sum() / max((r | q).sum(), 1)), 3)
o = np.full(ref.shape + (3,), 255, np.uint8)
o[ref & ~c] = (40, 170, 60); o[c & ~ref] = (220, 40, 40); o[c & ref] = (200, 200, 200)
Image.fromarray(o).save(d + '/profile_match.png')
print(json.dumps({"profile_iou": round(float(iou), 3), "bands": hb}))
