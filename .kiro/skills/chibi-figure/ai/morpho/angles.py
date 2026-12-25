"""At what angle is each drawing really seen? A "profile" that shows the far eyebrow is not a profile, a "three-quarter" is any angle.

A drawing taken for another angle puts its error into the shape: a profile turned 17 degrees towards us, read as a true one, flattens the nose and
pushes the far cheek out. Here the landmarks of all drawings (pairs left and right of the face, points on its middle line) are explained together by
one symmetric head and one angle a drawing: the depth of every landmark and the angles come out of the same least squares.

~/.venvs/bpy/bin/python -m morpho.angles MARKS.json     (from ai/)      MARKS.json: see references/gen5-jack-chibi/src/marks.json
"""
import argparse
import json
from pathlib import Path

import numpy as np


def solve(marks):
    """marks: {"half": {name: half width x}, "views": {view: {"start": degrees, "points": {name: u}}}}; a name ends in - or + for a pair's
    left or right one; u grows to the picture's right. -> angles (degrees), depth y of each landmark, misfit of each view (units), and the picture's u of the head's axis (x = 0, y = 0)."""
    from scipy.optimize import least_squares
    half, views = marks["half"], marks["views"]
    names, vs = list(half), list(views)
    x0 = np.r_[[np.radians(views[v]["start"]) for v in vs], np.zeros(len(vs)), [marks.get("depth", {}).get(n, -30.0) for n in names], [half[n] for n in names]]
    nv, nn = len(vs), len(names)

    def rest(p, split=False):
        a, o, y, h = p[:nv], p[nv:2 * nv], p[2 * nv:2 * nv + nn], p[2 * nv + nn:]
        out = []
        for i, v in enumerate(vs):
            r = []
            for n, u in views[v]["points"].items():
                s = {"-": -1, "+": 1}.get(n[-1], 0)
                k = names.index(n.rstrip("+-"))
                r.append(np.cos(a[i]) * s * h[k] + np.sin(a[i]) * y[k] + o[i] - u)
            out.append(np.array(r))
        if split:
            return out
        return np.r_[np.concatenate(out), 0.02 * (y - y.mean()), 0.5 * (h - [half[n] for n in names]),
                     [30 * (a[i] - np.radians(views[v]["start"])) if views[v].get("fixed") else 0 for i, v in enumerate(vs)], 0.3 * y.mean() + 9]
    q = least_squares(rest, x0, loss="soft_l1", f_scale=3.0).x
    miss = {v: float(np.sqrt((r ** 2).mean())) for v, r in zip(vs, rest(q, True))}
    return dict(zip(vs, (np.degrees(q[:nv]) + 180) % 360 - 180)), dict(zip(names, q[2 * nv:2 * nv + nn])), miss, dict(zip(vs, q[nv:2 * nv]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("marks")
    a = ap.parse_args()
    ang, y, miss, _ = solve(json.loads(Path(a.marks).read_text()))
    for v in ang:
        print("%-8s seen from %6.1f degrees   misfit %.1f units" % (v, ang[v], miss[v]))
    k = y.get("nose_tip", 0)
    print("depth behind the nose's tip: " + "  ".join("%s %.0f" % (n, v - k) for n, v in sorted(y.items(), key=lambda q: q[1])))


if __name__ == "__main__":
    main()
