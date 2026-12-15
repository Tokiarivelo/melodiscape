"""Colour an untextured multi-view shape from its reference photos (spec 19, phase G3 colouring; bpy).

~/.venvs/bpy/bin/python pipeline/modules/paint_views.py MODEL OUT --front-az DEG
    --view ID=CUT.png@REL_AZ@EL[@TOP] [--view …] [--search-az 6] [--search-el 6] [--name doom] [--tex 2048]
    [--power 3] [--erode 3] [--finish rubber|figurine] [--height-mm 120]

MODEL is upright (Z up, feet at z = 0, 3.4 high: `ai/inspect_mesh.py`'s `oriented.ply`); REL_AZ / EL are the
reference's camera relative to the figure's front, as `ai/qa_views.py` fitted them (`qa.json`, `views.ref_*`), on
the same rig (target z 1.6, distance 8, lens 62). TOP (optional, 0-1) marks a partial view, such as a sheet's head
panel cut at the chest: only the model above TOP × its height is matched to the photo (the panel's lower edge is a
frame cut, not an outline), and parts below it project outside the photo, so they are not painted by it.

1. Register each photo: around the given camera (±search, 2° then 1°), the model's silhouette is rasterised and the
   photo's figure matched by scale (0.8-1.2) and offset with an FFT cross-correlation of the masks; best IoU wins.
   A cut-out that lost part of the figure (Doom's rear lost its legs) still registers: the shift search slides it
   to where it fits. `check_<id>.png` shows the photo with the registered model outline.
2. Weight per vertex and view: visible from the camera (ray cast) × facing^power × inside the photo's eroded alpha.
   Where several views see a vertex, only those within `--winner` of the best (weight × photo resolution) count:
   two drawings of a sheet never agree exactly, and their average doubles the eyes and mouth.
3. Each view becomes a UV map + weight attribute + image; vertices no view sees take a colour diffused over the
   mesh from the seen ones (fill attribute). Blend = Σ wᵢ·photoᵢ + w_fill·fill, weights normalised per vertex.
4. Smart UV, bake to one texture (gutter filled), soft vinyl finish; export `<name>.glb`, `<name>_<mm>mm.stl`,
   `<name>.blend`, `paint.json` (registration and coverage per view).
"""

import argparse
import json
import math
import os
import sys

import bpy  # noqa: I001  (bpy before bmesh)
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage, sparse

TARGET_Z, DIST, LENS, SENSOR = 1.6, 8.0, 62.0, 36.0
WORK_H = 360            # registration raster height (px)


def _is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def parse_view(text):
    """`ID=PATH@REL_AZ@EL[@TOP]` → (id, path, rel_az, el, top); top 0 = whole figure."""
    ident, rest = text.split("=", 1)
    parts = rest.rsplit("@", 3)
    if len(parts) == 4 and all(map(_is_number, parts[1:])):
        return ident, parts[0], float(parts[1]), float(parts[2]), float(parts[3])
    path, az, el = rest.rsplit("@", 2)
    return ident, path, float(az), float(el), 0.0


def cam_frame(az_deg, el_deg):
    a, e = math.radians(az_deg), math.radians(el_deg)
    t = np.array([0.0, 0.0, TARGET_Z])
    loc = t + DIST * np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    fwd = (t - loc) / np.linalg.norm(t - loc)
    right = np.cross(fwd, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return loc, fwd, right, up


def project(co, frame):
    """Image-plane coordinates (x right, y down), in focal units; depth along the view."""
    loc, fwd, right, up = frame
    d = co - loc
    z = d @ fwd
    f = LENS / SENSOR
    return np.stack([f * (d @ right) / z, -f * (d @ up) / z], 1), z


def raster(xy, shape, dilate=2):
    h, w = shape
    m = np.zeros(shape, bool)
    xi, yi = np.round(xy[:, 0]).astype(int), np.round(xy[:, 1]).astype(int)
    ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
    m[yi[ok], xi[ok]] = True
    if dilate:
        m = ndimage.binary_dilation(m, iterations=dilate)
    return ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=2))


def best_shift(model_m, photo_m):
    """IoU-maximising integer shift of model_m onto photo_m (same shape), by FFT cross-correlation."""
    fa = np.fft.rfft2(photo_m.astype(np.float32))
    fb = np.fft.rfft2(model_m.astype(np.float32))
    inter = np.fft.irfft2(fa * np.conj(fb), s=photo_m.shape)
    union = photo_m.sum() + model_m.sum() - inter
    iou = inter / np.maximum(union, 1)
    k = np.unravel_index(np.argmax(iou), iou.shape)
    dy, dx = [(v if v <= n // 2 else v - n) for v, n in zip(k, photo_m.shape)]
    return float(iou[k]), dx, dy


def register(co, photo_alpha, az, el, search_az, search_el):
    """Camera and similarity (s, ox, oy: photo px = s·plane + o) that best overlay the model on the photo."""
    H, W = photo_alpha.shape
    k = WORK_H / H
    small = np.asarray(Image.fromarray(photo_alpha.astype(np.uint8) * 255).resize(
        (max(1, round(W * k)), WORK_H), Image.Resampling.BILINEAR)) > 127
    pad = np.zeros((small.shape[0] * 2, small.shape[1] * 2), bool)
    py0, px0 = small.shape[0] // 2, small.shape[1] // 2
    pad[py0:py0 + small.shape[0], px0:px0 + small.shape[1]] = small
    ys, _ = np.nonzero(small)
    fig_h = ys.max() - ys.min() + 1
    best = (-1.0,)

    def trial(a_, e_, scales):
        nonlocal best
        xy, _ = project(co, cam_frame(a_, e_))
        span = np.ptp(xy[:, 1])
        for f in scales:
            s = f * fig_h / span
            p = (xy - xy.min(0)) * s
            if p[:, 0].max() >= pad.shape[1] or p[:, 1].max() >= pad.shape[0]:
                continue
            m = raster(p, pad.shape)
            iou, dx, dy = best_shift(m, pad)
            if iou > best[0]:
                # photo px = ((xy - min) * s + shift - pad offset) / k
                best = (iou, a_, e_, s / k, (dx - px0 - xy.min(0)[0] * s) / k, (dy - py0 - xy.min(0)[1] * s) / k)

    scales = np.arange(0.8, 1.21, 0.04)
    for a_ in np.arange(az - search_az, az + search_az + 0.1, 2):
        for e_ in np.arange(max(0, el - search_el), el + search_el + 0.1, 3):
            trial(a_, e_, scales)
    _, a0, e0, s0, _, _ = best
    for a_ in np.arange(a0 - 1, a0 + 1.1, 1):
        for e_ in np.arange(max(0, e0 - 1.5), e0 + 1.6, 1.5):
            trial(a_, e_, np.arange(0.97, 1.031, 0.01) * s0 * k * np.ptp(project(co, cam_frame(a_, e_))[0][:, 1])
                  / fig_h)
    return best


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.endswith(".ply"):
        bpy.ops.wm.ply_import(filepath=path, forward_axis="Y", up_axis="Z")
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(me)
    bm.free()
    for c in list(me.color_attributes):
        me.color_attributes.remove(c)
    me.materials.clear()
    me.shade_smooth()
    me.update()
    return ob, me


def read_ply(path):
    """Vertices and 0-1 RGB of a binary little-endian PLY with float xyz and uchar colours (inspect_mesh output)."""
    with open(path, "rb") as f:
        head = []
        while True:
            line = f.readline().decode("ascii", "replace").strip()
            head.append(line)
            if line == "end_header":
                break
        props, n = [], 0
        for line in head:
            if line.startswith("element vertex"):
                n = int(line.split()[-1])
            elif line.startswith("property") and "list" not in line and n and not props[-1:] == ["__done"]:
                props.append(line.split())
            elif line.startswith("element face"):
                props.append(["__done"])
        props = [p_ for p_ in props if p_ != ["__done"]]
        types = {"float": "<f4", "uchar": "u1", "double": "<f8", "int": "<i4", "uint": "<u4"}
        dt = np.dtype([(p_[2], types[p_[1]]) for p_ in props])
        v = np.frombuffer(f.read(n * dt.itemsize), dt, n)
    co = np.stack([v["x"], v["y"], v["z"]], 1).astype(float)
    if "red" not in v.dtype.names:
        raise ValueError(f"{path}: no vertex colours")
    return co, np.stack([v["red"], v["green"], v["blue"]], 1) / 255.0


def similarity(src, dst):
    """Least-squares similarity (Umeyama): dst ≈ s·R·src + t."""
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    u, d, vt = np.linalg.svd(b.T @ a / len(src))
    sgn = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
    r = u @ sgn @ vt
    s_ = (d * np.diag(sgn)).sum() / (a ** 2).sum(1).mean()
    return s_, r, md - s_ * r @ ms


def align_prior(co, prior_co, rot_deg, iters=15):
    """Prior mesh turned about Z by rot_deg, then fitted to the model by trimmed ICP. Returns aligned points and
    the median distance after the fit (figure units)."""
    from scipy.spatial import cKDTree
    t = math.radians(rot_deg)
    rz = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    p = prior_co @ rz.T
    p = p - np.r_[p[:, :2].mean(0), p[:, 2].min()] + np.r_[co[:, :2].mean(0), co[:, 2].min()]
    tree = cKDTree(co)
    for _ in range(iters):
        d, i = tree.query(p)
        keep = d < np.percentile(d, 80)
        s_, r, tr = similarity(p[keep], co[i[keep]])
        p = s_ * p @ r.T + tr
    return p, float(np.median(tree.query(p)[0]))


def palette_snap(colours, palette_from, weights, k=8, softness=6.0, stats_from=None):
    """Each colour moved onto the photo palette (k-means of the painted colours, Lab): the prior names the part,
    the photo gives its shade. Generators wash colours out: matched as they are, a dull green lands nearer the grey
    than the green. So the prior's Lab distribution (`stats_from`, default `colours`) is first moved onto the
    photo's (mean and spread per channel, Reinhard), then snapped."""
    from scipy.cluster.vq import kmeans2
    from skimage.color import lab2rgb, rgb2lab
    lab_src = rgb2lab(palette_from[None])[0]
    wn = weights / weights.sum()
    rng = np.random.default_rng(0)
    pick = rng.choice(len(lab_src), size=min(len(lab_src), 20000), replace=False, p=wn)
    centres, _ = kmeans2(lab_src[pick] * [0.5, 1, 1], k, seed=1, minit="++")
    centres /= [0.5, 1, 1]
    lab = rgb2lab(np.clip(colours, 0, 1)[None])[0]
    ref = rgb2lab(np.clip(colours if stats_from is None else stats_from, 0, 1)[None])[0]
    mu_p = (lab_src * wn[:, None]).sum(0)
    sd_p = np.sqrt((((lab_src - mu_p) ** 2) * wn[:, None]).sum(0))
    lab = (lab - ref.mean(0)) / np.maximum(ref.std(0), 1e-6) * sd_p + mu_p
    d = np.linalg.norm((lab[:, None, :] - centres[None]) * [0.5, 1, 1], axis=2)
    w = np.exp(-(d - d.min(1, keepdims=True)) / softness)
    w /= w.sum(1, keepdims=True)
    return np.clip(lab2rgb((w @ centres)[None])[0], 0, 1), centres


def winner_weights(weights, scales, keep):
    """Per vertex, only the views close to the best one count: score = weight × photo scale (px per unit, so a
    close-up panel beats the full figure on the face), views under `keep` × the best score fade out over the band
    below it. Averaging two drawings that do not agree exactly gives doubled eyes and mouths (gen 8, pipeline v2)."""
    score = weights * np.asarray(scales, float)[None, :]
    best = score.max(1, keepdims=True)
    ratio = np.where(best > 0, score / np.maximum(best, 1e-12), 0)
    lo = max(0.0, 2 * keep - 1)
    return weights * np.clip((ratio - lo) / max(keep - lo, 1e-6), 0, 1)


def winner_blend(views, keep, blend):
    w = winner_weights(np.stack([v[4] for v in views], 1), [v[8] for v in views], keep)
    for j, v in enumerate(views):
        v[4] = w[:, j]
    return blend(views)


def normal_fill(co, nor, colours, known, k=32, radius=0.25, min_dot=0.3):
    """Colour of the unseen vertices from the nearest seen ones that face the same way (3D distance x normal
    agreement). Diffusing along the mesh crossed from the armour into the cape (grey smears on Doom's unseen cape
    side); a surface facing the same way is most often the same part. Returns colours and the vertices it reached."""
    from scipy.spatial import cKDTree
    out = colours.copy()
    done = known.copy()
    src = np.nonzero(known)[0]
    if not len(src):
        return out, done
    tree = cKDTree(co[src])
    todo = np.nonzero(~known)[0]
    dist, idx = tree.query(co[todo], k=min(k, len(src)), distance_upper_bound=radius)
    valid = np.isfinite(dist)
    idx = np.where(valid, idx, 0)
    agree = np.clip((nor[todo][:, None, :] * nor[src[idx]]).sum(2), 0, 1)
    w = valid * (agree > min_dot) * agree ** 2 * np.exp(-np.where(valid, dist, 0) / (radius / 3))
    tot = w.sum(1)
    ok = tot > 1e-6
    out[todo[ok]] = (w[ok, :, None] * colours[src[idx[ok]]]).sum(1) / tot[ok, None]
    done[todo[ok]] = True
    return out, done


def diffuse_fill(me, colours, known, iters=400):
    """Colour of the unseen vertices: averaged in from their neighbours, seen vertices fixed."""
    n = len(me.vertices)
    ev = np.zeros(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", ev)
    ev = ev.reshape(-1, 2)
    adj = sparse.coo_matrix((np.ones(len(ev) * 2), (np.r_[ev[:, 0], ev[:, 1]], np.r_[ev[:, 1], ev[:, 0]])),
                            shape=(n, n)).tocsr()
    deg = np.asarray(adj.sum(1)).ravel()
    avg = sparse.diags(1 / np.maximum(deg, 1)) @ adj
    x = np.where(known[:, None], colours, colours[known].mean(0) if known.any() else 0.5)
    for _ in range(iters):
        x = np.where(known[:, None], colours, avg @ x)
    return x


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("model")
    ap.add_argument("out")
    ap.add_argument("--front-az", type=float, required=True)
    ap.add_argument("--view", action="append", required=True, help="ID=CUT.png@REL_AZ@EL")
    ap.add_argument("--search-az", type=float, default=6)
    ap.add_argument("--search-el", type=float, default=6)
    ap.add_argument("--power", type=float, default=3.0, help="facing exponent: higher = the most frontal view wins")
    ap.add_argument("--erode", type=int, default=3, help="photo alpha erosion (px): keeps the cut-out fringe off")
    ap.add_argument("--edge", type=float, default=0.02,
                    help="weight ramps up over this share of the figure height from the photo's outline: a "
                         "misregistration of a few px there puts one part's colour on its neighbour")
    ap.add_argument("--conflict", type=float, default=25.0,
                    help="with --prior: ΔE above which the prior's part wins over a photo on grazing surfaces (0: off)")
    ap.add_argument("--winner", type=float, default=0.75,
                    help="keep only views scoring at least this share of the best one per vertex (0 = blend all)")
    ap.add_argument("--grazing", type=float, default=0.6, help="facing (cos) below which a surface counts as grazing")
    ap.add_argument("--fill-weight", type=float, default=0.03, help="weight of the diffused fill where views are weak")
    ap.add_argument("--prior", default="", help="PLY@FRONT_AZ: a coloured mesh of the same figure (TripoSR's "
                    "oriented.ply and its front azimuth) that names the parts no photo sees")
    ap.add_argument("--prior-reach", type=float, default=0.12, help="max distance to the aligned prior (units)")
    ap.add_argument("--tex", type=int, default=2048)
    ap.add_argument("--debug", action="store_true", help="also write debug.npz (positions, weights, colours)")
    ap.add_argument("--name", default="painted")
    ap.add_argument("--finish", default="rubber", choices=("rubber", "figurine"))
    ap.add_argument("--height-mm", type=int, default=120)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    os.makedirs(a.out, exist_ok=True)

    ob, me = load(a.model)
    n = len(me.vertices)
    co = np.zeros(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    nor = np.zeros(n * 3)
    me.vertices.foreach_get("normal", nor)
    nor = nor.reshape(-1, 3)
    tree = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    loop_v = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", loop_v)
    print(f"model: {n} vertices, {len(me.polygons)} faces", flush=True)

    views, report = [], {"model": os.path.abspath(a.model), "front_az": a.front_az, "views": {}}
    for ident, path, rel_az, el, top in map(parse_view, a.view):
        photo = np.asarray(Image.open(path).convert("RGBA"))
        alpha = photo[..., 3] > 127
        part = co[:, 2] >= top * co[:, 2].max() if top > 0 else np.ones(n, bool)
        iou, az, el_, s, ox, oy = register(co[part], alpha, a.front_az + rel_az, el, a.search_az, a.search_el)
        frame = cam_frame(az, el_)
        xy, depth = project(co, frame)
        px, py = xy[:, 0] * s + ox, xy[:, 1] * s + oy
        # visibility: the first hit from the camera toward the vertex is the vertex itself
        loc = Vector(frame[0])
        vis = np.zeros(n, bool)
        for i in range(n):
            d = Vector(co[i]) - loc
            dist = d.length
            hit = tree.ray_cast(loc, d / dist, dist + 1e-3)
            vis[i] = hit[0] is not None and hit[3] >= dist - 0.01
        facing = np.clip(((frame[0] - co) / np.linalg.norm(frame[0] - co, axis=1)[:, None] * nor).sum(1), 0, 1)
        inner = ndimage.binary_erosion(alpha, iterations=a.erode) if a.erode else alpha
        h, w = alpha.shape
        xi, yi = np.clip(np.round(px).astype(int), 0, w - 1), np.clip(np.round(py).astype(int), 0, h - 1)
        inside = inner[yi, xi] & (px >= 0) & (px < w) & (py >= 0) & (py < h)
        ys_, _ = np.nonzero(alpha)
        ramp = max(1.0, a.edge * (ys_.max() - ys_.min()))
        edge_d = ndimage.distance_transform_edt(inner)[yi, xi] / (ys_.max() - ys_.min())   # figure heights
        edge_w = np.clip(edge_d * (ys_.max() - ys_.min()) / ramp, 0, 1)
        wv = vis * inside * edge_w * facing ** a.power
        # the texture is sampled between vertices too: transparent pixels must carry the nearest figure colour, or
        # triangles on the outline pull the cut-out's background RGB in (grey and pink smears)
        near = ndimage.distance_transform_edt(~alpha, return_distances=False, return_indices=True)
        filled = photo[..., :3][near[0], near[1]]
        src = os.path.join(a.out, f"src_{ident}.png")
        Image.fromarray(filled).save(src)
        colour = filled[yi, xi].astype(float) / 255
        views.append([ident, src, px / w, 1 - py / h, wv, colour, edge_d, facing, s])
        rel_fit = (az - a.front_az + 180) % 360 - 180
        report["views"][ident] = {"file": os.path.abspath(path), "rel_az": round(rel_fit, 1), "el": round(el_, 1),
                                  "top": top,
                                  "registration_iou": round(iou, 4), "scale_px": round(s, 2),
                                  "visible_share": round(float(vis.mean()), 3),
                                  "painted_share": round(float((wv > 0.05).mean()), 3)}
        print(f"{ident}: rel az {rel_fit:+.0f} el {el_:.0f} registration IoU {iou:.3f}, "
              f"painted {100 * (wv > 0.05).mean():.0f} % of the vertices", flush=True)
        # check image: the photo with the registered model outline in green
        m = raster(np.stack([px, py], 1)[part], (h, w), dilate=1)
        edge = m & ~ndimage.binary_erosion(m, iterations=2)
        chk = photo[..., :3].copy()
        chk[alpha == 0] = 255
        chk[edge] = (0, 220, 0)
        Image.fromarray(chk).save(os.path.join(a.out, f"check_{ident}.png"))

    def blend(vs):
        w_ = np.stack([v[4] for v in vs], 1)
        t_ = w_.sum(1)
        return w_, t_, (w_[:, :, None] * np.stack([v[5] for v in vs], 1)).sum(1) / np.maximum(t_, 1e-9)[:, None]

    W, total, known_col = blend(views)
    seen = total > 0.05
    snapped = reach = None
    if a.prior:
        # The part from a full-turn generator's colours (TripoSR guesses every side: dull, but with the right parts),
        # the shade from the photos' palette.
        from scipy.spatial import cKDTree
        ppath, paz = a.prior.rsplit("@", 1)
        pco, pcol = read_ply(ppath)
        pal, med = align_prior(co, pco, a.front_az - float(paz))
        d, i = cKDTree(pal).query(co)
        reach = d < a.prior_reach
        snapped, _ = palette_snap(pcol[i], known_col[seen], total[seen], stats_from=pcol[i][reach])
        report["prior"] = {"file": os.path.abspath(ppath), "front_az": float(paz), "icp_median_dist": round(med, 4)}
        print(f"prior {os.path.basename(ppath)}: ICP median distance {med:.3f}", flush=True)
        # Photo vs prior on grazing surfaces: a part in front of another in the photo (Doom's arm before the cape)
        # lands on the surface behind it when the model's pose differs a little. Where the prior names a clearly
        # different part (ΔE > conflict) on a surface the camera grazes, the photo is dropped.
        if a.conflict > 0:
            from skimage.color import rgb2lab
            lab_prior = rgb2lab(snapped[None])[0]
            for v in views:
                de = np.linalg.norm(rgb2lab(v[5][None])[0] - lab_prior, axis=1)
                drop = (v[4] > 0) & reach & (v[7] < a.grazing) & (de > a.conflict)
                v[4] = np.where(drop, 0.0, v[4])
                report["views"][v[0]]["dropped_conflicts"] = int(drop.sum())
                print(f"{v[0]}: {drop.sum()} grazing vertices dropped (prior disagrees, ΔE > {a.conflict})", flush=True)
            W, total, known_col = blend(views)
            seen = total > 0.05
    if a.winner > 0 and len(views) > 1:
        W, total, known_col = winner_blend(views, a.winner, blend)
        seen = total > 0.05
    if a.debug:
        np.savez(os.path.join(a.out, "debug.npz"), co=co, nor=nor, W=W, C=np.stack([v[5] for v in views], 1))
    if snapped is not None:
        fill = known_col.copy()
        use = ~seen & reach
        fill[use] = snapped[use]
        fill = diffuse_fill(me, fill, seen | use)
        report["prior"]["share"] = round(float(use.mean()), 3)
    else:
        fill, reached = normal_fill(co, nor, known_col, seen)
        fill = diffuse_fill(me, fill, reached)      # what no seen surface nearby faces like: along the mesh
        report["normal_fill_share"] = round(float((reached & ~seen).mean()), 3)
    norm = total + a.fill_weight
    report["unseen_share"] = round(float((~seen).mean()), 3)
    print(f"unseen by every view: {100 * (~seen).mean():.1f} % of the vertices (diffused fill)", flush=True)

    # material: Σ wᵢ·photoᵢ + w_fill·fill
    mat = bpy.data.materials.new(a.name)
    mat.use_nodes = True
    nt = mat.node_tree
    pr = nt.nodes["Principled BSDF"]
    fa = me.attributes.new("fill", "FLOAT_COLOR", "POINT")
    fa.data.foreach_set("color", np.c_[fill ** 2.2, np.ones(n)].astype(np.float32).ravel())   # sRGB → linear
    wf = me.attributes.new("w_fill", "FLOAT", "POINT")
    wf.data.foreach_set("value", (a.fill_weight / norm).astype(np.float32))
    fill_node = nt.nodes.new("ShaderNodeAttribute")
    fill_node.attribute_name = "fill"
    wf_node = nt.nodes.new("ShaderNodeAttribute")
    wf_node.attribute_name = "w_fill"
    acc = nt.nodes.new("ShaderNodeVectorMath")
    acc.operation = "SCALE"
    nt.links.new(fill_node.outputs["Color"], acc.inputs[0])
    nt.links.new(wf_node.outputs["Fac"], acc.inputs["Scale"])
    for ident, path, u, v, wv, *_ in views:
        lay = me.uv_layers.new(name="uv_" + ident)
        lay.data.foreach_set("uv", np.stack([u, v], 1)[loop_v].astype(np.float32).ravel())
        wa = me.attributes.new("w_" + ident, "FLOAT", "POINT")
        wa.data.foreach_set("value", (wv / norm).astype(np.float32))
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = "uv_" + ident
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(os.path.abspath(path))
        tx.extension = "EXTEND"
        nt.links.new(uvn.outputs["UV"], tx.inputs["Vector"])
        wn = nt.nodes.new("ShaderNodeAttribute")
        wn.attribute_name = "w_" + ident
        sc = nt.nodes.new("ShaderNodeVectorMath")
        sc.operation = "SCALE"
        nt.links.new(tx.outputs["Color"], sc.inputs[0])
        nt.links.new(wn.outputs["Fac"], sc.inputs["Scale"])
        add = nt.nodes.new("ShaderNodeVectorMath")
        add.operation = "ADD"
        nt.links.new(acc.outputs[0], add.inputs[0])
        nt.links.new(sc.outputs[0], add.inputs[1])
        acc = add
    nt.links.new(acc.outputs[0], pr.inputs["Base Color"])
    pr.inputs["Roughness"].default_value = 0.6 if a.finish == "rubber" else 0.8
    pr.inputs["Specular IOR Level"].default_value = 0.35 if a.finish == "rubber" else 0.15
    me.materials.append(mat)

    # bake to one texture on a smart-UV layout
    bake_uv = me.uv_layers.new(name="bake")
    me.uv_layers.active = bake_uv
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")
    baked = bpy.data.images.new(a.name + "_baked", a.tex, a.tex)
    tb = nt.nodes.new("ShaderNodeTexImage")
    tb.image = baked
    for nd in nt.nodes:
        nd.select = False
    tb.select = True
    nt.nodes.active = tb
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=8, use_clear=True)
    baked.filepath_raw = os.path.join(a.out, a.name + "_baked.png")
    baked.file_format = "PNG"
    baked.save()
    tex = np.asarray(Image.open(baked.filepath_raw).convert("RGB"))
    empty = tex.sum(2) == 0
    idx = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
    Image.fromarray(tex[idx[0], idx[1]]).save(baked.filepath_raw)
    baked.reload()

    for nd in list(nt.nodes):
        if nd not in (pr, nt.nodes["Material Output"], tb):
            nt.nodes.remove(nd)
    uvb = nt.nodes.new("ShaderNodeUVMap")
    uvb.uv_map = "bake"
    nt.links.new(uvb.outputs["UV"], tb.inputs["Vector"])
    nt.links.new(tb.outputs["Color"], pr.inputs["Base Color"])
    for lay in [lay for lay in me.uv_layers if lay.name != "bake"]:
        me.uv_layers.remove(lay)
    for nm in [at.name for at in me.attributes if at.name == "fill" or at.name.startswith("w_")]:
        me.attributes.remove(me.attributes[nm])
    ob.name = a.name

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(a.out, a.name + ".glb"), use_selection=True, export_apply=True)
    mm = a.height_mm / 3.4
    ob.scale = (mm, mm, mm)
    bpy.ops.wm.stl_export(filepath=os.path.join(a.out, f"{a.name}_{a.height_mm}mm.stl"), export_selected_objects=True)
    ob.scale = (1, 1, 1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, a.name + ".blend"))
    with open(os.path.join(a.out, "paint.json"), "w") as f:
        json.dump(report, f, indent=1)
    print("exported", a.name, flush=True)


if __name__ == "__main__":
    main()
