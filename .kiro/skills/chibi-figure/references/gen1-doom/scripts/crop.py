import sys
from PIL import Image
d = sys.argv[1]
def rel(im, box):
    w, h = im.size
    return im.crop((int(box[0]*w), int(box[1]*h), int(box[2]*w), int(box[3]*h)))
a = Image.open('blockref.png').crop((0, 0, 600, 510)).resize((500, 425))
f = rel(Image.open(f'{d}/front.png'), (0.45, 0.62, 0.78, 0.86)).resize((500, 425))
b = rel(Image.open(f'{d}/bl.png'), (0.2, 0.55, 0.8, 0.9)).resize((500, 425))
g = rel(Image.open(f'{d}/fl.png'), (0.35, 0.6, 0.85, 0.9)).resize((500, 425))
c = Image.new('RGB', (2000, 425))
for i, im in enumerate((a, f, g, b)):
    c.paste(im, (500 * i, 0))
c.save(f'{d}/cmp.png')
