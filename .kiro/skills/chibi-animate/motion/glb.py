"""Reads a figure's GLB and writes an animated one (numpy only). Frame of a GLB: x to the figure's left, y up, z to its front."""
import json
import struct
from dataclasses import dataclass, field

import numpy as np

KIND = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
FULL = {"i1": 127.0, "u1": 255.0, "<i2": 32767.0, "<u2": 65535.0}


@dataclass
class Part:
    name: str
    v: np.ndarray
    n: np.ndarray
    c: np.ndarray
    f: np.ndarray
    material: int = 0
    joints: np.ndarray | None = None                                                   # (N, 4) indices
    weights: np.ndarray | None = None                                                  # (N, 4), each row sums to 1
    look: np.ndarray | None = None                                                     # effects: see `fx`
    flow: np.ndarray | None = None
    shapes: list = field(default_factory=list)                                          # faces: what each morph target adds to v
    rest: np.ndarray | None = None                                                      # an effect with bones of its own: their places, and their names
    bones: list | None = None
    arm: np.ndarray | None = None                                                      # sleeves unpicked (`seams`): whose each point is, and which lip
    seam: np.ndarray | None = None


@dataclass
class Model:
    parts: list
    materials: list
    extensions: list = field(default_factory=list)


def chunks(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def accessor(g, data, i, scaled=True):
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    kind, w = KIND[a["componentType"]], WIDE[a["type"]]
    at, size = v.get("byteOffset", 0) + a.get("byteOffset", 0), np.dtype(kind).itemsize * w
    step = v.get("byteStride", size)
    if step == size:
        x = np.frombuffer(data, kind, a["count"] * w, at).reshape(-1, w)
    else:
        raw = np.frombuffer(data, "u1", step * (a["count"] - 1) + size, at)
        x = np.lib.stride_tricks.as_strided(raw, (a["count"], size), (step, 1)).copy().view(kind)
    return x / FULL[kind] if scaled and a.get("normalized") else x


def read(path):
    g, data = chunks(path)
    parts = []
    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        if "rotation" in node or "matrix" in node:
            raise ValueError("%s: a turned part; apply its rotation first" % node.get("name"))
        s, t = np.array(node.get("scale", (1, 1, 1)), float), np.array(node.get("translation", (0, 0, 0)), float)
        for k, p in enumerate(g["meshes"][node["mesh"]]["primitives"]):
            at = p["attributes"]
            v = accessor(g, data, at["POSITION"])[:, :3] * s + t
            c = accessor(g, data, at["COLOR_0"])
            c = c if c.max() <= 1.001 else c / FULL[c.dtype.str.replace("|", "")]
            c = c if c.shape[1] == 4 else np.c_[c, np.ones(len(c))]
            parts.append(Part(node["name"] + ("" if k == 0 else "_%d" % k), v, accessor(g, data, at["NORMAL"])[:, :3].astype(float), c.astype(float),
                              accessor(g, data, p["indices"]).reshape(-1, 3).astype(np.int64), p.get("material", 0)))
    return Model(parts, g.get("materials", [{}]), [e for e in g.get("extensionsUsed", []) if e.startswith("KHR_materials")])


class Writer:
    def __init__(self):
        self.out, self.views, self.accessors = bytearray(), [], []

    def put(self, x, kind, target=None, normalized=False, bounds=False):
        x = np.ascontiguousarray(np.asarray(x, KIND[kind]))
        x = x.reshape(len(x), -1)
        while len(self.out) % 4:
            self.out.append(0)
        view = dict(buffer=0, byteOffset=len(self.out), byteLength=x.nbytes)
        if target:
            view["target"] = target
            if target == 34962:
                view["byteStride"] = x.shape[1] * x.dtype.itemsize
        self.out.extend(x.tobytes())
        self.views.append(view)
        a = dict(bufferView=len(self.views) - 1, componentType=kind, count=len(x), type={v: k for k, v in WIDE.items()}[x.shape[1]])
        if normalized:
            a["normalized"] = True
        if bounds:
            a["min"], a["max"] = x.min(0).tolist(), x.max(0).tolist()
        self.accessors.append(a)
        return len(self.accessors) - 1

    def padded(self, xyz, kind, full, **kw):
        q = np.zeros((len(xyz), 4), KIND[kind])
        q[:, :3] = np.round(np.clip(xyz, -1, 1) * full)
        i = self.put(q, kind, 34962, True, **kw)
        a = self.accessors[i]
        a["type"] = "VEC3"
        if "min" in a:
            a["min"], a["max"] = a["min"][:3], a["max"][:3]
        return i

    def index(self, f, n):
        return self.put(f.reshape(-1, 1), 5123 if n < 65536 else 5125, 34963)


def whole(w):
    """Weights as bytes that add up to 255 exactly, the largest one takes the rest."""
    q = np.floor(w * 255 + 1e-6).astype(int)
    q[np.arange(len(q)), w.argmax(1)] += 255 - q.sum(1)
    return q


def write(path, model, rig, clips, effects, fps=30, faces=(), extras=None):
    """rig: names, parents, rest (world positions); clips: name -> {tracks: {(node name, path): (T, k)}, times, extras}; effects: name -> (Part, parent); faces: parts with `shapes`, carried by the head."""
    W = Writer()
    g = dict(asset=dict(version="2.0", generator="chibi-animate"), scene=0, nodes=[], meshes=[], materials=[dict(m) for m in model.materials], animations=[])
    used = set(model.extensions) | {"KHR_mesh_quantization"}
    for m in g["materials"]:
        m.setdefault("name", "m")
    # joints come first: their node numbers are their joint numbers
    J = len(rig.names)
    for j, (n, p) in enumerate(zip(rig.names, rig.parents)):
        at = rig.rest[j] - (rig.rest[p] if p >= 0 else 0)
        g["nodes"].append(dict(name=n, translation=at.tolist()))
        if p >= 0:
            g["nodes"][p].setdefault("children", []).append(j)
    v = np.concatenate([p.v for p in model.parts])
    lo, hi = v.min(0), v.max(0)
    mid, half = (lo + hi) / 2, float((hi - lo).max() / 2)
    ibm = np.zeros((J, 4, 4))                                                           # column major; the shared scale of the packed positions is in it
    ibm[:, [0, 1, 2], [0, 1, 2]] = half
    ibm[:, 3, :3] = mid - rig.rest
    ibm[:, 3, 3] = 1
    skin = dict(joints=list(range(J)), inverseBindMatrices=W.put(ibm.reshape(J, 16), 5126), skeleton=0)
    g["skins"] = [skin]
    top = [0]
    for p in model.parts:
        at = dict(POSITION=W.padded((p.v - mid) / half, 5122, 32767, bounds=True), NORMAL=W.padded(p.n, 5120, 127),
                  COLOR_0=W.put(np.round(np.clip(p.c, 0, 1) * 255), 5121, 34962, True), JOINTS_0=W.put(p.joints, 5121, 34962), WEIGHTS_0=W.put(whole(p.weights), 5121, 34962, True))
        g["meshes"].append(dict(name=p.name, primitives=[dict(attributes=at, indices=W.index(p.f, len(p.v)), material=p.material)]))
        g["nodes"].append(dict(name="skin_" + p.name, mesh=len(g["meshes"]) - 1, skin=0))                          # a part may be called like its joint
        top.append(len(g["nodes"]) - 1)
    for p in faces:
        at = dict(POSITION=W.put(p.v - rig.rest[rig["head"]], 5126, 34962, bounds=True), NORMAL=W.padded(p.n, 5120, 127), COLOR_0=W.put(np.round(np.clip(p.c, 0, 1) * 255), 5121, 34962, True))
        g["meshes"].append(dict(name=p.name, weights=[0] * len(p.shapes), primitives=[dict(attributes=at, indices=W.index(p.f, len(p.v)), material=p.material,
                                                                                           targets=[dict(POSITION=W.put(d, 5126, 34962, bounds=True)) for d in p.shapes])]))
        g["nodes"].append(dict(name=p.name, mesh=len(g["meshes"]) - 1))
        g["nodes"][rig["head"]].setdefault("children", []).append(len(g["nodes"]) - 1)
    if effects:
        used.add("KHR_materials_unlit")
        g["materials"].append(dict(name="effect", pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=1), alphaMode="BLEND", doubleSided=True,
                                   extensions=dict(KHR_materials_unlit={})))
    kept, binds = {}, {}                                                                # one mesh for all the effects that share it
    for name, (p, parent) in effects.items():
        if id(p) not in kept:
            at = dict(POSITION=W.put(p.v, 5126, 34962, bounds=True), NORMAL=W.padded(p.n, 5120, 127), COLOR_0=W.put(np.round(np.clip(p.c, 0, 1) * 255), 5121, 34962, True))
            if p.look is not None:
                at.update(_LOOK=W.put(np.round(np.clip(p.look, 0, 1) * 255), 5121, 34962, True), _FLOW=W.put(np.round(np.clip(p.flow, -1, 1) * 32767), 5122, 34962, True))
            if p.joints is not None:
                at.update(JOINTS_0=W.put(p.joints, 5121, 34962), WEIGHTS_0=W.put(whole(p.weights), 5121, 34962, True))
            g["meshes"].append(dict(name="mesh_" + name, primitives=[dict(attributes=at, indices=W.index(p.f, len(p.v)), material=len(g["materials"]) - 1)]))
            kept[id(p)] = len(g["meshes"]) - 1
        if p.joints is not None:                                                        # a puppet: its bones hang side by side under its own ground, the mesh is where they are
            if id(p) not in binds:
                m = np.tile(np.eye(4), (len(p.rest), 1, 1))
                m[:, 3, :3] = -p.rest
                binds[id(p)] = W.put(m.reshape(-1, 16), 5126)
            own, first = "bone_" + name[3:], len(g["nodes"]) + 1
            g["nodes"].append(dict(name=own, children=list(range(first, first + len(p.rest)))))
            g["nodes"] += [dict(name=own + "_" + b, translation=r.tolist()) for b, r in zip(p.bones, p.rest)]
            g["skins"].append(dict(joints=list(range(first, first + len(p.rest))), inverseBindMatrices=binds[id(p)], skeleton=first - 1))
            g["nodes"].append(dict(name=name, mesh=kept[id(p)], skin=len(g["skins"]) - 1))
            top += [first - 1, len(g["nodes"]) - 1]
            continue
        g["nodes"].append(dict(name=name, mesh=kept[id(p)], scale=[0, 0, 0]))
        k = len(g["nodes"]) - 1
        if parent:
            g["nodes"][rig.names.index(parent)].setdefault("children", []).append(k)
        else:
            top.append(k)
    number = {n["name"]: i for i, n in enumerate(g["nodes"])}
    if len(number) != len(g["nodes"]):
        raise ValueError("two nodes share a name")
    for name, clip in clips.items():
        T = len(next(x for x in clip["tracks"].values() if not isinstance(x, tuple)))
        times, part_of = W.put(np.arange(T)[:, None] / fps, 5126, bounds=True), {}
        a = dict(name=name, samplers=[], channels=[], extras=clip.get("extras", {}))
        for (node, path_), x in clip["tracks"].items():
            if isinstance(x, tuple):                                                    # (first frame, rows): only while it is on the stage
                first, x = x
                if (first, len(x)) not in part_of:
                    part_of[first, len(x)] = W.put((first + np.arange(len(x)))[:, None] / fps, 5126, bounds=True)
                a["samplers"].append(dict(input=part_of[first, len(x)], output=W.put(x, 5126), interpolation="LINEAR"))
                a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=number[node], path=path_)))
                continue
            still = np.ptp(x, 0).max() < 1e-6
            x = x[[0, -1]] if still else x
            t = W.put(np.array([[0], [(T - 1) / fps]]), 5126, bounds=True) if still else times
            a["samplers"].append(dict(input=t, output=W.put(x.reshape(-1, 1) if path_ == "weights" else x, 5126), interpolation="LINEAR"))
            a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=number[node], path=path_)))
        g["animations"].append(a)
    while len(W.out) % 4:
        W.out.append(0)
    g.update(scenes=[dict(nodes=top, **(dict(extras=extras) if extras else {}))], buffers=[dict(byteLength=len(W.out))], bufferViews=W.views, accessors=W.accessors, extensionsUsed=sorted(used),
             extensionsRequired=["KHR_mesh_quantization"])
    if not g["animations"]:
        del g["animations"]
    text = json.dumps(g, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(W.out)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(W.out), b"BIN\0") + W.out)
