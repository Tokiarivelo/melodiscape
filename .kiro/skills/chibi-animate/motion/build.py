"""A figure's GLB in, the same figure with its skeleton, clips and effects out.

python -m motion.build WHO IN.glb OUT.glb [--clips idle,entrance]      (from .kiro/skills/chibi-animate/; WHO: a module of motion/cast)
"""
import argparse
import importlib

from . import glb, skeleton


def build(who, src, out, only=()):
    m = importlib.import_module(".cast." + who, __package__)
    rig = skeleton.build(m.SKELETON)
    model = skeleton.skin(glb.read(src), rig, m.PARTS)
    clips, effects = {}, {}
    for c in m.clips():
        if only and c.name not in only:
            continue
        t, fx = c.bake(rig, getattr(m, "SPRINGS", ()))
        clips[c.name] = dict(tracks=t, extras=c.extras())
        effects.update(fx)
    glb.write(out, model, rig, clips, effects)
    return rig, model, clips


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who")
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--clips", default="")
    a = ap.parse_args()
    _, model, clips = build(a.who, a.src, a.out, [c for c in a.clips.split(",") if c])
    import os
    print("%s: %d parts, %d points, clips %s, %.1f MB" % (a.who, len(model.parts), sum(len(p.v) for p in model.parts), ", ".join(clips), os.path.getsize(a.out) / 1e6))
