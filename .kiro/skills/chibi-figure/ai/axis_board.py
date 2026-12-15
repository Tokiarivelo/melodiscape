"""Measure a face panel and the model's render of it on BOTH axes, and print every deviation in head heights.

Width per row (the X axis) is not enough: a jaw that runs straight down into the collar, a chin too high or ears
pulled down by the cheek all keep the right width at most rows. This board also reads the Y axis: for each column,
where the face skin ends (the jaw contour), where the collar starts, and the rows of the eyes, mouth, chin, ears and
hairline.

~/.venvs/bpy/bin/python axis_board.py PANEL.png RENDER.png TOP CHIN OUT.png [--view face|profile] [--json OUT.json]
PANEL: the head panel on white (face view, or profile with the face on the left: --view profile). RENDER: the model rendered at the panel's framing (sheet_compare.py's
OUT/face.png; resized to the panel). TOP, CHIN: the panel's hair-top and chin rows (sheet_compare.py's own).
Prints, in head heights (TOP->CHIN = 1): landmark rows, ear box, jaw contour and collar top per column, the neck gap
between them, and the worst deviations. OUT.png: panel | render, each with its own contours, then the render with
the panel's contours (green) over the model's (magenta).
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import face_axes as FA  # noqa: E402


def report(dev):
    print("landmark rows (head heights from the hair top; + = model lower):")
    for k, (r, m, d) in dev["rows"].items():
        print("  %-14s panel %6.3f  model %6.3f  %+.3f" % (k, r, m, d))
    print("ears (+ = model lower / further out):")
    for k, (r, m, d) in dev["ears"].items():
        print("  %-14s panel %6.3f  model %6.3f  %+.3f" % (k, r, m, d))
    print("per column, x from the face centre in head heights (jaw and collar rows: Y axis, + = model lower):")
    print("  %6s  %8s %8s %7s  %8s %8s %7s  %6s %6s" % ("x", "jaw ref", "jaw mod", "d", "col ref", "col mod",
                                                        "d", "neck r", "neck m"))
    for row in dev["columns"]:
        print("  %+6.2f  " % row[0] + "  ".join("%8s" % ("-" if v is None else "%.3f" % v) for v in row[1:]))
    print("worst: %s %+.3f" % dev["worst"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("panel")
    ap.add_argument("render")
    ap.add_argument("top", type=float)
    ap.add_argument("chin", type=float)
    ap.add_argument("out")
    ap.add_argument("--json")
    ap.add_argument("--view", choices=("face", "profile"), default="face")
    a = ap.parse_args()
    from skimage.color import rgb2lab

    # measured at the render's resolution (thin shelves under the chin are 1-2 panel pixels): the panel is scaled up
    rim = Image.open(a.render).convert("RGB")
    pim0 = Image.open(a.panel).convert("RGB")
    sc = rim.width / pim0.width
    pim = pim0.resize(rim.size, Image.LANCZOS)
    a.top, a.chin = a.top * sc, a.chin * sc
    hh = a.chin - a.top
    meas = []
    for im in (pim, rim):
        lab = rgb2lab(np.asarray(im) / 255.0)
        f = FA.measure_face if a.view == "face" else FA.measure_profile
        meas.append(f(FA.classify(lab), lab[..., 0], a.top, a.chin))
    ref, mod = meas
    # the panel's own rows, measured: TOP and CHIN frame the render, so a wrong CHIN shifts every Y measure
    # (gen 8: the face panel's chin is at row 357, given as 340 -> features "0.06 too high", jaw tapered to the cheeks)
    alpha = np.asarray(pim0.convert("L")) < 235
    top_m = int(np.flatnonzero(alpha.sum(1) > 2)[0])
    chin_m = None if ref["chin_row"] is None else ref["chin_row"] / sc
    print("panel rows: hair top given %.0f, measured %d; chin given %.0f, measured %s" % (
        a.top / sc, top_m, a.chin / sc, "-" if chin_m is None else "%.0f" % chin_m))
    if chin_m is not None and abs(chin_m - a.chin / sc) > 0.02 * (a.chin - a.top) / sc:
        print("  WARNING: the given chin row is off by %.0f px (%.3f head heights): fix TOP,CHIN everywhere "
              "(sheet_compare, --taper-panel, --profile-rows) before reading the deviations" % (
                  chin_m - a.chin / sc, (chin_m - a.chin / sc) / ((a.chin - a.top) / sc)))
    W, H = pim.size
    sheet = Image.new("RGB", (W * 3, H), "white")
    drawf = FA.draw if a.view == "face" else FA.draw_profile
    for i, (im, m, col) in enumerate(((pim, ref, (0, 170, 0)), (rim, mod, (220, 0, 200)))):
        sheet.paste(im, (i * W, 0))
        drawf(ImageDraw.Draw(sheet), m, i * W, col)
    sheet.paste(rim, (2 * W, 0))
    dr = ImageDraw.Draw(sheet)
    drawf(dr, mod, 2 * W, (220, 0, 200))
    drawf(dr, ref, 2 * W, (0, 170, 0))
    sheet.save(a.out)

    if a.view == "profile":
        dev = FA.compare_profile(ref, mod, hh, a.top)
        print("landmarks (rows: head heights from the hair top, + = model lower; eye depth: behind the nose tip):")
        for kk, (r, m, d) in dev["rows"].items():
            print("  %-10s panel %6.3f  model %6.3f  %+.3f" % (kk, r, m, d))
        fmt = lambda v: "     -" if v is None else "%6.3f" % v  # noqa: E731
        print("front column per row below the nose tip (X axis, + = model further back):")
        for t, r, m, d in dev["front"]:
            print("  row %+.2f  panel %s  model %s  %s" % (t, fmt(r), fmt(m), fmt(d)))
        print("jaw underside per column behind the nose tip (Y axis, + = model lower):")
        for t, r, m, d in dev["jaw"]:
            print("  col %.2f  panel %s  model %s  %s" % (t, fmt(r), fmt(m), fmt(d)))
        print("worst: %s %+.3f" % dev["worst"])
        print("board", a.out)
    else:
        dev = FA.compare(ref, mod, hh, a.top)
        report(dev)
        print("board", a.out)
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"panel": ref, "model": mod, "deviations": dev}, f, indent=1, default=float)


if __name__ == "__main__":
    main()
