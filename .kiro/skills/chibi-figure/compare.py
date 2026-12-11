"""Side-by-side sheet: reference photos on the top row, renders from the same angles on the bottom row.

Run: python compare.py <out.png> ref1.jpg:render1.png ref2.jpg:render2.png ...
A pair may add a crop in relative coordinates for both images, to compare one detail:
    ref.jpg@0.3,0.1,0.8,0.6:render.png@0.2,0.05,0.8,0.65
Open the sheet with the Read tool after every change and compare part by part.
"""
import sys

from PIL import Image

W, H = 400, 500


def load(spec):
    path, _, box = spec.partition("@")
    im = Image.open(path).convert("RGB")
    if box:
        x0, y0, x1, y1 = (float(v) for v in box.split(","))
        w, h = im.size
        im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    k = min(W / im.width, H / im.height)          # fit the cell, enlarging small crops too
    return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)


def main():
    out, pairs = sys.argv[1], sys.argv[2:]
    sheet = Image.new("RGB", (W * len(pairs), H * 2), (10, 12, 30))
    for i, pair in enumerate(pairs):
        ref, _, ren = pair.rpartition(":") if pair.count(":") == 1 else pair.partition(":")
        for row, spec in enumerate((ref, ren)):
            im = load(spec)
            sheet.paste(im, (W * i + (W - im.width) // 2, H * row + (H - im.height) // 2))
    sheet.save(out)
    print("sheet", out)


if __name__ == "__main__":
    main()
