"""Detachment check for a forge figurine GLB: every loose island of the mesh must touch the rest.

    ~/.venvs/bpy/bin/python scripts/blender/check_figurine.py <model.glb> [--tol 0.002]

The figurine is one mesh made of many overlapping parts (limbs, plates, strands). Two parts "touch" when their triangles
intersect or come within `tol` (model units, about 1 = full height). Parts are grouped into connected clusters; every
cluster except the biggest is reported with its size and position: a hand away from the arm, a lock of hair away from
the skull, a pauldron floating over the shoulder. Exit code 1 when anything floats (used by the figurine skill).
"""

from __future__ import annotations

import argparse
import sys

import bpy  # noqa: I001  (bpy first: it registers the bmesh module)
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def islands(bm: bmesh.types.BMesh) -> list[list[bmesh.types.BMFace]]:
    seen: set[int] = set()
    out: list[list[bmesh.types.BMFace]] = []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, group = [f], []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            group.append(cur)
            for e in cur.edges:
                for n in e.link_faces:
                    if n.index not in seen:
                        seen.add(n.index)
                        stack.append(n)
        out.append(group)
    return out


def inside(point: Vector, trees: list[BVHTree]) -> bool:
    """Odd number of surface crossings along +z and along +x: the point is inside the closed parts."""
    for direction in (Vector((0.0, 0.0, 1.0)), Vector((1.0, 0.0, 0.0))):
        hits = 0
        for tree in trees:
            origin = point.copy()
            while True:
                hit = tree.ray_cast(origin, direction)
                if hit[0] is None:
                    break
                hits += 1
                origin = hit[0] + direction * 1e-5
        if hits % 2 == 0:
            return False
    return True


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("--tol", type=float, default=0.002)
    ap.add_argument("--min-size", type=float, default=0.03, help="ignore clusters smaller than this (sparks, specks)")
    args = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=args.glb)
    obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    for i, f in enumerate(bm.faces):
        f.index = i
    groups = islands(bm)
    trees, boxes = [], []
    for g in groups:
        verts = {v for f in g for v in f.verts}
        vl = list(verts)
        index = {v: i for i, v in enumerate(vl)}
        tris = [[index[v] for v in f.verts] for f in g if len(f.verts) == 3]
        trees.append(BVHTree.FromPolygons([v.co.copy() for v in vl], tris, epsilon=0.0))
        lo = Vector((min(v.co.x for v in vl), min(v.co.y for v in vl), min(v.co.z for v in vl)))
        hi = Vector((max(v.co.x for v in vl), max(v.co.y for v in vl), max(v.co.z for v in vl)))
        boxes.append((lo, hi, vl))
    n = len(groups)
    parent = list(range(n))

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    tol = args.tol
    for i in range(n):
        lo_i, hi_i, vl_i = boxes[i]
        for j in range(i + 1, n):
            if find(i) == find(j):
                continue
            lo_j, hi_j, vl_j = boxes[j]
            if any(lo_i[k] > hi_j[k] + tol or lo_j[k] > hi_i[k] + tol for k in range(3)):
                continue
            touching = bool(trees[i].overlap(trees[j]))
            if not touching:
                small, big = (vl_i, trees[j]) if len(vl_i) < len(vl_j) else (vl_j, trees[i])
                for v in small[:: max(1, len(small) // 24)]:
                    hit = big.find_nearest(v.co)
                    if hit[0] is not None and hit[3] < tol:
                        touching = True
                        break
            if touching:
                parent[find(i)] = find(j)
    clusters: dict[int, list[int]] = {}
    for i in range(n):
        clusters.setdefault(find(i), []).append(i)
    ranked = sorted(clusters.values(), key=lambda c: -sum(len(groups[i]) for i in c))
    print(f"{args.glb}: {n} parts, {len(ranked)} clusters")
    floating = 0
    for cluster in ranked[1:]:
        pts = [v.co for i in cluster for v in boxes[i][2]]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        size = max(hi - lo)
        if size < args.min_size:
            continue
        main = ranked[0]
        probes = [boxes[cluster[0]][2][0].co, boxes[cluster[-1]][2][-1].co, boxes[cluster[len(cluster) // 2]][2][0].co]
        if all(inside(p, [trees[i] for i in main]) for p in probes):
            continue  # buried in the body (a part inside the solid cannot be seen or fall off)
        floating += 1
        c = (lo + hi) / 2
        # The glTF import is Z-up: -y is the front of the figure, z the height.
        print(f"  FLOATING cluster of {len(cluster)} part(s), size {size:.3f}, centre x={c.x:.3f} y={c.y:.3f} height={c.z:.3f}  box x[{lo.x:.3f},{hi.x:.3f}] y[{lo.y:.3f},{hi.y:.3f}] height[{lo.z:.3f},{hi.z:.3f}]")
    print("OK: every part touches the figure" if not floating else f"{floating} floating cluster(s)")
    return 1 if floating else 0


if __name__ == "__main__":
    raise SystemExit(main())
