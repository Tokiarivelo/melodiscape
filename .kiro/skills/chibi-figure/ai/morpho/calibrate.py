"""Closes the loop: what the boards measured on every angle goes back into the model's tables.

~/.venvs/bpy/bin/python -m morpho.calibrate BOARD.json CAST.json [--gain 0.8]     (from ai/)
CAST.json (next to the cast module, read by it) holds "hair": rows (direction, thickness), "line": rows (z, dy) of the profile's front line,
"width": rows (z, dw) of the face's half width. Each run adds the last board's gaps to them, smoothed; two or three rounds settle it.
"""
import argparse
import json
from pathlib import Path

import numpy as np


WIDTH_TOP = -98               # above it the lobes are in the row
LINE_TOP = 66                 # above it the fringe's curls hang before the forehead: the edge read there is hair


def gather(rays, old, gain=0.8, step=9.0, cap=14.0):
    """Rays of all views on one set of directions; a new gap adds to what that direction already had."""
    new = np.array([r for v in rays for r in v], float)
    old = np.array(old, float).reshape(-1, 4)
    new[:, 3] = np.clip(new[:, 3], -cap, cap)
    dirs = [d for d in old[:, :3]]
    for d in new[:, :3]:
        if not any(d @ q > np.cos(np.radians(step)) for q in dirs):
            dirs.append(d)
    out = []
    for i, d in enumerate(dirs):
        w = np.exp((new[:, :3] @ d - 1) / (1 - np.cos(np.radians(12))))
        g = (w @ new[:, 3]) / (w.sum() + 0.2)
        out.append([*d, (old[i, 3] if i < len(old) else 0) + gain * g])
    for r in out:
        if r[2] < -0.35 and abs(r[0]) > 0.45:                       # beside the lobes no lock may be asked to stand out: it would hang alone under the ear
            r[3] = min(r[3], 0.0)
    return np.round(out, 3).tolist()


def rows(new, old, gain=0.8, cap=5.0, sigma=1.2, fade=24):
    """Smoothed, and brought back to nothing beyond both ends: a correction that stops short is a crease across the cheek."""
    from scipy.ndimage import gaussian_filter1d
    a = np.array(sorted(new), float)
    g = gaussian_filter1d(np.clip(a[:, 1], -cap, cap), sigma, mode="nearest") * gain
    if old:
        o = np.array(sorted(old), float)
        g = g + np.interp(a[:, 0], o[:, 0], o[:, 1])
    out = [[float(z), round(float(v), 2)] for z, v in zip(a[:, 0], g)]
    return ([[a[0, 0] - fade, 0.0]] if fade else []) + out + ([[a[-1, 0] + fade, 0.0]] if fade else [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("cast")
    ap.add_argument("--gain", type=float, default=0.8)
    ap.add_argument("--only", default="hair,line,width")
    a = ap.parse_args()
    p = Path(a.cast)
    c = json.loads(p.read_text()) if p.exists() else {}
    views = {v["view"]: v for v in json.loads(Path(a.board).read_text())}
    only = a.only.split(",")
    if "hair" in only:
        c["hair"] = gather([v["rays"] for v in views.values() if v.get("rays")], c.get("hair", []), a.gain)
    if "line" in only and "side" in views:
        c["line"] = rows([q for q in views["side"]["rows"] if q[0] < LINE_TOP], c.get("line"), a.gain)
    if "width" in only and "face" in views:
        c["width"] = rows([q for q in views["face"]["rows"] if q[0] < WIDTH_TOP], c.get("width"), a.gain, sigma=3)
    p.write_text(json.dumps(c) + "\n")
    print({k: (len(v), round(float(np.abs([q[-1] for q in v]).max()), 1)) for k, v in c.items() if isinstance(v, list) and v})


if __name__ == "__main__":
    main()
