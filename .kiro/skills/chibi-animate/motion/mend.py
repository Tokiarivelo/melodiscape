"""A figure that is already animated, mended in place: sleeves unpicked from the side (`SEW` of its cast module) and weights by today's rules, without its light source file.

python -m motion.mend WHO ANIMATED.glb OUT.glb [--detail DETAIL.glb OUT_DETAIL.glb]      (from .kiro/skills/chibi-animate/; also takes a `wear.glb`)

Only the parts that change are written again; clips, effects, faces, materials and all the other parts keep their bytes. The fine detail of the cinema mode is cut the same way: its picture is not touched.
A figure built again with `motion.build` gets the same by itself (`hands.ready`)."""
import argparse
import importlib
import io
import json
import struct
from collections import Counter

import numpy as np

from . import cloth, glb, hands, pose, skeleton
from .turns import smooth_signs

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


def grown(g, rows, rig):
    """The joints of the cloth (`skeleton.HALF`, `FALL`, `DROP`), added to a file made before them: nodes, inverse binds, and their turns in every clip, worked out from those of the limbs."""
    names = [n["name"] for n in g["nodes"]]
    if rig.names[min(rig.half)] in names:
        return

    def read(i):
        a = g["accessors"][i]
        return np.frombuffer(rows[a["bufferView"]], "<f4").reshape(a["count"], -1)

    def write(clip, j, like, x):
        rows.append(x.astype("<f4").tobytes())
        g["bufferViews"].append(dict(buffer=0))
        g["accessors"].append(dict(bufferView=len(rows) - 1, componentType=5126, count=len(x), type="VEC4"))
        clip["samplers"].append(dict(input=like["input"], output=len(g["accessors"]) - 1, interpolation="LINEAR"))
        clip["channels"].append(dict(sampler=len(clip["samplers"]) - 1, target=dict(node=names.index(rig.names[j]), path="rotation")))

    new, skin = {**rig.half, **rig.fall, **rig.drop}, g["skins"][0]
    for j, limb in sorted(new.items()):
        g["nodes"].append(dict(name=rig.names[j], translation=list(g["nodes"][names.index(rig.names[limb])]["translation"])))
        g["nodes"][names.index(rig.names[rig.parents[j]])].setdefault("children", []).append(len(names))
        skin["joints"].append(len(names))
        names.append(rig.names[j])
    a = g["accessors"][skin["inverseBindMatrices"]]
    m = read(skin["inverseBindMatrices"])
    rows[a["bufferView"]] = np.concatenate([m, m[[new[j] for j in sorted(new)]]]).astype("<f4").tobytes()
    a["count"] += len(new)
    for clip in g.get("animations", ()):
        turns = {names[c["target"]["node"]]: clip["samplers"][c["sampler"]] for c in clip["channels"] if "node" in c["target"] and c["target"]["path"] == "rotation"}
        for j, limb in rig.half.items():
            if rig.names[limb] in turns:
                write(clip, j, turns[rig.names[limb]], pose.halfway(read(turns[rig.names[limb]]["output"])))
        for j, limb in rig.fall.items():
            thigh, shin = turns.get(rig.names[limb]), turns.get(rig.names[limb + 1])
            if not thigh:
                continue
            shin = shin or dict(input=thigh["input"], output=None)
            both = [(read(k["input"])[:, 0], read(k["output"]) if k["output"] is not None else np.tile([0.0, 0, 0, 1], (len(read(k["input"])), 1))) for k in (thigh, shin)]
            like = max((thigh, shin), key=lambda k: g["accessors"][k["input"]]["count"])                    # a track that never moves is written short
            q, s = (pose.unit(np.stack([np.interp(read(like["input"])[:, 0], t, x[:, i]) for i in range(4)], 1)) for t, x in both)
            knee, ankle = rig.rest[limb + 1] - rig.rest[limb], rig.rest[limb + 2] - rig.rest[limb + 1]
            write(clip, j, like, pose.fall(q, s, knee, ankle))
            write(clip, next(d for d, k in rig.drop.items() if k == limb + 1), like, pose.drop(q, s, ankle))
    fit = g["scenes"][0].get("extras", {}).get("wear", {}).get("fit")
    if fit:
        for j in new:
            n = rig.names[j]
            fit["joints"][n], fit["tips"][n], fit["parents"][n] = rig.rest[j].round(4).tolist(), rig.tips[j].round(4).tolist(), rig.names[rig.parents[j]]


def stepped(g, rows, rig, m, most=3.0):
    """The legs of every clip as `pose.solve` sets them now, written where the file has them more than `most` degrees away. Gives the names of those clips."""
    names, out = [n["name"] for n in g["nodes"]], []
    used = Counter(k["output"] for clip in g.get("animations", ()) for k in clip["samplers"])
    clips = {c.name: c for c in m.clips()} if hasattr(m, "clips") else {}

    def read(i):
        a = g["accessors"][i]
        return np.frombuffer(rows[a["bufferView"]], "<f4").reshape(a["count"], -1)

    for clip in g.get("animations", ()):
        if clip["name"] not in clips:
            continue
        ch, X, Q = clips[clip["name"]].poses(rig, getattr(m, "SPRINGS", ()))
        t = np.arange(len(Q)) / 30
        for c in clip["channels"]:
            n = names[c["target"]["node"]] if "node" in c["target"] else ""
            if c["target"]["path"] != "rotation" or n[:-2] not in ("thigh", "shin", "foot"):
                continue
            j = rig.names.index(n)
            q = pose.unit(pose.mul(pose.inv(Q[:, rig.parents[j]]), Q[:, j]))
            k = clip["samplers"][c["sampler"]]
            at, old = read(k["input"])[:, 0], read(k["output"])
            now = np.stack([np.interp(at, t, x) for x in smooth_signs(q).T], 1)
            if np.degrees(2 * np.arccos(np.clip(np.abs((pose.unit(now) * old).sum(1)), 0, 1))).max() > most and len(at) > 2:
                row = pose.unit(now).astype("<f4").tobytes()
                if used[k["output"]] == 1:
                    rows[g["accessors"][k["output"]]["bufferView"]] = row
                else:                                                                    # two clips share the track
                    rows.append(row)
                    g["bufferViews"].append(dict(buffer=0))
                    g["accessors"].append(dict(bufferView=len(rows) - 1, componentType=5126, count=len(now), type="VEC4"))
                    k["output"] = len(g["accessors"]) - 1
                out.append(clip["name"])
    return sorted(set(out))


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
    fresh = set(told) | {p.name for p in parts if set(skeleton.rule_of(p.name, m.PARTS)[1:].split()) & {"arms", "legs", "skirt", "arm_r", "arm_l"}}            # the rest differs by rounding alone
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
    steps = stepped(g, rows, rig, m)
    if steps:
        print("legs set again: %s" % ", ".join(steps))
    grown(g, rows, rig)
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
