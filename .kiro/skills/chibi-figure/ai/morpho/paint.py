"""Colour as a material: the photo gives the skin its drawing (brows, lips, freckles) once its light is removed."""
import numpy as np
from .kit import bump, evaluate, noise, smooth01
from . import head


def to_linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(r, g, b):
    return np.array([r, g, b], float) / 255


# where the mouth (row, half width), a nostril, the face's half width and the photo's edge lie on this head
MOUTH, NOSTRIL, FACE_HALF, FRONT_TO = (-103, 42), (12.5, -42, -62), 112.0, 108.0


class FacePhoto:
    """The front panel in the head frame: (X, Z) -> colour, de-lit, eyes and hair painted out."""

    def __init__(self, path, cx, cy, roll, scale=1.0, shift=None, warp=None, keep=None, rows=None, drop=None):
        """warp: (X, Z) of the head frame -> the panel's own proportions; keep: (X, Z) -> where dark pixels stay (a beard);
        drop: (X, Z) -> where the panel shows something else (the far ear on a turned face); rows: [(z, dz)] where the panel draws a row lower or higher than the head has it."""
        from PIL import Image
        from scipy import ndimage as nd
        self.im = np.asarray(Image.open(path).convert("RGB"), float) / 255
        self.cx, self.cy, self.scale = cx, cy, scale
        self.c, self.s = np.cos(np.radians(roll)), np.sin(np.radians(roll))
        self.shift = shift or (lambda z: 0 * z)
        self.warp, self.rows = warp, rows
        self.k = 2                                   # texture samples per unit
        xs = np.arange(-150, 150, 1 / self.k)
        zs = np.arange(-160, 160, 1 / self.k)
        X, Z = np.meshgrid(xs, zs)
        T = self.sample(X, Z)
        r, g, b = T[..., 0], T[..., 1], T[..., 2]
        lum = T @ [0.3, 0.59, 0.11]
        skin = (r > 0.42) & (r - b > 0.13) & (r > g)
        o = head.lid_distance(np.abs(X).ravel(), Z.ravel()).reshape(X.shape)
        brow = (np.abs(np.abs(X) - 62) < 48) & (np.abs(Z - 32) < 16)
        half = FACE_HALF * np.sqrt(np.clip(1 - ((np.minimum(Z, -45) + 45) / 100) ** 2, 0, 1)) - 14 * smooth01((Z - 35) / 25)
        face = (np.abs(X) < half - 4) & (Z < 98)
        ok = (skin | brow | (np.abs(Z - MOUTH[0]) < 20) & (np.abs(X) < MOUTH[1] + 3)) & face & (o > 3.2)
        if keep:
            ok |= keep(X, Z) & face & (r > b)
        if drop:
            ok &= ~drop(X, Z)
        nostril = (np.abs(X) < NOSTRIL[0] + 21) & (np.abs(Z - NOSTRIL[2]) < 5) & (lum < 0.42)
        ok &= ~nd.binary_dilation(nostril, iterations=2)
        ok = nd.binary_erosion(ok, iterations=1) | brow & (o > 3.2)
        w = ok.astype(float)
        fill, sig = np.where(ok[..., None], T, 0), [2, 5, 12, 30, 80]
        out = T.copy()
        need = ~ok
        for sg in sig:                               # holes take the colour around them, near first
            a = nd.gaussian_filter(w, sg)
            f = np.stack([nd.gaussian_filter(fill[..., i], sg) for i in range(3)], -1) / np.maximum(a, 1e-6)[..., None]
            use = need & (a > 0.06)
            out[use] = f[use]
            need &= ~use
        lin = to_linear(np.clip(out, 0, 1))
        core = ok & (np.abs(X) < 95) & (Z > -130) & (Z < 90) & ~brow
        self.base = np.median(lin[core], 0) * [0.92, 0.94, 0.94]
        lum = lin @ [0.2126, 0.7152, 0.0722]
        lips = (np.abs(Z - MOUTH[0]) < 20) & (np.abs(X) < MOUTH[1])
        flat = (~(brow | lips) & (o > 6)).astype(float)
        a = nd.gaussian_filter(flat, 22) + 1e-4
        low = nd.gaussian_filter(lum * flat, 22) / a
        gain = (np.median(lum[core]) / np.maximum(low, 1e-3)) ** (0.8 + 0.2 * smooth01((np.abs(X) / np.maximum(half, 20) - 0.55) / 0.35))   # the drawing's light goes, its pigment stays
        lin = lin * np.clip(gain, 0.5, 2.0)[..., None]
        # what light is left there (a pale streak by the nose, the jaw's shade) goes halfway back to the skin's own colour
        soft = nd.gaussian_filter((~(brow | lips) & (o > 5)).astype(float), 3)
        rel = (lin @ [0.2126, 0.7152, 0.0722]) / np.median((lin @ [0.2126, 0.7152, 0.0722])[core])
        even = self.base * np.clip(rel, 0.4, 1.8)[..., None] ** 0.45
        lin = lin + (0.42 * soft)[..., None] * (even - lin)
        self.tex, self.xs, self.zs = lin, xs, zs

    def sample(self, X, Z):
        from scipy.ndimage import map_coordinates
        if self.warp:
            X, Z = self.warp(X, Z)
        X = X + self.shift(Z)
        if self.rows:
            a = np.array(self.rows, float)
            Z = Z + np.interp(Z, a[:, 0], a[:, 1])
        u = self.cx + (self.c * X + self.s * Z) / self.scale
        v = self.cy + (self.s * X - self.c * Z) / self.scale
        return np.stack([map_coordinates(self.im[..., i], [v, u], order=1, mode="nearest") for i in range(3)], -1)

    def at(self, X, Z):
        from scipy.ndimage import map_coordinates
        c = [(Z - self.zs[0]) * self.k, (X - self.xs[0]) * self.k]
        return np.stack([map_coordinates(self.tex[..., i], c, order=1, mode="nearest") for i in range(3)], -1)


def head_skin(P, N, photo):
    """Linear colour of the head's skin."""
    base = photo.base
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    c = np.repeat(base[None], len(P), 0)
    c = c * (1 + 0.035 * noise(P, 60, 3) + 0.025 * noise(P, 9, 4))[:, None]
    red = 0.7 * bump(np.linalg.norm((P[:, [0, 2]] * [0, 1]) + np.c_[x - 68, 0 * z + 62], axis=1), 38)
    ear = smooth01((x - 124) / 25) * (y > 105 + head.EAR_Y)
    c = c * (1 + np.outer(red * 0.25 + ear * 0.35, [0.30, -0.18, -0.22]))
    facing = smooth01((-N[:, 1] - 0.22) / 0.35)
    facing = np.maximum(facing, smooth01((1.25 - np.hypot(P[:, 0] / (MOUTH[1] + 4), (z - MOUTH[0] + 1) / 17)) / 0.3) * (y < 40))       # the lips' steep walls keep the drawing's red
    front = facing * smooth01((FRONT_TO - 34 * smooth01((z - 40) / 45) - x) / 26) * smooth01((106 - z) / 26) * smooth01((70 - y) / 25)
    front *= smooth01((z + 158 + 0.2 * (FACE_HALF - 112)) / 16)
    c += front[:, None] * (photo.at(P[:, 0], z) - c)
    o = head.lid_distance(x, z)
    e = np.array([head.EYE["x"], head.EYE["y"], head.EYE["z"]])
    r = np.linalg.norm(np.c_[x, y, z] - e, axis=1)
    lid = (np.abs(x - 61) < 40) & (np.abs(z) < 30) & (y < 40)
    rim = lid * smooth01((2.9 - o) / 1.8)
    up = smooth01((z - np.interp(x, head.LID[:, 0], head.LID[:, 1:].mean(1)) + 1) / 4)
    liner = lid * up * smooth01((4.2 + 1.6 * smooth01((x - 50) / 25) - o) / 2.0) * smooth01((x - 33) / 10)       # the lashes' roots, thicker outwards
    rim = np.maximum(rim, liner)
    dark, pink = to_linear(srgb(38, 22, 18)), to_linear(srgb(176, 98, 78))
    c += (rim * up)[:, None] * (dark - c) + (rim * (1 - up) * 0.6)[:, None] * (pink - c)
    nos = bump(np.linalg.norm((np.c_[x, y, z] - NOSTRIL) / [6.8, 9, 5], axis=1), 0.9) * (N[:, 2] < 0.2)
    c += (nos * 0.9)[:, None] * (to_linear(srgb(60, 26, 18)) - c)
    # what lies in a hollow gets the light that skin has already reddened (the ear's bowl, the nostrils, under the lip)
    ao = np.minimum(np.clip(evaluate(head.skin, P + N * 5) / 5, 0, 1), np.clip(evaluate(head.skin, P + N * 11) / 11, 0, 1) + 0.12)
    c *= 1 - np.outer(smooth01((0.95 - ao) / 0.75) * (0.55 + 0.75 * (y > 105 + head.EAR_Y)) * smooth01((o - 1) / 7), [0.52, 0.72, 0.79])
    return np.clip(c * [1.03, 0.955, 0.885], 0, 1)


def eye(P, side):
    e = np.array([side * head.EYE["x"], head.EYE["y"], head.EYE["z"]])
    a = head.iris_axis(side)
    q = P - e
    t = q @ a
    perp = q - np.outer(t, a)
    rho = np.linalg.norm(perp, axis=1)
    phi = np.arctan2(perp[:, 2], perp[:, 0])
    R = head.EYE["iris_r"]
    white = to_linear(srgb(236, 228, 222))
    c = np.repeat(white[None], len(P), 0)
    corner = smooth01((rho - 20) / 14)
    c += (corner * 0.55)[:, None] * (to_linear(srgb(214, 160, 146)) - c)
    c *= (1 - head.EYE.get("shade", 0) * smooth01((perp[:, 2] - 1) / 11))[:, None]               # the upper lid's shadow on the white
    streak = 0.5 + 0.5 * np.sin(phi * 41 + 3 * np.sin(phi * 7)) * np.sin(phi * 23 + 1)
    iris = to_linear(srgb(52, 26, 16)) + np.outer(streak * 0.5 + 0.9 * smooth01((-perp[:, 2] + 2) / 12), to_linear(srgb(66, 34, 18)) * 0.55)
    iris *= (1 - 0.62 * smooth01((perp[:, 2] + 3) / 9))[:, None]              # under the upper lid the iris is nearly black
    m = smooth01((R + 0.8 - rho) / 1.6)
    c += m[:, None] * (iris - c)
    ring = bump(rho - R + 0.8, 2.0) * 0.9
    c += ring[:, None] * (to_linear(srgb(16, 9, 8)) - c)
    pup = smooth01((head.EYE.get("pupil", 7.8) - rho) / 1.2)
    c += pup[:, None] * (to_linear(srgb(5, 4, 4)) - c)
    for x, z, r, k in head.EYE.get("glints", ()):                               # painted catch lights, on the same side in both eyes
        c += (k * smooth01((r + 0.8 - np.hypot(perp[:, 0] - x, perp[:, 2] - z)) / 1.6))[:, None] * (1.0 - c)
    pink = smooth01((40 - np.abs(P[:, 0])) / 6)
    c += (pink * 0.8)[:, None] * (to_linear(srgb(196, 118, 104)) - c)
    c[t < 0] = white
    return c
