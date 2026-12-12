"""Eye, mouth and chin rows of a front view (photo cut-out or level orthographic render), as shares of the head
height (hair top = 0, chin = 1), to score the vertical match of the face against the reference."""
import sys, json, numpy as np
DEBUG = False
from PIL import Image
from skimage.color import rgb2lab
def rows(img_rgb, alpha, chin_row=None):
    im = np.asarray(img_rgb).astype(float) / 255
    al = alpha > 128
    from scipy import ndimage as ndi
    lb_, n_ = ndi.label(al)
    al = lb_ == 1 + np.argmax(ndi.sum(al, lb_, range(1, n_ + 1)))   # the figure, not stray render pixels
    ys = np.nonzero(al.any(1))[0]; t, b = ys.min(), ys.max(); H = b - t
    lab = rgb2lab(im); L = lab[..., 0]
    ch = np.hypot(lab[..., 1], lab[..., 2]); hu = np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))
    skin = (L > 35) & (ch > 18) & (hu > 38) & (hu < 66) & al
    lips = (ch > 45) & (hu < 45) & (L < 62) & (L > 25) & al
    yc = int(t + 0.25 * H)
    xs = np.nonzero(skin[yc])[0]; xc = int(np.median(xs))
    # mouth: the reddest rows on the centre band, between 18 % and 45 % of the figure
    r0, r1 = int(t + 0.18 * H), int(t + 0.45 * H)
    if chin_row is not None:                         # a known chin: the lips are above it (the red vest is below)
        r0, r1 = int(t + 0.55 * (chin_row - t)), int(chin_row - 0.03 * (chin_row - t))
    lip_r = lips[r0:r1, xc - 12:xc + 13].sum(1)
    mouth = r0 + int(np.argmax(lip_r))
    lx = np.nonzero(lips[mouth, xc - 40:xc + 41])[0]
    if len(lx):
        xc = xc - 40 + int(np.median(lx))           # centre on the lips
    # chin: below the mouth, the last skin row on the centre column before something else (collar, vest)
    # chin: the shadow edge under the chin (strongest drop of lightness going down) between the lower lip and
    # the collar
    colL = L[:, xc - 6:xc + 7].mean(1)
    colh = hu[:, xc - 6:xc + 7].mean(1)
    colc = ch[:, xc - 6:xc + 7].mean(1)
    y = mouth
    while y < mouth + 30 and colh[y] < 46 and colc[y] > 40:     # through the lower lip
        y += 1
    y0 = y + int(0.04 * (mouth - t)) + 2          # past the shadow line under the lower lip
    y1 = y0
    while y1 < y0 + 60 and colh[y1] < 66:                        # up to the collar
        y1 += 1
    g = np.convolve(colL, np.ones(3) / 3, "same")
    drop = g[y0:y1 - 2] - g[y0 + 2:y1]
    last = y0 + int(np.argmax(drop)) + 1 if y1 - y0 > 4 else y1
    if DEBUG: print("mouth", mouth, "lip end", y, "y0", y0, "y1", y1, "xc", xc)
    chin = last if chin_row is None else chin_row
    # eyes: rows with the most very dark pixels inside the face, between 8 % and the mouth
    fw = np.nonzero(skin[yc])[0]
    xl, xr = fw.min(), fw.max()
    e0, e1 = int(t + 0.45 * (mouth - t)), int(mouth - 0.15 * (mouth - t))   # below the hair, above the nose
    dark = ((L < 30) & al)[e0:e1, xl + int(0.15 * (xr - xl)):xl + int(0.85 * (xr - xl))]
    cnt = np.convolve(dark.sum(1), np.ones(5) / 5, "same")
    on = np.nonzero(cnt > 0.25 * cnt.max())[0]
    segs = np.split(on, np.nonzero(np.diff(on) > 2)[0] + 1)
    low = segs[-1]                                   # the lowest dark band above the nose: the eyes, not the fringe
    eye = e0 + int(low[np.argmax(cnt[low])])
    head = chin - t
    return {"top": int(t), "eye": round((eye - t) / head, 3), "mouth": round((mouth - t) / head, 3),
            "chin_row": int(chin), "chin_share_fig": round((chin - t) / H, 4)}
def from_files(img, alpha_src):
    rgb = Image.open(img).convert("RGB")
    al = np.asarray(Image.open(alpha_src))[..., 3]
    return rows(rgb, al)
if __name__ == "__main__":
    # landmarks.py REF_CUT.png INSPECT_DIR...: eye / mouth rows of the reference and of each model's front_o render
    ref = Image.open(sys.argv[1])
    rw = Image.new("RGB", ref.size, "white"); rw.paste(ref, (0, 0), ref)
    r = rows(rw, np.asarray(ref)[..., 3])
    print("ref  ", json.dumps(r))
    for d in sys.argv[2:]:
        m = from_files("%s/front_o.png" % d, "%s/front_o_rgba.png" % d)
        print(d, json.dumps(m), "eye %+.3f mouth %+.3f (head heights)" % (m["eye"] - r["eye"], m["mouth"] - r["mouth"]))
