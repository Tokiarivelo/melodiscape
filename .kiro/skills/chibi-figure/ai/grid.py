"""One piece of a drawing, enlarged under a numbered grid: how every point of a face is READ, never guessed.

$PY grid.py DRAWING.png OUT.png X0 Y0 X1 Y1 [--times 8] [--step 10]

Numbers are pixels of the drawing. Open the picture, write the points down in the order of the outline. One feature a picture: each eye alone, the mouth, each brow, each ear; a picture under 1600 pixels
wide is seen at its own size, a larger one is shrunk and the numbers lie."""
import argparse

from PIL import Image, ImageDraw


def grid(im, box, times=8, step=10):
    x0, y0, x1, y1 = box
    p = im.convert("RGB").crop(box).resize(((x1 - x0) * times, (y1 - y0) * times), Image.LANCZOS)
    d = ImageDraw.Draw(p)
    for v in range(x0 - x0 % step + step, x1, step):
        d.line(((v - x0) * times, 0, (v - x0) * times, p.size[1]), fill=(255, 0, 0) if v % (5 * step) == 0 else (0, 150, 255))
        d.text(((v - x0) * times + 1, 1), str(v), fill=(0, 0, 255))
    for v in range(y0 - y0 % step + step, y1, step):
        d.line((0, (v - y0) * times, p.size[0], (v - y0) * times), fill=(255, 0, 0) if v % (5 * step) == 0 else (0, 150, 255))
        d.text((1, (v - y0) * times + 1), str(v), fill=(0, 0, 255))
    return p


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("drawing")
    ap.add_argument("out")
    ap.add_argument("box", type=int, nargs=4)
    ap.add_argument("--times", type=int, default=8)
    ap.add_argument("--step", type=int, default=10)
    a = ap.parse_args()
    p = grid(Image.open(a.drawing), a.box, a.times, a.step)
    p.save(a.out)
    print(a.out, p.size, "" if p.size[0] <= 1600 else "WARNING wider than 1600: it will be shrunk before you see it")
