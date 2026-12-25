"""The head's turn, nod, lean and place on the figure, fitted instead of guessed (after panels.py, before the last rounds).

    python -m morpho.posefit FIG.blend FIGURE.png --who gen5 --panels DIR

The figure is modelled in the sheet's own pixels, so the camera is known; what is left is the pose of the head. The posed points are
brought back to the head's frame, then turned until skin and outline cover the drawing's. The pupils weigh in: an outline alone lets
the face slide on the head. Prints the values to write in the cast module (AT, ROLL, YAW, PITCH, and the scale it would like)."""
import argparse
import importlib
import json
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

from .boards import DARK, GROUND, SKIN, cloud, drawn, fit, iou, label, look, splat, srgb


def unpose(who, p, rounds=30):
    """who.pose upside down: a fixed point, the turn is a small one."""
    q = p - who.pose(np.zeros((1, 3)))
    for _ in range(rounds):
        q = q + 0.8 * (p - who.pose(q))
    return q


def set_pose(who, x):
    who.YAW, who.PITCH, who.ROLL = map(float, x[:3])
    who.AT = np.array([x[3], who.AT[1], x[4]], float)


def targets(m):
    """Both pupils and the chin's row on the sheet, from what panels.py measured on the figure."""
    (u, v), t, s = m["eyes"]["hero"], np.radians(m["views"]["hero"]["roll"]), m["span"]["hero"]
    d = s["pupils"] / 2 * np.array([np.cos(t), -np.sin(t)])
    return np.array([[u, v] - d, [u, v] + d]), v + s["chin"] * np.cos(t)


def main():
    from PIL import Image
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("figure", help="the whole figure cropped from the sheet at its origin")
    ap.add_argument("--who", required=True)
    ap.add_argument("--panels", required=True, help="the folder written by morpho.panels: pupils and chin of the view \"hero\"")
    a = ap.parse_args()
    who = importlib.import_module(".cast." + a.who, __package__)
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    pts, col, hair = cloud(0.4, only=("head", "curls", "hair_mass", "eye_l", "eye_r").__contains__)
    r = np.random.default_rng(0)                               # curls hold nearly all the surface: as many points of skin as of hair
    few = np.concatenate([r.choice(i, 60000, replace=len(i) < 60000) for i in (np.flatnonzero(hair), np.flatnonzero(~hair))])
    pts, col, hair = pts[few], col[few], hair[few]
    q = unpose(who, pts)
    keep = q[:, 2] > -205 * who.K
    q, lab = q[keep], label(srgb(col[keep]), hair[keep])
    k = 0.3
    want, chin = targets(json.loads((Path(a.panels) / "panels.json").read_text()))
    im = Image.open(a.figure).convert("RGB")
    ref = drawn(im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS))
    ref[0] = GROUND
    ref = ref[:int((chin + 12) * k)]
    eyes = np.array([[-60.0, -22, 0], [60, -22, 0]]) * who.K

    def seen(p):
        x, z, d = look(p, 0, who.EL, 0)
        return np.c_[who.X0 + x, who.Z0 - z], d

    def score(x, parts=False):
        set_pose(who, x)
        uv, d = seen(who.pose(q * x[5]))
        m = splat(uv * k, d, lab, ref.shape)
        e = np.linalg.norm(seen(who.pose(eyes * x[5]))[0] - want, axis=1).mean()
        r = iou(ref == SKIN, m == SKIN), iou(ref > 0, m > 0), iou(ref == DARK, m == DARK), e
        return r if parts else r[0] + r[1] + 0.5 * r[2] - 0.012 * e
    x0 = (who.YAW, who.PITCH, who.ROLL, who.AT[0], who.AT[2], 1.0)
    print("before", np.round(score(x0, True), 3))
    best = max((fit(score, (y,) + x0[1:], (4, 3, 2, 8, 8, 0.02), 4) for y in (x0[0], x0[0] - 10)), key=lambda r: r[1])[0]
    print("after ", np.round(score(best, True), 3))
    print("YAW %.1f  PITCH %.1f  ROLL %.1f  AT.x %.1f  AT.z %.1f  scale %.3f" % tuple(best))


if __name__ == "__main__":
    main()
