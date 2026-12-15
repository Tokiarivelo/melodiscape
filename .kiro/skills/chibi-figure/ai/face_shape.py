"""Pure helpers for the face and per-part shape steps of correct_mesh.py (numpy only, unit-tested).

- panel_half_widths: half-width of a head-only panel's silhouette per head-height share (the --taper-panel target).
- taper_ratio: per-row lateral scale of the lower face toward a target, shrink or widen, never across the ears.
- robust_front: the face's front line per row from a band of vertices (several, not the single furthest one).
- taubin: low-pass smoothing that does not shrink (lambda / mu passes), weighted per vertex (the --part-smooth step).
- part_weights: soft per-part weights from region masks and strengths.
"""
import numpy as np


def panel_half_widths(alpha, top, chin, shares, cx=None):
    """Half-width of the silhouette run through column cx, at rows top + share * (chin - top), in head heights.

    alpha: 2D bool mask of the panel (figure = True). cx defaults to the median column of the row at 90 % of the
    head height (the face, under the hair). Rows outside the image, or where cx is background, give NaN.
    """
    alpha = np.asarray(alpha, bool)
    hh = float(chin - top)
    if cx is None:
        y90 = int(np.clip(round(top + 0.9 * hh), 0, alpha.shape[0] - 1))
        cols = np.nonzero(alpha[y90])[0]
        cx = int(np.median(cols)) if len(cols) else alpha.shape[1] // 2
    out = np.full(len(shares), np.nan)
    for i, s in enumerate(shares):
        y = int(round(top + s * hh))
        if y < 0 or y >= alpha.shape[0] or not alpha[y, cx]:
            continue
        row = alpha[y]
        left = cx - (np.argmin(row[cx::-1]) if not row[:cx + 1].all() else cx + 1) + 1
        right = cx + (np.argmin(row[cx:]) if not row[cx:].all() else len(row) - cx) - 1
        out[i] = (right - left) / 2.0 / hh
    return out


def taper_ratio(target, model, widen_ok, lo=0.7, hi=1.2, sigma=1.5):
    """Per-row scale target / model, clipped to [lo, 1] where widen_ok is False (rows the ears cross) and [lo, hi]
    elsewhere, then smoothed so neighbouring rows never step (a step is a crease across the cheek)."""
    target, model = np.asarray(target, float), np.asarray(model, float)
    ok = ~np.isnan(target) & ~np.isnan(model) & (model > 0)
    r = np.ones(len(target))
    r[ok] = target[ok] / model[ok]
    top = np.where(np.asarray(widen_ok, bool), hi, 1.0)
    r = np.clip(r, lo, top)
    r[~ok] = 1.0
    return gaussian1d(r, sigma)


def gaussian1d(x, sigma):
    """Gaussian smoothing of a 1D array with edge padding (no scipy needed)."""
    x = np.asarray(x, float)
    if sigma <= 0:
        return x.copy()
    rad = max(1, int(round(3 * sigma)))
    t = np.arange(-rad, rad + 1)
    kern = np.exp(-0.5 * (t / sigma) ** 2)
    kern /= kern.sum()
    return np.convolve(np.pad(x, rad, mode="edge"), kern, mode="valid")


def robust_front(u, z, grid, half_band, top_n=3):
    """Front line per grid row: mean of the top_n largest u among vertices within half_band of the row.

    The single furthest vertex of a thin slice jumps from row to row on a coarse mesh (2-3 vertices a slice): fitted
    row by row, those jumps became horizontal stripes across the face (generation 8). NaN where fewer than 2.
    """
    u, z = np.asarray(u, float), np.asarray(z, float)
    out = np.full(len(grid), np.nan)
    for j, zz in enumerate(grid):
        sel = u[np.abs(z - zz) < half_band]
        if len(sel) >= 2:
            out[j] = np.sort(sel)[-min(top_n, len(sel)):].mean()
    return out


def taubin(co, adj, weight, passes, lam=0.5, mu=-0.53):
    """Taubin smoothing: a shrinking pass (lam) then an inflating one (mu) per iteration, so low frequencies keep
    their volume while ridges one or two edges wide (row stripes, marching-cubes dimples) are removed.

    co (n, 3); adj: row-normalised adjacency (anything with @, e.g. a scipy CSR matrix); weight (n,) in [0, 1].
    """
    co = np.array(co, float)
    w = np.asarray(weight, float)[:, None]
    for _ in range(int(passes)):
        co = co + lam * w * (adj @ co - co)
        co = co + mu * w * (adj @ co - co)
    return co


def part_weights(masks, strengths, n):
    """Per-vertex pass count from named region masks: the strongest region a vertex belongs to wins.

    masks: {part: (n,) float weights in [0, 1]}; strengths: {part: passes}. Returns (passes (n,), max passes).
    Smoothing runs max passes with weight passes / max, so every part gets its own strength in one loop.
    """
    passes = np.zeros(n)
    for part, m in masks.items():
        passes = np.maximum(passes, np.asarray(m, float) * strengths.get(part, 0))
    top = passes.max() if len(passes) else 0
    return passes, top
