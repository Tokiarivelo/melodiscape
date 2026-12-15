"""Grid sheet: every head panel of a view sheet at one head height, on one set of horizontal landmark lines.

Run it first, for every generation: it shows where the panels disagree (generation 8: the eye at 0.659 of the head on
the face panel, 0.643 on the profile, 0.62 on the figurine; the face panel's chin at row 356, the profile's at 340),
and it gives every later step (fits, board, modelling on a cage) the same rows to work on.

~/.venvs/bpy/bin/python grid_sheet.py OUT_DIR --panel face=FACE.png --panel profile=PROFILE.png
    [--panel back=BACK.png@TOP,CHIN] [--panel threeq=THREEQ.png@TOP,CHIN] [--height 600] [--ref face]
Panels on white. face and profile (face on the image left) are measured: hair top = first figure row, chin = the
face skin's lowest row on the centre line (face) or under the chin (profile). Other panels need @TOP,CHIN.
--ref: the panel whose landmarks draw the grid (default face); each other panel's own landmarks are drawn as short
coloured ticks on its side, with their offset in head heights in grid.json.
Writes OUT_DIR/grid_sheet.png (all panels scaled to --height px from hair top to chin, hair tops on one row), and
OUT_DIR/grid.json: per panel its rows (pixels and head shares from the hair top), scale and centre column.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import face_axes as FA  # noqa: E402

LINES = ("hairline", "eye", "nose", "mouth", "chin", "collar")
COLS = {"hairline": (120, 80, 40), "eye": (0, 120, 255), "nose": (0, 170, 90), "mouth": (220, 0, 90),
        "chin": (255, 120, 0), "collar": (120, 0, 200), "ear top": (0, 160, 160), "ear bottom": (0, 160, 160)}


def first_row(rgb):
    fig = rgb.min(2) < 235
    rows = np.flatnonzero(fig.sum(1) > 2)
    return int(rows[0]) if len(rows) else 0


def measure(name, rgb, top=None, chin=None):
    """Landmark rows (pixels) of a panel. Face and profile measure their own chin, from a first guess at 0.75 of
    the figure height, refined once."""
    from skimage.color import rgb2lab
    lab = rgb2lab(rgb / 255.0)
    k, L = FA.classify(lab), lab[..., 0]
    top = first_row(rgb) if top is None else top
    out = {"top": float(top)}
    if name.startswith("face") or name.startswith("profile"):
        f = FA.measure_face if name.startswith("face") else FA.measure_profile
        guess = chin if chin is not None else top + 0.75 * (rgb.shape[0] - top)
        m = f(k, L, top, guess)
        for _ in range(3):
            m = f(k, L, top, guess)
            if m.get("chin_row") is None or abs(m["chin_row"] - guess) < 1:
                break
            guess = m["chin_row"]
        out["chin"] = float(m["chin_row"] if m.get("chin_row") is not None else guess)
        out["eye"], out["mouth"] = m.get("eye"), m.get("mouth")
        if name.startswith("face"):
            out["hairline"] = m.get("hairline")
            out["centre"] = m["cx"]
            i0 = int(np.argmin([abs(x - m["cx"]) for x in m["xs"]]))
            out["collar"] = m["collar"][i0]
            ears = list(m["ears"].values())
            if ears:
                out["ear top"] = float(np.mean([e["top"] for e in ears]))
                out["ear bottom"] = float(np.mean([e["bottom"] for e in ears]))
        else:
            out["nose"] = m["nose"][0]
            out["centre"] = m["nose"][1]
    else:
        if chin is None:
            raise SystemExit("panel %s: give @TOP,CHIN (only face and profile panels are measured)" % name)
        out["chin"] = float(chin)
        out["centre"] = rgb.shape[1] / 2.0
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--panel", action="append", required=True, help="NAME=PATH[@TOP,CHIN]")
    ap.add_argument("--height", type=int, default=600, help="hair top to chin, in pixels, for every panel")
    ap.add_argument("--ref", default="face")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    panels = []
    for spec in a.panel:
        name, rest = spec.split("=", 1)
        top = chin = None
        if "@" in rest:
            rest, rows = rest.rsplit("@", 1)
            top, chin = [float(v) for v in rows.split(",")]
        rgb = np.asarray(Image.open(rest).convert("RGB")).astype(float)
        m = measure(name, rgb, top, chin)
        hh = m["chin"] - m["top"]
        m["head_px"] = hh
        m["shares"] = {k: (v - m["top"]) / hh for k, v in m.items()
                       if k in LINES + ("ear top", "ear bottom") and v is not None}
        panels.append((name, rest, m))
        print("%-8s hair top %4.0f  chin %4.0f  head %4.0f px  " % (name, m["top"], m["chin"], hh) +
              "  ".join("%s %.3f" % (k, v) for k, v in m["shares"].items()), flush=True)

    ref = next((p for p in panels if p[0] == a.ref), panels[0])[2]
    grid = dict(ref["shares"])
    grid["chin"] = 1.0
    H = a.height
    margin_top, margin_bot, label_w, gap = int(0.12 * H), int(0.5 * H), 110, 20
    tiles = []
    for name, path, m in panels:
        s = H / m["head_px"]
        im = Image.open(path).convert("RGB")
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        tiles.append((name, im, m, s))
    W = label_w + sum(t[1].width + gap for t in tiles)
    sheet = Image.new("RGB", (W, margin_top + H + margin_bot), "white")   # a full figure is cut at 1.5 heads
    dr = ImageDraw.Draw(sheet)
    y0 = margin_top                                         # the hair top row of every panel
    x = label_w
    for name, im, m, s in tiles:
        sheet.paste(im, (x, int(round(y0 - m["top"] * s))))
        cx = x + m["centre"] * s
        dr.line([(cx, 0), (cx, sheet.height)], fill=(160, 160, 160), width=1)       # centre axis
        for k, v in m["shares"].items():                    # this panel's own landmarks: ticks
            if k in grid and abs(v - grid[k]) > 0.005:
                y = y0 + v * H
                dr.line([(x, y), (x + 40, y)], fill=COLS.get(k, (0, 0, 0)), width=3)
                dr.text((x + 44, y - 6), "%+.3f" % (v - grid[k]), fill=COLS.get(k, (0, 0, 0)))
        dr.text((x + 4, 6), name, fill=(0, 0, 0))
        x += im.width + gap
    # tenth lines, then the reference's landmark lines across every panel
    for t in np.arange(-0.5, 1.51, 0.1):
        y = y0 + t * H
        if 0 <= y < sheet.height:
            dr.line([(label_w, y), (W, y)], fill=(225, 225, 225), width=1)
    dr.line([(0, y0), (W, y0)], fill=(0, 0, 0), width=1)
    dr.text((4, y0 - 12), "hair top", fill=(0, 0, 0))
    for k, v in sorted(grid.items(), key=lambda kv: kv[1]):
        y = y0 + v * H
        dr.line([(0, y), (W, y)], fill=COLS.get(k, (0, 0, 0)), width=1)
        dr.text((4, y - 12), "%s %.3f" % (k, v), fill=COLS.get(k, (0, 0, 0)))
    sheet.save(os.path.join(a.out, "grid_sheet.png"))
    out = {"ref": a.ref, "grid": grid, "height_px": H,
           "panels": {n: {"path": p, "rows": {k: v for k, v in m.items() if not isinstance(v, dict)},
                          "shares": m["shares"],
                          "off_grid": {k: m["shares"][k] - grid[k] for k in m["shares"] if k in grid}}
                      for n, p, m in panels}}
    with open(os.path.join(a.out, "grid.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)
    print("grid sheet", os.path.join(a.out, "grid_sheet.png"))


if __name__ == "__main__":
    main()
