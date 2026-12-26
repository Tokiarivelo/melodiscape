"""A walk looked at as an animator does: the figure from the side and from the front, frame after frame, the ground ruled every tenth so that a foot that slides is seen at once.

python -m motion.stride WHO IN.glb OUT.png --clip entrance_4 --from 0.95 --to 2.75 [--frames 12] [--size 220]      (from .kiro/skills/chibi-animate/; 20 s, then 8 s: the skin is kept in --keep)
It prints, for each time a foot is down, how far the point it stands on moves: more than 0.006 is seen."""
import argparse
import importlib
import os
import pickle

import numpy as np

from . import glb, hands, skeleton
from .clip import FPS
from .play import picture


def model_of(who, src, keep):
    m = importlib.import_module(".cast." + who, __package__)
    rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
    name = os.path.join(keep, "stride-%s.pickle" % who)
    if os.path.exists(name) and os.path.getmtime(name) > os.path.getmtime(src):
        return m, rig, pickle.load(open(name, "rb"))                                    # written by this file, in a folder of ours
    model = skeleton.skin(hands.ready(glb.read(src), m), rig, m.PARTS)
    parts = [p for p in model.parts if not p.name.startswith("plinth")]
    pickle.dump(parts, open(name, "wb"))
    return m, rig, parts


def drifts(clip, rig, X, Q):
    """[(foot, from, to, how far the point under it goes)] for each time a foot is down in a gait."""
    from .gait import sole
    t, out = np.arange(len(X)) / FPS, []
    for g in clip.gaits:
        falls, beat, step, way = g.falls()
        for f in "rl":
            down = g.foot(f, t, falls, beat, rig)[3] & (t >= g.t0) & (t <= g.t1)
            h, heel, ball, toe = sole(rig, f)
            j = skeleton.LEG[f] + 2
            from .turns import spin
            at = {n: X[:, j] + spin(Q[:, j], np.array([0, -h, z])) for n, z in (("heel", heel), ("ball", ball), ("toe", toe))}
            edges = np.flatnonzero(np.diff(np.r_[0, down.astype(int), 0]))
            for a, b in zip(edges[::2], edges[1::2]):
                low = np.maximum(np.min([at[n][a:b, 1] for n in at], 0), at["ball"][a, 1] - 0.012)
                run = sum(min(np.linalg.norm((at[n][i + 1] - at[n][i])[[0, 2]]) for n in at) for i in range(a, b - 1))
                out.append((f, t[a], t[b - 1], float(run), float(np.ptp(low))))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for n in ("who", "src", "out"):
        ap.add_argument(n)
    ap.add_argument("--clip", default="entrance_4")
    ap.add_argument("--from", dest="a", type=float, default=0.95)
    ap.add_argument("--to", dest="b", type=float, default=2.75)
    ap.add_argument("--frames", type=int, default=12)
    ap.add_argument("--size", type=int, default=220)
    ap.add_argument("--az", default="90,0")
    ap.add_argument("--keep", default="/tmp")
    q = ap.parse_args()
    from PIL import Image
    m, rig, parts = model_of(q.who, q.src, q.keep)
    c = next(c for c in m.clips() if c.name == q.clip)
    ch, X, Q = c.poses(rig, getattr(m, "SPRINGS", ()))
    for f, a, b, run, rise in drifts(c, rig, X, Q):
        print("%s %.2f-%.2f  moves %.4f  sole rises %.4f" % (f, a, b, run, rise))
    floor = rig.rest[skeleton.MOVER, 1]
    views = [float(v) for v in q.az.split(",")]
    sheet = Image.new("RGB", (q.size * q.frames, q.size * len(views)))
    for i, t in enumerate(np.linspace(q.a, q.b, q.frames)):
        k = int(round(t * FPS))
        s = 1 + ch["squash"][k, 0]
        w = 1 / np.sqrt(s)
        things = []
        for p in parts:
            v = skeleton.deform(p, rig, X[k], Q[k])
            o = X[k, skeleton.MOVER]
            things.append((p.name, o + (v - o) * [w, s, w], p.f, p.c, False))
        x, z = ch["slide"][k]
        solid = list(things)
        for n in range(-34, 12):                                                        # the rule on the ground
            for dx, dz, lx, lz in ((n * 0.1, 0.0, 0.003, 0.12), (0.0, n * 0.1, 0.12, 0.003)):
                if (lz > lx) != (abs(ch["turn"][k, 0]) > 45):
                    continue                                                            # ruled across the way it goes
                g = np.array([[dx - lx, floor, dz - lz], [dx + lx, floor, dz - lz], [dx + lx, floor, dz + lz], [dx - lx, floor, dz + lz]]) + ([0, 0, z] if lz > lx else [x, 0, 0])
                things.append(("rule", g, np.array([[0, 2, 1], [0, 3, 2]]), np.tile([1.0, 0.8, 0.3, 1], (4, 1)), False))
        for r, az in enumerate(views):
            sheet.paste(Image.fromarray(picture(things if az else solid, az + ch["turn"][k, 0] * (abs(ch["turn"][k, 0]) > 45), 5, q.size, 1.12, (x, 0.54, z), 420 * q.size)), (i * q.size, r * q.size))
    sheet.save(q.out)
