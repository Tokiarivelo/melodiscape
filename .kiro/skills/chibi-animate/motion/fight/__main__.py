"""$PY -m motion.fight ANIMATED.glb OUT.glb [--triangles 22000] [--picture 2048] [--normals 1024] [--draft] [--maps FOLDER]      (WORK as for scripts/blender/tools/setup.sh, once: meshoptimizer; `basisu` on the path)"""
import argparse
import os
import time

import numpy as np

from . import bake, body, compare, faces, file, pool, seams, unwrap
from .thin import thin

LEVELS = (1.0, 0.48, 0.2)                                                               # share of the finest level
WRONG = 0.03                                                                            # share of a level that may have another colour than the finest
FULLER = 1.25                                                                           # a level over WRONG is made again with this many times its triangles


def halved(im, normal=False):
    x = im.reshape(im.shape[0] // 2, 2, im.shape[1] // 2, 2, 3).astype(float).mean((1, 3))
    if normal:
        x = x / 127.5 - 1
        x = (x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9) + 1) * 127.5
    return np.round(x).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--triangles", type=int, default=22000)
    ap.add_argument("--effects", type=int, default=pool.MOST, help="triangles of effects at the worst moment")
    ap.add_argument("--store", type=int, default=pool.STORE, help="triangles of the effects of all the moves together")
    ap.add_argument("--picture", type=int, default=2048)
    ap.add_argument("--normals", type=int, default=1024)
    ap.add_argument("--face", type=float, default=1.0, help="how much finer still the head is told, in triangles and on the picture: for a small picture, whose mouth is smeared from near")
    ap.add_argument("--draft", action="store_true", help="pictures packed fast and badly, to look at a try")
    ap.add_argument("--maps", help="a folder for the pictures as PNG, to look at them")
    a = ap.parse_args()
    clock = time.time()

    def lap(what):
        nonlocal clock
        print("  %-34s %5.1f s" % (what, time.time() - clock), flush=True)
        clock = time.time()

    body.FINE["head"] = tuple(a.face * x for x in body.FINE["head"])
    full = body.read(a.src)
    p = full.player
    b = body.welded(full)
    lying = body.beards(b)
    b = body.coarse(body.gathered(b, lying))
    front, back = body.remembered(b, a.src)
    keep = body.spread(b, (front + back) > 0, 1)
    lap("what is seen: %d of %d" % (keep.sum(), len(keep)))
    drawn = body.hosts(full, b, keep, lying)
    f, owner, far = body.fewer(b, b.f[keep & ~np.isin(b.part, list(drawn))], a.triangles, 0.05)
    uv, patches = unwrap.unwrap(b.v, f, np.array([body.fine(n, 1) for n in b.names])[owner])
    light = body.tight(b, f, owner)
    lap("%d triangles, %d patches" % (len(f), patches))
    print("  drawn on another part:", ", ".join("%s on %s" % (b.names[i], b.names[j]) for i, j in drawn.items()) or "none")
    smooth = bake.corners(light.v, light.f)
    colour, normal, matter, lost = bake.bake(full, light, owner, uv, smooth, drawn, a.picture)
    lap("pictures (%.2f %% of the texels met nothing)" % (100 * lost))
    if a.maps:
        from PIL import Image
        for k, im in dict(colour=colour, normal=normal, matter=matter).items():
            Image.fromarray(im).save(os.path.join(a.maps, k + ".png"))
    # a point for each corner that has its own place on the picture or its own normal
    key = np.c_[light.f.reshape(-1, 1), np.round(uv.reshape(-1, 2) * 65535), np.round(smooth.reshape(-1, 3) * 60)].astype(np.int64)
    _, first, one = np.unique(key, axis=0, return_index=True, return_inverse=True)
    g = one.reshape(-1, 3)
    old = light.f.ravel()[first]
    points = dict(v=light.v[old], n=smooth.reshape(-1, 3)[first], uv=np.c_[uv.reshape(-1, 2)[first][:, 0], 1 - uv.reshape(-1, 2)[first][:, 1]], joints=light.joints[old], weights=light.weights[old])
    stand = np.array([n.startswith("plinth") for n in b.names])[owner]
    light_ = body.Body(points["v"], points["n"], light.c[old], g[~stand], points["joints"], points["weights"], owner[~stand], b.names, b.matter, p)
    rule = body.ruler(body.tight(light, light.f[~stand], owner[~stand]))
    of = np.zeros(len(old), int)
    of[g.ravel()] = np.repeat(owner, 3)
    levels = [g[~stand]]
    extra, ruled = np.c_[points["n"], body.codes(light_), points["uv"]], points["v"] * rule[of][:, None]
    patch = seams.patches(g, points["uv"])
    for k, share in enumerate(LEVELS[1:], 1):
        fine = levels[-1] if k == 1 else thinned                                         # the next level comes from this one before it is mended: its points are still those of `extra`
        while True:
            (thinned, gap), = thin([(fine, ruled, extra, [0.003] * 3 + [0.012] * 8 + [0.1] * 2, share * len(levels[0]), 0.3, ["Permissive"])])
            q, more, on = seams.mended(thinned, points, patch)
            far, wrong = seams.wrong(levels[0], q, more["v"], more["uv"], colour)
            print("  colours of level %d, %d triangles: %.1f of 255 away, %.2f %% plainly wrong" % (k, len(q), far, 100 * wrong))
            if wrong <= WRONG:
                break
            share *= FULLER
            if share * len(levels[0]) >= len(fine):
                raise SystemExit("level %d shows colours that are not its own: triangles across the patches of the picture" % k)
        points, patch = more, on
        levels.append(q)
    whole_ = body.Body(points["v"], points["n"], None, g[~stand], points["joints"], points["weights"], owner[~stand], b.names, b.matter, p)
    for k, (mean, least, where, gap) in enumerate(compare.outlines(full, whole_, levels)):
        print("  outline of level %d: %.2f %% the same, at worst %.2f %% (%s), never further than %.2f %% of the height" % (k, 100 * mean, 100 * least, where, 100 * gap))
    lap("outlines compared")
    (store, worst, far_), face = pool.pool(p, a.effects, a.store), faces.face(p)
    lap("levels %s, effects %d (%s)" % (", ".join(str(len(q)) for q in levels), sum(len(x) for x in store.faces.values()), ", ".join("%s to %.4f" % q for q in far_.items())))
    small = dict(colour=colour, matter=halved(matter), normal=halved(normal, True) if a.normals < a.picture else normal)
    pictures = file.ktx2(small, a.draft)
    lap("pictures packed")
    clip, (most, when) = max(worst.items(), key=lambda q: q[1][0])
    told = dict(version=1, levels=[len(q) for q in levels], effects=most, face=len(face.f) if face else 0)
    said = file.write(a.out, p, points, levels, g[stand], face, store, pictures, told)
    lap("written")
    drawn_at_most = len(levels[0]) + told["face"] + most
    print("%s: %.2f MB, %d primitives, %d bones, %d points; body %d + face %d + effects %d at most (%s at %.1f s) = %d triangles" % (
        os.path.basename(a.out), os.path.getsize(a.out) / 1e6, said["primitives"], said["bones"], len(points["v"]), len(levels[0]), told["face"], most, clip, when, drawn_at_most))
    print("  text %.2f MB, numbers %.2f MB before packing, pictures %s" % (said["text"] / 1e6, said["numbers"] / 1e6, ", ".join("%s %.2f" % (k, x / 1e6) for k, x in said["pictures"].items())))


main()
