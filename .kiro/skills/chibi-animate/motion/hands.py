"""Hands that open and close. The fingers of `morpho` are drawn once, in one place (`stage.finger_joints`): a rig only needs where that hand was put.

Hand(wrist, turn, size, side): wrist in GLB units; turn: the 3 x 3 matrix given to `posed_hand` when the figure was modelled (figure frame: x right, y back, z up); size: GLB units
for one unit of the drawn hand. rest: how closed the figure shows it (1: a fist). only: the fingers that may move (a hand that holds a thing keeps the others).
new=PART: the modelled hand PART is a closed lump: it is replaced by an open hand of its colour, shown closed (`rest=1`), which can then really open."""
import dataclasses
from dataclasses import dataclass, field
import os
import sys

import numpy as np

from . import seams, skeleton
from .glb import Part
from .skeleton import FINGERS

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "..", "chibi-figure", "ai"))


def to_glb(p):
    """Figure frame (x right, y back, z up) to the file's (x, y up, z front)."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)


@dataclass
class Hand:
    wrist: tuple
    turn: np.ndarray
    size: float
    side: int
    rest: float = 0.0
    only: tuple = FINGERS
    new: str = ""
    glove: bool = False                                                                 # leather has no nails
    given: object = None                                                                # chains of a hand modelled otherwise: (5, 4, 3) in GLB units, with `palm` (3,)
    towards: object = None
    chains: np.ndarray = field(init=False)
    palm: np.ndarray = field(init=False)

    def __post_init__(self):
        if self.given is not None:
            self.chains, self.palm = np.array(self.given, float), np.broadcast_to(np.array(self.towards, float), (5, 3))
            return
        from morpho.cast.stage import finger_joints
        R = np.asarray(self.turn, float)
        self.chains = to_glb(finger_joints((0, 0, 0), R, self.size, self.side)) + self.wrist
        inside = np.array([(-1, 0, 0)] * 4 + [(-0.55, 0.85, 0)], float) * [self.side, 1, 1]      # the palm looks to -x of the drawn hand; the thumb closes across it
        self.palm = to_glb(inside @ R.T)


def hanging(elbow, wrist, side, size, out=(1, 0, 0), **more):
    """A hand that prolongs its forearm. out: where the back of a left hand looks (GLB axes); the default hangs beside the thigh, palm inwards."""
    f = lambda p: np.array([p[0], -p[2], p[1]], float)                                  # GLB to the figure's frame
    up = f(elbow) - f(wrist)
    up /= np.linalg.norm(up)
    x = f(out) - up * (f(out) @ up)
    x /= np.linalg.norm(x)
    return Hand(wrist, np.stack([x, np.cross(up, x), up], 1), size, side, **more)


def mesh(h, colour, material, cells=0.9):
    """The open hand as a part of the file."""
    from morpho.cast.stage import hand_colour, posed_hand
    from morpho.kit import mesh as solid, relax
    I = np.eye(3)
    f = lambda P: posed_hand(P, (0, 0, 0), I, 1.0, h.side, pose="open")
    v, t = solid(f, (-62, -62, -128), (62, 62, 26), cells)
    v = relax(v, t, 2)
    c = np.repeat(np.asarray(colour, float)[None], len(v), 0) if h.glove else hand_colour(v, (0, 0, 0), I, 1.0, np.asarray(colour, float), h.side, "open")
    p = to_glb((v * h.size) @ np.asarray(h.turn, float).T) + h.wrist
    n = np.zeros_like(p)
    a = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    for k in range(3):
        np.add.at(n, t[:, k], a)
    return Part(h.new, p, n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12), np.c_[np.clip(c, 0, 1), np.ones(len(p))], np.asarray(t, np.int64), material)


def renew(model, hands):
    """Closed lumps replaced by hands with fingers."""
    for h in (hands or {}).values():
        if h.new:
            i = [p.name for p in model.parts].index(h.new)
            old = model.parts[i]
            model.parts[i] = mesh(h, np.median(old.c[:, :3], 0), old.material)
    return model


def ready(model, m):
    """A light file made ready for its cast module `m`: its hands, a garment in one piece cut in two at the waist (`CUT`), so that it is a top and a bottom in the wardrobe, sleeves unpicked from the side (`SEW`)."""
    model = renew(model, getattr(m, "HANDS", {}))
    for name, (low, y, x) in getattr(m, "CUT", {}).items():
        i = [p.name for p in model.parts].index(name)
        model.parts[i:i + 1] = halves(model.parts[i], low, y, x)
    sew(model, m)
    return model


def sew(model, m):
    """The garments of `SEW` cut under the arms: part name -> where its new faces come from."""
    told, rig = {}, skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
    for name, how in getattr(m, "SEW", {}).items():
        i = [p.name for p in model.parts].index(name)
        rule = {p.name: skeleton.rule_of(p.name, m.PARTS) for p in model.parts}
        kind = lambda r: "arm" if r[:5] == "~arms" else "worn" if r in ("on " + name, "~trunk", "~skirt", "=body", "=chest", "=spine") else None
        worn = [(kind(rule[p.name]), p.v) for p in model.parts if p.name != name and kind(rule[p.name])]
        model.parts[i], told[name] = seams.unpick(model.parts[i], rig, others=worn, **how)
    return told


def halves(part, low, y, x):
    """What is under the height y and nearer to the middle than x (the sleeves hang lower than the waist) becomes `low`. Points and normals are kept: put together they look as before."""
    f = np.asarray(part.f).reshape(-1, 3)
    m = part.v[f].mean(1)
    under = (m[:, 1] < y) & (np.abs(m[:, 0]) < x)
    out = []
    for name, keep in ((part.name, ~under), (low, under)):
        used, g = np.unique(f[keep], return_inverse=True)
        out.append(dataclasses.replace(part, name=name, v=part.v[used], n=part.n[used], c=part.c[used], f=g.reshape(-1, 3)))
    return out


def acting(c, t, side, rest):
    """What the hands of a clip do when nobody wrote it: they tighten before a blow, open on a power, close again. (T, 5)"""
    x = np.full(len(t), float(rest))
    to = lambda x, goal, *keys: x + (goal - x) * np.interp(t, [k[0] for k in keys], [k[1] for k in keys])
    if c.kind in ("attack", "power", "ultimate", "entrance", "victory"):
        spans = c.active or [(e["t"], e["t"] + 0.6) for e in c.events[:1]]
        for a, b in spans:
            b = min(b, a + 1.6)
            x = to(x, 1.0, (a - 0.45, 0), (a - 0.20, 1), (a, 1), (b + 0.05, 1 if c.kind == "attack" else 0), (b + 0.45, 0))
            if c.kind != "attack":
                x = to(x, -0.12, (a - 0.06, 0), (a + 0.06, 1), (b, 1), (b + 0.45, 0))
    if c.kind in ("hit", "down"):
        x = to(x, -0.10, (0, 0), (0.08, 1), (0.40, 1), (0.75, 0))
    late = np.array([0, 0.02, 0.04, 0.06, 0.01])                                        # one finger after the other
    ends = np.clip(np.minimum(t, t[-1] - t) / 0.15, 0, 1) if c.kind != "entrance" else np.clip((t[-1] - t) / 0.15, 0, 1)
    x = rest + (x - rest) * ends
    return np.stack([np.interp(t - d, t, x) for d in late], 1)
