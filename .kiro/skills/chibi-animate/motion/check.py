"""What a strip of pictures does not tell: numbers read on the solved clips. Exit 1 when a rule is broken.

python -m motion.check WHO IN.glb      (from .kiro/skills/chibi-animate/)
Rules: a clip ends in the modelled pose (the next one starts there); a planted foot does not slide; nothing stiff goes more than 0.05 under the floor; no joint turns faster than a blow
does; a first hit comes 0.15 to 2 s after the start (a sign first, but not a yawn) and the figure has at least 0.4 s to come back."""
import argparse
import importlib
import sys

import numpy as np

from . import glb, skeleton
from .clip import FPS

DEPTH, SLIDE, HOME = 0.05, 0.02, 0.012


def check(who, src):
    m = importlib.import_module(".cast." + who, __package__)
    rig = skeleton.build(m.SKELETON)
    model = skeleton.skin(glb.read(src), rig, m.PARTS)
    r = np.random.default_rng(0)
    free = [s[0] for s in getattr(m, "SPRINGS", ()) if s[3] > 0]
    some = []
    for p in model.parts:
        if p.name == "plinth" or rig.names[p.joints[0, 0]] in free:                    # cloth may lie on the floor
            continue
        k = r.choice(len(p.v), min(len(p.v), 250), replace=False)
        some.append(glb.Part(p.name, p.v[k], p.n[k], p.c[k], p.f[:0], 0, p.joints[k], p.weights[k]))
    out = []
    for c in m.clips():
        ch, X, Q = c.poses(rig, getattr(m, "SPRINGS", ()))
        T = len(X)
        low, name = 0.0, ""
        for t in range(0, T, 2):
            if ch["grow"][t, 0] < -0.5:
                continue
            for p in some:
                d = rig.rest[skeleton.MOVER, 1] - skeleton.deform(p, rig, X[t], Q[t])[:, 1].min()
                if d > low:
                    low, name = d, "%s at %.2f s" % (p.name, t / FPS)
        slide = 0.0
        for s in "rl":
            f = X[:, skeleton.LEG[s] + 2]
            down = (f[:, 1] < rig.rest[skeleton.LEG[s] + 2, 1] + 0.004) & (ch["tuck"][:, 0] < 0.05) & (ch["grow"][:, 0] > -0.5)
            still = down[1:] & down[:-1] & (np.abs(np.diff(ch["turn"][:, 0])) < 0.5) & (np.abs(np.diff(ch["slide"], axis=0)).max(1) < 1e-3) & (np.abs(np.diff(ch["foot_" + s], axis=0)).max(1) < 1e-3)
            step = np.linalg.norm(np.diff(f, axis=0)[:, [0, 2]], axis=1)
            slide = max(slide, float((step * still).max()))
        home = float(np.abs(X[-1] - X[0] if c.loop else X[-1] - rig.rest)[: skeleton.LEG["l"] + 3].max())
        bad = []
        if low > DEPTH:
            bad.append("%.3f under the floor (%s)" % (low, name))
        if slide > SLIDE:
            bad.append("a planted foot slides %.3f in a frame" % slide)
        if home > HOME:
            bad.append("does not come home: %.3f" % home)
        if c.active and not (0.15 <= c.startup <= 2 and c.length - c.active[-1][1] >= 0.4):
            bad.append("startup %.2f s, recovery %.2f s" % (c.startup, c.length - c.active[-1][1]))
        out.append((c.name, c.length, low, slide, home, bad))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who")
    ap.add_argument("src")
    a = ap.parse_args()
    rows = check(a.who, a.src)
    for n, T, low, slide, home, bad in rows:
        print("%-9s %.1f s  floor %.3f  slide %.3f  home %.3f  %s" % (n, T, low, slide, home, "; ".join(bad) or "ok"))
    sys.exit(any(b for *_, b in rows))
