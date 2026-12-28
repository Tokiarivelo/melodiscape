# One watertight print solid from a display glb, in mm, without touching the display model.
# blender-as-module: python print_solid.py -- statue.glb out.stl 180 0.05 0.12
#   args: glb, stl out, height in mm, voxel (mm), adaptivity of the mesh out
# Closed thick parts -> their own SDF; closed thin parts -> SDF pushed out (OFFSET);
# open or loose parts -> SDF of a dense point cloud on the surface (PTS radius).
# All are unioned as SDF grids, so the inside of every part is filled and
# nothing floats. Drop inner cavities afterwards (keep the largest shell).
# The part names below are gen16's materials: rename them for another figure.
import bpy, bmesh, sys, math, mathutils, time
argv = sys.argv[sys.argv.index('--')+1:]
glb, out_stl, height_mm = argv[0], argv[1], float(argv[2])
VOX = float(argv[3]) if len(argv) > 3 else 0.05
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
objs = [o for o in sc.objects if o.type == 'MESH']
for o in objs:
    bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
objs = [o for o in sc.objects if o.type == 'MESH']
H = max((o.matrix_world @ mathutils.Vector(c)).z for o in objs for c in o.bound_box)
K = height_mm / H
def matname(o):
    used = {p.material_index for p in o.data.polygons}
    return o.data.materials[min(used)].name
# apply transforms at mm scale
for o in objs:
    o.data = o.data.copy()
    o.data.transform(mathutils.Matrix.Scale(K, 4) @ o.matrix_world)
    o.matrix_world = mathutils.Matrix.Identity(4)
by = {matname(o): o for o in objs}
print('parts', sorted(by))
# 1) drop lens and lashes
for n in ('lens', 'hair'):
    if n in by: bpy.data.objects.remove(by.pop(n))
# 2) split tassel strands out of gold.001 (loose parts lower than the sash tails)
def split_loose(o, test):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    seen = set(); take = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; part = []; seen.add(f.index)
        while stack:
            g = stack.pop(); part.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        vs = {v for g in part for v in g.verts}
        if test([v.co for v in vs]): take.extend(part)
    bm2 = bmesh.new()
    vmap = {}
    for f in take:
        nv = [vmap.setdefault(v, bm2.verts.new(v.co)) for v in f.verts]
        bm2.faces.new(nv)
    bmesh.ops.delete(bm, geom=list(set(take)), context='FACES')
    bm.to_mesh(o.data); bm.free()
    me = bpy.data.meshes.new(o.name + '_split'); bm2.to_mesh(me); bm2.free()
    ob = bpy.data.objects.new(o.name + '_split', me); sc.collection.objects.link(ob)
    return ob
by['tassel'] = split_loose(by['gold.001'], lambda co: max(c.z for c in co) < 95)
# laces poking out of the trousers: lace bits above the shoe's lace bar (model y > 0.0805 m)
LACE_TOP = 0.0805 * K
lace_cut = split_loose(by['cotton.001'], lambda co: len(co) < 400 and min(c.z for c in co) > LACE_TOP)
bpy.data.objects.remove(lace_cut)
# 3) close open holes on solid parts
for n in ('skin', 'skin.001', 'cotton.001', 'cotton'):
    o = by[n]; bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    edges = [e for e in bm.edges if e.is_boundary]
    r = bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    print('filled', n, len(edges), 'boundary edges ->', len(r['faces']), 'faces')
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
# how each part becomes a level set: ('mesh',) closed solid, ('pts', radius, density per mm2) dilated surface
SOLID = ['coat', 'eye', 'mass.001', 'lacquer.002', 'rubber', 'lacquer.001', 'skin', 'skin.001', 'cotton.001', 'steel', 'coat.001', 'cotton.002', 'cape', 'lacquer', 'chrome', 'gold.001', 'cotton']
# open or loose pieces: a dilated cloud of surface points (radius in mm)
PTS = {'gold.001': 0.13, 'tassel': 0.32, 'cotton': 0.12, 'mass': 0.07, 'hair.001': 0.05, 'gold': 0.10}
# closed but thin pieces: their own level set pushed outwards (mm)
OFFSET = {'lacquer': 0.22, 'chrome': 0.18, 'cape': 0.20, 'coat.001': 0.10, 'cotton.002': 0.12, 'steel': 0.05}
# geometry node tree on a carrier object
ng = bpy.data.node_groups.new('print', 'GeometryNodeTree')
ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
N, L = ng.nodes, ng.links
boolean = N.new('GeometryNodeSDFGridBoolean'); boolean.operation = 'UNION'
grid_in = [s for s in boolean.inputs if s.name in ('Grid', 'Grid 2')][-1]
print('boolean inputs', [s.name for s in boolean.inputs])
def obj_geo(o):
    oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = o; oi.transform_space = 'RELATIVE'
    return oi.outputs['Geometry']
for n, o in by.items():
    if n in SOLID and n not in ('cotton',):
        m = N.new('GeometryNodeMeshToSDFGrid'); L.new(obj_geo(o), m.inputs['Mesh'])
        m.inputs['Voxel Size'].default_value = VOX; m.inputs['Band Width'].default_value = 3
        if n in OFFSET:
            m.inputs['Band Width'].default_value = int(OFFSET[n] / VOX) + 4
            off = N.new('GeometryNodeSDFGridOffset'); L.new(m.outputs[0], off.inputs['Grid'])
            off.inputs['Distance'].default_value = OFFSET[n]
            L.new(off.outputs[0], grid_in)
        else:
            L.new(m.outputs[0], grid_in)
    if n in PTS:
        d = N.new('GeometryNodeDistributePointsOnFaces'); L.new(obj_geo(o), d.inputs['Mesh'])
        r = PTS[n]; d.inputs['Density'].default_value = 1.0 / (r * 0.3) ** 2
        p = N.new('GeometryNodePointsToSDFGrid'); L.new(d.outputs['Points'], p.inputs['Points'])
        p.inputs['Radius'].default_value = r; p.inputs['Voxel Size'].default_value = VOX
        L.new(p.outputs[0], grid_in)
tm = N.new('GeometryNodeGridToMesh'); L.new(boolean.outputs[0], tm.inputs['Grid'])
tm.inputs['Threshold'].default_value = 0.0; tm.inputs['Adaptivity'].default_value = float(argv[4]) if len(argv) > 4 else 0.0
go = N.new('NodeGroupOutput'); L.new(tm.outputs[0], go.inputs[0])
me = bpy.data.meshes.new('carrier'); car = bpy.data.objects.new('carrier', me); sc.collection.objects.link(car)
mod = car.modifiers.new('print', 'NODES'); mod.node_group = ng
t = time.time()
dg = bpy.context.evaluated_depsgraph_get(); ev = car.evaluated_get(dg)
res = bpy.data.meshes.new_from_object(ev)
print('evaluated in', round(time.time() - t), 's; verts', len(res.vertices), 'faces', len(res.polygons))
out = bpy.data.objects.new('statue_print', res); sc.collection.objects.link(out)
for o in list(sc.objects):
    o.select_set(o == out)
bpy.context.view_layer.objects.active = out
bpy.ops.wm.stl_export(filepath=out_stl, export_selected_objects=True, ascii_format=False, apply_modifiers=False, global_scale=1.0)
print('wrote', out_stl)
