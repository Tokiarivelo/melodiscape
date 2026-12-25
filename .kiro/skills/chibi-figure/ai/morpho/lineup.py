"""Every head drawing beside the finished head rendered from the very same angle, at the same size, on the same rows: the picture to judge by eye.

~/.venvs/bpy/bin/python -m morpho.lineup FIGURE.blend PANELS_DIR OUT_DIR --who gen5 --marks MARKS.json [--prior PRIOR_DIR] [--res 700]     (from ai/)
(--marks left out: PANELS_DIR is the folder of straight views written by morpho.rectify, compared at exactly 0, 45, 90 and 180 degrees)
Writes OUT_DIR/drawing_<view>.png, model_<view>.png, prior_<view>.png (the image-to-3D head, when given) and lineup.png.
"""
import argparse
import importlib
import json
from pathlib import Path

import bpy  # noqa: I001
import numpy as np

from . import boards
from .boards import drawn
from .render import shoot, studio
from .tilt import require, views

TOP, LOW = 1.12 * boards.H, -215.0                # head units seen: the hair's top to the collar


def camera(who, az):
    """Right, up and back of a camera that looks at the head's own face from az, and the point it looks at."""
    o, *e = who.pose(np.vstack([np.zeros(3), np.eye(3) * 10]))
    X, Y, Z = [(q - o) / np.linalg.norm(q - o) for q in e]
    a = np.radians(az)
    right, back = np.cos(a) * X + np.sin(a) * Y, np.sin(a) * X - np.cos(a) * Y
    c = o + who.K * (60 * Y + (TOP + LOW) / 2 * Z)
    return (right, Z, back), c


def middle(im):
    """Column of the head's middle: half way between the outline's edges, hair rows only."""
    m = im[:int(im.shape[0] * 0.5)]
    x = np.flatnonzero(m.any(0))
    return (x[0] + x[-1]) / 2


def main():
    ap = argparse.ArgumentParser()
    for n in ("blend", "panels", "out"):
        ap.add_argument(n)
    ap.add_argument("--who", required=True)
    ap.add_argument("--marks", default="", help="none: PANELS_DIR is a folder of straight views written by morpho.rectify")
    ap.add_argument("--prior", default="")
    ap.add_argument("--res", type=int, default=700)
    ap.add_argument("--samples", type=int, default=20)
    a = ap.parse_args()
    from PIL import Image
    who = importlib.import_module(".cast." + a.who, __package__)
    global TOP, LOW
    boards.use(who)
    H = boards.H
    TOP, LOW = 1.12 * H, getattr(who, "LOW", LOW)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    require(a.panels)
    ang, _ = views(a.panels, a.marks)
    meta = json.loads((Path(a.panels) / "panels.json").read_text())
    s, w = meta["size"] / H, round(a.res * 0.98)
    k = a.res / (TOP - LOW)
    rows = {"drawing": [], "model": [], "prior": []}
    for n in ang:
        im = Image.open(Path(a.panels) / (n + ".png")).convert("RGB")
        im = im.resize((round(im.width / s * k), round(im.height / s * k)), Image.LANCZOS)
        x = round(middle(drawn(im) > 0) - w / 2)
        o = Image.new("RGB", (w, a.res), (250, 250, 250))
        o.paste(im, (-x, 0))
        rows["drawing"].append(o)

    def render(kind):
        piv, cam = studio()
        for n, az in ang.items():
            axes, c = camera(who, az)
            im = shoot(piv, cam, (az + who.YAW, 0, tuple(c), (TOP - LOW) * who.K, 1.25), str(out / "tmp"), a.res, a.samples, far=6000, axes=axes)
            x = round(middle(np.asarray(im).min(-1) < 200) - w / 2)
            rows[kind].append(im.crop((x, 0, x + w, a.res)))
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    render("model")
    if a.prior:
        q = np.load(Path(a.prior) / "prior.npz")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        me = bpy.data.meshes.new("prior")
        me.from_pydata(who.place(q["v"].astype(float)).tolist(), [], q["f"].tolist())
        me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[q["c"] ** 2.2, np.ones(len(q["c"]))].astype(np.float32).ravel())
        me.shade_smooth()
        m = bpy.data.materials.new("prior")
        m.use_nodes = True
        t = m.node_tree
        c = t.nodes.new("ShaderNodeVertexColor")
        c.layer_name = "Col"
        b = t.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.75
        b.inputs["Specular IOR Level"].default_value = 0.2
        t.links.new(c.outputs[0], b.inputs["Base Color"])
        me.materials.append(m)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("prior", me))
        render("prior")
    rows = {n: r for n, r in rows.items() if r}
    for n, r in rows.items():
        for v, im in zip(ang, r):
            im.save(out / ("%s_%s.png" % (n, v)))
    Image.fromarray(np.vstack([np.hstack([np.asarray(i) for i in r]) for r in rows.values()])).save(out / "lineup.png")


if __name__ == "__main__":
    main()
