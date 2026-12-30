"""The skin of the light body laid flat on one picture (Blender: `bpy`)."""
import numpy as np

SHARP = 62                                                                              # degrees between two faces of one patch
MARGIN = 0.0022
SHAPE = "AABB"                                                                          # finer shapes fill the picture no better here, and take forty times as long


def islands(f, uv):
    """The patch of each face: faces that share a point and its place on the picture."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components

    _, one = np.unique(np.c_[f.reshape(-1, 1), np.round(uv.reshape(-1, 2) * 1e6).astype(np.int64)], axis=0, return_inverse=True)
    one = one.reshape(-1, 3)
    n = one.max() + 1
    a = np.concatenate([one[:, 0], one[:, 1]])
    b = np.concatenate([one[:, 1], one[:, 2]])
    return connected_components(sp.coo_matrix((np.ones(len(a)), (a, b)), (n, n)), directed=False)[1][one[:, 0]]


def unwrap(v, f, room):
    """(faces, 3, 2) places between 0 and 1. room: how much larger than its true size each face is drawn."""
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    used, g = np.unique(f, return_inverse=True)
    g = g.reshape(-1, 3)
    me = bpy.data.meshes.new("light")
    me.from_pydata(v[used].tolist(), [], g.tolist())
    if len(me.polygons) != len(f):
        raise RuntimeError("Blender dropped faces")
    o = bpy.data.objects.new("light", me)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    me.uv_layers.new(name="uv")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(SHARP), island_margin=0.0, area_weight=0.6, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers["uv"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2).astype(float)
    k = room[:, None, None]
    patch = islands(g, uv)
    n = patch.max() + 1
    mid = np.stack([np.bincount(patch, uv[..., i].mean(1), n) for i in (0, 1)], 1) / np.bincount(patch, minlength=n)[:, None]
    uv = mid[patch][:, None] + (uv - mid[patch][:, None]) * k
    me.uv_layers["uv"].data.foreach_set("uv", uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=MARGIN, shape_method=SHAPE)
    bpy.ops.object.mode_set(mode="OBJECT")
    out = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers["uv"].data.foreach_get("uv", out)
    return out.reshape(-1, 3, 2).astype(float), n
