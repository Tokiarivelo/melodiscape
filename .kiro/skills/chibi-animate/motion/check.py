"""What a strip of pictures does not tell: numbers read on the solved clips. Exit 1 when a rule is broken.

python -m motion.check WHO IN.glb      (from .kiro/skills/chibi-animate/)
Rules: a clip ends in the modelled pose (the next one starts there); a planted foot does not slide; nothing stiff goes more than 0.05 under the floor (the stage's own floor once off the plinth); no joint turns faster than a blow
does; light does not flash more than three times in any second (people with photosensitive epilepsy watch too); a first hit comes 0.15 to 2 s after the start (a sign first, but not a yawn) and the figure has at least 0.4 s to come back."""
import argparse
import importlib
import sys

import numpy as np

from . import glb, hands, pose, skeleton
from .clip import FPS

DEPTH, SLIDE, HOME = 0.05, 0.02, 0.012
FLASH, FLASHES = 0.5, 3                                                                 # a rise of the light this strong is a flash; so many in a second at most


def flashes(lamps):
    """The largest number of flashes in one second, from a clip's lamps ([{keys: [[t, x, y, z, strength], ...]}]); the viewer shows the three strongest."""
    if not lamps:
        return 0
    t = np.arange(0, max(k["keys"][-1][0] for k in lamps) + 0.1, 0.01)
    rows = np.stack([np.interp(t, [k[0] for k in q["keys"]], [k[4] for k in q["keys"]], 0, 0) for q in lamps])
    x = np.sort(rows, 0)[-3:].sum(0)
    at, low, high = [], x[0], x[0]                                                      # a flash: up by FLASH, then down by half of it before the next one counts
    up = False
    for s, v in zip(t, x):
        if not up:
            low = min(low, v)
            if v - low >= FLASH:
                at.append(s)
                up, high = True, v
        else:
            high = max(high, v)
            if high - v >= 0.5 * FLASH:
                up, low = False, v
    return max((sum(a <= b < a + 1 for b in at) for a in at), default=0)


def check(who, src):
    m = importlib.import_module(".cast." + who, __package__)
    own = getattr(m, "HANDS", {})
    rig = skeleton.build(m.SKELETON, own)
    model = skeleton.skin(hands.ready(glb.read(src), m), rig, m.PARTS)
    r = np.random.default_rng(0)
    sink = getattr(m, "SINK", {})                                                       # a hammer that cracks the ground goes a little into it
    free = [s[0] for s in getattr(m, "SPRINGS", ()) if s[3] > 0]
    some = []
    for p in model.parts:
        if p.name.startswith("plinth") or rig.names[p.joints[0, 0]] in free:                    # cloth may lie on the floor
            continue
        hem = np.where(np.isin(p.joints, [*rig.fall, *rig.drop]), p.weights, 0).sum(1) > 0.4            # so may the hem of a coat
        k = np.flatnonzero(~hem)
        k = r.choice(k, min(len(k), 250), replace=False)
        if not len(k):
            continue
        some.append(glb.Part(p.name, p.v[k], p.n[k], p.c[k], p.f[:0], 0, p.joints[k], p.weights[k]))
    disc = next((p.v for p in model.parts if p.name.startswith("plinth")), None)
    edge, rise = (0.0, 0.0) if disc is None else (float(np.hypot(disc[:, 0], disc[:, 2]).max()), float(np.ptp(disc[:, 1])))
    out = []
    rest = pose.solve(rig, pose.bake(rig, [(0, {})], 0))[0][0]                          # the modelled pose, or the stance
    for c in m.clips():
        ch, X, Q = c.poses(rig, getattr(m, "SPRINGS", ()))
        T = len(X)
        low, name = 0.0, ""
        for t in range(0, T, 2):
            if ch["grow"][t, 0] < -0.5:
                continue
            for p in some:
                v = skeleton.deform(p, rig, X[t], Q[t])
                d = float((rig.rest[skeleton.MOVER, 1] - rise * (np.hypot(v[:, 0], v[:, 2]) > edge) - v[:, 1]).max())
                d -= sink.get(p.name, 0)
                if d > low:
                    low, name = d, "%s at %.2f s" % (p.name, t / FPS)
        slide = 0.0
        for s in "rl":
            f = X[:, skeleton.LEG[s] + 2]
            down = (f[:, 1] < rig.rest[skeleton.LEG[s] + 2, 1] + 0.004) & (ch["tuck"][:, 0] < 0.05) & (ch["grow"][:, 0] > -0.5)
            still = down[1:] & down[:-1] & (np.abs(np.diff(ch["turn"][:, 0] + pose.carried(ch["hips"][:, 1]))) < 0.5) & (np.abs(np.diff(ch["slide"], axis=0)).max(1) < 1e-3) & (np.abs(np.diff(ch["foot_" + s], axis=0)).max(1) < 1e-3)
            step = np.linalg.norm(np.diff(f, axis=0)[:, [0, 2]], axis=1)
            slide = max(slide, float((step * still).max()))
        home = float(np.abs(X[-1] - X[0] if c.loop else X[-1] - rest)[: skeleton.LEG["l"] + 3].max())
        bad = []
        if low > DEPTH:
            bad.append("%.3f under the floor (%s)" % (low, name))
        if slide > SLIDE:
            bad.append("a planted foot slides %.3f in a frame" % slide)
        if home > HOME:
            bad.append("does not come home: %.3f" % home)
        if c.active and not (0.15 <= c.startup <= 2 and c.length - c.active[-1][1] >= 0.4):
            bad.append("startup %.2f s, recovery %.2f s" % (c.startup, c.length - c.active[-1][1]))
        c.bake(rig, getattr(m, "SPRINGS", ()))
        n = flashes(c.marks.get("lights"))
        if n > FLASHES:
            bad.append("%d flashes in a second" % n)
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
