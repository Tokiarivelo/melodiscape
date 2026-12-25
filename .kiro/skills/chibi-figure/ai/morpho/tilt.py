"""Before any 3D: at what angle is every drawing really seen, and is it the angle its name promises?

A "profile" is often turned towards us: a part of the other side of the face shows (far brow, far lashes). A front can be turned, a head can nod or
lean. Two independent measures: the landmarks (morpho.angles), and, without any landmark, a head made by an image-to-3D model from ONE drawing,
turned until its outline and its skin lie on the front drawing: how far it turned is that drawing's angle.

~/.venvs/bpy/bin/python -m morpho.tilt PANELS_DIR [--marks MARKS.json] [--heads DIR]     (from ai/; one of the two at least)
Writes PANELS_DIR/angles.json, which morpho.boards and morpho.lineup ask for. What is TILTED is drawn again at the right angle by morpho.rectify.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from . import boards
from .boards import drawn, fit, iou, label, look, splat

PROMISED = {"face": 0.0, "quarter": 45.0, "side": 90.0, "back": 180.0}
SLACK = 5.0                                            # degrees a drawing may be off before it is drawn again; the back has no landmarks: twice that


def off(name, az):
    """Degrees between what the drawing's name promises (on either side) and what it shows: + = turned towards us."""
    return PROMISED[name] - abs((az + 180) % 360 - 180)


def verdict(name, az):
    d = off(name, az)
    if name == "face":
        return "straight" if abs(d) <= SLACK else "TILTED by %.0f degrees: one cheek is wider than the other" % abs(d)
    if abs(d) <= (2 * SLACK if name == "back" else SLACK):
        return "straight"
    if name == "back":
        return "TILTED by %.0f degrees: one ear shows more than the other" % d
    return "TILTED by %.0f degrees towards %s" % (abs(d), "us: a part of the other side of the face shows" if d > 0 else "the back")


def by_heads(heads, panels, k=0.4):
    """{drawing: (turn, nod, lean, score)}: a head made from a drawing alone looks straight at us when that drawing is seen. Turned until it lies on the FRONT
    drawing (outline and skin, its own size and place free), it has turned by the drawing's own angle. The back: the front's head turned round."""
    from multiprocessing import get_context
    jobs = [(n, str(Path(heads) / n / "raw.obj"), panels, k, boards.H) for n in ("face", "quarter", "side") if (Path(heads) / n / "raw.obj").exists()]
    if jobs and jobs[0][0] == "face" and (Path(panels) / "back.png").exists():
        jobs.append(("back", jobs[0][1], panels, k, boards.H))
    with get_context("fork").Pool(min(3, len(jobs) or 1)) as pool:
        return dict(pool.map(_turned, jobs))


def _turned(job):
    from PIL import Image

    from .prior import load
    name, raw, panels, k, boards.H = job
    v, f, c = load(raw)
    rng = np.random.default_rng(0)
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    i, w = rng.choice(len(f), 90000, p=a / a.sum()), rng.dirichlet((1, 1, 1), 90000)
    p, col = np.einsum("ij,ijk->ik", w, v[f[i]]), np.einsum("ij,ijk->ik", w, c[f[i]])
    lab = label(col * 255)
    meta = json.loads((Path(panels) / "panels.json").read_text())
    s, chin = meta["size"] / boards.H, meta["consensus"]["chin"]
    p = (p - (p.max(0) + p.min(0)) / 2) / np.ptp(p[:, 2]) * boards.H * (1.2 + chin)                  # `prior --cut` leaves a little neck
    p[:, 2] -= 0.1 * boards.H
    im = Image.open(Path(panels) / ("back.png" if name == "back" else "face.png")).convert("RGB")
    r = drawn(im.resize((round(im.width / s * k), round(im.height / s * k)), Image.LANCZOS))
    r = r[:int((1.12 + chin * 0.96) * boards.H * k)]                                                # above the collar
    z0, low = (1.12 + (chin - 1) / 2) * boards.H * k, (np.arange(len(r)) > 0.75 * boards.H * k)[:, None]

    def score(q):
        u, z, d = look(p * q[5], *q[:3])
        m = splat(np.c_[r.shape[1] / 2 + (u + q[3]) * k, z0 - (z + q[4]) * k], d, lab, r.shape)
        t = lambda a, b: iou(a, b) + iou(a & low, b & low)                                           # the face's own rows weigh twice
        return (t(m > 0, r > 0) + t(m == 1, r == 1)) / 4                                             # `fit` climbs
    grid = {"face": (-12, 0, 12), "back": (165, 180, 195)}.get(name, range(-90, 91, 15))
    first = sorted(((score([a0, 0, 0, 0, 0, 1.0]), a0) for a0 in grid), reverse=True)[:2]
    q, best = max((fit(score, [a0, 0, 0, 0, 0, 1.0], [8, 4, 3, 12, 10, 0.05], 5) for _, a0 in first), key=lambda t: t[1])
    if name == "back":                                    # nearly the same from both sides: turned only if that is clearly better than straight
        q0, b0 = fit(score, [180, 0, 0, 0, 0, 1.0], [0, 4, 3, 12, 10, 0.05], 5)
        if best < b0 + 0.012:
            q, best = q0, b0
    turn = q[0] if name == "back" else -q[0]
    return name, (round(float(turn), 1), round(float(q[1]), 1), round(float(q[2]), 1), round(float(best), 3))


def require(panels):
    """For the tools that compare: no comparison before the drawings' angles are known."""
    p = Path(panels) / "angles.json"
    if not p.exists():
        raise SystemExit("the drawings' angles are not checked: run  -m morpho.tilt %s --marks MARKS.json [--heads DIR]" % panels)
    q = json.loads(p.read_text())
    todo = [n for n, d in q.items() if d["verdict"] != "straight" and not d.get("redrawn")]
    if todo:
        print("TILTED and not drawn again yet: %s  (-m morpho.rectify)" % ", ".join("%s seen from %.0f" % (n, q[n]["turn"]) for n in todo))
    return q


def views(panels, marks=""):
    """({drawing: degrees}, {drawing: column of the head's axis from the middle, units}): from the landmarks, or, for a folder morpho.rectify has
    written, the exact angles its pictures were drawn again at."""
    if marks:
        from .angles import solve
        ang, _, _, axis = solve(json.loads(Path(marks).read_text()))
        return {**ang, "back": 180.0}, axis
    q = json.loads((Path(panels) / "angles.json").read_text())
    if any("axis" not in d for d in q.values()):
        raise SystemExit("%s holds the drawings as given: --marks MARKS.json, or the folder written by morpho.rectify" % panels)
    return {n: d["turn"] for n, d in q.items()}, {n: d["axis"] for n, d in q.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("panels")
    ap.add_argument("--marks", default="")
    ap.add_argument("--heads", default="", help="folder with face/raw.obj, quarter/raw.obj, side/raw.obj: image-to-3D heads, each made from that drawing alone")
    ap.add_argument("--who", default="")
    a = ap.parse_args()
    if not (a.marks or a.heads):
        ap.error("--marks or --heads")
    if a.who:
        import importlib
        boards.use(importlib.import_module(".cast." + a.who, __package__))
    m, h = {}, {}
    if a.marks:
        from .angles import solve
        m = solve(json.loads(Path(a.marks).read_text()))[0]
    if a.heads:
        h = by_heads(a.heads, a.panels)
    out = {}
    for n in PROMISED:
        if n not in m and n not in h:
            continue
        az = float(m.get(n, h.get(n, (180.0,))[0]))
        out[n] = dict(turn=round(az, 1), verdict=verdict(n, az))
        if n in m:
            out[n]["landmarks"] = round(float(m[n]), 1)
        if n in h:
            out[n].update(outline=h[n][0], nod=h[n][1], lean=h[n][2], score=h[n][3])
        print("%-8s promised %3.0f   landmarks %s   outline %s   -> %s" % (n, PROMISED[n], "%+6.1f" % m[n] if n in m else "     -",
              "%+6.1f (nod %+.0f, lean %+.0f)" % h[n][:3] if n in h else "-", out[n]["verdict"]))
        if n in m and n in h and abs(m[n] - h[n][0]) > 12:
            print("         the two measures differ by %.0f degrees: look at the landmarks again" % abs(m[n] - h[n][0]))
    (Path(a.panels) / "angles.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
