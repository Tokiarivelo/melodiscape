"""The skeleton every chibi shares, and what each part of a figure follows.

A joint's rest turn is none: its axes are the figure's own. A cast module gives the places of the joints (measured on its model), the trunk's rows and one rule
per part. Weights come from which limb a point lies on, then spread along the surface: never through the air from a sleeve to the side it hangs by.
"""
import fnmatch
from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp
from scipy.spatial import cKDTree

BASE = [("root", None), ("mover", "root"), ("body", "mover"), ("spine", "body"), ("chest", "spine"), ("head", "chest")]
for _s in ("r", "l"):
    BASE += [("arm_" + _s, "chest"), ("fore_" + _s, "arm_" + _s), ("hand_" + _s, "fore_" + _s)]
for _s in ("r", "l"):
    BASE += [("thigh_" + _s, "body"), ("shin_" + _s, "thigh_" + _s), ("foot_" + _s, "shin_" + _s)]
ROOT, MOVER, BODY, SPINE, CHEST, HEAD = range(6)
ARM = {"r": 6, "l": 9}
LEG = {"r": 12, "l": 15}
SIDE = {"r": -1, "l": 1}


@dataclass
class Rig:
    names: list
    parents: list
    rest: np.ndarray                                                                   # (J, 3) world places
    tips: np.ndarray                                                                   # (J, 3) the end of the bone: the first child, or given
    trunk: np.ndarray                                                                  # rows (y, half width, half depth, middle z)
    limb: dict                                                                         # radius of an arm and of a leg

    def __getitem__(self, name):
        return self.names.index(name)


def build(spec):
    """spec: joints {name: (x, y, z)} for the base (left limbs may be left out: mirrored), extra [(name, parent, place, tip)], tips, trunk, limb."""
    at = {k: np.array(v, float) for k, v in spec["joints"].items()}
    at.setdefault("root", np.zeros(3))
    at.setdefault("mover", np.array([0, spec.get("floor", 0.0), 0]))
    for n, _ in BASE:
        if n not in at and n.endswith("_l"):
            at[n] = at[n[:-1] + "r"] * [-1, 1, 1]
        if n not in at and n.endswith("_r"):
            at[n] = at[n[:-1] + "l"] * [-1, 1, 1]
    names, parents = [n for n, _ in BASE], [-1 if p is None else [m for m, _ in BASE].index(p) for _, p in BASE]
    tips = {k: np.array(v, float) for k, v in spec.get("tips", {}).items()}
    for n, p, place, tip in spec.get("extra", ()):
        names.append(n)
        parents.append(names.index(p))
        at[n], tips[n] = np.array(place, float), np.array(tip, float)
    rest = np.array([at[n] for n in names])
    ends = rest.copy()
    for j in range(len(names)):
        kids = [k for k, p in enumerate(parents) if p == j]
        ends[j] = tips[names[j]] if names[j] in tips else rest[kids[0]] if kids else rest[j]
    return Rig(names, parents, rest, ends, np.array(sorted(spec["trunk"]), float), spec["limb"])


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def on_line(P, a, b):
    """Share along a segment, and the distance to it."""
    d = b - a
    t = np.clip((P - a) @ d / (d @ d + 1e-12), 0, 1)
    return t, np.linalg.norm(P - a - t[:, None] * d, axis=1)


def trunk_share(rig, P, W, k, soft=0.03):
    """Body, spine, chest by height."""
    y = P[:, 1]
    up, top = ramp(y, rig.rest[SPINE, 1] - soft, rig.rest[SPINE, 1] + soft), ramp(y, rig.rest[CHEST, 1] - soft, rig.rest[CHEST, 1] + soft)
    W[k, BODY] += (1 - up)[k]
    W[k, SPINE] += (up * (1 - top))[k]
    W[k, CHEST] += (up * top)[k]


def garment(rig, P, limbs):
    """First weights: each point goes to the trunk or to the limb whose skin it is nearest to, in radii."""
    W = np.zeros((len(P), len(rig.names)))
    y, hw, hd, cz = rig.trunk.T
    q = P[:, 1]
    near = {"trunk": np.sqrt((P[:, 0] / np.interp(q, y, hw)) ** 2 + ((P[:, 2] - np.interp(q, y, cz)) / np.interp(q, y, hd)) ** 2)}
    for s in "rl":
        if "arm_" + s in limbs:
            j = ARM[s]
            a, b = on_line(P, rig.rest[j], rig.rest[j + 1])[1], on_line(P, rig.rest[j + 1], rig.rest[j + 2])[1]
            near["arm_" + s] = np.minimum(a, b) / rig.limb["arm"] + 1e3 * (P[:, 0] * SIDE[s] < 0.25 * abs(rig.rest[j, 0]))
        if "leg_" + s in limbs:
            near["leg_" + s] = np.where((P[:, 0] * SIDE[s] >= 0) & (q < rig.rest[LEG[s], 1]), 0.0, 1e3)
    names = list(near)
    best = np.argmin([near[n] for n in names], 0)
    for i, n in enumerate(names):
        k = best == i
        if n == "trunk":
            trunk_share(rig, P, W, k)
        elif n[:3] == "arm":
            j = ARM[n[-1]]
            a, b = rig.rest[j + 2] - rig.rest[j], rig.rest[j + 1] - rig.rest[j]
            bend = (rig.rest[j + 1] - rig.rest[j]) / np.linalg.norm(b) + (rig.rest[j + 2] - rig.rest[j + 1]) / np.linalg.norm(rig.rest[j + 2] - rig.rest[j + 1])
            t = ramp((P - rig.rest[j + 1]) @ bend / np.linalg.norm(bend), -0.02, 0.02)                      # the elbow: a plane across the bend
            W[k, j], W[k, j + 1] = (1 - t)[k], t[k]
        else:
            legs(rig, P, W, k, n[-1])
    return W


def legs(rig, P, W, k, s):
    j = LEG[s]
    y = P[:, 1]
    hip, knee, ankle = rig.rest[j, 1], rig.rest[j + 1, 1], rig.rest[j + 2, 1]
    a, b, c = ramp(-y, -hip - 0.01, -hip + 0.05), ramp(-y, -knee - 0.025, -knee + 0.025), ramp(-y, -ankle - 0.015, -ankle + 0.015)
    W[k, BODY] += (1 - a)[k]
    W[k, j] += (a * (1 - b))[k]
    W[k, j + 1] += (a * b * (1 - c))[k]
    W[k, j + 2] += (a * b * c)[k]


def spread(W, v, f, reach):
    """Weights blurred along the surface over about `reach`; points that share a place are one point."""
    _, first, back = np.unique(np.round(v / 1e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    back = back.ravel()
    g = back[f]
    e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]])
    e = e[e[:, 0] != e[:, 1]]
    n = len(first)
    A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    A.data[:] = 1
    A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    x = v[first]
    step = np.linalg.norm(x[e[:, 0]] - x[e[:, 1]], axis=1).mean()
    w = W[first]
    for _ in range(int(np.clip((reach / step) ** 2, 1, 160))):
        w = 0.4 * w + 0.6 * (A @ w)
    return w[back]


def four(W):
    """The four strongest joints of each point."""
    j = np.argsort(-W, 1)[:, :4]
    w = np.take_along_axis(W, j, 1)
    w[w < 0.004] = 0
    return np.where(w > 0, j, 0), w / w.sum(1, keepdims=True)


def rule_of(name, rules):
    for pattern, rule in rules:
        if fnmatch.fnmatchcase(name, pattern):
            return rule
    raise ValueError("no rule for part %r" % name)


def skin(model, rig, rules):
    """Fills joints and weights of every part. A rule is one of
    "=JOINT" stiff on it; "~arms" / "~legs" / "~arms legs" cloth over trunk and limbs; "~neck" head above, chest below;
    "~A B C" a chain (a cape, by the joints' order); "on PART" follows the cloth it lies on, point by point; "with PART" stiff, as the cloth under its middle."""
    full, late = {}, []
    J = len(rig.names)
    for p in model.parts:
        r = rule_of(p.name, rules)
        W = np.zeros((len(p.v), J))
        if r[0] == "=":
            W[:, rig[r[1:]]] = 1
        elif r in ("~arms", "~legs", "~arms legs", "~legs arms"):
            W = spread(garment(rig, p.v, [k[:3] + "_" + s for k in r[1:].split() for s in "rl"]), p.v, p.f, 0.018)
        elif r == "~trunk":
            trunk_share(rig, p.v, W, slice(None))
        elif r == "~neck":
            y = rig.rest[HEAD, 1]
            t = ramp(p.v[:, 1], y - 0.045, y + 0.005)
            W[:, HEAD], W[:, CHEST] = t, 1 - t
        elif r[0] == "~":
            ids = [rig[n] for n in r[1:].split()]
            y = np.array([rig.rest[i, 1] for i in ids])                                # hanging: from the top joint down
            s = np.interp(-p.v[:, 1], -y, np.arange(len(ids)))
            for i, j in enumerate(ids):
                W[:, j] = np.clip(1 - np.abs(s - i), 0, 1)
        else:
            late.append((p, r))
            continue
        full[p.name] = (p.v, W)
        p.joints, p.weights = four(W)
    for p, r in late:
        how, on = r.split()
        v, W = full[on]
        i = cKDTree(v).query(p.v if how == "on" else p.v.mean(0)[None])[1]
        p.joints, p.weights = four(np.broadcast_to(W[i], (len(p.v), J)).copy())
    return model


def deform(part, rig, places, turns, scale=None):
    """The part's points under world places (J, 3) and turns (J, 4); what the player computes."""
    from .turns import spin
    out = np.zeros_like(part.v)
    for k in range(4):
        j, w = part.joints[:, k], part.weights[:, k:k + 1]
        x = part.v - rig.rest[j]
        out += w * (spin(turns[j], x) + places[j])
    if scale is not None:
        out = (out - scale[0]) * scale[1] + scale[0]
    return out
