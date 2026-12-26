"""The noise the clouds are carved from: a 128^3 tile that closes on itself, four channels of one byte.
R puffs (gradient noise eaten by rounded cells), G B A rounded cells finer and finer. `python noise.py OUT.raw`."""
import sys

import numpy as np

N = 128


def cells(freq: int, seed: int) -> np.ndarray:
    """1 at the heart of a cell, 0 between them (inverted Worley), tiled `freq` times."""
    rng = np.random.default_rng(seed)
    at = rng.random((freq, freq, freq, 3)).astype(np.float32)
    axis = (np.arange(N, dtype=np.float32) + 0.5) / N * freq
    base = np.floor(axis).astype(int)
    best = np.full((N, N, N), 9.0, np.float32)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                a, b, c = base + i, base + j, base + k
                p = at[np.ix_(a % freq, b % freq, c % freq)]
                dx = (a[:, None, None] + p[..., 0]) - axis[:, None, None]
                dy = (b[None, :, None] + p[..., 1]) - axis[None, :, None]
                dz = (c[None, None, :] + p[..., 2]) - axis[None, None, :]
                np.minimum(best, dx * dx + dy * dy + dz * dz, out=best)
    return np.clip(1 - np.sqrt(best), 0, 1)


def gradient(freq: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    g = rng.normal(size=(freq, freq, freq, 3)).astype(np.float32)
    g /= np.linalg.norm(g, axis=-1, keepdims=True)
    axis = (np.arange(N, dtype=np.float32) + 0.5) / N * freq
    i = np.floor(axis).astype(int)
    f = axis - i
    s = f * f * f * (f * (f * 6 - 15) + 10)
    out = np.zeros((N, N, N), np.float32)
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                v = g[np.ix_((i + a) % freq, (i + b) % freq, (i + c) % freq)]
                dot = v[..., 0] * (f - a)[:, None, None] + v[..., 1] * (f - b)[None, :, None] + v[..., 2] * (f - c)[None, None, :]
                w = (s if a else 1 - s)[:, None, None] * (s if b else 1 - s)[None, :, None] * (s if c else 1 - s)[None, None, :]
                out += dot * w
    return out


def main(out: str) -> None:
    smooth = sum(gradient(4 * 2**o, 10 + o) * 0.5**o for o in range(5))
    smooth = np.clip(smooth * 0.75 + 0.5, 0, 1)
    w = [cells(f, 40 + f) for f in (4, 8, 16, 32)]
    puffs = 0.625 * w[0] + 0.25 * w[1] + 0.125 * w[2]
    base = np.clip((smooth - (puffs - 1)) / (1 - (puffs - 1)), 0, 1)  # gradient noise dilated by the cells: cauliflower
    lay = np.stack([base, 0.625 * w[0] + 0.25 * w[1] + 0.125 * w[2], 0.625 * w[1] + 0.25 * w[2] + 0.125 * w[3], w[3]], -1)
    lo, hi = lay.min((0, 1, 2)), lay.max((0, 1, 2))
    ((lay - lo) / (hi - lo) * 255).astype(np.uint8).tofile(out)


if __name__ == "__main__":
    main(sys.argv[1])
