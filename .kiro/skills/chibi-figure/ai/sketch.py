"""A first drawing when none exists, or a missing part of one (a hidden hand, arms uncrossed): lit, rounded shapes painted from hand-placed points.
It is only the start: `refine.py` then draws it properly on this machine, and nothing is sent anywhere.

    from sketch import Sketch
    s = Sketch(512, 640)
    s.shape([(x, y), ...], (r, g, b), soft=14)      # a rounded solid from its outline
    s.save("sketch.png", (1024, 1280))
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import splev, splprep
from scipy.ndimage import gaussian_filter


def curve(pts, closed=True, n=300):
    p = np.array(pts, float)
    p = np.vstack([p, p[:1]]) if closed else p
    t, _ = splprep(p.T, s=0, per=closed, k=3 if len(p) > 3 else len(p) - 1)
    return np.array(splev(np.linspace(0, 1, n), t)).T


class Sketch:
    def __init__(self, w, h, paper=(226, 226, 226), k=3, light=(-0.45, -0.6, 0.66)):
        self.w, self.h, self.k, self.light = w, h, k, np.array(light)
        self.im = np.ones((h * k, w * k, 3)) * np.array(paper, float) if not isinstance(paper, Image.Image) else \
            np.asarray(paper.convert("RGB").resize((w * k, h * k), Image.LANCZOS), float).copy()

    def mask(self, pts):
        m = Image.new("L", (self.w * self.k, self.h * self.k))
        ImageDraw.Draw(m).polygon([(float(x) * self.k, float(y) * self.k) for x, y in pts], fill=255)
        return np.asarray(m) / 255.0

    def _box(self, m, pad):
        y, x = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
        return None if not len(y) else (slice(max(y[0] - pad, 0), y[-1] + pad), slice(max(x[0] - pad, 0), x[-1] + pad))

    def put(self, m, colour, soft=14, gloss=0.10, clip=None):
        """Lays a mask as a rounded solid; colour: one, or an image of the canvas' size."""
        m = m if clip is None else m * clip
        b = self._box(m, int(2 * soft * self.k) + 6)
        if b is None:
            return m
        q = m[b]
        h = gaussian_filter(q, soft * self.k / 2)
        gy, gx = np.gradient(h)
        n = np.stack([-gx * soft * self.k, -gy * soft * self.k, np.full_like(h, 0.75)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        d = np.clip((n * self.light).sum(-1), 0, 1)[..., None]
        c = np.asarray(colour, float)
        c = (c[b] if c.ndim == 3 else c) * (0.50 + 0.62 * d) + 255 * gloss * d ** 14
        a = gaussian_filter(q, 1.0)[..., None]
        self.im[b] = self.im[b] * (1 - a) + np.clip(c, 0, 255) * a
        return m

    def shape(self, pts, colour, soft=14, smooth=True, **kw):
        return self.put(self.mask(curve(pts) if smooth else pts), colour, soft, **kw)

    def oval(self, x, y, a, b, colour, soft=10, turn=0.0, **kw):
        q = np.linspace(0, 2 * np.pi, 200)
        u, v, c, s = a * np.cos(q), b * np.sin(q), np.cos(turn), np.sin(turn)
        return self.shape(np.c_[x + u * c - v * s, y + u * s + v * c], colour, soft, False, **kw)

    def line(self, pts, colour, wide, **kw):
        """A cord through points; wide: one width, or one a point (a finger, an arm)."""
        p = np.array(pts, float)
        r = np.broadcast_to(np.asarray(wide, float) / 2, len(p))
        q = curve(p, False) if len(p) > 2 else np.linspace(p[0], p[-1], 60)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        r = np.interp(np.linspace(0, t[-1], len(q)), t, r) * self.k
        m = Image.new("L", (self.w * self.k, self.h * self.k))
        d = ImageDraw.Draw(m)
        for (x, y), e in zip(q * self.k, r):
            d.ellipse([x - e, y - e, x + e, y + e], fill=255)
        return self.put(np.asarray(m) / 255.0, colour, kw.pop("soft", float(np.max(wide)) * 0.8), **kw)

    def shade(self, pts, dark=0.35, soft=8, clip=None, smooth=True):
        m = gaussian_filter(self.mask(curve(pts) if smooth else pts), soft * self.k / 2) * dark
        self.im *= 1 - (m if clip is None else m * clip)[..., None]

    def tint(self, x, y, a, b, colour, much=0.3, soft=7, clip=None):
        q = np.linspace(0, 2 * np.pi, 80)
        m = gaussian_filter(self.mask(np.c_[x + a * np.cos(q), y + b * np.sin(q)]), soft * self.k / 2) * much
        m = (m if clip is None else m * clip)[..., None]
        self.im = self.im * (1 - m) + np.array(colour, float) * m

    def image(self, size=None):
        im = Image.fromarray(np.clip(self.im, 0, 255).astype("uint8"))
        return im.resize(size or (self.w, self.h), Image.LANCZOS)

    def save(self, path, size=None):
        self.image(size).save(path)
