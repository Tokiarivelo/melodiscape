"""The skeleton every chibi shares, and what each part of a figure follows.

A joint's rest turn is none: its axes are the figure's own. A cast module gives the places of the joints (measured on its model), the trunk's rows and one rule
per part. Weights come from which limb a point lies on, then spread along the surface: never through the air from a sleeve to the side it hangs by.
"""
import fnmatch
from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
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
SOFT = 0.022                                                                          # over how much of the surface the trunk gives way to a limb
HALF = [("cap_r", "arm_r"), ("cap_l", "arm_l"), ("hip_r", "thigh_r"), ("hip_l", "thigh_l")]                     # joints that take half the turn of a limb: cloth goes from the trunk to the limb in two steps
FALL = [("fall_r", "thigh_r"), ("fall_l", "thigh_l")]                                                              # what hangs behind a leg: it is pushed back by the leg, and stays down when the knee goes up (`pose.fall`)
DROP = [("drop_r", "shin_r"), ("drop_l", "shin_l")]                                                              # what hangs in front of a shin: it falls from the knee and never goes back under the thigh with the heel (`pose.drop`)
FINGERS = ("index", "middle", "ring", "little", "thumb")

CLOSED = dict(index=(78, 92), middle=(80, 94), ring=(82, 94), little=(84, 92), thumb=(38, 46))      # degrees of each joint in a closed fist


@dataclass
class Rig:
    names: list
    parents: list
    rest: np.ndarray                                                                   # (J, 3) world places
    tips: np.ndarray                                                                   # (J, 3) the end of the bone: the first child, or given
    trunk: np.ndarray                                                                  # rows (y, half width, half depth, middle z)
    limb: dict                                                                         # radius of an arm and of a leg
    flex: dict = field(default_factory=dict)                                           # joint -> (side, finger, axis, degrees when the fist is closed)
    curl: dict = field(default_factory=dict)                                           # side -> how closed the hand was modelled to be shown, 0 open, 1 a fist
    chains: dict = field(default_factory=dict)                                         # side -> (5, 4, 3): where the fingers bend
    axles: dict = field(default_factory=dict)                                          # joint -> the line it turns about (a wheel): `roll_NAME`
    fall: dict = field(default_factory=dict)                                           # joint -> the thigh it hangs behind
    drop: dict = field(default_factory=dict)                                           # joint -> the shin it hangs in front of
    half: dict = field(default_factory=dict)                                           # joint -> the limb it goes half way with
    stance: dict = field(default_factory=dict)                                         # channels (see `pose`) of the pose the drawing shows, when the figure was modelled in another one (arms down)

    def __getitem__(self, name):
        return self.names.index(name)


def build(spec, hands=None):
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
    flex, curl, chains = {}, {}, {}
    for s, h in (hands or {}).items():                                                  # two joints a finger: the knuckle and the middle one, the last phalanx keeps its bend
        curl[s], chains[s] = float(spec.get("stance", {}).get("fingers_" + s, h.rest)), h.chains
        for i, (f, p) in enumerate(zip(FINGERS, h.chains)):
            if f not in h.only:
                continue
            for k, (n, up) in enumerate(((f + "_" + s, "hand_" + s), (f + "2_" + s, f + "_" + s))):
                names.append(n)
                parents.append(names.index(up))
                at[n], tips[n] = p[k], p[k + 1]
                way = p[k + 1] - p[k]
                axis = np.cross(way, h.palm[i])
                flex[len(names) - 1] = (s, i, axis / np.linalg.norm(axis), CLOSED[f][k])
    half, fall, drop = {}, {}, {}
    for n, limb in HALF + FALL + DROP:                                                                # last, so that a file made before them gets them without changing a number
        (half if (n, limb) in HALF else fall if (n, limb) in FALL else drop)[len(names)] = names.index(limb)
        parents.append(parents[names.index(limb)])
        names.append(n)
        at[n] = at[limb]
        tips[n] = tips.get(limb, at[limb.replace("arm", "fore").replace("thigh", "shin").replace("shin", "foot" if limb[:4] == "shin" else "shin")])
    rest = np.array([at[n] for n in names])
    ends = rest.copy()
    for j in range(len(names)):
        kids = [k for k, p in enumerate(parents) if p == j]
        ends[j] = tips[names[j]] if names[j] in tips else rest[kids[0]] if kids else rest[j]
    return Rig(names, parents, rest, ends, np.array(sorted(spec["trunk"]), float), spec["limb"], flex, curl, chains, {k: np.array(v, float) / np.linalg.norm(v) for k, v in spec.get("axles", {}).items()}, fall, drop, half, {k: np.atleast_1d(np.array(v, float)) for k, v in spec.get("stance", {}).items() if k[:8] != "fingers_"})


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


def garment(rig, P, limbs, arm=None):
    """First weights: each point goes to the trunk or to the limb whose skin it is nearest to, in radii. "skirt": what hangs below the hips follows the thighs half way.
    arm: what `seams` said of each point (-1 right sleeve, 1 left sleeve, a half on the seam), when the sleeves were unpicked."""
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
    if arm is not None:                                                                # the seam decides, not the distance
        for s in "rl":
            if "arm_" + s in near:
                near["arm_" + s] = np.where(arm * SIDE[s] > 0, 0.0, 1e6)
        near["trunk"] = np.where(np.abs(arm) > 0.75, 1e5, near["trunk"] + 0.1)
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
    if "skirt" in limbs:
        skirt(rig, P, W)
    return W


def skirt(rig, P, W, apart=0.45, calf=0.8):
    """What hangs below the hips. In front it goes with the thigh under it, as much as the trousers do: less, and a knee that goes up comes out through the cloth.
    Behind it hangs straight (`fall_r`, `fall_l`) until a leg pushes it back.
    apart: how wide the cloth between the legs is, in shares of the legs' distance; calf: how much of a long hem goes with the shins."""
    r, l = LEG["r"], LEG["l"]
    hip, x = rig.rest[l, 1], abs(rig.rest[l, 0])
    y, _, hd, cz = rig.trunk.T
    behind = ramp((np.interp(P[:, 1], y, cz) - P[:, 2]) / np.interp(P[:, 1], y, hd), -0.3, 0.7)
    low = W[:, BODY] * ramp(-P[:, 1], -hip - 0.01, -hip + 0.05)
    side = ramp(P[:, 0], -apart * x, apart * x)
    knee = (rig.rest[l + 1, 1] + rig.rest[r + 1, 1]) / 2
    shin = calf * ramp(-P[:, 1], -knee - 0.02, -knee + 0.05)
    hem = {j: d for d, j in rig.drop.items()}
    for f, j in rig.fall.items():
        share = low * (side if j == l else 1 - side)
        W[:, f] += share * behind
        W[:, j] += share * (1 - behind) * (1 - shin)
        W[:, hem[j + 1]] += share * (1 - behind) * shin
    W[:, BODY] -= low


def halved(rig, W):
    """Where a point is shared between the trunk and a limb, the joint that goes half way takes it: the cloth of an armpit and of a hip bends twice instead of folding on itself."""
    W = W.copy()
    for h, limb in rig.half.items():
        trunk = [CHEST, SPINE] if rig.names[h][:3] == "cap" else [BODY, SPINE] + [f for f, j in rig.fall.items() if j == limb]
        a, b = W[:, trunk].sum(1), W[:, limb]
        both = a + b
        t = b / np.maximum(both, 1e-9)
        W[:, h] += both * (1 - np.abs(2 * t - 1))
        W[:, limb] = both * np.maximum(2 * t - 1, 0)
        W[:, trunk] *= (both * np.maximum(1 - 2 * t, 0) / np.maximum(a, 1e-9))[:, None]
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


def hand(rig, P, s, size):
    """First weights of a hand: the palm, or the finger whose line is nearest in its own radii, past the joint that moves it."""
    W = np.zeros((len(P), len(rig.names)))
    C, wrist = rig.chains[s], rig.rest[rig["hand_" + s]]
    heart = C[:4, 0].mean(0)
    near, along = [np.minimum(on_line(P, wrist, heart)[1], on_line(P, C[0, 0], C[3, 0])[1] * 1.3) / (1.55 * size)], [np.zeros(len(P))]
    for p in C:
        q = [on_line(P, a, b) for a, b in zip(p[:-1], p[1:])]
        k = np.argmin([d for _, d in q], 0)
        back = (P - p[0]) @ (p[1] - p[0]) / np.linalg.norm(p[1] - p[0])                 # still in the palm: a length before the knuckle, negative
        L = np.linalg.norm(p[1] - p[0])
        t = np.choose(k, [np.minimum(back, L), L + q[1][0], L + 1 + q[2][0]]) / L
        near.append(np.min([d for _, d in q], 0) / size + 0.35 * np.maximum(-back / size, 0))
        along.append(np.where(k == 0, np.minimum(back / L, 1), t))
    best = np.argmin(near, 0)
    W[:, rig["hand_" + s]] = 1
    for i, f in enumerate(FINGERS):
        if f + "_" + s not in rig.names:
            continue
        k = best == i + 1
        L = np.linalg.norm(C[i, 1] - C[i, 0])
        a, b = ramp(along[i + 1], -0.35 * size / L, 0.75 * size / L), ramp(along[i + 1], 1 - 0.55 * size / L, 1 + 0.55 * size / L)
        W[k, rig["hand_" + s]], W[k, rig[f + "_" + s]], W[k, rig[f + "2_" + s]] = (1 - a)[k], (a * (1 - b))[k], (a * b)[k]
    return W


def spread(W, v, f, reach, seam=None):
    """Weights blurred along the surface over about `reach`; points that share a place are one point, but for the two lips of a seam."""
    key = np.round(v / 1e-5).astype(np.int64)
    _, first, back = np.unique(key if seam is None else np.c_[key, seam], axis=0, return_index=True, return_inverse=True)
    back = back.ravel()
    g = back[f]
    e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]])
    e = e[e[:, 0] != e[:, 1]]
    n = len(first)
    x = v[first]
    long = np.linalg.norm(x[e[:, 0]] - x[e[:, 1]], axis=1)
    near = np.exp(-(long / reach) ** 2) + 1e-6                                             # a long thin triangle joins two places that have nothing to do with each other: hardly counted
    A = sp.coo_matrix((np.r_[near, near], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1e-9)) @ A
    step = min(long.mean(), reach)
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
    "=JOINT" stiff on it; "~arm_r" a sleeve that hangs from that arm only; "~arms" / "~legs" / "~arms legs" cloth over trunk and limbs, "~arms skirt" a coat or a tunic that hangs over the thighs, "~skirt" the same worn under a coat, without sleeves; "~neck" head above, chest below; "~hand_r" a hand with its fingers;
    ">A B" a cable from A down to B; "~A B C" a chain (a cape, by the joints' order); "on PART" follows the cloth it lies on, point by point; "with PART" stiff, as the cloth under its middle."""
    full, late = {}, []
    J = len(rig.names)
    for p in model.parts:
        r = rule_of(p.name, rules)
        W = np.zeros((len(p.v), J))
        if r[0] == "=":
            W[:, rig[r[1:]]] = 1
        elif r[0] == "~" and set(r[1:].split()) <= {"arms", "legs", "skirt"}:
            W = spread(garment(rig, p.v, ["skirt"] * ("skirt" in r) + [k[:3] + "_" + s for k in r[1:].split() if k != "skirt" for s in "rl"], p.arm), p.v, p.f, SOFT, p.seam)
            W = halved(rig, W)
        elif r in ("~arm_r", "~arm_l"):                                                # a sleeve that is a part of its own: the trunk has no say in it
            W = spread(garment(rig, p.v, [r[1:]], np.full(len(p.v), float(SIDE[r[-1]]))), p.v, p.f, SOFT)
        elif r[:6] == "~hand_":
            size = np.linalg.norm(rig.chains[r[6]][0, 1] - rig.chains[r[6]][0, 0]) * 0.5   # about the radius of a finger
            W = spread(hand(rig, p.v, r[6], size), p.v, p.f, 0.35 * size)
        elif r == "~trunk":
            trunk_share(rig, p.v, W, slice(None))
        elif r == "~neck":
            y = rig.rest[HEAD, 1]
            t = ramp(p.v[:, 1], y - 0.045, y + 0.005)
            W[:, HEAD], W[:, CHEST] = t, 1 - t
        elif r[0] == ">":                                                              # a cable: its top goes with the first joint, its foot with the second
            a, b = (rig[n] for n in r[1:].split())
            t = ramp(-p.v[:, 1], -p.v[:, 1].max() + 0.012, -p.v[:, 1].min() - 0.012)
            W[:, a], W[:, b] = 1 - t, t
        elif r[0] == "~":
            ids = [rig[n] for n in r[1:].split()]
            y = np.array([rig.rest[i, 1] for i in ids])                                # hanging: from the top joint down
            s = np.interp(-p.v[:, 1], -y, np.arange(len(ids)))
            for i, j in enumerate(ids):
                W[:, j] = np.clip(1 - np.abs(s - i), 0, 1)
        else:
            late.append((p, r))
            continue
        full[p.name] = (p, W)
        p.joints, p.weights = four(W)
    for p, r in late:
        how, on = r.split()
        cloth, W = full[on]
        i = under(rig, p, cloth) if how == "on" else cKDTree(cloth.v[own(cloth)]).query(p.v.mean(0)[None])[1]
        i = i if how == "on" else own(cloth)[i]
        p.joints, p.weights = four(sewn(p, W[i]) if how == "on" else np.broadcast_to(W[i], (len(p.v), J)).copy())
    return model


def sewn(p, W, small=0.075, large=0.25):
    """Weights of what is sewn on a cloth, by the size of each loose piece: a small one (a button, a badge) goes in one piece, a longer one (a cord, a strap) bends without a kink,
    a large one (a border, a lining) follows its cloth to the point, or the cloth comes out through it."""
    lab = loose(p)
    n = np.bincount(lab)
    mean = np.stack([np.bincount(lab, W[:, k]) / n for k in range(W.shape[1])], 1)
    lo, hi = np.full((len(n), 3), 9.0), np.full((len(n), 3), -9.0)
    np.minimum.at(lo, lab, p.v)
    np.maximum.at(hi, lab, p.v)
    size = np.linalg.norm(hi - lo, axis=1)[lab][:, None]
    return np.where(size < small, mean[lab], np.where(size < large, spread(W, p.v, p.f, 0.02), W))


def loose(p):
    """The number of the loose piece each point of a part belongs to."""
    key = np.unique(np.round(p.v / 1e-5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    g = key[np.asarray(p.f).reshape(-1, 3)]
    return connected_components(sp.coo_matrix((np.ones(2 * len(g)), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), (key.max() + 1,) * 2), False)[1][key]


def own(cloth, side=0):
    """The points of a garment that are its body's (0) or a sleeve's; all of them when its sleeves were never unpicked."""
    return np.arange(len(cloth.v)) if cloth.arm is None else np.flatnonzero(np.abs(cloth.arm - side) < 0.6)


def under(rig, p, cloth):
    """The point of the cloth under each point of what is sewn on it. Below the armpit each loose piece lies on the body or on one sleeve, whole: a pocket beside a hanging sleeve stays when the arm goes up."""
    i = cKDTree(cloth.v).query(p.v)[1]
    if cloth.arm is None:
        return i
    lab = loose(p)
    low = p.v[:, 1] < rig.rest[ARM["r"], 1] - 0.05
    for n in np.unique(lab[low]):
        k = low & (lab == n)
        said = cloth.arm[i[k]]
        side = max((-1, 0, 1), key=lambda s: (np.abs(said - s) < 0.6).sum() * (1 + (s == 0)))
        some = own(cloth, side)
        i[k] = some[cKDTree(cloth.v[some]).query(p.v[k])[1]]
    return i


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
