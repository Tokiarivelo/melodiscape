"""Machines in pieces (headless Blender): every piece is its own node, with where it comes from, what turns it home and how it runs once in place.

The stage of the web app (`apps/web/src/xr/making/machine.ts`) reads the extras of each node:
- `chapter`, `order`: when it comes; `from`: way it comes from, in heights of the machine; `spin`: turns about its axis on the way (a screw, a wheel);
- `run`: how it moves in the finished machine: {"how": "turn"|"swing"|"slide"|"hand", "axis": [x, y, z], "ratio": turns for one turn of the driver, "phase": ..}.
Vectors in the extras are in the axes of the file (Y up, front +Z); everything here is modelled in Blender's (Z up, front -Y). The origin of a node is
the point it turns about. Materials are names only: the app gives each its matter (`metals.ts`).
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable, Sequence

# isort: off
import bpy  # before bmesh: the module bmesh exists only once bpy is loaded
import bmesh
from mathutils import Matrix, Vector
# isort: on

TAU = 2 * math.pi
Point = Sequence[float]

COLOURS = {
    "brass": (0.88, 0.58, 0.25), "rose": (0.86, 0.47, 0.32), "steel": (0.62, 0.64, 0.68), "blued": (0.03, 0.065, 0.2), "plate": (0.1, 0.108, 0.13),
    "dark": (0.022, 0.024, 0.03), "ruby": (0.55, 0.004, 0.03), "glass": (0.6, 0.7, 0.75), "wood": (0.23, 0.085, 0.03), "enamel": (0.85, 0.83, 0.77),
    "ink": (0.01, 0.01, 0.014), "leather": (0.16, 0.06, 0.025), "thread": (0.7, 0.6, 0.45), "rubber": (0.02, 0.02, 0.022), "coat": (0.42, 0.01, 0.015),
    "cream": (0.8, 0.74, 0.6), "iron": (0.12, 0.125, 0.135), "copper": (0.85, 0.36, 0.2), "chrome": (0.8, 0.82, 0.85), "lamp": (1.0, 0.9, 0.7), "tail": (0.8, 0.01, 0.01),
    "alloy": (0.55, 0.57, 0.6), "exhaust": (0.45, 0.4, 0.36),
}


def clear() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def matter(name: str) -> bpy.types.Material:
    found = bpy.data.materials.get(name)
    if found:
        return found
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    node = made.node_tree.nodes["Principled BSDF"]
    node.inputs["Base Color"].default_value = (*COLOURS[name], 1)
    node.inputs["Metallic"].default_value = float(name in ("brass", "rose", "steel", "blued", "plate", "copper", "chrome", "alloy", "exhaust", "iron"))
    node.inputs["Roughness"].default_value = 0.35
    return made


# --- meshes (Blender axes) -------------------------------------------------------------------------------------------------------------------------

def outline(loops: Iterable[Sequence[Point]], thick: float, bevel: float, name: str) -> bpy.types.Object:
    """A plate cut along closed outlines in the x, y plane (inner ones are holes), centred on z = 0, its edges rounded."""
    curve = bpy.data.curves.new("cut", "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH"
    curve.extrude, curve.bevel_depth, curve.bevel_resolution = max(thick / 2 - bevel, 0), bevel, 1
    curve.offset = -bevel
    for loop in loops:
        line = curve.splines.new("POLY")
        line.points.add(len(loop) - 1)
        for p, q in zip(line.points, loop, strict=True):
            p.co = (q[0], q[1], 0, 1)
        line.use_cyclic_u = True
    return _mesh(curve, name)


def _mesh(data, name: str) -> bpy.types.Object:
    held = bpy.data.objects.new("held", data)
    bpy.context.scene.collection.objects.link(held)
    mesh = bpy.data.meshes.new_from_object(held.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(held)
    mesh.materials.clear()
    mesh.materials.append(matter(name))
    made = bpy.data.objects.new("piece", mesh)
    bpy.context.scene.collection.objects.link(made)
    return made


def text(words: str, size: float, thick: float, bevel: float, name: str) -> bpy.types.Object:
    curve = bpy.data.curves.new("text", "FONT")
    curve.body, curve.size, curve.align_x, curve.align_y = words, size, "CENTER", "CENTER"
    curve.extrude, curve.bevel_depth = thick / 2, bevel
    curve.resolution_u = 3
    return _mesh(curve, name)


def lathe(profile: Sequence[Point], name: str, sides: int = 48, closed: bool = False) -> bpy.types.Object:
    """Turned about z: `(radius, height)` from the bottom up along the outside."""
    mesh = bmesh.new()
    rings = [[mesh.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in (TAU * i / sides for i in range(sides))] if r > 1e-7 else [mesh.verts.new((0, 0, z))] for r, z in profile]
    pairs = list(zip(rings, rings[1:], strict=False)) + ([(rings[-1], rings[0])] if closed else [])
    for a, b in pairs:
        for i in range(sides):
            j = (i + 1) % sides
            quad = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            quad = [v for k, v in enumerate(quad) if v not in quad[:k]]
            if len(quad) > 2:
                mesh.faces.new(quad)
    return _done(mesh, name)


def tube(path: Sequence[Point], radius: float | Sequence[float], name: str, sides: int = 12, closed: bool = False, wide: float = 1.0) -> bpy.types.Object:
    """A wire along a path; `wide` flattens it into a band (its width along z times this)."""
    pts = [Vector(p) for p in path]
    n = len(pts)
    mesh = bmesh.new()
    rings = []
    side = None
    for i, p in enumerate(pts):
        ahead = (pts[(i + 1) % n] if closed or i < n - 1 else p) - (pts[i - 1] if closed or i else p)
        ahead.normalize()
        if side is None:
            side = ahead.cross(Vector((0, 0, 1)))
            if side.length < 1e-3:
                side = Vector((1, 0, 0))
        side = (side - ahead * side.dot(ahead)).normalized()
        up = ahead.cross(side)
        r = radius if isinstance(radius, (int, float)) else radius[i]
        rings.append([mesh.verts.new(p + side * math.cos(TAU * k / sides) * r + up * math.sin(TAU * k / sides) * r * wide) for k in range(sides)])
    for a, b in list(zip(rings, rings[1:], strict=False)) + ([(rings[-1], rings[0])] if closed else []):
        for k in range(sides):
            mesh.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    if not closed:
        mesh.faces.new(rings[0][::-1])
        mesh.faces.new(rings[-1])
    return _done(mesh, name)


def box(size: Point, name: str, bevel: float = 0.0, segments: int = 2) -> bpy.types.Object:
    mesh = bmesh.new()
    bmesh.ops.create_cube(mesh, size=1, matrix=Matrix.Diagonal((*size, 1)))
    if bevel:
        bmesh.ops.bevel(mesh, geom=mesh.edges[:], offset=bevel, segments=segments, profile=0.5, affect="EDGES")
    return _done(mesh, name)


def _done(mesh: bmesh.types.BMesh, name: str) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces[:])
    data = bpy.data.meshes.new("piece")
    mesh.to_mesh(data)
    mesh.free()
    data.materials.append(matter(name))
    made = bpy.data.objects.new("piece", data)
    bpy.context.scene.collection.objects.link(made)
    return made


def moved(o: bpy.types.Object, at: Point = (0, 0, 0), turn: Point = (0, 0, 0), scale: float | Point = 1.0) -> bpy.types.Object:
    """Turn in degrees about x, then y, then z, then the move; baked in the mesh."""
    s = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X") @ Matrix.Diagonal((*s, 1))
    o.data.transform(m)
    if m.determinant() < 0:
        o.data.flip_normals()
    return o


def joined(*parts: bpy.types.Object) -> bpy.types.Object:
    """Several solids that are one piece."""
    first, *rest = parts
    mesh = bmesh.new()
    slots: list[str] = []
    for part in parts:
        names = [m.name for m in part.data.materials]
        for n in names:
            if n not in slots:
                slots.append(n)
        before = len(mesh.faces)
        mesh.from_mesh(part.data)
        mesh.faces.ensure_lookup_table()
        for face in mesh.faces[before:]:
            face.material_index = slots.index(names[face.material_index])
    data = first.data
    mesh.to_mesh(data)
    mesh.free()
    data.materials.clear()
    for n in slots:
        data.materials.append(matter(n))
    for part in rest:
        bpy.data.objects.remove(part)
    return first


# --- parts of clocks and engines -------------------------------------------------------------------------------------------------------------------

def ring_path(r: float, n: int = 48, a0: float = 0, a1: float = TAU) -> list[tuple[float, float]]:
    return [(r * math.cos(a), r * math.sin(a)) for a in (a0 + (a1 - a0) * i / n for i in range(n if abs(a1 - a0 - TAU) < 1e-6 else n + 1))]


def spokes(root: float, hub: float, count: int, wide: float, n: int = 10) -> list[list[tuple[float, float]]]:
    """Holes between the spokes of a wheel."""
    holes = []
    for s in range(count):
        mid, half = TAU * (s + 0.5) / count, math.pi / count
        a, b = half - math.asin(min(0.9, wide / 2 / root)), max(0.05, half - math.asin(min(0.9, wide / 2 / hub)))
        holes.append([(root * math.cos(mid - a + 2 * a * i / n), root * math.sin(mid - a + 2 * a * i / n)) for i in range(n + 1)]
                     + [(hub * math.cos(mid + b - 2 * b * i / 5), hub * math.sin(mid + b - 2 * b * i / 5)) for i in range(6)])
    return holes


def wheel(teeth: int, module: float, thick: float, name: str, arms: int = 5, bore: float = 0.0) -> bpy.types.Object:
    """A clock wheel, a tooth at angle 0, its axis z. Pitch radius: `module * teeth / 2`."""
    pitch, step = module * teeth / 2, TAU / teeth
    tip, root = pitch + 0.95 * module, pitch - 1.2 * module
    rim = []
    for i in range(teeth):
        for a, r in ((-0.27, root), (-0.24, pitch - 0.3 * module), (-0.2, pitch), (-0.13, pitch + 0.6 * module), (-0.05, tip), (0.05, tip), (0.13, pitch + 0.6 * module), (0.2, pitch), (0.24, pitch - 0.3 * module), (0.27, root)):
            t = (i + a) * step
            rim.append((r * math.cos(t), r * math.sin(t)))
    loops = [rim]
    if arms:
        loops += spokes(root - 2.2 * module, max(0.2 * pitch, 2.5 * module), arms, 2.0 * module)
    if bore:
        loops.append(ring_path(bore, 24))
    return outline(loops, thick, min(0.18 * module, 0.18 * thick), name)


def escape_wheel(teeth: int, radius: float, thick: float, name: str) -> bpy.types.Object:
    """Pointed teeth that lean forward, thin arms."""
    rim = []
    step = TAU / teeth
    for i in range(teeth):
        for a, r in ((0.0, 0.8), (0.55, 0.99), (0.6, 1.0), (0.64, 0.99), (0.7, 0.82), (0.8, 0.79)):
            t = (i + a) * step
            rim.append((radius * r * math.cos(t), radius * r * math.sin(t)))
    return outline([rim, *spokes(0.68 * radius, 0.18 * radius, 5, 0.1 * radius)], thick, 0.1 * thick, name)


def screw(r: float, long: float, name: str = "blued") -> bpy.types.Object:
    """Its head up along z with a slot, the shank down; the top of what it holds is z = 0."""
    slot = outline([[(r * 0.99 * math.cos(a), r * 0.99 * math.sin(a)) for a in (s + (e - s) * i / 14 for i in range(15))] for s, e in ((0.17, math.pi - 0.17), (math.pi + 0.17, TAU - 0.17))], 0.22 * r, 0.05 * r, name)
    return joined(lathe([(0, 0), (r, 0), (r, 0.36 * r), (0.98 * r, 0.42 * r), (0, 0.42 * r)], name, 28), moved(slot, (0, 0, 0.52 * r)), lathe([(0, -long), (0.42 * r, -long + 0.2 * r), (0.48 * r, 0), (0, 0)], name, 16))


def jewel(r: float) -> bpy.types.Object:
    """A ruby in its gold setting, seen from +z."""
    return joined(lathe([(0.22 * r, 0.0), (0.62 * r, 0.0), (0.66 * r, 0.12 * r), (0.5 * r, 0.2 * r), (0.22 * r, 0.05 * r)], "ruby", 28), lathe([(0.62 * r, -0.05 * r), (r, -0.05 * r), (r, 0.16 * r), (0.86 * r, 0.22 * r), (0.66 * r, 0.14 * r)], "brass", 32))


def spiral(r0: float, r1: float, turns: float, wire: float, high: float, name: str, per: int = 40) -> bpy.types.Object:
    """A flat spring; its band stands along z."""
    n = int(turns * per)
    return tube([((r0 + (r1 - r0) * i / n) * math.cos(TAU * turns * i / n), (r0 + (r1 - r0) * i / n) * math.sin(TAU * turns * i / n), 0) for i in range(n + 1)], wire, name, 6, wide=high / wire)


# --- the machine -----------------------------------------------------------------------------------------------------------------------------------

class Machine:
    """The pieces of one machine, in the order they come."""

    def __init__(self, name: str, chapters: Sequence[tuple[str, float]], height: float, **told) -> None:
        self.name, self.chapters, self.height = name, [c for c, _ in chapters], height
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.root["machine"] = json.dumps({"chapters": [{"id": c, "weight": w} for c, w in chapters], "height": height, **told})
        self.count = 0

    def add(self, name: str, o: bpy.types.Object, chapter: str, at: Point = (0, 0, 0), turn: Point = (0, 0, 0), come: Point = (0, 0, 0.8), spin: float = 0.0, axis: Point = (0, 0, 1), run: dict | None = None,
            parent: bpy.types.Object | None = None, wait: float = 0.0) -> bpy.types.Object:
        """`at` and `turn` place the piece; `come` is the way it comes from; `axis` (of the piece before `turn`) is what it spins and runs about; `wait` keeps it after the pieces that follow."""
        o.data.set_sharp_from_angle(angle=math.radians(32))
        for face in o.data.polygons:
            face.use_smooth = True
        o.name = o.data.name = name
        o.parent = parent or self.root
        rotation = Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X")
        # The turn is baked in the mesh: a node only has a place, its axis is told in the axes of the machine.
        o.data.transform(rotation)
        o.location = at
        way = rotation @ Vector(axis)
        self.count += 1
        told = {"chapter": self.chapters.index(chapter), "order": self.count + wait, "from": _axes(come), "axis": _axes(way), "spin": spin}
        if run:
            told["run"] = {k: (_axes(v) if k == "along" else v) for k, v in run.items()}
        o["piece"] = json.dumps(told)
        return o

    def export(self, path: str) -> None:
        tris = sum(len(p.vertices) - 2 for o in self.root.children_recursive for p in o.data.polygons)
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_extras=True, export_yup=True, export_apply=False, export_animations=False, export_texcoords=False, export_materials="EXPORT")
        print(self.name, len(self.root.children_recursive), "pieces", tris, "triangles")


def _axes(v: Point) -> list[float]:
    return [round(float(v[0]), 4), round(float(v[2]), 4), round(-float(v[1]), 4)]
