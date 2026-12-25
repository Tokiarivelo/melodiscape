"""Files of a figure: GLB (vertex colours), and one closed volume for a 3D printer (STL in mm).

~/.venvs/bpy/bin/python -m morpho.export FIGURE.blend OUT.glb [--decimate 0.5]        (from ai/)
~/.venvs/bpy/bin/python -m morpho.export FIGURE.blend OUT.stl --height-mm 120          (strand hair replaced by hair.printed)
"""
import argparse

import bpy  # noqa: I001
import numpy as np


def close(o):
    """Caps the openings of a part (a sleeve or a neck cut off inside another part): a voxel remesh turns an open part into
    lace. Returns how many edges stay open."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    e = [x for x in bm.edges if x.is_boundary]
    if e:
        bmesh.ops.holes_fill(bm, edges=e, sides=0)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
    left = sum(x.is_boundary for x in bm.edges)
    bm.free()
    if left:
        print("WARNING %s: %d edges still open" % (o.name, left))
    return left


def outer_shell(v, q):
    """The largest connected shell (pockets closed inside the body are of no use to a printer) and its open edges."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([q[:, [i, (i + 1) % q.shape[1]]] for i in range(q.shape[1])])
    _, lab = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v),) * 2), directed=False)
    big = np.bincount(lab).argmax()
    # a pocket has a negative volume (its faces look inward); a positive one is a part that touches nothing and would be lost
    tri = np.concatenate([q[:, [0, i, i + 1]] for i in range(1, q.shape[1] - 1)])
    p = v.astype(np.float64)
    vol = np.bincount(lab[tri[:, 0]], np.einsum("ij,ij->i", p[tri[:, 0]], np.cross(p[tri[:, 1]], p[tri[:, 2]])) / 6, minlength=lab.max() + 1)
    vol = vol * np.sign(vol[big])
    for k in np.flatnonzero((vol > 1e-5 * vol[big]) & (np.arange(len(vol)) != big)):
        w = p[lab == k]
        print("WARNING loose part lost: %.2f %% of the volume, from %s to %s" % (100 * vol[k] / vol[big], np.round(w.min(0)), np.round(w.max(0))))
        if vol[k] > 1e-3 * vol[big]:
            raise SystemExit("no print file: a part as large as an ear touches nothing")
    keep = lab == big
    q = (np.cumsum(keep) - 1)[q[keep[q[:, 0]]]]
    e = np.sort(np.concatenate([q[:, [i, (i + 1) % q.shape[1]]] for i in range(q.shape[1])]), 1)
    _, n = np.unique(e[:, 0].astype(np.int64) * len(v) + e[:, 1], return_counts=True)
    return v[keep], q, int((n != 2).sum()), float(keep.mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("out")
    ap.add_argument("--decimate", type=float, default=1.0)
    ap.add_argument("--height-mm", type=float, default=120)
    ap.add_argument("--voxel", type=float, help="figure units; default: the height / 610, 0.2 mm on a 120 mm print")
    a = ap.parse_args()
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    if a.out.endswith(".stl"):
        import importlib
        from . import figure, hair
        names = [o.name for o in obs]
        for o in list(obs):
            if o.name in ("curls", "hair_mass") or o.name.startswith("lashes"):
                bpy.data.objects.remove(o)
        if any(n == "curls" for n in names):
            who = bpy.context.scene.get("cast")          # another character: its own hairline and proportions
            m = who and importlib.import_module(".cast." + who, __package__)
            place = getattr(m, "HAIR_AT", m.place) if who else figure.to_figure          # HAIR_AT: a cast member whose hair is bent with its head
            v, f = hair.printed()
            figure.add("hair_print", place(v), f, (0, 0, 0), "mass")
        obs = [o for o in bpy.data.objects if o.type == "MESH"]
        for o in obs:
            close(o)
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.data.remesh_voxel_size = a.voxel or max(o.dimensions.z / 610, 0.5)
        o.data.remesh_voxel_adaptivity = 0
        bpy.ops.object.voxel_remesh()
        me = o.data
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        q = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", q)
        v, q = v.reshape(-1, 3), q.reshape(-1, 4)            # a voxel remesh is all quads
        v, q, bad, share = outer_shell(v, q)
        z = v[:, 2]
        v = (v - [0, 0, z.min()]) * (a.height_mm / (z.max() - z.min()))
        bpy.data.objects.remove(o)
        o = figure.add("print", v, q, (0.5, 0.5, 0.5), "mass")
        o.select_set(True)
        print("print volume: %d quads, %.1f %% of the surface in one piece, %d edges not shared by two faces, %s mm" % (len(q), 100 * share, bad, np.round(np.ptp(v, 0), 1)))
        bpy.ops.wm.stl_export(filepath=a.out, export_selected_objects=True)
        return
    from mathutils import Matrix, Vector
    floor = min((o.matrix_world @ Vector(c)).z for o in obs for c in o.bound_box)
    for o in obs:
        if a.decimate < 1 and o.name not in ("curls",) and not o.name.startswith("lashes") and len(o.data.polygons) > 20000:
            m = o.modifiers.new("d", "DECIMATE")
            m.ratio = max(a.decimate, 0.5 if o.name != "plinth" else 0.3) if o.name.startswith(("head", "eye", "plinth")) else a.decimate   # the face's colour lives on its vertices
        o.matrix_world = Matrix.Scale(0.001, 4) @ Matrix.Translation((0, 0, -floor))
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=a.out, export_apply=True, use_selection=True, export_vertex_color="MATERIAL", export_texcoords=False,
                              export_animations=False)
    from .outward import no_veil, turn_out
    print("%d parts turned out, %d veils off" % (len(turn_out(a.out)), no_veil(a.out)))


if __name__ == "__main__":
    main()
