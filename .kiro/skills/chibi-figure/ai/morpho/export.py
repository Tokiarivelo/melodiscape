"""Files of a figure: GLB (vertex colours), and one closed volume for a 3D printer (STL in mm).

~/.venvs/bpy/bin/python -m morpho.export FIGURE.blend OUT.glb [--decimate 0.5]        (from ai/)
~/.venvs/bpy/bin/python -m morpho.export FIGURE.blend OUT.stl --height-mm 120          (strand hair replaced by hair.printed)
"""
import argparse

import bpy  # noqa: I001
import numpy as np


def outer_shell(v, q):
    """The largest connected shell (pockets closed inside the body are of no use to a printer) and its open edges."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([q[:, [i, (i + 1) % q.shape[1]]] for i in range(q.shape[1])])
    _, lab = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v),) * 2), directed=False)
    keep = lab == np.bincount(lab).argmax()
    q = (np.cumsum(keep) - 1)[q[keep[q[:, 0]]]]
    e = np.sort(np.concatenate([q[:, [i, (i + 1) % q.shape[1]]] for i in range(q.shape[1])]), 1)
    _, n = np.unique(e[:, 0].astype(np.int64) * len(v) + e[:, 1], return_counts=True)
    return v[keep], q, int((n != 2).sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("out")
    ap.add_argument("--decimate", type=float, default=1.0)
    ap.add_argument("--height-mm", type=float, default=120)
    ap.add_argument("--voxel", type=float, default=1.3)
    a = ap.parse_args()
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    if a.out.endswith(".stl"):
        from . import figure, hair
        for o in list(obs):
            if o.name in ("curls", "hair_mass") or o.name.startswith("lashes"):
                bpy.data.objects.remove(o)
        v, f = hair.printed()
        figure.add("hair_print", figure.to_figure(v), f, (0, 0, 0), "mass")
        obs = [o for o in bpy.data.objects if o.type == "MESH"]
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.data.remesh_voxel_size = a.voxel
        o.data.remesh_voxel_adaptivity = 0
        bpy.ops.object.voxel_remesh()
        me = o.data
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        q = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", q)
        v, q = v.reshape(-1, 3), q.reshape(-1, 4)            # a voxel remesh is all quads
        v, q, bad = outer_shell(v, q)
        z = v[:, 2]
        v = (v - [0, 0, z.min()]) * (a.height_mm / (z.max() - z.min()))
        bpy.data.objects.remove(o)
        o = figure.add("print", v, q, (0.5, 0.5, 0.5), "mass")
        o.select_set(True)
        print("print volume: %d quads, %d edges not shared by two faces, %s mm" % (len(q), bad, np.round(np.ptp(v, 0), 1)))
        bpy.ops.wm.stl_export(filepath=a.out, export_selected_objects=True)
        return
    from mathutils import Matrix
    for o in obs:
        if a.decimate < 1 and o.name not in ("curls",) and not o.name.startswith("lashes") and len(o.data.polygons) > 20000:
            m = o.modifiers.new("d", "DECIMATE")
            m.ratio = max(a.decimate, 0.5) if o.name.startswith(("head", "eye")) else a.decimate   # the face's colour lives on its vertices
        o.matrix_world = Matrix.Scale(0.001, 4) @ Matrix.Translation((0, 0, 92))
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=a.out, export_apply=True, use_selection=True, export_vertex_color="MATERIAL", export_texcoords=False,
                              export_animations=False)


if __name__ == "__main__":
    main()
