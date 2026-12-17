"""Body on the grid sheet, part by part (ai/parts/: torso, arm, hand + fingers, leg, foot, clothes, plinth).

~/.venvs/bpy/bin/python build_body.py OUT_DIR --figure FIGURE_CUT.png [--head HEAD_DIR] [--res 110]
    [--chin-ratio 0.42] [--xc -0.02] [--depth 0.72]
Measures the full-figure front panel on the head's grid (parts/figure.py: chin from the eye and mouth rows and the
head sheet's (chin - mouth) / (mouth - eye), so body and head share one head height), builds every part as its own
closed mesh in head units (chin z = 0, face +X, the figure's left +Y) and writes OUT_DIR/parts/<part>.ply,
OUT_DIR/body.ply, OUT_DIR/body.json (every measure) and, with --head (a build_head.py output), OUT_DIR/figure.ply:
head and body together. Colours: the front panel projected on what faces it, where the panel's class matches the
part (vest: red and cream; sleeves: olive; trousers, shoes, plinth: dark; skin), the part's median colour elsewhere.
The measured widths are the garments' outer surface; the body parts under them are 0.015 head thinner.
Depth comes from chibi ratios (the head sheet has no body profile): say so when delivering.
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import figure, torso, arm, hand, leg, foot, clothes, garment, plinth, volume  # noqa: E402
from parts.util import FA, write_ply  # noqa: E402

# the trunk shows only in the vest's V neck: the shirt there (as skin it read as a bare chest)
CLASSES = {"trunk": (FA.CLOTH,), "arm_l": (FA.SKIN,), "arm_r": (FA.SKIN,), "hand_l": (FA.SKIN,),
           "hand_r": (FA.SKIN,), "leg_l": (FA.SKIN,), "leg_r": (FA.SKIN,), "vest": (FA.RED, FA.BG),
           "sleeves": (FA.CLOTH,), "collar": (FA.CLOTH,), "trousers": (FA.HAIR,), "shoe_l": (FA.HAIR, FA.BG), "shoe_r": (FA.HAIR, FA.BG),
           "sole_l": (FA.BG, FA.CLOTH), "sole_r": (FA.BG, FA.CLOTH), "plinth": (FA.HAIR,)}


def read_ply(path):
    with open(path, "rb") as fh:
        head = b""
        while not head.endswith(b"end_header\n"):
            head += fh.readline()
        nv = int(head.split(b"element vertex ")[1].split()[0])
        nf = int(head.split(b"element face ")[1].split()[0])
        vd = np.frombuffer(fh.read(nv * 15), dtype=[("p", "<f4", 3), ("c", "u1", 3)])
        fd = np.frombuffer(fh.read(nf * 13), dtype=[("n", "u1"), ("i", "<i4", 3)])
    return vd["p"].astype(float), fd["i"], vd["c"]


def knit_back(f, ri, ci, base, size=28):
    """The vest's back colour per vertex: the front panel's red knit where the front shows plain red at the same
    row and column, else a tile of plain red knit (the window of the front most fully red) as grain on `base`."""
    from scipy.ndimage import uniform_filter
    red = f.m & (f.k == FA.RED)
    frac = uniform_filter(red.astype(float), size)
    r0, c0 = np.unravel_index(int(np.argmax(frac)), frac.shape)
    r0, c0 = max(r0 - size // 2, 0), max(c0 - size // 2, 0)
    tile = f.rgb[r0:r0 + size, c0:c0 + size].astype(float)
    lum = tile.mean(2)
    grain = np.clip(lum / max(float(lum.mean()), 1.0), 0.7, 1.3)
    g = grain[ri % grain.shape[0], ci % grain.shape[1]]
    out = base[None, :] * g[:, None]
    # the front's own red only where its whole neighbourhood is red (next to a white motif it is pinkish)
    plain = (frac[ri, ci] > 0.97) & red[ri, ci]
    out[plain] = f.rgb[ri[plain], ci[plain]]
    return out


def project(f, name, verts, nrm):
    """The front panel where it faces the camera and its class fits the part; the part's median colour elsewhere."""
    rr = f.chin - verts[:, 2] * f.hh
    cc = f.cx + verts[:, 1] * f.hh
    H, W = f.m.shape
    ri = np.clip(np.round(rr).astype(int), 0, H - 1)
    ci = np.clip(np.round(cc).astype(int), 0, W - 1)
    ok = (rr >= 0) & (rr < H) & (cc >= 0) & (cc < W) & f.m[ri, ci] & np.isin(f.k[ri, ci], CLASSES[name])
    pix = f.rgb[ri, ci]
    sel = f.m & np.isin(f.k, CLASSES[name])
    rows = np.unique(ri[ok]) if ok.any() else None
    if rows is not None and len(rows):
        band = np.zeros(H, bool)
        band[rows.min():rows.max() + 1] = True
        sel = sel & band[:, None]
    main = sel & (f.k == CLASSES[name][0])                          # the base colour: the part's first class only
    base = np.median(f.rgb[main], axis=0) if main.any() else np.array([128.0, 128, 128])
    w = np.clip(nrm[:, 0], 0, 1) ** 1.5 * ok
    back = np.broadcast_to(base, pix.shape).astype(float)
    if name == "vest":
        # no panel shows the vest's back: the front's knit there, not a flat red. The front's own pixel where it is
        # plain red knit (the ribbed hem, the body), elsewhere (the white motifs) a tile of plain knit cut from the
        # front, its grain on the red's median
        back = knit_back(f, ri, ci, base)
    col = pix * w[:, None] + back * (1 - w[:, None])
    return np.clip(col, 0, 255).astype(np.uint8)


def front_check(f, G, occ, path):
    """The model's front silhouette (every part, seen along X) over the panel's: grey both, red model only, blue panel
    only. The body's first check, before any render: proportions and limb places on the panel's own pixels."""
    from PIL import Image
    sil = np.zeros((len(G.ys), len(G.zs)), bool)
    for o in occ.values():
        sil |= o.max(0) > 0.5
    H, W = f.m.shape
    model = np.zeros((H, W), bool)
    rr, cc = np.mgrid[0:H, 0:W]
    zi = np.round(((f.chin - rr) / f.hh - G.zs[0]) * G.R).astype(int)
    yi = np.round(((cc - f.cx) / f.hh - G.ys[0]) * G.R).astype(int)
    ok = (zi >= 0) & (zi < len(G.zs)) & (yi >= 0) & (yi < len(G.ys))
    model[ok] = sil[yi[ok], zi[ok]]
    ref = f.m & (f.k != FA.BG) | (f.m & (rr > f.hem))
    ref = f.m
    img = np.full((H, W, 3), 255, np.uint8)
    img[ref & model] = (150, 150, 150)
    img[model & ~ref] = (230, 40, 40)
    img[ref & ~model] = (40, 90, 230)
    for r_ in (f.chin, f.collar, f.hem, f.crotch, f.ankle, f.plinth_top):
        img[int(r_), :] = (0, 160, 0)
    Image.fromarray(img).save(path)
    iou = (ref & model).sum() / max((ref | model).sum(), 1)
    print("front silhouette IoU %.3f (body rows only: %.3f)" % (iou, ((ref & model)[f.collar:]).sum() /
                                                                max(((ref | model)[f.collar:]).sum(), 1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--figure", required=True)
    ap.add_argument("--head")
    ap.add_argument("--res", type=int, default=110)
    ap.add_argument("--chin-ratio", type=float, default=0.42)
    ap.add_argument("--xc", type=float, default=-0.02, help="the trunk's depth centre on the head frame")
    ap.add_argument("--depth", type=float, default=0.72, help="trunk depth / width")
    ap.add_argument("--face", help="head sheet's face panel cut: with --profile, the chest seen in profile sets the "
                    "trunk's depth and depth centre")
    ap.add_argument("--profile")
    ap.add_argument("--curl", type=float, default=35, help="finger curl, degrees")
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, "parts"), exist_ok=True)

    f = figure.measure(a.figure, chin_ratio=a.chin_ratio)
    # the photo's lighting out of every material (the renderer makes the shadows): skin, shirt, vest, its white motifs,
    # trousers and shoes (the hair class), each brought to its own median brightness
    f.rgb = volume.delight(f.rgb, f.k, f.m, (FA.SKIN, FA.CLOTH, FA.RED, FA.BG, FA.HAIR), 0.04 * f.hh)
    torso.prepare(f, depth=a.depth, xc=a.xc)
    if a.face and a.profile:                                       # the chest in the profile panel's lowest rows
        from parts import sheet
        g = sheet.measure(a.face, a.profile)
        ok = np.isfinite(g.torso[:, 0]) & np.isfinite(g.torso[:, 1])
        if ok.sum() > 5:
            low = np.flatnonzero(ok)[-6:]
            back, front = float(np.median(g.torso[low, 0])), float(np.median(g.torso[low, 1]))
            z_low = float(np.median(1 - g.S[low]))
            w_low = float(np.interp(-z_low, -f.trunk["z"], f.trunk["w"]))
            a.xc = (back + front) / 2
            a.depth = float(np.clip((front - back) / 2 / max(w_low, 1e-3), 0.5, 1.0))
            torso.prepare(f, depth=a.depth, xc=a.xc)
            print("trunk from the profile's chest at z %.2f: centre %.3f, depth/width %.2f" % (z_low, a.xc, a.depth))
            # the chest's front and back row by row under the collar (a single depth/width ratio put the upper chest
            # 0.02 head in front of the photo and the belly 0.02 behind it: the X grid). Only under the collar
            zr = 1 - g.S[ok]
            sel = (zr < -0.14)       # above, the photo's front is the collar: pulling the chest back to it opened a
                                     # wide V of neck under the collar
            if sel.sum() > 5:
                zp, fr, bk = zr[sel], g.torso[ok][sel, 1], g.torso[ok][sel, 0]
                o = np.argsort(zp)
                from parts.util import smooth1
                f.trunk["profile"] = (zp[o], smooth1(fr[o], 6), smooth1(bk[o], 6))
                print("trunk front/back from the profile, z %.2f..%.2f" % (zp.min(), zp.max()))
    arms = [arm.measure(f, s, a.xc) for s in (0, 1)]
    # both arms equally thick (the panel shows one wider where its sleeve is rolled or turned): radii averaged row by
    # row, each arm's centre line kept
    nr = min(len(arms[0]["radii"]), len(arms[1]["radii"]))
    for j in range(nr):
        r_ = 0.5 * (arms[0]["radii"][j] + arms[1]["radii"][j])
        arms[0]["radii"][j] = arms[1]["radii"][j] = r_
    hands = [hand.measure(f, s, a.xc) for s in (0, 1)]
    legs = [leg.measure(f, s, a.xc) for s in (0, 1)]
    nl = min(len(legs[0]["radii"]), len(legs[1]["radii"]))        # both trouser legs alike
    for j in range(nl):
        legs[0]["radii"][j] = legs[1]["radii"][j] = 0.5 * (legs[0]["radii"][j] + legs[1]["radii"][j])
    shoes = [foot.measure(f, s, a.xc) for s in (0, 1)]
    f.plinth["x0"] = float(np.mean([s["x"] for s in shoes if s])) - 0.05
    lr = lambda i: "r" if i == 0 else "l"                          # noqa: E731  image left = the figure's right

    nk = None                                       # the shirt collar sits on the head build's neck
    if a.head and os.path.exists(os.path.join(a.head, "head.json")):
        nk = json.load(open(os.path.join(a.head, "head.json"))).get("collar_neck")
        if nk:                                      # the collar from its pattern, folded on the neck (garment.py)
            collar_mesh = garment.collar(f, nk, arms=arms)
    z0, z1 = f.plinth["z_bot"] - 0.03, f.trunk["z_top"] + 0.05
    G = volume.Grid(a.res, lo=(-0.75, -0.9), z0=z0, z1=z1)
    names = ["trunk", "vest", "sleeves", "trousers", "plinth"] + [p + "_" + lr(i) for p in
                                                                   ("arm", "hand", "leg", "shoe", "sole")
                                                                   for i in (0, 1)]
    occ = {n: G.empty() for n in names}
    for kz, z in enumerate(G.zs):
        X, Y = G.X, G.Y
        occ["trunk"][:, :, kz] = G.occ(garment.shirt_front(f, X, Y, z, torso.margin(f, X, Y, z) - 0.015))
        occ["vest"][:, :, kz] = G.occ(clothes.vest(f, X, Y, z, arms))
        occ["trousers"][:, :, kz] = G.occ(clothes.trousers(f, X, Y, z, legs))
        occ["plinth"][:, :, kz] = G.occ(plinth.margin(f, X, Y, z))
        sl = np.full(X.shape, -1.0)
        for i in (0, 1):
            s = lr(i)
            occ["arm_" + s][:, :, kz] = G.occ(arm.margin(arms[i], X, Y, z, inset=0.015))
            occ["leg_" + s][:, :, kz] = G.occ(leg.margin(legs[i], X, Y, z, inset=0.015))
            occ["shoe_" + s][:, :, kz] = G.occ(foot.margin(shoes[i], X, Y, z))
            occ["sole_" + s][:, :, kz] = G.occ(foot.margin(shoes[i], X, Y, z, part="sole"))
            sl = np.maximum(sl, clothes.sleeves(f, X, Y, z, arms[i]))
        occ["sleeves"][:, :, kz] = G.occ(sl)

    # the hands on their own grid, 3x finer: on the figure's grid a finger is 2 voxels thick and the blur fused the
    # fingers into a mitten
    hand_grids = {}
    for i in (0, 1):
        if hands[i] is None:
            continue
        x0, y0, x1, y1, hz0, hz1 = hand.box(hands[i])
        HG = volume.Grid(a.res * 3, lo=(x0, y0), hi=(x1, y1), z0=hz0, z1=hz1)
        ho = HG.empty()
        for kz, z in enumerate(HG.zs):
            ho[:, :, kz] = HG.occ(hand.margin(hands[i], HG.X, HG.Y, z, curl=a.curl))
        hand_grids["hand_" + lr(i)] = HG
        occ["hand_" + lr(i)] = ho

    chk = {k: v for k, v in occ.items() if k not in hand_grids}
    for i in (0, 1):                                  # the silhouette check on the figure's grid: the hands there too
        if hands[i] is not None:
            ch = G.empty()
            for kz, z in enumerate(G.zs):
                ch[:, :, kz] = G.occ(hand.margin(hands[i], G.X, G.Y, z, curl=a.curl))
            chk["hand_" + lr(i)] = ch
    front_check(f, G, chk, os.path.join(a.out, "front_check.png"))
    allv, allf, allc, off, stats = [], [], [], 0, {}
    for name, o in occ.items():
        v, fc, nrm = volume.to_mesh(hand_grids.get(name, G), o, taubin=20)
        if v is None:
            continue
        key = name if name in CLASSES else name
        col = project(f, key, v, nrm)
        if name == "trunk":
            col = garment.shirt_colours(f, v, col)
        write_ply(os.path.join(a.out, "parts", name + ".ply"), v, fc, col)
        allv.append(v); allf.append(fc + off); allc.append(col); off += len(v)
        stats[name] = {"vertices": int(len(v)), "faces": int(len(fc))}
    if nk:
        # the collar's stand and fall, closed sheets of the cloth's thickness; one cloth colour (the front panel's
        # folds and shadows painted on it read as stains, the renderer's light shades it)
        (sv, sf), (fv, ff), point_buttons = collar_mesh
        v, fc = np.concatenate([sv, fv]), np.concatenate([sf, ff + len(sv)])
        col = project(f, "collar", v, garment.vertex_normals(v, fc))
        col = np.broadcast_to(np.median(col, axis=0), col.shape).copy()
        write_ply(os.path.join(a.out, "parts", "collar.ply"), v, fc, col)
        allv.append(v); allf.append(fc + off); allc.append(col); off += len(v)
        stats["collar"] = {"vertices": int(len(v)), "faces": int(len(fc))}
        # the shirt's fronts sewn on its body and on the stand's ends: the plackets (the collar's cloth colour) and
        # the buttons (darker): the shirt is one garment, body, sleeves, collar, plackets and buttons
        plackets, buttons = garment.shirt_pieces(f, nk)
        buttons = buttons + point_buttons
        cloth = col[0].astype(float)
        for name, pieces, c in (("placket", plackets, cloth), ("buttons", buttons, cloth * 0.78)):
            v = np.concatenate([p_[0] for p_ in pieces])
            offs = np.cumsum([0] + [len(p_[0]) for p_ in pieces[:-1]])
            fc = np.concatenate([p_[1] + o_ for p_, o_ in zip(pieces, offs)])
            colp = np.broadcast_to(np.clip(c, 0, 255).astype(np.uint8), (len(v), 3)).copy()
            write_ply(os.path.join(a.out, "parts", name + ".ply"), v, fc, colp)
            allv.append(v); allf.append(fc + off); allc.append(colp); off += len(v)
            stats[name] = {"vertices": int(len(v)), "faces": int(len(fc))}
    write_ply(os.path.join(a.out, "body.ply"), np.concatenate(allv), np.concatenate(allf), np.concatenate(allc))
    if a.head:
        for p in sorted(glob.glob(os.path.join(a.head, "parts", "*.ply"))):
            v, fc, col = read_ply(p)
            allv.append(v); allf.append(fc + off); allc.append(col); off += len(v)
        write_ply(os.path.join(a.out, "figure.ply"), np.concatenate(allv), np.concatenate(allf),
                  np.concatenate(allc))
    meta = {"landmarks": figure.summary(f), "rows": {k: int(getattr(f, k)) for k in
                                                     ("top", "chin", "collar", "hem", "crotch", "ankle",
                                                      "plinth_top", "bot")},
            "eye_row": float(f.eye), "mouth_row": float(f.mouth), "head_px": f.hh, "trunk_depth": a.depth,
            "trunk_xc": a.xc, "hands": hands, "shoes": shoes, "plinth": f.plinth, "parts": stats}
    json.dump(meta, open(os.path.join(a.out, "body.json"), "w"), indent=1, default=float)
    print("landmarks", meta["landmarks"])
    print("parts: " + ", ".join("%s %d" % (k, v["faces"]) for k, v in stats.items()))


if __name__ == "__main__":
    main()
