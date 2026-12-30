"""The model at the photograph's own camera, beside it: the ruler of a resemblance.

$PY -m morpho.photoangle MODEL.blend OUT.png --photo CROP.png --az -72 --el 2 --roll -13 [--at 0,0,784 --span 560] [--res 900] [--more=0,0,0/-45,2,0]

A person is recognised from the side they were seen from. A photograph taken in profile with the head bent forward says nothing about a front view: judged there, a model can always pass. Here the camera turns
(`az`: 0 the face, -90 the left of the picture; `el`: from above; `roll`: the head's lean in the photograph) until the model stands as the person does. `--more` adds other views on the right.
The photograph is read from where it lies: it never enters the repository, nor does this picture when the photograph is somebody else's.
"""
import argparse

from PIL import Image


def views(o):
    """(az, el, roll) of every render, the photograph's own first."""
    return [(o.az, o.el, o.roll)] + [tuple(float(k) for k in m.split(",")) for m in o.more.split("/") if m]


def beside(pictures, high):
    """The pictures in a row, all `high` pixels tall."""
    pictures = [p.convert("RGB").resize((max(1, round(p.width * high / p.height)), high), Image.LANCZOS) for p in pictures]
    out, x = Image.new("RGB", (sum(p.width for p in pictures) + 6 * (len(pictures) - 1), high), "white"), 0
    for p in pictures:
        out.paste(p, (x, 0))
        x += p.width + 6
    return out


def options(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("out")
    ap.add_argument("--photo")
    ap.add_argument("--az", type=float, required=True)
    ap.add_argument("--el", type=float, default=0.0)
    ap.add_argument("--roll", type=float, default=0.0)
    ap.add_argument("--at", default="0,0,784")
    ap.add_argument("--span", type=float, default=560.0)
    ap.add_argument("--res", type=int, default=900)
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--more", default="", help="az,el,roll/az,el,roll, written with = because of the minus signs")
    return ap.parse_args(argv)


def main():
    import bpy

    from . import render
    o = options()
    bpy.ops.wm.open_mainfile(filepath=o.blend)
    pivot, camera = render.studio()
    at = tuple(float(k) for k in o.at.split(","))
    shots = [render.shoot(pivot, camera, (az, el, at, o.span, 1.0), o.out, o.res, o.samples, roll=roll) for az, el, roll in views(o)]
    beside(([Image.open(o.photo)] if o.photo else []) + shots, o.res).save(o.out)


if __name__ == "__main__":
    main()
