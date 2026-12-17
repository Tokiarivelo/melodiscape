"""Compare a part-built figure with its reference photos on one metric grid: X, Y and Z in head units.

~/.venvs/bpy/bin/python axis_grid.py BODY_OUT HEAD_OUT OUT_DIR --face FACE_CUT --profile PROFILE_CUT
    [--figure FIGURE_CUT] [--zmin -0.45] [--zmax 0.35] [--parts collar,placket,buttons,trunk,sleeves]

Every photo is registered on the figure's frame (chin z = 0, hair top z = 1; face +X; the figure's left +Y) the way
the builds read it: the face panel by its hair-top, chin and centre (`sheet.measure`), the profile panel by its
hair-top, chin and ear column (X = (ear_col - col) / head), the full-figure photo by `figure.measure`. The model is
rendered orthographically with the photo's exact framing (same pixels per head, same origin), so a grid line is the
same head-unit coordinate on both. For each view OUT_DIR/<view>.png holds:
  photo + grid | render + grid | photo with the model's outline (magenta) and the chosen parts' outline (cyan)
and OUT_DIR/<view>.json + stdout a table per row (every 0.025 head): the photo's shirt-cloth span along the
horizontal axis vs the model's chosen parts (as seen, occluded by the rest), and the differences in head units.
Never judge a garment by eye alone: read the grid and the table.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from parts import figure as FIG, sheet  # noqa: E402
from parts.util import FA, load, clean_mask, classes  # noqa: E402

STEP, MAJOR = 0.05, 0.25


def scene(plys, parts):
    """Import the PLYs; each object keeps its part name. Returns the objects."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = []
    for p in plys:
        bpy.ops.wm.ply_import(filepath=p)
        ob = bpy.context.selected_objects[0]
        ob.name = os.path.splitext(os.path.basename(p))[0]
        obs.append(ob)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.cameras.new("c")
    cam.type = "ORTHO"
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    return obs, co


def render(co, view, W, H, s, origin, path, mode):
    """Orthographic render framed like the photo: W x H pixels, s pixels per head unit, `origin` the photo's
    (horizontal axis zero column, chin row). mode 'colour' (vertex colours, studio light) or 'id' (flat object
    colour, no anti-aliasing)."""
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    co.data.ortho_scale = max(W, H) / s
    c0, chin = origin
    zc = (chin - H / 2) / s
    sh = sc.display.shading
    if mode == "id":
        sh.light, sh.color_type = "FLAT", "OBJECT"
        sc.display.render_aa = "OFF"
    else:
        sh.light, sh.color_type = "STUDIO", "VERTEX"
        sc.display.render_aa = "8"
    if view == "profile":                                       # camera at +Y, image right = -X
        xc = (c0 - W / 2) / s
        co.location = (xc, 20.0, zc)
        co.rotation_euler = (np.pi / 2, 0, np.pi)
    else:                                                       # camera at +X, image right = +Y
        yc = (W / 2 - c0) / s
        co.location = (20.0, yc, zc)
        co.rotation_euler = (np.pi / 2, 0, np.pi / 2)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return np.asarray(Image.open(path).convert("RGBA"))


def grid(img, s, origin, view, z0, z1, h0, h1):
    """Draw the head-unit grid: vertical lines at the horizontal axis values (Y front, X profile), horizontal lines at
    Z; every 0.05 thin, every 0.25 thick and labelled."""
    im = img.convert("RGB").copy()
    d = ImageDraw.Draw(im, "RGBA")
    c0, chin = origin
    sign = -1 if view == "profile" else 1
    font = ImageFont.load_default()
    for v in np.arange(np.floor(h0 / STEP) * STEP, h1 + 1e-9, STEP):
        x = c0 + sign * v * s
        major = abs(v / MAJOR - round(v / MAJOR)) < 1e-6
        d.line([(x, 0), (x, im.height)], fill=(0, 120, 255, 150 if major else 60), width=2 if major else 1)
        if major:
            d.text((x + 2, 2), ("X" if view == "profile" else "Y") + "%+.2f" % v, fill=(0, 80, 200, 255), font=font)
    for v in np.arange(np.floor(z0 / STEP) * STEP, z1 + 1e-9, STEP):
        y = chin - v * s
        major = abs(v / MAJOR - round(v / MAJOR)) < 1e-6
        d.line([(0, y), (im.width, y)], fill=(255, 60, 0, 150 if major else 60), width=2 if major else 1)
        if major or abs(v) < 1e-9:
            d.text((2, y + 2), "Z%+.2f" % v, fill=(200, 40, 0, 255), font=font)
    return im


def outline(mask):
    """The border pixels of a boolean mask."""
    e = mask.copy()
    e[1:, :] &= mask[:-1, :]; e[:-1, :] &= mask[1:, :]; e[:, 1:] &= mask[:, :-1]; e[:, :-1] &= mask[:, 1:]
    return mask & ~e


def spans(mask, s, origin, view, z0, z1, step=0.025):
    """Per row (every `step` head), the mask's extent along the horizontal axis, in head units: (z, lo, hi)."""
    c0, chin = origin
    out = []
    for z in np.arange(z1, z0 - 1e-9, -step):
        r = int(round(chin - z * s))
        if not 0 <= r < mask.shape[0]:
            continue
        cols = np.flatnonzero(mask[r])
        if len(cols) == 0:
            out.append((round(float(z), 3), None, None))
            continue
        a, b = (cols[0] - c0) / s, (cols[-1] - c0) / s
        if view == "profile":
            a, b = -b, -a
        out.append((round(float(z), 3), round(float(a), 3), round(float(b), 3)))
    return out


def tops(mask, s, origin, view, h0, h1, step=0.025):
    """Per column (every `step` head along the horizontal axis), the mask's highest Z, in head units."""
    c0, chin = origin
    sign = -1 if view == "profile" else 1
    out = []
    for v in np.arange(np.ceil(h0 / step) * step, h1 + 1e-9, step):
        c = int(round(c0 + sign * v * s))
        if not 0 <= c < mask.shape[1]:
            continue
        rows = np.flatnonzero(mask[:, c])
        out.append((round(float(v), 3), None if len(rows) == 0 else round(float((chin - rows[0]) / s), 3)))
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("body")
    ap.add_argument("head")
    ap.add_argument("out")
    ap.add_argument("--face", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--figure")
    ap.add_argument("--zmin", type=float, default=-0.45)
    ap.add_argument("--zmax", type=float, default=0.35)
    ap.add_argument("--parts", default="collar,placket,buttons,trunk,sleeves")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    import glob
    plys = sorted(glob.glob(os.path.join(a.body, "parts", "*.ply"))) + sorted(glob.glob(os.path.join(a.head, "parts",
                                                                                                     "*.ply")))
    sel = set(a.parts.split(","))
    obs, co = scene(plys, sel)
    for i, ob in enumerate(obs):                                # id colours: chosen parts red, the rest green
        ob.color = (1, 0, 0, 1) if ob.name in sel else (0, 1, 0, 1)

    g = sheet.measure(a.face, a.profile)
    views = [("front", a.face, g.fhh, (g.cx, g.f_chin)),
             ("profile", a.profile, g.phh, (g.ear_col, g.p_chin))]
    if a.figure:
        f = FIG.measure(a.figure)
        views.append(("figure", a.figure, f.hh, (f.cx, f.chin)))
    report = {}
    for view, path, s, origin in views:
        rgb, alpha = load(path)
        m = clean_mask(alpha)
        k, _ = classes(rgb)
        H, W = m.shape
        K = 3 if view != "figure" else 2                       # render finer than the photo, then resample
        o2 = (origin[0] * K, origin[1] * K)
        col = render(co, "profile" if view == "profile" else "front", W * K, H * K, s * K, o2,
                     os.path.join(a.out, view + "_render.png"), "colour")
        ids = render(co, "profile" if view == "profile" else "front", W * K, H * K, s * K, o2,
                     os.path.join(a.out, view + "_id.png"), "id")
        col = np.asarray(Image.fromarray(col).resize((W, H), Image.LANCZOS))
        ids = np.asarray(Image.fromarray(ids).resize((W, H), Image.NEAREST))
        model = ids[..., 3] > 127
        part = model & (ids[..., 0] > 127) & (ids[..., 1] < 128)
        cloth = m & (k == FA.CLOTH)
        h0 = (0 - origin[0]) / s * (-1 if view == "profile" else 1)
        h1 = (W - origin[0]) / s * (-1 if view == "profile" else 1)
        h0, h1 = min(h0, h1), max(h0, h1)
        z1, z0 = origin[1] / s, (origin[1] - H) / s
        px = np.asarray(rgb, float)
        px = px * 255 if px.max() <= 1.0 else px
        photo = Image.new("RGB", (W, H), "white")
        photo.paste(Image.fromarray(np.clip(px, 0, 255).astype(np.uint8)), (0, 0),
                    Image.fromarray((m * 255).astype(np.uint8)))
        p_im = grid(photo, s, origin, view, z0, z1, h0, h1)
        bg = Image.new("RGB", (W, H), "white")
        bg.paste(Image.fromarray(col), (0, 0), Image.fromarray(col))
        r_im = grid(bg, s, origin, view, z0, z1, h0, h1)
        ov = np.asarray(p_im).copy()
        ov[outline(model)] = (255, 0, 255)
        ov[outline(part)] = (0, 220, 255)
        ov[outline(cloth)] = (255, 220, 0)
        sheet_im = Image.new("RGB", (W * 3 + 20, H + 24), "white")
        for i, im in enumerate((p_im, r_im, Image.fromarray(ov))):
            sheet_im.paste(im, (i * (W + 10), 24))
        ImageDraw.Draw(sheet_im).text((4, 4), "%s: photo + grid | model + grid | photo, outlines: model magenta, "
                                      "parts cyan, photo's shirt cloth yellow (head units)" % view, fill=(0, 0, 0))
        sheet_im.save(os.path.join(a.out, view + ".png"))
        zr0, zr1 = max(a.zmin, z0), min(a.zmax, z1)
        sp_p, sp_m = spans(cloth, s, origin, view, zr0, zr1), spans(part, s, origin, view, zr0, zr1)
        rows = []
        print("\n%s (%s axis), shirt cloth span per row, head units:" % (view, "X" if view == "profile" else "Y"))
        print("  %7s  %16s  %16s  %14s" % ("z", "photo lo..hi", "model lo..hi", "d lo / d hi"))
        for (z, a0, b0), (_, a1, b1) in zip(sp_p, sp_m):
            dl = None if a0 is None or a1 is None else round(a1 - a0, 3)
            dh = None if b0 is None or b1 is None else round(b1 - b0, 3)
            rows.append({"z": z, "photo": [a0, b0], "model": [a1, b1], "d": [dl, dh]})
            fmt = lambda v: " " * 6 if v is None else "%+6.3f" % v   # noqa: E731
            print("  %+7.3f  %s..%s  %s..%s  %s / %s" % (z, fmt(a0), fmt(b0), fmt(a1), fmt(b1), fmt(dl), fmt(dh)))
        # the Z axis: the top of the shirt cloth per column, in the band of the collar (under the chin's row)
        band = np.zeros_like(cloth)
        r_lo, r_hi = int(origin[1] - zr1 * s), int(origin[1] - zr0 * s)
        band[max(r_lo, 0):max(r_hi, 0)] = True
        cols = []
        print("  top Z of the shirt cloth per column (%s): photo / model / d" % ("X" if view == "profile" else "Y"))
        for (v, t0), (_, t1) in zip(tops(cloth & band, s, origin, view, h0, h1), tops(part & band, s, origin, view,
                                                                                     h0, h1)):
            if t0 is None and t1 is None:
                continue
            d = None if t0 is None or t1 is None else round(t1 - t0, 3)
            cols.append({"h": v, "photo": t0, "model": t1, "d": d})
            print("  %+7.3f  %s / %s / %s" % (v, "  --  " if t0 is None else "%+.3f" % t0,
                                            "  --  " if t1 is None else "%+.3f" % t1,
                                            "" if d is None else "%+.3f" % d))
        report[view] = {"px_per_head": s, "rows": rows, "cols": cols}
        json.dump(report[view], open(os.path.join(a.out, view + ".json"), "w"), indent=1)


if __name__ == "__main__":
    main()
