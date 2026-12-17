"""The full-figure front panel measured on the head's grid: every body landmark as a height in head units.

measure(cut) -> f: z = (chin row - row) / head height (chin 0, hair top 1, down is negative); y = (col - cx) / head
height (the figure's left +Y is the image's right). Rows found from the classes of the cut (face_axes.classify):
chin (last skin row on the centre line before the collar), shoulders (the cloth below the chin), the vest's hem
(the last red row on the centre line), crotch (the background opening between the legs), the plinth (rows wider than
80 % of its widest), the ankles (narrowest leg row above the shoes). Per row: torso half-width (the run holding the
centre line, sleeves excluded), each arm's centre and half-width outside it, each leg's centre and half-width.
"""
from types import SimpleNamespace

import numpy as np

from .util import FA, load, clean_mask, classes, runs, smooth1


def measure(cut, chin_ratio=0.42):
    rgb, alpha = load(cut)
    m = clean_mask(alpha)
    k, L = classes(rgb)
    rows = np.flatnonzero(m.any(1))
    top, bot = int(rows[0]), int(rows[-1])
    H = bot - top
    widths = m.sum(1)
    cx = float(np.median([np.flatnonzero(m[r]).mean() for r in range(top + int(0.15 * H), top + int(0.3 * H))]))
    c = int(round(cx))
    # eyes: the dark rows inside the face skin; mouth: the red rows on the centre line under them; the chin from
    # the head sheet's own ratio (chin - mouth) / (mouth - eye), so the body and the head share one head height
    r = top
    while r < bot and k[r, c] != FA.SKIN:                          # the forehead: first skin on the centre line
        r += 1
    r0 = r + int(0.02 * H)
    w8 = int(0.08 * H)
    from scipy import ndimage as ndi
    dk = (k == FA.HAIR) & m
    lab, n = ndi.label(dk)
    if n:                                                          # the hair: the dark mass reaching highest, not an eye
        sl = ndi.find_objects(lab)
        hair_id = 1 + int(np.argmin([s_[0].start for s_ in sl]))
        dk = dk & (lab != hair_id)
    dark = dk[r0:top + int(0.4 * H)]
    left, right = dark[:, c - w8:c - 8].sum(1), dark[:, c + 8:c + w8].sum(1)
    cand = np.flatnonzero((left > 3) & (right > 3))                # a dark blob on both sides: the eyes
    if len(cand):
        first = cand[0]
        cand = cand[cand < first + 0.04 * H]
    eye = r0 + float(np.median(cand)) if len(cand) else top + 0.27 * H
    lips = np.flatnonzero(((k == FA.RED) & m)[int(eye) + 10:top + int(0.45 * H), c - 6:c + 7].any(1))
    if len(lips):                                                 # the first run of red rows: the lips, not the vest
        gaps = np.flatnonzero(np.diff(lips) > 3)
        lips = lips[:gaps[0] + 1] if len(gaps) else lips
    mouth = int(eye) + 10 + (lips[0] + lips[-1]) / 2.0 if len(lips) else eye + 0.1 * H
    chin = int(round(mouth + chin_ratio * (mouth - eye)))
    r = chin
    while r < bot and k[r, c] not in (FA.CLOTH, FA.RED):
        r += 1
    collar = r
    hh = float(chin - top)
    z = lambda row: (chin - row) / hh                              # noqa: E731
    y = lambda col: (col - cx) / hh                                # noqa: E731
    # vest hem: last red row on the centre line band
    red = (k == FA.RED) & m
    band = red[:, c - 3:c + 4].any(1)
    hem = int(np.flatnonzero(band)[-1])
    # plinth: wide rows at the bottom; its top surface is an ellipse seen from a little above: the soles stand on
    # its middle, a third of the way down from its back edge
    wide = np.flatnonzero(widths > 0.8 * widths[bot - int(0.08 * H):bot + 1].max())
    plinth_back = int(wide[wide > hem].min())
    plinth_top = int(plinth_back + 0.3 * (bot - plinth_back))
    # crotch: first row under the hem where an opening of 3+ background pixels, cloth on both sides, appears near the
    # centre line (on the background class: the cut fills holes). Near, not on: a weight shift puts the legs' gap off
    # the head's centre (gen 8: +12 px, the centre column opened 0.13 head too low)
    fig = m & (k != FA.BG)
    wc = max(6, int(0.03 * H))

    def opens(row):
        band = fig[row, c - wc:c + wc + 1]
        holes = np.flatnonzero(~band)
        if len(holes) < 3:
            return False
        for g in np.split(holes, np.flatnonzero(np.diff(holes) > 1) + 1):
            if len(g) >= 3 and g[0] > 0 and g[-1] < len(band) - 1:
                return True
        return False

    r = hem                                                        # held 4 rows: the hem's shadow line is no crotch
    while r < plinth_back and not all(opens(r + i) for i in range(4)):
        r += 1
    crotch = r
    # arms are read on the full mask down to where the centre column opens (the hands hang beside the thighs there);
    # the legs from the crotch
    split = crotch
    while split < plinth_back and fig[split, c - 2:c + 3].sum() > 2:
        split += 1
    # per row runs
    torso = np.full(m.shape[0], np.nan)
    arm_c = np.full((m.shape[0], 2), np.nan)
    arm_w = np.full((m.shape[0], 2), np.nan)
    leg_c = np.full((m.shape[0], 2), np.nan)
    leg_w = np.full((m.shape[0], 2), np.nan)
    for rr in range(collar, plinth_back):
        rs = runs(fig[rr], min_len=3, gap=8) if rr >= split else runs(m[rr], min_len=3, gap=2)
        if crotch <= rr < split:                                    # legs above the arms' split: thin gaps only
            lr = [ab for ab in runs(fig[rr], min_len=3, gap=2) if ab[1] - ab[0] > 0.05 * hh]
            lt = [ab for ab in lr if ab[1] < c + wc and (ab[0] + ab[1]) / 2 < cx]     # the runs on each side of the
            rt = [ab for ab in lr if ab[0] > c - wc and (ab[0] + ab[1]) / 2 > cx]     # gap, not the hands beyond
            if lt and rt:
                for side, ab in ((0, lt[-1]), (1, rt[0])):
                    leg_c[rr, side], leg_w[rr, side] = (ab[0] + ab[1]) / 2, (ab[1] - ab[0]) / 2
        if rr < split:
            body = (k[rr] == FA.RED) | (k[rr] == FA.CLOTH) | (k[rr] == FA.HAIR) | (k[rr] == FA.SKIN)
            if rr <= hem:
                vr = [ab for ab in runs(red[rr] | ((k[rr] == FA.HAIR) & m[rr]) | ((k[rr] == FA.BG) & m[rr]), 3, 6)
                      if ab[0] <= c <= ab[1]]
                if vr and rr > collar + 0.08 * hh:
                    a_, b_ = vr[0]
                    torso[rr] = max(c - a_, b_ - c) / hh
            for a_, b_ in rs:
                if a_ <= c <= b_ and np.isfinite(torso[rr]):
                    tw = torso[rr] * hh
                    for side, (lo, hi) in ((0, (a_, int(c - tw))), (1, (int(c + tw), b_))):
                        if hi - lo > 3:
                            arm_c[rr, side], arm_w[rr, side] = (lo + hi) / 2, (hi - lo) / 2
                elif b_ < c - 5 or a_ > c + 5:                      # a separate run beside the body: an arm or a hand
                    side = 0 if b_ < c else 1
                    arm_c[rr, side], arm_w[rr, side] = (a_ + b_) / 2, (b_ - a_) / 2
        else:
            lr = [ab for ab in rs if ab[1] - ab[0] > 0.05 * hh]
            inner = [ab for ab in lr if abs((ab[0] + ab[1]) / 2 - cx) < 0.45 * hh]
            for ab in inner[:1] + inner[-1:] if len(inner) >= 2 else []:
                side = 0 if (ab[0] + ab[1]) / 2 < cx else 1
                leg_c[rr, side], leg_w[rr, side] = (ab[0] + ab[1]) / 2, (ab[1] - ab[0]) / 2
            for ab in lr:                                           # hands hanging beside the thighs
                if abs((ab[0] + ab[1]) / 2 - cx) >= 0.45 * hh:
                    side = 0 if ab[1] < cx else 1
                    arm_c[rr, side], arm_w[rr, side] = (ab[0] + ab[1]) / 2, (ab[1] - ab[0]) / 2
    # ankle: the narrowest leg row in the lowest 35 % of the legs
    lw = np.nanmax(np.where(np.isfinite(leg_w), leg_w, -1), 1)
    lw[lw < 0] = np.nan
    lo = int(crotch + 0.7 * (plinth_back - crotch))
    seg = lw[lo:plinth_back]
    if np.isfinite(seg).any():                                     # smoothed: one short run is not the ankle
        sm = smooth1(seg, 3)
        ankle = int(lo + np.flatnonzero(sm <= sm.min() + 1.0)[-1])
    else:
        ankle = lo
    # each arm's lowest row, its sleeve cuff (last cloth row) and its hand (skin rows)
    arms = []
    for side in (0, 1):
        rr = np.flatnonzero(np.isfinite(arm_c[:, side]))
        cuff = None
        for r_ in rr:
            col = int(arm_c[r_, side])
            if k[r_, col] == FA.CLOTH:
                cuff = r_
        arms.append({"rows": rr, "cuff": cuff, "end": int(rr.max()) if len(rr) else None})
    f = SimpleNamespace(rgb=rgb, m=m, k=k, top=top, bot=bot, chin=chin, eye=eye, mouth=mouth, plinth_back=plinth_back, collar=collar, hh=hh, cx=cx, hem=hem,
                        crotch=crotch, plinth_top=plinth_top, ankle=ankle, torso=torso, arm_c=arm_c, arm_w=arm_w,
                        leg_c=leg_c, leg_w=leg_w, arms=arms, z=z, y=y)
    pw = np.flatnonzero(m[min(plinth_top + 4, bot)])
    f.plinth = {"z_top": z(plinth_top), "z_bot": z(bot), "r": (pw[-1] - pw[0]) / 2 / hh, "y0": y((pw[-1] + pw[0]) / 2)}
    f.sole = z(plinth_top)
    return f


def summary(f):
    out = {k_: round(float(f.z(getattr(f, k_))), 3) for k_ in ("collar", "hem", "crotch", "ankle", "plinth_top")}
    out["figure_height_heads"] = round(float((f.bot - f.top) / f.hh), 3)
    out["chin_share"] = round(float(f.hh / (f.plinth_top - f.top)), 3)
    return out
