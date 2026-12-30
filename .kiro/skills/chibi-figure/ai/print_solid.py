"""One watertight print solid from a display .glb, in millimetres, without touching the display model. Needs `bpy` 5.3.

    $PY ai/print_solid.py statue.glb out.stl [--height 180] [--voxel 0.05] [--adapt 0.12] [--parts parts.json]

Every part (one material = one part) becomes a signed distance grid, all grids are united, one mesh comes out: the inside of every part is filled and nothing floats.
  solid   a closed part, as it is; with `offset` (mm) it is pushed out: a plate thinner than the nozzle would not print
  points  an open or loose part (ribbons, locks, brows): a cloud of points on its surface, each a ball of `points` mm
An example, the figure of generation 17: `ai/print_parts/gen17.json`. A part that the file does not name is judged alone: closed, it is a solid; open, points of 0.12 mm.

parts.json (all keys may be missing; names are the materials of the .glb; heights in mm on the printed figure):
  {"drop": ["lens"], "fill": ["skin"], "solid": ["coat"], "offset": {"sash": 0.2}, "points": {"tassel": 0.32},
   "split": [{"from": "gold", "to": "tassel", "below": 95}, {"from": "cotton", "to": null, "above": 8.05, "fewer": 400}]}
`split` takes the loose pieces of a part that stand wholly `below` or `above` a height (and have `fewer` points than that) into a new part; `null` throws them away.
`fill` closes the holes of a part first. A name may be in `solid` and in `points`: both are united.
"""
import argparse
import json
import sys
import time

import bmesh
import bpy
import mathutils

OPEN_MM = 0.12


def pieces(bm):
    """The faces of each loose piece."""
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, piece = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            piece.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        out.append(piece)
    return out


def load(glb, height):
    """The parts by name of material, in millimetres, standing on their own feet."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    tops = [(o.matrix_world @ mathutils.Vector(c)).z for o in meshes for c in o.bound_box]
    scale = mathutils.Matrix.Scale(height / max(tops), 4)
    parts = {}
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(scale @ o.matrix_world)
        for i in {f.material_index for f in bm.faces}:
            name = o.data.materials[i].name if i < len(o.data.materials) and o.data.materials[i] else o.name
            part = parts.setdefault(name, bmesh.new())
            take(bm, [f for f in bm.faces if f.material_index == i], part)
        bm.free()
    for o in list(bpy.context.scene.objects):
        bpy.data.objects.remove(o)
    for bm in parts.values():
        weld(bm)
    return parts


def take(source, faces, into):
    """Copies faces of one mesh into another."""
    points = {}
    for f in faces:
        ring = [points.get(v) or points.setdefault(v, into.verts.new(v.co)) for v in f.verts]
        try:
            into.faces.new(ring)
        except ValueError:
            pass  # the same face twice


def weld(bm):
    """A .glb cuts a surface at each seam of its texture: joined again, or every part would look open."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.faces.index_update()


def split(parts, rule):
    bm = parts.get(rule["from"])
    if bm is None:
        return print("split: no part", rule["from"])
    taken = []
    for piece in pieces(bm):
        points = {v for f in piece for v in f.verts}
        zs = [v.co.z for v in points]
        if max(zs) < rule.get("below", float("inf")) and min(zs) > rule.get("above", float("-inf")) and len(points) < rule.get("fewer", float("inf")):
            taken.extend(piece)
    if rule.get("to") and taken:
        take(bm, taken, parts.setdefault(rule["to"], bmesh.new()))
        weld(parts[rule["to"]])
    bmesh.ops.delete(bm, geom=taken, context="FACES")
    bm.faces.index_update()
    print("split", rule["from"], "->", rule.get("to"), len(taken), "faces")


def is_closed(bm):
    return len(bm.faces) > 3 and all(len(e.link_faces) == 2 for e in bm.edges)


def united(parts, how, voxel, adapt):
    """The mesh of all parts together, by a tree of geometry nodes."""
    tree = bpy.data.node_groups.new("print", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    new, link = tree.nodes.new, tree.links.new
    union = new("GeometryNodeSDFGridBoolean")
    union.operation = "UNION"
    into = [s for s in union.inputs if s.name in ("Grid", "Grid 2")][-1]
    for name, bm in parts.items():
        bmesh.ops.triangulate(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        source = new("GeometryNodeObjectInfo")
        source.inputs["Object"].default_value = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(source.inputs["Object"].default_value)
        shape = source.outputs["Geometry"]
        solid, offset, ball = how(name, bm)
        print(f"{name}: {'solid' if solid else ''}{f' pushed out {offset}' if solid and offset else ''}{f' points of {ball} mm' if ball else ''}")
        if solid:
            grid = new("GeometryNodeMeshToSDFGrid")
            link(shape, grid.inputs["Mesh"])
            grid.inputs["Voxel Size"].default_value = voxel
            grid.inputs["Band Width"].default_value = int(offset / voxel) + 4 if offset else 3
            if offset:
                push = new("GeometryNodeSDFGridOffset")
                link(grid.outputs[0], push.inputs["Grid"])
                push.inputs["Distance"].default_value = offset
                grid = push
            link(grid.outputs[0], into)
        if ball:
            cloud = new("GeometryNodeDistributePointsOnFaces")
            link(shape, cloud.inputs["Mesh"])
            cloud.inputs["Density"].default_value = 1.0 / (ball * 0.3) ** 2
            grid = new("GeometryNodePointsToSDFGrid")
            link(cloud.outputs["Points"], grid.inputs["Points"])
            grid.inputs["Radius"].default_value = ball
            grid.inputs["Voxel Size"].default_value = voxel
            link(grid.outputs[0], into)
    skin = new("GeometryNodeGridToMesh")
    link(union.outputs[0], skin.inputs["Grid"])
    skin.inputs["Threshold"].default_value = 0.0
    skin.inputs["Adaptivity"].default_value = adapt
    link(skin.outputs[0], new("NodeGroupOutput").inputs[0])
    carrier = bpy.data.objects.new("carrier", bpy.data.meshes.new("carrier"))
    bpy.context.scene.collection.objects.link(carrier)
    carrier.modifiers.new("print", "NODES").node_group = tree
    return bpy.data.meshes.new_from_object(carrier.evaluated_get(bpy.context.evaluated_depsgraph_get()))


def keep_largest(mesh):
    """Only the outer shell: the hollows left inside and what floats are thrown away. How many were, and how many edges are not shared by two faces."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    shells = sorted(pieces(bm), key=lambda p: -abs(sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in p)))
    for piece in shells[1:]:
        points = [v.co for f in piece for v in f.verts]
        print("thrown away:", len(piece), "faces near", tuple(round(sum(p[i] for p in points) / len(points), 1) for i in range(3)))
    bmesh.ops.delete(bm, geom=[f for p in shells[1:] for f in p], context="FACES")
    loose = sum(len(e.link_faces) != 2 for e in bm.edges)
    volume = bm.calc_volume(signed=False) / 1000
    bm.to_mesh(mesh)
    bm.free()
    return len(shells) - 1, loose, volume


def main(argv=None):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("glb")
    ask.add_argument("stl")
    ask.add_argument("--height", type=float, default=180)
    ask.add_argument("--voxel", type=float, default=0.05)
    ask.add_argument("--adapt", type=float, default=0.12, help="0 keeps every voxel, more makes fewer triangles")
    ask.add_argument("--parts", help="what to do with each part, see above")
    a = ask.parse_args(argv)
    rules = {}
    if a.parts:
        with open(a.parts, encoding="utf-8") as f:
            rules = json.load(f)
    began = time.time()
    parts = load(a.glb, a.height)
    print("parts", sorted(parts))
    for name in rules.get("drop", []):
        parts.pop(name, None)
    for rule in rules.get("split", []):
        split(parts, rule)
    for name in set(rules.get("fill", [])) & set(parts):
        bm = parts[name]
        print("filled", name, len(bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)["faces"]), "holes")
    parts = {n: bm for n, bm in parts.items() if bm.faces}
    solids, offsets, points = rules.get("solid", []), rules.get("offset", {}), rules.get("points", {})

    def how(name, bm):
        named = name in solids or name in offsets or name in points
        solid = name in solids or name in offsets or (not named and is_closed(bm))
        return solid, offsets.get(name, 0), points.get(name) or (0 if solid else OPEN_MM)

    mesh = united(parts, how, a.voxel, a.adapt)
    thrown, loose, volume = keep_largest(mesh)
    out = bpy.data.objects.new("print", mesh)
    bpy.context.scene.collection.objects.link(out)
    for o in bpy.context.scene.objects:
        o.select_set(o == out)
    bpy.context.view_layer.objects.active = out
    bpy.ops.wm.stl_export(filepath=a.stl, export_selected_objects=True, ascii_format=False, apply_modifiers=False, global_scale=1.0)
    print(f"{a.stl}: {len(mesh.polygons)} triangles, {volume:.1f} ml, {loose} edges not shared, {thrown} shells thrown away, {time.time() - began:.0f} s")
    if loose:
        print("WARNING: the solid is not closed")
    return {"loose": loose, "thrown": thrown, "volume": volume}


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
