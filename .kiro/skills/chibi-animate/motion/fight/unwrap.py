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


def covering(uv):
    """Pairs of triangles of one patch that lie over each other on the picture (sharing an edge is not covering)."""
    n = len(uv)
    lo, hi = uv.min(1), uv.max(1)
    a, b = np.nonzero(np.triu((lo[:, None] < hi[None]).all(-1) & (lo[None] < hi[:, None]).all(-1), 1)) if n > 1 else (np.zeros(0, int),) * 2
    side = uv[:, [1, 2, 0]] - uv
    out = np.stack([side[..., 1], -side[..., 0]], -1)
    out /= np.linalg.norm(out, axis=-1, keepdims=True) + 1e-15
    area = np.abs(side[:, 0, 0] * side[:, 1, 1] - side[:, 0, 1] * side[:, 1, 0])
    slack = 0.02 * np.sqrt(np.minimum(area[a], area[b]))
    apart = np.zeros(len(a), bool)
    for one in (a, b):
        for k in range(3):
            x, y = (np.einsum("nkd,nd->nk", uv[q], out[one, k]) for q in (a, b))
            apart |= np.minimum(x.max(1), y.max(1)) - np.maximum(x.min(1), y.min(1)) <= slack
    return a[~apart], b[~apart]


def unfold(f, uv):
    """A patch that comes back over itself (the fold between a sleeve and its side) gave two cloths one place on the picture, and one took the colour of the other: it is cut into pieces that lie flat. Returns (uv, pieces cut off)."""
    uv, patch, cut = uv.copy(), islands(f, uv), 0
    wide = np.ptp(uv.reshape(-1, 2), axis=0).max() + 1
    order = np.argsort(patch, kind="stable")
    for mine in np.split(order, np.flatnonzero(np.diff(patch[order])) + 1):
        a, b = covering(uv[mine])
        if not len(a):
            continue
        over = [set() for _ in mine]
        for i, j in zip(a.tolist(), b.tolist()):
            over[i].add(j)
            over[j].add(i)
        edges = {}
        for i, t in enumerate(f[mine].tolist()):
            for k in range(3):
                edges.setdefault(tuple(sorted((t[k], t[k - 1]))), []).append(i)
        beside = [set() for _ in mine]
        for q in edges.values():
            for i in q:
                beside[i].update(q)
        left = set(range(len(mine)))
        size = np.linalg.norm(np.cross(*(np.c_[uv[mine][:, k] - uv[mine][:, 0], np.zeros(len(mine))] for k in (1, 2))), axis=1)
        first = True
        while left:
            seed = max(left, key=lambda i: size[i])
            piece, todo, shut = {seed}, [seed], set(over[seed])
            while todo:
                for j in sorted(beside[todo.pop(0)]):
                    if j in left and j not in piece and j not in shut:
                        piece.add(j)
                        shut |= over[j]
                        todo.append(j)
            left -= piece
            if not first:
                cut += 1
                uv[mine[sorted(piece)]] += cut * wide                                 # elsewhere: the packing lays it down again
            first = False
    return uv, cut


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
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers["uv"].data.foreach_get("uv", uv)
    uv, _ = unfold(g, uv.reshape(-1, 3, 2).astype(float))
    me.uv_layers["uv"].data.foreach_set("uv", uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode="EDIT")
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
