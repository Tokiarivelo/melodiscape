"""Step 1 of the method: cut the figure out of a product photo, ready for the image-to-3D generator.

python ai/cutout.py photo.jpg out_dir [--crop x0,y0,x1,y1] [--height 1000] [--erase x0,y0,x1,y1 ...]
                    [--floor 0.8] [--keep-hue 136] [--de 14] [--mode auto|rembg|combined]

Writes to out_dir:
  <name>_ref.jpg   the prepared photo (cropped, resized, captions erased): the --ref of inspect_mesh / score
  <name>_ref_cut.png  RGBA cut-out for run_tripo.py / correct_mesh.py (the name score.load_ref looks for)
  <name>_ref_check.png the cut-out on magenta: look at it before generating

Why not rembg alone: on a dark studio set (generation 4) rembg makes the dark parts half transparent (a shaded cape,
steel reflecting the blue background). When the border of the photo is a plain background, the mask is rembg OR the
Lab distance to that background, estimated row by row from the border pixels that match it (a fist touching the edge
must not spoil the estimate). Thin strays are opened away (9 x 9), the largest component kept, holes filled. Below
--floor (share of the height) the floor and captions differ from the background: only rembg, or the --keep-hue cloth
colour, counts there. Captions printed over the figure (--erase boxes, in photo pixels before the crop) are inpainted
from their neighbours: bright low-chroma letters and saturated dots.
Coordinates are in the original photo's pixels; the cached rembg model is isnet-general-use (MIT).
"""
import argparse
import os

import numpy as np
from PIL import Image
from scipy import ndimage
from skimage.color import rgb2lab


def box(s):
    v = [int(float(x)) for x in s.split(",")]
    if len(v) != 4:
        raise argparse.ArgumentTypeError("x0,y0,x1,y1")
    return v


ap = argparse.ArgumentParser()
ap.add_argument("photo")
ap.add_argument("out")
ap.add_argument("--name", default=None, help="file stem (default: the photo's)")
ap.add_argument("--crop", type=box, default=None, help="x0,y0,x1,y1 in photo pixels")
ap.add_argument("--height", type=int, default=1000, help="resize to this height (0: keep)")
ap.add_argument("--erase", type=box, action="append", default=[], help="caption box x0,y0,x1,y1 (photo pixels)")
ap.add_argument("--mode", choices=("auto", "rembg", "combined"), default="auto",
                help="auto: combined when the photo border is a plain background, else rembg")
ap.add_argument("--de", type=float, default=14.0, help="Lab distance to the background that counts as figure")
ap.add_argument("--floor", type=float, default=0.8, help="below this share of the height, only rembg / keep-hue")
ap.add_argument("--keep-hue", type=float, default=None, help="Lab hue (deg) of a cloth kept below the floor line")
ap.add_argument("--keep-tol", type=float, default=25.0)
ap.add_argument("--holes", type=int, default=400,
                help="reopen enclosed background-coloured holes of at least this many px (gap between legs); 0: off")
ap.add_argument("--holes-from", type=float, default=0.45,
                help="only below this share of the height (highlights on a helmet look like a white set)")
ap.add_argument("--open", type=int, default=9, help="opening size (px) removing strays thinner than it")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
name = a.name or os.path.splitext(os.path.basename(a.photo))[0]

# ---- 1. crop, resize, erase captions
full = Image.open(a.photo).convert("RGB")
x0, y0, x1, y1 = a.crop or (0, 0, full.width, full.height)
im = full.crop((x0, y0, x1, y1))
if a.height:
    im = im.resize((round(im.width * a.height / im.height), a.height), Image.LANCZOS)
sx, sy = im.width / (x1 - x0), im.height / (y1 - y0)
rgb = np.asarray(im).astype(float)
lab = rgb2lab(rgb / 255)
H, W = lab.shape[:2]
chroma = np.hypot(lab[..., 1], lab[..., 2])

hole = np.zeros((H, W), bool)
for bx0, by0, bx1, by1 in a.erase:
    c0, r0 = max(0, int((bx0 - x0) * sx)), max(0, int((by0 - y0) * sy))
    c1, r1 = min(W, int((bx1 - x0) * sx)), min(H, int((by1 - y0) * sy))
    sub = (slice(r0, r1), slice(c0, c1))
    hole[sub] = ((lab[sub][..., 0] > 78) & (chroma[sub] < 12)) | (chroma[sub] > 45)
hole = ndimage.binary_dilation(hole, iterations=2)
known = ~hole
for _ in range(60):                      # grow known colours into the caption pixels
    if known.all():
        break
    acc, cnt = np.zeros_like(rgb), np.zeros((H, W))
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        k = np.roll(known, (dy, dx), (0, 1))
        acc += np.roll(rgb, (dy, dx), (0, 1)) * k[..., None]
        cnt += k
    new = ~known & (cnt > 0)
    rgb[new] = acc[new] / cnt[new][:, None]
    known |= new
rgb8 = rgb.clip(0, 255).astype(np.uint8)
ref_path = os.path.join(a.out, name + "_ref.jpg")
Image.fromarray(rgb8).save(ref_path, quality=95)
lab = rgb2lab(rgb8 / 255.0)
chroma = np.hypot(lab[..., 1], lab[..., 2])
print("prepared %dx%d, %d caption pixels erased" % (W, H, hole.sum()), flush=True)

# ---- 2. rembg
from rembg import new_session, remove  # noqa: E402

r = np.asarray(remove(Image.fromarray(rgb8), session=new_session("isnet-general-use")))[..., 3]

# ---- 3. plain background? per-row estimate from the border pixels that match it
border = np.concatenate([lab[:, :12].reshape(-1, 3), lab[:, -12:].reshape(-1, 3), lab[:12].reshape(-1, 3)])
g = np.median(border, 0)
plain = (np.linalg.norm(border - g, axis=1) < 10).mean()
mode = a.mode if a.mode != "auto" else ("combined" if plain > 0.6 else "rembg")
print("background Lab %s, plain border %.0f %% -> %s" % (g.round(1).tolist(), 100 * plain, mode), flush=True)

if mode == "combined":
    rows = []
    for y in range(H):
        b = np.concatenate([lab[y, :12], lab[y, -12:]])
        ok = np.linalg.norm(b - g, axis=1) < 10
        rows.append(np.median(b[ok], 0) if ok.sum() > 3 else g)
    rowbg = ndimage.uniform_filter1d(np.array(rows), 15, axis=0)
    dE = np.linalg.norm(lab - rowbg[:, None, :], axis=2)
    m = (r > 128) | (dE > a.de)
    low = r > 128
    if a.keep_hue is not None:
        hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))
        dh = np.abs((hue - a.keep_hue + 180) % 360 - 180)
        low |= (dh < a.keep_tol) & (chroma > 12) & (lab[..., 0] > 12)
    m[int(a.floor * H):] = low[int(a.floor * H):]
else:
    m = r > 128
    dE = None
m = ndimage.binary_opening(m, structure=np.ones((a.open, a.open)))
lbl, n = ndimage.label(m)
if n == 0:
    raise SystemExit("no figure found")
m = ndimage.binary_fill_holes(lbl == 1 + np.argmax(ndimage.sum(m, lbl, range(1, n + 1))))
if a.holes:
    # fill_holes also fills the background seen between the legs or under a bent arm: reopen it where it is
    # background-coloured (plain sets) or where rembg says background
    bg = (dE < a.de * 0.5) if dE is not None else (r < 64)
    bg[: int(a.holes_from * H)] = False
    hl, nh = ndimage.label(m & ndimage.binary_opening(bg, structure=np.ones((5, 5))))
    sizes = ndimage.sum(np.ones_like(m), hl, range(1, nh + 1))
    reopened = np.isin(hl, 1 + np.flatnonzero(sizes >= a.holes))
    m &= ~reopened
    print("reopened %d px of enclosed background" % reopened.sum(), flush=True)
alpha = np.where(ndimage.binary_erosion(m, iterations=2), 255, np.where(m, np.maximum(r, 160), 0)).astype(np.uint8)
cut = Image.fromarray(np.dstack([rgb8, alpha]))
cut.save(os.path.join(a.out, name + "_ref_cut.png"))
check = Image.new("RGBA", cut.size, (255, 0, 255, 255))
check.alpha_composite(cut)
check.convert("RGB").save(os.path.join(a.out, name + "_ref_check.png"))
sides = [n for n, e in (("top", m[0]), ("bottom", m[-1]), ("left", m[:, 0]), ("right", m[:, -1])) if e.mean() > 0.005]
print("figure %.0f %% of the frame%s" % (100 * m.mean(), "; touches the %s edge (cut off? widen --crop; the bottom is fine "
      "for a base standing on the photo's edge)" % "/".join(sides) if sides else ""), flush=True)
