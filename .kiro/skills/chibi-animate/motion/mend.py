"""A figure that is already animated, mended in place: sleeves unpicked from the side (`SEW` of its cast module) and weights by today's rules, without its light source file.

python -m motion.mend WHO ANIMATED.glb OUT.glb [--detail DETAIL.glb OUT_DETAIL.glb]      (from .kiro/skills/chibi-animate/; also takes a `wear.glb`)

Only the parts that change are written again; clips, effects, faces, materials and all the other parts keep their bytes. The fine detail of the cinema mode is cut the same way: its picture is not touched.
A figure built again with `motion.build` gets the same by itself (`hands.ready`)."""
import argparse
import importlib
import io
import json
import struct

import numpy as np

from . import cloth, glb, hands, skeleton

MOVED = 0.05                                                                           # a weight that changes by less is left as it is


def save(path, g, rows):
    """A GLB whose buffer is the rows, one for each view."""
    out = bytearray()
    for view, row in zip(g["bufferViews"], rows):
        while len(out) % 4:
            out.append(0)
        view["byteOffset"], view["byteLength"] = len(out), len(row)
        out.extend(row)
    while len(out) % 4:
        out.append(0)
    g["buffers"][0]["byteLength"] = len(out)
    text = json.dumps(g, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(out)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(out), b"BIN\0") + out)


def load(path):
    g, data = glb.chunks(path)
    return g, [bytes(data[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]) for v in g["bufferViews"]]


def whole(p, J):
    W = np.zeros((len(p.v), J))
    np.add.at(W, (np.repeat(np.arange(len(p.v)), 4), p.joints.ravel()), p.weights.ravel())
    return W


def mend(who, src, out):
    """Names of the parts written again -> (points before, points after); and what `seams` tells of the ones that were cut."""
    m = importlib.import_module(".cast." + who, __package__)
    rig, parts = cloth.rig_of(m), cloth.parts(src)
    J = len(rig.names)
    before = {p.name: (len(p.v), whole(p, J)) for p in parts}
    if any(p.name in getattr(m, "SEW", {}) and is_cut(p, rig) for p in parts):
        raise SystemExit("%s: already mended" % src)
    model = glb.Model(parts, [])
    told = hands.sew(model, m)
    skeleton.skin(model, rig, m.PARTS)
    g, rows = load(src)
    ibm = glb.accessor(g, glb.chunks(src)[1], g["skins"][0]["inverseBindMatrices"])[0].reshape(4, 4)
    half, mid = ibm[0, 0], ibm[3, :3]
    node = {n["name"][5:]: n for n in g["nodes"] if n.get("skin") == 0 and "mesh" in n}
    changed = {}
    fresh = set(told) | {p.name for p in parts if skeleton.rule_of(p.name, m.PARTS)[:5] == "~arm_"} | set(getattr(m, "MEND", ()))            # the rest differs by rounding alone
    for p in model.parts:
        n, W = before[p.name]
        r = skeleton.rule_of(p.name, m.PARTS)
        if p.name not in fresh and not (r[:3] in ("on ", "wit") and r.split()[1] in fresh):
            continue
        if p.name not in told and np.abs(whole(p, J) - W).max() < MOVED:
            continue
        changed[p.name] = (n, len(p.v))
        prim = g["meshes"][node[p.name]["mesh"]]["primitives"][0]
        at = prim["attributes"]

        def put(i, x):
            a = g["accessors"][i]
            rows[a["bufferView"]] = np.ascontiguousarray(x).tobytes()
            a["count"] = len(x)
            return a

        four = lambda x, kind, full: np.c_[np.round(np.clip(x, -1, 1) * full), np.zeros(len(x))].astype(kind)
        if p.name in told:
            q = four((p.v - mid) / half, "<i2", 32767)
            a = put(at["POSITION"], q)
            a["min"], a["max"] = q[:, :3].min(0).tolist(), q[:, :3].max(0).tolist()
            put(at["NORMAL"], four(p.n, "i1", 127))
            put(at["COLOR_0"], np.round(np.clip(p.c, 0, 1) * 255).astype("u1"))
            small = len(p.v) < 65536
            put(prim["indices"], p.f.reshape(-1).astype("<u2" if small else "<u4"))["componentType"] = 5123 if small else 5125
        put(at["JOINTS_0"], p.joints.astype("u1"))
        put(at["WEIGHTS_0"], glb.whole(p.weights).astype("u1"))
    save(out, g, rows)
    return changed, {n: (next(p for p in model.parts if p.name == n), t) for n, t in told.items()}


def is_cut(p, rig):
    """Is this garment cut already? Its lips are then two rows of points at the same places with other weights."""
    key = np.unique(np.round(p.v / 1e-5).astype(int), axis=0, return_inverse=True)[1].ravel()
    order = np.argsort(key)
    twin = order[1:][key[order][1:] == key[order][:-1]], order[:-1][key[order][1:] == key[order][:-1]]
    J = len(rig.names)
    W = whole(p, J)
    return (np.abs(W[twin[0]] - W[twin[1]]).max(1) > 0.8).sum() > 8 if len(twin[0]) else False


def quiet(told, rows):
    """A place of the two pictures where they say nothing: for the surfaces nobody ever sculpted."""
    from PIL import Image
    side, flat = told["size"], None
    for k in ("normal", "colour"):
        x = np.abs(np.asarray(Image.open(io.BytesIO(rows[told[k]])).convert("RGB")).astype(int) - 128).max(2)
        s = side // x.shape[0]
        b = 32 // s
        n = x.shape[0] // b
        y = x[:n * b, :n * b].reshape(n, b, n, b).max((1, 3)) <= 2
        flat = y if flat is None else flat & y
    where = np.argwhere(flat)
    if not len(where):
        raise ValueError("no quiet place in the pictures of the detail")
    return (where[-1][::-1] * 32 + 16) / side


def cut_detail(src, out, cuts, light):
    """cuts: part name -> (mended part, Sewn); light: name -> faces of the light part before."""
    g, rows = load(src)
    told = g["scenes"][0]["extras"]["detail"]
    calm = np.round(quiet(told, rows) * 65535).astype(int)
    done = []
    for d in told["parts"]:
        name = d["name"].removeprefix("skin_")
        if name not in cuts:
            continue
        part, sew = cuts[name]
        old = np.frombuffer(rows[d["old"]], "<u2" if d["points"] < 65536 else "<u4").astype(int)
        uv = np.frombuffer(rows[d["uv"]], "<u2").reshape(-1, 2).astype(float)
        f = np.frombuffer(rows[d["index"]], "<u2" if len(uv) < 65536 else "<u4").reshape(-1, 3).astype(int)
        f0 = light[name]
        if d["points"] != f0.max() + 1 or not (np.sort(old[f], 1) == np.sort(f0, 1)).all():
            raise ValueError("%s: the detail was made for another file" % name)
        turn = np.argmax(old[f][:, None, :] == f0[:, :, None], 2)                              # corner by corner, as the light part has them
        t = uv[np.take_along_axis(f, turn, 1)]                                                 # (F, 3, 2)
        new = sew.source < 0
        q = np.einsum("fij,fjk->fik", sew.where, t[np.maximum(sew.source, 0)])
        q[new] = calm
        q = np.clip(np.round(q), 0, 65535).astype(int)
        rows_ = np.c_[part.f.reshape(-1), q.reshape(-1, 2)]
        kept, index = np.unique(rows_, axis=0, return_inverse=True)
        kind = lambda x, n: x.astype("<u2" if n < 65536 else "<u4").tobytes()
        d["points"] = len(part.v)
        rows[d["old"]], rows[d["uv"]], rows[d["index"]] = kind(kept[:, 0], len(part.v)), kept[:, 1:].astype("<u2").tobytes(), kind(index.ravel(), len(kept))
        done.append(name)
    save(out, g, rows)
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who")
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--detail", nargs=2, metavar=("IN", "OUT"))
    a = ap.parse_args()
    light = {p.name: p.f for p in cloth.parts(a.src)}
    changed, cuts = mend(a.who, a.src, a.out)
    print("%s: %s" % (a.who, ", ".join("%s %d -> %d" % (n, *k) if k[0] != k[1] else n for n, k in changed.items()) or "nothing to mend"))
    if a.detail:
        print("detail: %s" % ", ".join(cut_detail(*a.detail, cuts, light)))


if __name__ == "__main__":
    main()
