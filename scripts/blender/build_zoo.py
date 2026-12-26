"""The elephant whose named parts the object editor opens (bpy 5); the animals of the world are in `build_savanna.py`.

    ~/.venvs/bpy/bin/python scripts/blender/build_zoo.py [--out apps/web/public/models]
"""

from __future__ import annotations

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_models as bm  # noqa: E402
from build_models import Builder, bpy, shade, tint  # noqa: E402
from build_ocean import chain, countershade, ell, lin, loft, mix  # noqa: E402
from realistic_parts import cells, hv, masonry, ring_tube, rbox, vary  # noqa: E402

PI = math.pi
BUDGET = {"elephant": 2300}


def leg(b, x, y, top, knee, col_fn, r_top, r_mid, r_low, hoof, n=6, seg=7, fwd=0.0):
    """A leg: a smooth tube from the body down through a knee to the ankle, a hoof or foot at the ground."""
    pts = [(x, y, top), (x + fwd * 0.4, y, (top + knee) / 2), (x + fwd, y, knee), (x + fwd * 0.3, y, knee * 0.5), (x, y, 0.025)]
    ring_tube(b, pts, [r_top, r_mid, r_mid * 0.9, r_low, r_low * 1.1], col_fn, seg=seg, n=n)
    ell(b, (x + 0.01, y, 0.022), (r_low * 1.5, r_low * 1.3, 0.026), hoof, seg=seg, rings=3)


def elephant() -> bpy.types.Object:
    """African bush elephant after the reference photo (1.3 long incl. trunk x 0.6 wide x 0.8 high): a barrel body with a dipping
    back and a high rump, pillar legs with toenails, a domed head with big fan ears, a long trunk with wrinkle rings that curls at
    the tip, curved ivory tusks, a thin tail with a tuft. Hide in dusty grey-brown with lighter dust patches on the back and
    darker belly, wrinkles in the trunk and legs.
    Editable parts (spec 13-authored-models): body, legs, head, trunk, ears, tusks, eyes, tail; the skin keeps its own
    natural colour (no `mw:` material), so the default look does not change."""
    b = Builder()
    skin = lin("#8f8a82")
    dust = lin("#b8a98f")
    dark = lin("#736e67")
    ivory = lin("#efe7d2")
    nail = lin("#cfc7b4")

    def hide(p, n, t=0.0):
        d = max(0.0, hv(int(p.x * 13), int(p.y * 13), int(p.z * 13), 3))
        low = max(0.0, (0.42 - p.z) / 0.3)
        c = mix(skin, dust, min(1.0, 0.45 * d + 0.5 * low + 0.2 * max(0.0, n.z)))
        c = vary(c, 0.07, int(p.x * 30), int(p.z * 30), int(p.y * 30))
        return mix(c, dark, 0.4 * max(0.0, -n.z - 0.25))

    st = [(-0.46, 0.0, 0.0, 0, 0.5), (-0.43, 0.14, 0.13, 0, 0.5), (-0.36, 0.22, 0.2, 0, 0.53), (-0.24, 0.265, 0.25, 0, 0.53), (0.04, 0.27, 0.27, 0, 0.5), (0.18, 0.28, 0.27, 0, 0.52), (0.3, 0.26, 0.24, 0, 0.55), (0.4, 0.21, 0.19, 0, 0.57), (0.45, 0.14, 0.13, 0, 0.58), (0.48, 0.0, 0.0, 0, 0.58)]
    b.part("body")
    loft(b, st, lambda p, n: hide(p, n), seg=10)
    b.part("legs")
    for i, (x, y, fwd) in enumerate(((-0.27, 0.15, -0.015), (-0.27, -0.15, -0.015), (0.2, 0.15, 0.01), (0.2, -0.15, 0.01))):
        leg(b, x, y, 0.42, 0.2, lambda p, n, t: hide(p, n), 0.115, 0.09, 0.08, vary(dark, 0.08, i, 1), n=4, seg=6, fwd=fwd)
        ell(b, (x + 0.085, y, 0.03), (0.02, 0.06, 0.022), nail, seg=5, rings=3)  # the toenails, as one pale strip
    b.part("head")
    ell(b, (0.5, 0, 0.55), (0.17, 0.15, 0.17), skin, seg=8, rings=6, amp=0.05, seed=2)
    ell(b, (0.5, 0, 0.66), (0.11, 0.11, 0.09), mix(skin, dust, 0.3), seg=8, rings=5)  # the domed forehead
    ell(b, (0.56, 0, 0.47), (0.08, 0.1, 0.08), dark, seg=6, rings=4)  # the root of the trunk and the mouth
    b.part("trunk")
    tpts = [(0.6, 0, 0.5), (0.68, 0, 0.4), (0.72, 0, 0.27), (0.7, 0, 0.15), (0.64, 0, 0.09), (0.59, 0, 0.12)]
    ring_tube(b, tpts, [0.085, 0.07, 0.055, 0.045, 0.036, 0.03], lambda p, n, t: shade(mix(skin, dark, 0.35), 0.82 + 0.22 * (int(t * 10) % 2)), seg=7, n=10)
    for s in (-1, 1):
        side = "left" if s < 0 else "right"
        b.part(f"ear_{side}")
        ell(b, (0.43, s * 0.22, 0.55), (0.028, 0.16, 0.19), vary(mix(skin, lin("#a58f89"), 0.35), 0.1, s + 3, 2), rot=(0.0, 0.0, s * 0.35), seg=8, rings=5, amp=0.04, seed=s + 5)
        b.part(f"tusk_{side}")
        ring_tube(b, [(0.6, s * 0.07, 0.45), (0.7, s * 0.09, 0.37), (0.78, s * 0.085, 0.43), (0.8, s * 0.08, 0.53)], [0.034, 0.028, 0.018, 0.005], lambda p, n, t: shade(ivory, 0.9 + 0.1 * t), seg=5, n=5)
        b.part(f"eye_{side}")
        ell(b, (0.58, s * 0.11, 0.6), (0.018, 0.018, 0.018), lin("#1d1a18"), seg=5, rings=3)
    b.part("tail")
    ring_tube(b, [(-0.44, 0, 0.5), (-0.5, 0, 0.42), (-0.52, 0, 0.3)], [0.026, 0.018, 0.012], lambda p, n, t: dark, seg=5, n=5)
    ell(b, (-0.52, 0, 0.26), (0.02, 0.02, 0.04), lin("#3a3430"), seg=5, rings=3)
    # Parameters (spec 13-authored-models, phase 2): shape keys the editor sliders drive, and points to place things at.
    b.morph("gros", (1.08, 1.3, 1.08))
    b.morph("haut", (1.0, 1.0, 1.3))
    b.morph("large", (1.0, 1.35, 1.0))
    b.anchor("trunk_tip", (0.64, 0.0, 0.1))
    b.anchor("back", (-0.05, 0.0, 0.8))
    return b.finish("elephant", BUDGET["elephant"], 0.3)


MODELS = {"elephant": elephant}


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="apps/web/public/models")
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    wanted = [n for n in args.only.split(",") if n] or list(MODELS)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ok = True
    for name in wanted:
        obj = MODELS[name]()
        obj.name = name
        tris, size = bm.export(obj, args.out)
        flag = "ok" if tris <= BUDGET[name] * 1.05 else "OVER BUDGET"
        ok &= flag == "ok"
        print(f"{name:12s} {tris:5d} triangles  {size / 1024:6.1f} KB  {flag}")
        bpy.data.objects.remove(obj)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
