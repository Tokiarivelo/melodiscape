"""What the cloth does when the arms go up: the same few poses for every figure, without light or effects, and how far each part is stretched.

python -m motion.cloth WHO ANIMATED.glb [STRIP.png] [--size 420] [--az 0,180] [--poses out,up]      (from .kiro/skills/chibi-animate/; 2 s without a picture)

It reads the weights the file holds. A side of a coat that rises with the sleeve (a flying squirrel) shows as `web`: cloth below the armpit, on the trunk's side, carried up by an arm. Exit 1 past WEB; the cloth of an armpit always stretches, `torn` is there to compare two versions."""
import argparse
import importlib
import sys

import numpy as np

from . import glb, pose, skeleton

POSES = dict(
    out=dict(arm_r=(90, 90, 90, 90), arm_l=(90, 90, 90, 90)),
    up=dict(arm_r=(150, 90, 165, 90), arm_l=(150, 90, 165, 90)),
    ahead=dict(arm_r=(90, 5, 90, 5), arm_l=(90, 5, 90, 5)),
    across=dict(arm_r=(60, 30, 90, -40), arm_l=(60, 30, 90, -40)),
    twist=dict(arm_r=(120, 60, 60, 60), arm_l=(30, 150, 60, 150), chest=(8, 25, 0)),
    step=dict(at=(0, -0.05, 0), foot_r=(-0.03, 0.10, 0.12, 0), foot_l=(0.03, 0, -0.06, 0)))
WEB = 0.035                                                                            # surface, for a figure one unit high: what nobody sees; 0.09 is a wing


def parts(path):
    """The parts of an animated file at rest, in its own units, with the weights it holds."""
    g, data = glb.chunks(path)
    skin = g["skins"][0]
    m = glb.accessor(g, data, skin["inverseBindMatrices"])[0].reshape(4, 4)                # the root's: its rest is the origin
    out = []
    for n in g["nodes"]:
        if n.get("skin") != 0 or "mesh" not in n:
            continue
        p = g["meshes"][n["mesh"]]["primitives"][0]
        at = {k: glb.accessor(g, data, i) for k, i in p["attributes"].items()}
        out.append(glb.Part(n["name"][5:], at["POSITION"][:, :3] * m[0, 0] + m[3, :3], at["NORMAL"][:, :3].astype(float), at["COLOR_0"].astype(float), glb.accessor(g, data, p["indices"]).reshape(-1, 3).astype(np.int64),
                            p.get("material", 0), at["JOINTS_0"].astype(int), at["WEIGHTS_0"].astype(float)))
    return out


def rig_of(m):
    return skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))


def posed(rig, keys):
    X, Q = pose.solve(rig, pose.bake(rig, [(0, keys)], 0))
    return X[0], Q[0]


def measure(rig, some, keys):
    """[(part, web, torn, worst)]: surface below the armpits carried up by an arm; surface of triangles pulled to twice their length; the worst pull of any."""
    X, Q = posed(rig, keys)
    pit = min(rig.rest[skeleton.ARM[s], 1] for s in "rl")
    arms = [j for s in "rl" for j in range(skeleton.ARM[s], skeleton.ARM[s] + 3)]
    y, hw = rig.trunk[:, 0], rig.trunk[:, 1]
    rows = []
    for p in some:
        v = skeleton.deform(p, rig, X, Q)
        a, b = p.v[p.f], v[p.f]
        L = lambda t: np.stack([np.linalg.norm(t[:, i] - t[:, i - 1], axis=1) for i in range(3)], 1)
        l0, l1 = L(a), L(b)
        pull = (l1 / np.maximum(l0, 0.0015)).max(1)
        area = 0.5 * np.linalg.norm(np.cross(b[:, 1] - b[:, 0], b[:, 2] - b[:, 0]), axis=1)
        of_arm = np.where(np.isin(p.joints, arms), p.weights, 0).sum(1)[p.f].mean(1)
        c = a.mean(1)
        torn = area[pull > 2.2].sum()
        mixed = (of_arm > 0.12) & (of_arm < 0.88) & (c[:, 1] < pit - 0.09)               # neither the sleeve's nor the trunk's, well below the armpit
        rows.append((p.name, area[mixed].sum(), torn, pull.max(initial=1)))
    return rows


def hung(rig, p, X, Q):
    """How long a skirt or a coat still is below the hips, against its rest, in the frame of the body: 1 when it hangs; under 0.6 it was rolled up between the legs."""
    hem = p.v[:, 1] < np.percentile(p.v[:, 1], 3)
    turn = np.repeat(pose.inv(Q[skeleton.BODY])[None], len(p.v), 0)
    v = pose.spin(turn, skeleton.deform(p, rig, X, Q) - X[skeleton.BODY])
    hip = rig.rest[skeleton.LEG["l"], 1] - rig.rest[skeleton.BODY, 1]
    far = np.linalg.norm(v[hem] - [0, hip, 0], axis=1) / np.linalg.norm(p.v[hem] - rig.rest[skeleton.BODY] - [0, hip, 0], axis=1)
    return float(np.median(far))


def twist(rig, Q):
    """How far each thigh is turned about itself against the hips, in degrees, a row a frame: past 90 the legs cross and everything worn on them is wrung."""
    turn = pose.inv(Q[:, skeleton.BODY])
    side = [pose.spin(pose.mul(turn, Q[:, a]), np.tile([1.0, 0, 0], (len(Q), 1))) for a in skeleton.LEG.values()]
    return np.max([np.degrees(np.arctan2(np.abs(x[:, 2]), x[:, 0])) for x in side], 0)


def soft(m, p):
    r = skeleton.rule_of(p.name, m.PARTS)
    return r[:2] in ("~a", "~l", "~t") or r[:3] == "on "


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who")
    ap.add_argument("glb")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--size", type=int, default=420)
    ap.add_argument("--az", default="0")
    ap.add_argument("--poses", default=",".join(POSES))
    ap.add_argument("--span", type=float, default=1.35)
    a = ap.parse_args()
    m = importlib.import_module(".cast." + a.who, __package__)
    rig, some, bad = rig_of(m), parts(a.glb), False
    names = a.poses.split(",")
    for n in names:
        rows = measure(rig, [p for p in some if soft(m, p)], POSES[n])
        web, torn = sum(r[1] for r in rows), sum(r[2] for r in rows)
        bad |= web > WEB
        said = "  ".join("%s %.4f/%.4f x%.0f" % r for r in sorted(rows, key=lambda r: -r[1] - r[2])[:4] if r[1] + r[2] > 0.0008)
        print("%-9s %-7s web %.4f  torn %.4f   %s" % (a.who, n, web, torn, said))
    if a.out:
        from PIL import Image, ImageDraw

        from .play import picture
        z, turns = a.size, [float(x) for x in a.az.split(",")]
        im = Image.new("RGB", (z * len(names), z * len(turns)))
        for c, n in enumerate(names):
            X, Q = posed(rig, POSES[n])
            things = [(p.name, skeleton.deform(p, rig, X, Q), p.f, p.c, False) for p in some if not p.name.startswith("plinth")]
            for r, az in enumerate(turns):
                q = Image.fromarray(picture(things, az, size=z, span=a.span, centre=(0, 0.55, 0), n=int(4.5 * z * z)))
                ImageDraw.Draw(q).text((6, 5), "%s %s" % (a.who, n), fill=(255, 255, 255))
                im.paste(q, (c * z, r * z))
        im.save(a.out)
    return int(bad)


if __name__ == "__main__":
    sys.exit(main())
