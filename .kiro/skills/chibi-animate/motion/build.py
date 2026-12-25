"""A figure's GLB in, the same figure with its skeleton, clips and effects out.

python -m motion.build WHO IN.glb OUT.glb [--clips idle,entrance]      (from .kiro/skills/chibi-animate/; WHO: a module of motion/cast)
"""
import argparse
import importlib

import numpy as np

from . import face, glb, hands, skeleton
from .clip import FPS


def dress(m):
    """A material that every light suits: no milky sheen, no lacquer that costs a second look on every pixel, cloth and leather that do not shine like glass."""
    p = dict(m.get("pbrMetallicRoughness", {}))
    p["roughnessFactor"] = max(p.get("roughnessFactor", 1.0), ROUGH.get(m.get("name", "").split(".")[0].split("_")[0], 0.0))
    return dict(m, pbrMetallicRoughness=p, extensions={k: v for k, v in m.get("extensions", {}).items() if not k.startswith("KHR_materials")})


ROUGH = dict(leather=0.55, drawn=0.30, steel=0.42, toyhair=0.55, toyskin=0.62, skin=0.62, cape=0.88, feather=0.6, rubber=0.62, cotton=0.9, bronze=0.42)


def outward(p):
    """A part whose faces look inside it is turned out: a renderer that shows both sides hides the mistake, but light and shadows are computed the wrong way round."""
    a, b, c = (p.v[p.f[:, i]] - p.v.mean(0) for i in range(3))
    if (np.cross(a, b) * c).sum() < 0:
        p.f, p.n = p.f[:, ::-1], -p.n
    return p


def build(who, src, out, only=()):
    m = importlib.import_module(".cast." + who, __package__)
    own = getattr(m, "HANDS", {})
    rig = skeleton.build(m.SKELETON, own)
    model = skeleton.skin(hands.renew(glb.read(src), own), rig, m.PARTS)
    model.materials, model.extensions = [dress(x) for x in model.materials], []
    model.parts = [outward(p) for p in model.parts]
    faces = face.parts(model, getattr(m, "FACE", {}))
    clips, effects = {}, {}
    for c in m.clips():
        if only and c.name not in only:
            continue
        t, fx = c.bake(rig, getattr(m, "SPRINGS", ()))
        lids, voice, brows = face.acting(c, np.arange(len(next(iter(t.values())))) / FPS)
        t.update({(p.name, "weights"): face.brow_weights(brows) if p.name[:9] == "face_brow" else face.weights(voice if p.name == "face_mouth" else lids) for p in faces})
        clips[c.name] = dict(tracks=t, extras=c.extras())
        effects.update(fx)
    glb.write(out, model, rig, clips, effects, faces=faces)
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
