"""Prepare reference cut-outs for a multi-view engine: square RGBA canvases at one scale across views.

Multi-view engines read the views as one object, so a back view framed tighter than the front makes a smaller back
(the model then blends two sizes). The front is fitted to the canvas; every other view is scaled to it:

- `height` (default): same figure height as the front, same top row;
- `top-width`: same width over the top share of the figure (the hood or the hair), same top row. Use it when a view
  lost its bottom in the cut-out (Doom's 201 px rear lost legs and base: by height it came out 25 % too big).
"""

import numpy as np
from PIL import Image


def bbox(im: Image.Image, thr: int = 127) -> tuple[int, int, int, int]:
    a = np.asarray(im.convert("RGBA"))[..., 3] > thr
    ys, xs = np.nonzero(a)
    if not len(xs):
        raise ValueError("empty cut-out (no alpha above threshold)")
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def top_width(im: Image.Image, share: float = 0.30) -> int:
    """Widest row over the top `share` of the figure (the figure is the whole image's alpha)."""
    a = np.asarray(im.convert("RGBA"))[..., 3] > 127
    rows = np.nonzero(a.any(axis=1))[0]
    y0, y1 = rows.min(), rows.max()
    widths = [int(np.ptp(np.nonzero(r)[0])) + 1 for r in a[y0:y0 + max(1, int(share * (y1 - y0)))] if r.any()]
    return max(widths)


def _paste(canvas: Image.Image, fig: Image.Image, top: int) -> None:
    canvas.paste(fig, ((canvas.width - fig.width) // 2, top), fig)


def prepare(views: dict[str, Image.Image], size: int = 1024, margin: float = 0.06, scale_by: str = "height",
            share: float = 0.30) -> tuple[dict[str, Image.Image], dict[str, float]]:
    """Return the prepared canvases and the scale applied to each view (canvas px per source px)."""
    if "front" not in views:
        raise ValueError("the front view is required")
    if scale_by not in ("height", "top-width"):
        raise ValueError("scale_by must be 'height' or 'top-width'")
    out, scales = {}, {}
    front = views["front"].convert("RGBA")
    front = front.crop(bbox(front))
    k = size * (1 - 2 * margin) / max(front.size)
    fig = front.resize((round(front.width * k), round(front.height * k)), Image.Resampling.LANCZOS)
    top = (size - fig.height) // 2
    canvas = Image.new("RGBA", (size, size))
    _paste(canvas, fig, top)
    out["front"], scales["front"] = canvas, k
    for name, im in views.items():
        if name == "front":
            continue
        im = im.convert("RGBA")
        im = im.crop(bbox(im))
        s = fig.height / im.height if scale_by == "height" else top_width(fig, share) / top_width(im, share)
        part = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.Resampling.LANCZOS)
        c = Image.new("RGBA", (size, size))
        _paste(c, part, top)
        out[name], scales[name] = c, s
    return out, scales
