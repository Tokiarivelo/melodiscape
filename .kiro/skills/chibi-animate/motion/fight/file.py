"""Writes the fight version: one table of points for the three levels, one for the effects, the pictures in KTX2, everything packed by meshopt."""
import io
import json
import os
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from ..glb import Writer, accessor, whole
from . import solid
from .thin import ordered

HERE = Path(__file__).resolve().parent
PACKER = HERE.parents[1] / "arena/pack_figure.mjs"
DRAFT = dict(colour=["-etc1s", "-comp_level", "0", "-q", "200"], matter=["-etc1s", "-comp_level", "0", "-q", "128", "-linear"], normal=["-etc1s", "-comp_level", "0", "-q", "255", "-normal_map"])
# ETC1S keeps five bits of a colour: a dark felt comes out in blue and green patches. Colours and normals are worth the better codec, the matter is not.
CODEC = dict(colour=["-uastc", "-uastc_level", "0", "-uastc_rdo_l", "5.0"], matter=["-etc1s", "-q", "160", "-linear"], normal=["-uastc", "-uastc_level", "0", "-uastc_rdo_l", "3.0", "-normal_map"])


def ktx2(pictures, draft=False):
    """{name: RGB picture} -> {name: bytes}; one `basisu` for each picture, at the same time."""
    from PIL import Image

    out = {}
    with tempfile.TemporaryDirectory() as d:
        work = {}
        for name, im in pictures.items():
            src, dst = os.path.join(d, name + ".png"), os.path.join(d, name + ".ktx2")
            Image.fromarray(im).save(src, compress_level=1)
            work[name] = dst, subprocess.Popen([os.environ.get("BASISU", "basisu"), "-ktx2", "-ktx2_zstandard_level", "6" if draft else "20", "-mipmap", *(DRAFT if draft else CODEC)[name], src, "-output_file", dst], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for name, (dst, job) in work.items():
            told = job.communicate()[0]
            if job.returncode:
                raise RuntimeError(told.decode()[-1500:])
            out[name] = Path(dst).read_bytes()
    return out


class Tables(Writer):
    """Tables of the animations lie one after the other in one view for each clip and each width: a view for each would weigh more in text than in numbers."""

    def rows(self, tables, kind, normalized=False):
        """tables: arrays of one width. Returns the number of the accessor of each."""
        from ..glb import KIND, WIDE

        x = [np.ascontiguousarray(np.asarray(t, KIND[kind]).reshape(len(t), -1)) for t in tables]
        while len(self.out) % 4:
            self.out.append(0)
        view, at, found = len(self.views), 0, []
        self.views.append(dict(buffer=0, byteOffset=len(self.out), byteLength=0))
        name = {v: k for k, v in WIDE.items()}[x[0].shape[1]]
        same = {}                                                                        # four fingers that close together are one table
        for t in x:
            key = t.tobytes()
            if key in same:
                found.append(same[key])
                continue
            a = dict(bufferView=view, byteOffset=at, componentType=kind, count=len(t), type=name)
            if normalized:
                a["normalized"] = True
            self.accessors.append(a)
            found.append(len(self.accessors) - 1)
            same[key] = found[-1]
            self.out.extend(key)
            at += t.nbytes
        self.views[view]["byteLength"] = at
        return found


def short(x, bits=13):
    """Numbers with fewer digits: what is under a ten-thousandth of the figure is not seen and packs badly."""
    return np.round(np.asarray(x, float) * 2 ** bits) / 2 ** bits


def rarer(t, x, off):
    """The same way with one moment in four, or in two, when the straight lines between them stay within `off` of it."""
    for step in (4, 2):
        k = np.r_[np.arange(0, len(t) - 1, step), len(t) - 1]
        if len(t) > 2 * step and max(np.abs(np.interp(t, t[k], x[k, j]) - x[:, j]).max() for j in range(x.shape[1])) < off:
            return t[k], x[k]
    return t, x


def animations(p, W, number, face, node_of_face):
    """The clips of the full file on the nodes of the light one: same names, times and marks; what never leaves its rest is not written."""
    out = []
    times = {}

    def clock(t):
        k = np.asarray(t, np.float32).tobytes()
        if k not in times:
            times[k] = W.put(np.asarray(t)[:, None], 5126, bounds=True)
        return times[k]

    for name, clip in p.clips.items():
        a = dict(name=name, samplers=[], channels=[], extras=clip.get("extras", {}))
        rows, faces = {"rotation": [], "translation": [], "scale": []}, {}
        gone = {i: x.max(1) < 1e-4 for i, path, _, x in p.cache[name] if path == "scale" and p.nodes[i]["name"].startswith("fx_")}
        for i, path, t, x in p.cache[name]:
            n = p.nodes[i]["name"]
            if path == "weights":
                faces[n] = (t, x.reshape(len(t), -1))
                continue
            if n not in number:
                continue
            rest = np.array(p.nodes[i].get(path, dict(rotation=(0, 0, 0, 1), translation=(0, 0, 0), scale=(1, 1, 1))[path]), float)
            if np.abs(x - rest).max() < 1e-5 and not n.startswith("fx_"):
                continue
            hidden = gone.get(i)
            if hidden is not None and path != "scale" and len(hidden) == len(x) and not hidden.all():      # while nobody sees it, it waits where it will be
                seen = np.flatnonzero(~hidden)
                x = x[seen[np.clip(np.searchsorted(seen, np.arange(len(x))), 0, len(seen) - 1)]]
            if len(x) > 2 and np.ptp(x, axis=0).max() < 1e-5:
                t, x = t[[0, -1]], x[[0, -1]]
            if n.startswith(("fx_", "bone_")):                                         # the bones of the figure keep every moment: a fist is looked at
                t, x = rarer(t, x, 0.012 if path == "rotation" else 0.004)
            rows[path].append((number[n], t, x))
        for path, mine in rows.items():
            if not mine:
                continue
            turn = path == "rotation"
            got = W.rows([np.round(np.clip(x, -1, 1) * 8191) * 4 if turn else short(x) for _, _, x in mine], 5122 if turn else 5126, turn)
            for (node, t, _), k in zip(mine, got):
                a["samplers"].append(dict(input=clock(t), output=k))
                a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=node, path=path)))
        if faces and face is not None:
            t = max((q[0] for q in faces.values()), key=len)
            w = np.zeros((len(t), len(face.shapes)))
            for n, (u, x) in faces.items():
                k, many = face.first[n]
                w[:, k:k + many] = np.stack([np.interp(t, u, x[:, j]) for j in range(many)], 1)
            a["samplers"].append(dict(input=clock(t), output=W.put(np.round(np.clip(w, 0, 1).reshape(-1, 1) * 255), 5121, normalized=True)))
            a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=node_of_face, path="weights")))
        out.append(a)
    return out


def write(out, p, points, levels, plinth, face, store, pictures, told):
    """points: v, n, uv, joints, weights of the body; levels: faces of each; plinth: faces; told: what the scene says of itself."""
    (*levels, plinth), old = ordered([*levels, plinth])
    points = {k: x[old] for k, x in points.items()}
    q = store.points
    # each effect by itself: water is drawn from the first to the last, as in the full file
    runs = {kind: np.split(f, np.flatnonzero(np.diff(store.runs[kind])) + 1) for kind, f in store.faces.items() if len(f)}
    laid, old = ordered([f for x in runs.values() for f in x])
    hard = np.zeros(len(q["v"]), bool)
    for kind in solid.KINDS:
        hard[store.faces[kind].ravel()] = True
    q = {k: x[old] for k, x in dict(q, solid=hard).items()}
    faces = {}
    for kind, x in runs.items():
        faces[kind], laid = np.concatenate(laid[:len(x)]), laid[len(x):]
    W = Tables()
    joints = [p.nodes[j]["name"] for j in p.skin["joints"]]
    g = dict(asset=dict(version="2.0", generator="chibi-animate fight"), scene=0, nodes=[], meshes=[], skins=[])
    grounds = {p.nodes[p.up[j]]["name"] for j, _, _ in store.puppets.values()}
    keep = {i for i, n in enumerate(p.nodes) if n["name"] in joints or n["name"] in store.bones or n["name"] in grounds}
    number = {}
    for i in sorted(keep, key=lambda i: (i not in p.skin["joints"], i)):
        n = p.nodes[i]
        number[n["name"]] = len(g["nodes"])
        g["nodes"].append({k: n[k] for k in ("name", "translation", "rotation", "scale") if k in n})
    top = []
    for i in keep:
        me, up = number[p.nodes[i]["name"]], p.up.get(i)
        if up in keep:
            g["nodes"][number[p.nodes[up]["name"]]].setdefault("children", []).append(me)
        else:
            top.append(me)
    top.sort()

    def drawn(name, mesh, **more):
        g["meshes"].append(dict(name=name, **mesh))
        g["nodes"].append(dict(name=name, mesh=len(g["meshes"]) - 1, **more))
        return len(g["nodes"]) - 1

    # the body
    v = points["v"]
    lo, hi = v.min(0), v.max(0)
    mid, half = (lo + hi) / 2, float((hi - lo).max() / 2)
    rest = p.world(None, 0)[p.skin["joints"]][:, :3, 3]
    m = np.zeros((len(joints), 4, 4))
    m[:, [0, 1, 2], [0, 1, 2]] = half
    m[:, 3, :3] = mid - rest
    m[:, 3, 3] = 1
    g["skins"].append(dict(joints=[number[n] for n in joints], inverseBindMatrices=W.put(m.reshape(-1, 16), 5126), skeleton=number[joints[0]]))
    at = dict(POSITION=W.padded(short((v - mid) / half), 5122, 32767, bounds=True), NORMAL=W.padded(points["n"], 5120, 127), TEXCOORD_0=W.put(np.minimum(np.round(np.clip(points["uv"], 0, 1) * 16384) * 4, 65535), 5123, 34962, True),
              JOINTS_0=W.put(points["joints"], 5121, 34962), WEIGHTS_0=W.put(whole(points["weights"]), 5121, 34962, True))
    for k, f in enumerate(levels):
        top.append(drawn("fight_body_%d" % k, dict(primitives=[dict(attributes=at, indices=W.index(f, len(v)), material=0)]), skin=0))
    if len(plinth):
        top.append(drawn("fight_plinth", dict(primitives=[dict(attributes=at, indices=W.index(plinth, len(v)), material=0)]), skin=0))
    # the face, in the head's frame
    face_node = None
    if face is not None:
        span = float(max(np.abs(face.v).max(), np.abs(face.shapes).max()))
        at = dict(POSITION=W.padded(face.v / span, 5122, 32767, bounds=True), NORMAL=W.padded(face.n, 5120, 127), COLOR_0=W.put(np.round(np.c_[face.c, np.ones(len(face.c))] * 255), 5121, 34962, True))
        face_node = drawn("fight_face", dict(weights=[0] * len(face.shapes), primitives=[dict(attributes=at, indices=W.index(face.f, len(face.v)), material=1,
                                                                                              targets=[dict(POSITION=W.padded(d / span, 5122, 32767, bounds=True)) for d in face.shapes])]), scale=[span] * 3)
        g["nodes"][number["head"]].setdefault("children", []).append(face_node)
    # the effects: one bone each, those of a puppet after them. Light and water in one table, what is solid in another: its places along a body are finer, its points may follow four bones
    first = store.first
    span = float(np.abs(q["v"]).max()) if len(q["v"]) else 1.0
    for hard, bones in ((False, store.bones[:first]), (True, store.bones[first:])):
        mine = np.flatnonzero(q["solid"] == hard)
        if not len(mine):
            continue
        new = np.zeros(len(q["v"]), int)
        new[mine] = np.arange(len(mine))
        x = {k: a[mine] for k, a in q.items()}
        m = np.tile(np.eye(4), (len(bones), 1, 1))
        m[:, [0, 1, 2], [0, 1, 2]] = span
        for k, n in enumerate(bones):
            if n in store.puppets:
                m[k, 3, :3] = -store.puppets[n][1]
        g["skins"].append(dict(joints=[number[n] for n in bones], inverseBindMatrices=W.put(m.reshape(-1, 16), 5126)))
        joints_ = np.where(x["weights"] > 0, x["joints"] - first * hard, 0)
        flow = np.round(np.clip(x["flow"], -1, 1) * 32767) if hard else np.round(np.clip(x["flow"], -1, 1) * 255) * 128
        at = dict(POSITION=W.padded(np.round(x["v"] / span * 4095) / 4095.875, 5122, 32767, bounds=True), NORMAL=W.padded(np.round(x["n"] * 21) / 21.166, 5120, 127), COLOR_0=W.put(np.round(np.clip(x["c"], 0, 1) * 255), 5121, 34962, True),
                  _LOOK=W.put(np.round(np.clip(x["look"], 0, 1) * 255), 5121, 34962, True), _FLOW=W.put(flow, 5122, 34962, True),
                  JOINTS_0=W.put(joints_, 5121 if len(bones) <= 256 else 5123, 34962), WEIGHTS_0=W.put(whole(x["weights"]), 5121, 34962, True))
        for kind, f in faces.items():
            if len(f) and (kind in solid.KINDS) == hard:
                top.append(drawn("fx_" + kind, dict(primitives=[dict(attributes=at, indices=W.index(new[f], len(mine)), material=2)]), skin=len(g["skins"]) - 1))
    g["animations"] = animations(p, W, number, face, face_node)
    # the pictures
    g["images"], g["textures"] = [], []
    for name, b in pictures.items():
        while len(W.out) % 4:
            W.out.append(0)
        W.views.append(dict(buffer=0, byteOffset=len(W.out), byteLength=len(b)))
        W.out.extend(b)
        g["images"].append(dict(name=name, mimeType="image/ktx2", bufferView=len(W.views) - 1))
        g["textures"].append(dict(sampler=0, extensions=dict(KHR_texture_basisu=dict(source=len(g["images"]) - 1))))
    order = {n: dict(index=k) for k, n in enumerate(pictures)}
    g["samplers"] = [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]
    g["materials"] = [dict(name="fight", pbrMetallicRoughness=dict(baseColorTexture=order["colour"], metallicRoughnessTexture=order["matter"], metallicFactor=1, roughnessFactor=1), normalTexture=order["normal"],
                           occlusionTexture=order["matter"]),
                      dict(name="fight_face", doubleSided=True, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=0.6)),
                      dict(name="effect", pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1), alphaMode="BLEND", doubleSided=True, extensions=dict(KHR_materials_unlit={}))]
    while len(W.out) % 4:
        W.out.append(0)
    g.update(scenes=[dict(nodes=top, extras=dict(fight=dict(told, ranges=store.ranges)))], buffers=[dict(byteLength=len(W.out))], bufferViews=W.views, accessors=W.accessors,
             extensionsUsed=["KHR_materials_unlit", "KHR_mesh_quantization", "KHR_texture_basisu"], extensionsRequired=["KHR_mesh_quantization", "KHR_texture_basisu"])
    text = json.dumps(g, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    b = io.BytesIO()
    b.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(W.out)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(W.out), b"BIN\0") + W.out)
    with tempfile.TemporaryDirectory() as d:
        plain = os.path.join(d, "plain.glb")
        Path(plain).write_bytes(b.getvalue())
        from .thin import modules
        r = subprocess.run(["node", str(PACKER), modules(), plain, str(out)], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-2000:])
    return dict(text=len(text), numbers=len(W.out), pictures={k: len(x) for k, x in pictures.items()}, primitives=sum(len(x["primitives"]) for x in g["meshes"]), bones=len(joints))
