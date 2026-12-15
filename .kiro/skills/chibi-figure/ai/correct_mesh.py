"""Step 5 of the method (correction) + step 6 (export), on a copy of the generated mesh.

~/.venvs/bpy/bin/python correct_mesh.py <inspect_dir> <reference cut-out RGBA png> <out_dir> [--tex 2048] [--height-mm 120]
<inspect_dir> holds oriented.ply + report.json from inspect_mesh.py (fitted reference camera).
1. repair for printing: drop loose parts < 1 %, fill holes, consistent normals -> watertight check
2. project the reference image onto the faces that see the reference camera (sharp face, eyes, emblems), blended
   with the generator's vertex colours elsewhere (facing ratio x visibility x photo alpha)
3. bake the blend into one texture on a smart-UV layout; export GLB (texture), STL (mm) and .blend
Finish: --finish rubber (default: satin soft vinyl, roughness 0.6, specular 0.35, no coat, no sheen), --finish figurine
(matte painted figurine, roughness 0.8, specular 0.15) and --smooth N
volume-preserving Laplacian passes. Low roughness + coat + generator ripples read as glass.
Colour: --palette K transfers the photo's palette (Lab clusters) onto the washed-out generator colours.
Cloth: --cloth-hue H (Lab hue of the cape) irons the cloth, gives it the photo's cloth colour and sculpts folds.
A final cleanup merges touching sheets as the STL will and re-closes any non-manifold edge (always watertight).
Outputs are named --name (thor -> thor.glb, thor_120mm.stl, thor.blend, thor_baked.png).
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # chibi_kit, score
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image  # noqa: E402
import chibi_kit as K  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import face_shape as FS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("inspect_dir")
ap.add_argument("cut")
ap.add_argument("out")
ap.add_argument("--name", default="chibi", help="output file stem (thor -> thor.glb, thor_120mm.stl)")
ap.add_argument("--tex", type=int, default=2048)
ap.add_argument("--height-mm", type=float, default=120.0)
ap.add_argument("--finish", choices=("rubber", "figurine", "gloss"), default="rubber",
                help="rubber: satin soft-vinyl look of designer toys (default); figurine: matte painted PVC/resin (roughness 0.8, specular 0.15; dark hair stays black instead of turning into grey glass); gloss: lacquered")
ap.add_argument("--palette", type=int, default=8, help="photo palette clusters for the colour transfer (0: off)")
ap.add_argument("--palette-strength", type=float, default=0.85)
ap.add_argument("--cloth-hue", type=float, default=None, help="Lab hue (deg) of the cloth to fold, e.g. 35 for a red cape")
ap.add_argument("--cloth-tol", type=float, default=10.0, help="hue tolerance (deg): full weight within it, none at twice")
ap.add_argument("--cloth-chroma", type=float, default=30.0, help="minimum chroma of the cloth (skin is ~25-35)")
ap.add_argument("--cloth-smooth", type=int, default=20, help="Laplacian passes on the cloth only, before the folds")
ap.add_argument("--cloth-shade", type=float, default=0.3, help="share of the generator's baked shading kept on the cloth")
ap.add_argument("--folds", type=int, default=11, help="folds per full turn around the body axis")
ap.add_argument("--fold-depth", type=float, default=0.022, help="fold depth at the hem, share of the figure height")
ap.add_argument("--despeckle", type=int, default=2, help="passes snapping outlier pits/spikes to their neighbours")
ap.add_argument("--bump", action="append", default=[], metavar="X,Y,DEPTH,RADIUS",
                help="raise a relief the generator flattened (nose, lips): X,Y in pixels of the cut-out, DEPTH and "
                     "RADIUS as shares of the figure height (nose: 0.014,0.022). Pushed toward the reference camera, "
                     "so the photo projection stays registered. Repeatable")
ap.add_argument("--profile", default=None, help="side view of the head (a sheet's profile panel, on white): the head "
                "is reshaped so its side silhouette (skull, forehead, nose, lips, chin) follows it")
ap.add_argument("--profile-rows", default=None, help="TOP,CHIN pixel rows of the hair top and the chin in --profile")
ap.add_argument("--profile-eye", type=float, default=None, help="pixel row of the eye in --profile: the face is "
                "anchored at the brow/eye depth (the generator gets that right), so only nose, lips, chin and skull move")
ap.add_argument("--profile-power", type=float, default=2.0, help="how far into the face the front move reaches "
                "(weight = depth share ** power; higher = only the outermost surface)")
ap.add_argument("--profile-width", type=float, default=0.5, help="width of the front move across the face, share of "
                "the head half-width (cheeks follow the lips and chin)")
ap.add_argument("--fill-face", type=float, default=0.0, metavar="P",
                help="refill the cheeks and jaw the generator carved away: each head row between the eyes and the chin "
                     "is pushed out to a superellipse (exponent P, 2.5 = round and full) as wide as the model and as "
                     "deep as the profile's face line, centred on the ear. Adds volume only. Needs --profile-eye, --ear")
ap.add_argument("--fill-jaw", type=float, default=0.0, metavar="SHARE",
                help="with --fill-face: keep the lower face this share of the widest cheek row down to the chin, so the "
                     "jaw corner sits under the ear and the jaw line runs level from the chin (a toddler's full jaw, "
                     "not a chin on a long neck); 0.9 is a good start")
ap.add_argument("--ear-move", action="store_true",
                help="with --ear: find the generator's ear (the most lateral skin near the reference ear) and slide it, "
                     "with the side of the head around it, to the reference ear's place (generators put ears too high)")
ap.add_argument("--skin-even", type=int, default=0, metavar="PASSES",
                help="with --profile: even out the skin colour of the lower face and jaw sides (the generator bakes "
                     "shadows and smears there, stretched further by --fill-face); 40 is a good start")
ap.add_argument("--fill-front", type=float, default=None, metavar="NOSE_X",
                help="with --fill-face: below the ears, take each face row's half-width from the front cut-out's "
                     "silhouette (the run of pixels through column NOSE_X) instead of the model, and pull in what is "
                     "wider: the lower face then matches the front view and the side view at once")
ap.add_argument("--proj-facing", type=float, default=0.15,
                help="faces turned further from the reference camera than this (cosine) keep their vertex colours; "
                     "raise to 0.35 when the photo smears in streaks over the sides of the face and jaw")
ap.add_argument("--neck-skin", action="store_true",
                help="with --profile: under the chin, fit the neck skin to the profile's skin front (the neck line), "
                     "not to its silhouette, whose front there is the shirt collar standing forward of the neck")
ap.add_argument("--taper-front", type=float, default=None, metavar="NOSE_X",
                help="with --profile: last shape step, pull each row of the lower face (below the ears) in to the front "
                     "cut-out's half-width (the run of pixels through column NOSE_X), a lateral scale about the face "
                     "plane that leaves the side profile as it is. The fills leave the cheeks and jaw wide")
ap.add_argument("--taper-panel", default=None, metavar="PANEL.png@TOP,CHIN",
                help="with --taper-front: take the lower face's half-width from this head-only front panel (hair-top "
                     "and chin rows) instead of the full-body cut-out, whose small face can be drawn narrower (gen 8: "
                     "jaw 15-28 %% narrower than the face panel, a hollow between cheek and chin)")
ap.add_argument("--taper-max", type=float, default=1.0,
                help="largest widening of a lower-face row by --taper-front, below the ears only (1.0: shrink only)")
ap.add_argument("--pf-sigma", type=float, default=1.0,
                help="--profile-final: smoothing of the per-row move, in rows of 0.004 head heights. 1 left horizontal "
                     "stripes across the face on a coarse mesh (gen 8); 4 removes them and keeps the lips")
ap.add_argument("--pf-band", type=float, default=0.6,
                help="--profile-final: half-height of the vertex band measured per row, in rows; the front line is the "
                     "mean of the 3 furthest vertices of the band (0.6: the furthest of a thin slice, as before)")
ap.add_argument("--carve-lower", default=None, metavar="FACE.png@TOP,CHIN",
                help="with --profile: below the ears, the lower face and the neck are carved inside the skin outline of "
                     "the face panel (width per row) and of the profile panel (front per row) at once; a jaw running "
                     "straight into the collar, a fin under the chin and cheeks fused with the collar go. FACE.png is "
                     "the face panel on white, TOP,CHIN its MEASURED hair-top and chin rows (axis_board.py prints them)")
ap.add_argument("--pf-facing", action="store_true",
                help="--profile-final moves only surfaces facing forward (shrinks the fin it pulls under the chin)")
ap.add_argument("--carve-power", type=float, default=2.5, help="cross-section shape of --carve-lower (2 = ellipse)")
ap.add_argument("--part-smooth", default=None, metavar="PART=PASSES,...",
                help="last shape step, Taubin smoothing (no shrinking) per body part: face (skin in front of the ears, "
                     "brow to chin), jaw (sides and underside of the lower face), neck, body (cloth below the collar). "
                     "Hair (curls), ears and plinth (modelled parts) never move. e.g. face=8,jaw=12,neck=6,body=3")
ap.add_argument("--proj-profile", action="store_true",
                help="with --profile: also project the profile panel's colours onto both sides of the head (mirrored), "
                     "registered by the profile fit. The front photo only grazes the cheeks, jaw, ears and side hair "
                     "(stretched streaks); hair and skin only, never onto cloth")
ap.add_argument("--proj-back", default=None, metavar="PANEL.png",
                help="project a back view of the head (a sheet's back panel, on white) onto the back of the head and "
                     "the nape, registered on the head outline (scale and height searched); hair and skin only")
ap.add_argument("--proj-max-rows", default=None, metavar="SIDE,BACK",
                help="lowest panel rows used by --proj-profile / --proj-back (above a label pill or the cut edge)")
ap.add_argument("--proj-free-rows", default=None, metavar="SIDE,BACK",
                help="panel rows below which --proj-profile / --proj-back paint whatever class the model has there "
                     "(collar, vest, sleeves: the generator paints them beige or smeared, so class matching leaves "
                     "them as they are). Use when the panel's body lines up with the model's (check the compare sheet)")
ap.add_argument("--proj-ears", action="store_true",
                help="with --proj-profile and --ear-build: the profile panel also paints the modelled ears (they are "
                     "built where the panel's ear is)")
ap.add_argument("--ear-build", action="store_true",
                help="with --ear: flatten the generator's ear into the skull and fuse a modelled ear there instead "
                     "(helix rim, scapha, antihelix, concha, tragus, lobe). Sculpting a coarse generated mesh gives a "
                     "crumpled pad; a modelled ear reads as an ear from every side")
ap.add_argument("--plinth", action="store_true",
                help="replace the generator's lumpy base with a clean bevelled disc (same height and radius), fused "
                     "with the feet")
ap.add_argument("--proj-ortho", action="store_true",
                help="project the front photo with a level orthographic camera (the reference sheet is a flat front "
                     "view): a height share on the photo is then the same share on the model, so the front features "
                     "land on the same rows as the side profile. The fitted perspective camera looks from above and "
                     "puts eyes, nose, mouth and chin too high")
ap.add_argument("--symmetrize", type=int, default=0, metavar="PASSES",
                help="with --profile: make the head mirror-symmetric about the face's centre plane (average each "
                     "vertex with the mirror of its counterpart), so both side views follow the one reference profile "
                     "and agree with the front; 2 passes")
ap.add_argument("--chin-share", type=float, default=None, metavar="S",
                help="chin height as a share of the figure from the top, measured on the level front render of the "
                     "previous run (landmarks); overrides the camera estimate so the side profile is laid on the "
                     "rows where the front face really is")
ap.add_argument("--front-fit", type=float, default=None, metavar="NOSE_X",
                help="with --profile: fit the hair cap's width, row by row above the eyes, to the front cut-out's "
                     "silhouette (about column NOSE_X), each side on its own: the width axis of the front view, as "
                     "the profile fit is the depth axis of the side view")
ap.add_argument("--ear-flare", type=float, default=0.25,
                help="--ear-build: how far the ear's back edge stands off the head, in ear half-widths (seen from the "
                     "front a child's ears stick out: 0.5..0.8)")
ap.add_argument("--front-rows", default=None, metavar="PR:FR,...",
                help="with --profile: the front photo and the profile panel are two drawings and can put the nose and "
                     "lips at different heights (gen 7: 0.02-0.03 of the head height lower on the front). Pairs of "
                     "matching rows, profile panel row : front cut-out row (eye, nose tip, nose base, lips, chin): "
                     "the front photo is re-mapped vertically between them (no shift 0.1 head heights beyond the "
                     "end pairs), so its painted features, and the --nose / --mouth / --chin sculpts placed in its "
                     "pixels, land on the relief fitted to the profile")
ap.add_argument("--profile-final", action="store_true",
                help="with --profile and --profile-eye: after every face sculpt (--nose, --mouth, --chin), fit the face's "
                     "centre line once more to the profile panel, row by row at the panel's resolution, from the eye "
                     "to the chin: the first fit runs on the coarse mesh and is smoothed over ~5 rows, which fills the "
                     "dip under the nose and the groove under the lower lip; sculpts placed from the front photo can "
                     "sit off the profile's rows")
ap.add_argument("--fit-torso", action="store_true",
                help="with --profile: a profile panel that shows the chest too sets how far the head sits forward of the "
                     "torso (a generator guesses that depth from the front view): the head and neck move along the face "
                     "axis by the chest rows' offset, fading out down the neck")
ap.add_argument("--fit-neck", action="store_true",
                help="the back of the neck under the chin follows the profile as well (skin only; the collar stays)")
ap.add_argument("--profile-anchor", default="eye", choices=["eye", "head"],
                help="where the reference profile is pinned in depth: 'eye' keeps the model's eye-band front; "
                     "'head' centres it on the whole head (front and back, eye to crown), so the head's depth follows "
                     "the reference too. Use 'head' once the chin height is right (--chin-share)")
ap.add_argument("--profile-max", type=float, default=0.15, help="largest move of the face side, share of the head height")
ap.add_argument("--front-chin", type=float, default=None, help="pixel row of the chin in the cut-out (front view)")
ap.add_argument("--profile-faces", choices=("left", "right"), default="left", help="where the face looks in --profile")
ap.add_argument("--ear", default=None, metavar="X,Y,W,H", help="ear box in --profile pixels (centre, size): sculpt "
                "both ears (helix rim, concha hollow, antihelix) where the generator left a smooth bump")
ap.add_argument("--ear-depth", type=float, default=0.28, help="relief of the ear sculpt, share of the ear width")
ap.add_argument("--seams", type=float, default=0.0, metavar="DEPTH",
                help="carve where skin meets cloth (neck/collar, wrists/cuffs) and lift the cloth edge: groove depth "
                     "as a share of the figure height (0.004). The generator fuses them into one smooth surface")
ap.add_argument("--curls", type=float, default=0.0, metavar="RADIUS",
                help="sculpt curly hair: curl radius as a share of the figure height (0.016 for a toddler's curls; "
                     "0: off). The generator gives hair as one smooth, glued block with curls only painted on")
ap.add_argument("--curl-depth", type=float, default=0.008, help="curl relief, share of the figure height")
ap.add_argument("--hair-l", type=float, default=30.0, help="Lab L below which a dark, low-chroma vertex is hair")
ap.add_argument("--nose", default=None, metavar="X,Y,LEN,DEPTH",
                help="sculpt a nose: tip at X,Y (cut-out pixels), bridge LEN pixels long up to between the eyes, tip "
                     "standing DEPTH (share of the figure height, ~0.02 for a chibi) out of the face: ridge, round "
                     "tip, nostril wings and the undercut back to the lip. The mesh is refined there first")
ap.add_argument("--mouth", default=None, metavar="X,Y,W,DEPTH",
                help="sculpt the lips seen from the side: mouth centre X,Y (cut-out pixels), mouth width W pixels, "
                     "lip relief DEPTH (share of the figure height, ~0.01): upper lip, pouting lower lip, the mouth "
                     "line and the groove under the lower lip")
ap.add_argument("--chin", default=None, metavar="X,Y,DEPTH", help="round chin: centre of the chin pad X,Y (cut-out "
                "pixels), relief DEPTH (share of the figure height). Sized from --mouth W")
ap.add_argument("--smooth", type=int, default=4, help="volume-preserving Laplacian passes against generator ripples")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(a.out, exist_ok=True)
rep = json.load(open(os.path.join(a.inspect_dir, "report.json")))

K.new_scene()
scene = bpy.context.scene
bpy.ops.wm.ply_import(filepath=os.path.join(a.inspect_dir, "oriented.ply"), forward_axis="Y", up_axis="Z")
ob = [o for o in scene.objects if o.type == "MESH"][0]
me = ob.data

# ---------------------------------------------------------------- 1. repair
bm = bmesh.new()
bm.from_mesh(me)
islands, seen = [], set()
for v in bm.verts:
    if v in seen:
        continue
    isl, stack = [], [v]
    seen.add(v)
    while stack:
        u = stack.pop()
        isl.append(u)
        for e in u.link_edges:
            w = e.other_vert(u)
            if w not in seen:
                seen.add(w)
                stack.append(w)
    islands.append(isl)
total = sum(len(i) for i in islands)
drop = [v for i in islands if len(i) < 0.01 * total for v in i]
bmesh.ops.delete(bm, geom=drop, context="VERTS")
holes_before = sum(1 for e in bm.edges if e.is_boundary)
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
# generator ripples catch sharp highlights (the "glass" look): a few volume-preserving Laplacian passes
for _ in range(a.smooth):
    bmesh.ops.smooth_laplacian_vert(bm, verts=bm.verts, lambda_factor=0.35, lambda_border=0.0, use_x=True, use_y=True,
                                    use_z=True, preserve_volume=True)
nonman_after = sum(1 for e in bm.edges if not e.is_manifold)
bm.to_mesh(me)
bm.free()
for p in me.polygons:
    p.use_smooth = True
print("repair: dropped %d verts, filled %d boundary edges, non-manifold after %d" % (len(drop), holes_before, nonman_after),
      flush=True)

# ---------------------------------------------------------------- 1b. colours: photo palette, cloth folds
from skimage.color import rgb2lab, lab2rgb
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree


def lin2srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def srgb2lin(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, np.power((c + 0.055) / 1.055, 2.4))


vattr = [c for c in me.color_attributes if c.domain == "POINT"][0]
nv = len(me.vertices)
from scipy import sparse
_ev = np.zeros(len(me.edges) * 2, np.int64)
me.edges.foreach_get("vertices", _ev)
_ev = _ev.reshape(-1, 2)
_A = sparse.coo_matrix((np.ones(len(_ev) * 2), (np.r_[_ev[:, 0], _ev[:, 1]], np.r_[_ev[:, 1], _ev[:, 0]])), (nv, nv)).tocsr()
_A = _A + sparse.identity(nv, format="csr")
_A = sparse.diags(1.0 / np.asarray(_A.sum(1)).ravel()) @ _A


def mesh_smooth(x, n):
    """Average a per-vertex field over the mesh neighbours n times (umbrella operator)."""
    for _ in range(n):
        x = _A @ x
    return x

vlin = np.zeros(nv * 4, np.float32)
vattr.data.foreach_get("color", vlin)
vlin = vlin.reshape(-1, 4)
vlab = rgb2lab(lin2srgb(vlin[:, :3])[None])[0]
photo = np.asarray(Image.open(a.cut).convert("RGBA")).astype(float) / 255
plab = rgb2lab(photo[..., :3])[photo[..., 3] > 0.5]
palette_log = []
if a.palette:
    # generators wash colours out (lower chroma, hue drift: a red cape turns pink). Cluster both colour sets, send
    # each vertex cluster to the nearest photo cluster (lightness counts half) and shift by the cluster difference,
    # soft-weighted, so the local variation of the vertex colours is kept.
    rng = np.random.default_rng(0)
    sub = plab[rng.choice(len(plab), min(30000, len(plab)), replace=False)]
    W = np.array([0.5, 1.0, 1.0])
    P, _ = kmeans2(sub * W, a.palette, minit="++", seed=1)
    V, lab_v = kmeans2(vlab * W, a.palette, minit="++", seed=1)
    match = cKDTree(P).query(V)[1]
    delta = (P[match] - V) / W
    d2 = ((vlab * W)[:, None, :] - V[None]) ** 2
    wgt = np.exp(-d2.sum(2) / (2 * 12.0 ** 2))
    wgt /= wgt.sum(1, keepdims=True) + 1e-9
    # smooth the shift over the mesh: a per-vertex shift turns noisy vertices into dark specks
    vlab = vlab + a.palette_strength * mesh_smooth(wgt @ delta, 8)
    for j in range(a.palette):
        palette_log.append({"from": (V[j] / W).round(1).tolist(), "to": (P[match[j]] / W).round(1).tolist(),
                            "share": round(float((lab_v == j).mean()), 3)})
    print("palette transfer:", "; ".join("%s->%s" % (e["from"], e["to"]) for e in palette_log), flush=True)

fold_share = 0.0
if a.cloth_hue is not None:
    # cloth region by hue and chroma, smoothed over the mesh so the folds fade out instead of stepping
    # detect on mesh-smoothed colours: the generator paints dark, greyish shadow patches on the hidden side that
    # would fall out of the hue/chroma window and keep their dirty colour
    det = mesh_smooth(vlab, 15)
    hue = np.degrees(np.arctan2(det[:, 2], det[:, 1]))
    dh = np.abs((hue - a.cloth_hue + 180) % 360 - 180)
    chroma = np.hypot(det[:, 1], det[:, 2])
    cloth = np.clip((2 * a.cloth_tol - dh) / a.cloth_tol, 0, 1) * np.clip((chroma - a.cloth_chroma) / 10, 0, 1)
    cloth = np.clip(1.5 * mesh_smooth(cloth, 6), 0, 1)
    # cloth colour: the photo's own cloth colour (median of its cloth pixels), keeping only the smooth variation of
    # the generator colours, so the hidden side gets the same deep colour and no specks
    ph = np.degrees(np.arctan2(plab[:, 2], plab[:, 1]))
    pc = (np.abs((ph - a.cloth_hue + 180) % 360 - 180) < a.cloth_tol) & (np.hypot(plab[:, 1], plab[:, 2]) > a.cloth_chroma)
    target = np.median(plab[pc], 0)
    soft = mesh_smooth(vlab, 10)
    cl = target + np.c_[a.cloth_shade * (soft[:, 0] - np.average(soft[:, 0], weights=cloth + 1e-6)), np.zeros((nv, 2))]
    vlab = vlab + (0.85 * cloth)[:, None] * (cl - vlab)
    print("cloth colour Lab", target.round(1), "from %d photo pixels" % pc.sum(), flush=True)
    co = np.array([v.co[:] for v in me.vertices])
    # cloth is smooth: iron out the marching-cubes dimples (a dark cloth shows them as a grid of specks) before folding
    for _ in range(a.cloth_smooth):
        co = co + (0.5 * cloth)[:, None] * (mesh_smooth(co, 1) - co)
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    nor = np.array([v.normal[:] for v in me.vertices])
    H = co[:, 2].max() - co[:, 2].min()
    zc = co[cloth > 0.5, 2]
    ztop, zbot = np.percentile(zc, 98), np.percentile(zc, 1)
    ramp = np.clip((ztop - co[:, 2]) / (ztop - zbot), 0, 1) ** 1.3       # folds open towards the hem
    theta = np.arctan2(co[:, 1], co[:, 0])
    wave = np.sin(a.folds * theta + 1.7 * np.sin(2.3 * theta + 4 * co[:, 2] / H))   # slightly irregular folds
    off = mesh_smooth(a.fold_depth * H * cloth * ramp * wave, 3)
    # displace along mesh-smoothed normals: raw generator normals are noisy and dig pits (dark specks in renders)
    ns = mesh_smooth(nor, 12)
    ns /= np.linalg.norm(ns, axis=1, keepdims=True) + 1e-9
    co = co + ns * off[:, None]
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    # shade the valleys and deepen the hem a little: depth the bake keeps
    vlab[:, 0] -= cloth * (4.0 * ramp * (1 - wave) + 3.0 * ramp)
    fold_share = float((cloth > 0.5).mean())
    print("cloth folds on %.0f %% of the vertices (hem %.2f..top %.2f)" % (100 * fold_share, zbot, ztop), flush=True)

# despeckle: isolated pits and spikes (generator noise, deepened by the folds) render as dark specks. Snap vertices
# whose offset from their neighbours' mean, along the smoothed normal, is an outlier
co = np.array([v.co[:] for v in me.vertices])
ns = mesh_smooth(np.array([v.normal[:] for v in me.vertices]), 6)
ns /= np.linalg.norm(ns, axis=1, keepdims=True) + 1e-9
snapped = 0
for _ in range(a.despeckle):
    avg = mesh_smooth(co, 1)
    d = ((co - avg) * ns).sum(1)
    out = np.abs(d) > 3 * d.std()
    co[out] = avg[out]
    snapped += int(out.sum())
me.vertices.foreach_set("co", co.astype(np.float32).ravel())
me.update()
print("despeckle: %d vertex moves" % snapped, flush=True)
vlin[:, :3] = srgb2lin(lab2rgb(vlab[None])[0])
vattr.data.foreach_set("color", vlin.astype(np.float32).ravel())
# moves can collapse slivers: dissolve degenerate faces, merge what touches, re-close, so the STL stays watertight
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
# merge what touches, as the STL will (ironed cloth can lie on the body): then cut out and re-close any edge that
# ends up shared by more than two faces
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
for _ in range(8):
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bad = {v for e in bm.edges if not e.is_manifold and not e.is_boundary for v in e.verts}
    bad |= {v for v in bm.verts if not v.is_manifold and not v.is_boundary}
    if not bad:
        break
    bmesh.ops.delete(bm, geom=list(bad), context="VERTS")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
nonman_after = sum(1 for e in bm.edges if not e.is_manifold)
bm.to_mesh(me)
bm.free()
me.update()
print("after cleanup: %d vertices, non-manifold %d" % (len(me.vertices), nonman_after), flush=True)


def defer_disp(vec):
    """Store a sculpt displacement, applied after the UV unwrap: unwrapping the sculpted curls and grooves directly
    cuts thousands of tiny islands whose margins starve the texture (a smeared face)."""
    at = me.attributes.get("pending_disp") or me.attributes.new("pending_disp", "FLOAT_VECTOR", "POINT")
    buf = np.zeros(len(me.vertices) * 3, np.float32)
    at.data.foreach_get("vector", buf)
    at.data.foreach_set("vector", (buf.reshape(-1, 3) + vec).astype(np.float32).ravel())


def vert_lab():
    at = [c for c in me.color_attributes if c.domain == "POINT"][0]
    buf = np.zeros(len(me.vertices) * 4, np.float32)
    at.data.foreach_get("color", buf)
    return rgb2lab(lin2srgb(buf.reshape(-1, 4)[:, :3])[None])[0]


def skin_of(lab):
    ch = np.hypot(lab[:, 1], lab[:, 2])
    hue = np.degrees(np.arctan2(lab[:, 2], lab[:, 1]))
    return (lab[:, 0] > 28) & (lab[:, 0] < 85) & (ch > 14) & (ch < 48) & (hue > 38) & (hue < 78)


# the photo is framed on the figure as generated: later steps (plinth squash, ears) move its extremes
co_frame = np.array([v.co[:] for v in me.vertices])
profile_log = None
if a.profile:
    # ---- head side profile. Image-to-3D models see the face from the front only: depth is guessed, so noses come
    # out flat and skulls oval. Fit the head's side silhouette, row by row, to a real side view: for each height,
    # move the front-most and back-most parts to the profile's extents, fading toward the head's centre line.
    from scipy import ndimage
    from PIL import ImageDraw
    cut_a = np.asarray(Image.open(a.cut).convert("RGBA"))[..., 3]
    fy = np.nonzero(cut_a.max(1) > 128)[0]
    co = np.array([v.co[:] for v in me.vertices])
    zmin, zmax = co[:, 2].min(), co[:, 2].max()
    zchin_share = zmax - (a.front_chin - fy.min()) / (fy.max() - fy.min()) * (zmax - zmin)
    # the chin height from the reference camera, not from a share of the figure height: the photo is a perspective
    # view from above, so its height shares are not the model's (the share put the chin 0.1 head low, and the whole
    # side profile was fitted to the wrong rows). Map the cut-out onto the model through the fitted camera and take
    # the front-most vertex seen at the chin pixel.
    from bpy_extras.object_utils import world_to_camera_view as w2c
    cam0 = bpy.data.objects.new("chincam", bpy.data.cameras.new("chincam"))
    K.col.objects.link(cam0)
    cam0.data.lens = 62
    l0 = Vector(rep["ref_camera"])
    cam0.location = l0
    cam0.rotation_euler = (Vector((0, 0, 1.6)) - l0).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam0
    cutw, cuth = cut_a.shape[1], cut_a.shape[0]
    scene.render.resolution_x, scene.render.resolution_y = cutw, cuth
    bpy.context.view_layer.update()
    uv0 = np.array([w2c(scene, cam0, Vector(c))[:] for c in co])
    fx_ = np.nonzero(cut_a.max(0) > 128)[0]
    s_ = (fy.max() - fy.min()) / ((uv0[:, 1].max() - uv0[:, 1].min()) * cuth)
    pxu0 = (uv0[:, 0] - (uv0[:, 0].min() + uv0[:, 0].max()) / 2) * cutw * s_ + (fx_.min() + fx_.max()) / 2
    pyu0 = fy.max() - (uv0[:, 1] - uv0[:, 1].min()) * cuth * s_
    x_c = float(a.nose.split(",")[0]) if a.nose else (fx_.min() + fx_.max()) / 2
    near = np.hypot(pxu0 - x_c, pyu0 - a.front_chin) < 4
    if a.proj_ortho:
        zchin = zchin_share                      # a level orthographic projection keeps height shares
    elif near.sum() >= 3:
        vis = np.flatnonzero(near)[np.argsort(uv0[near, 2])[:3]]        # the closest to the camera = what is seen
        zchin = float(np.median(co[vis, 2]))
    else:
        zchin = zchin_share
    bpy.data.objects.remove(cam0)
    # curls are displaced after this fit and raise the hair surface by about this much: the rendered head top, the
    # reference's hair top and a chin share measured on renders all include them
    curl_out = 0.9 * a.curl_depth * (zmax - zmin) if a.curls else 0.0
    ztop = zmax + curl_out
    if a.chin_share is not None:
        zchin = ztop - a.chin_share * (ztop - zmin)
    print("chin height: %.3f from the camera (%.3f from the figure share, %+.0f %% of the head)" % (
        zchin, zchin_share, 100 * (zchin - zchin_share) / (zmax - zchin)), flush=True)
    head_h = ztop - zchin
    cam_xy = np.array(rep["ref_camera"][:2], float)
    fwd = np.r_[cam_xy / np.linalg.norm(cam_xy), 0.0]           # the face looks toward the reference camera
    side = np.cross([0, 0, 1.0], fwd)
    u, sx = co @ fwd, co @ side
    pr = np.asarray(Image.open(a.profile).convert("RGB")).astype(float) / 255
    pm = np.linalg.norm(rgb2lab(pr) - [100, 0, 0], axis=2) > 10
    pm = ndimage.binary_opening(pm, np.ones((3, 3)))
    lb, n = ndimage.label(pm)
    pm = ndimage.binary_fill_holes(lb == 1 + np.argmax(ndimage.sum(pm, lb, range(1, n + 1))))
    # the profile's skin (the neck): under the chin the silhouette's front is the shirt collar, standing forward of
    # the neck. Fitting the neck skin to it gave a throat sloping from the chin to the collar (gen 7)
    lab_pr = rgb2lab(pr)
    ch_pr = np.hypot(lab_pr[..., 1], lab_pr[..., 2])
    hu_pr = np.degrees(np.arctan2(lab_pr[..., 2], lab_pr[..., 1]))
    pskin = pm & (lab_pr[..., 0] > 25) & (ch_pr > 12) & (ch_pr <= 62) & (hu_pr > 28) & (hu_pr <= 70)
    pskin = ndimage.binary_opening(pskin, np.ones((3, 3)))
    if a.profile_faces == "right":
        pm = pm[:, ::-1]
        pskin = pskin[:, ::-1]
    rt, rc = [float(v) for v in a.profile_rows.split(",")]
    k = head_h / (rc - rt)                                      # model units per profile pixel
    nb = 80
    zlow = zchin - 0.16 * head_h                                 # under the chin: jaw underside and neck
    edges_z = np.linspace(zlow, zmax, nb + 1)
    skin_v = skin_of(vert_lab())
    zc = (edges_z[:-1] + edges_z[1:]) / 2
    head = co[:, 2] > zlow - 0.02 * head_h
    s_mid = np.median(sx[head])
    hw_half = np.percentile(np.abs(sx[head] - s_mid), 98)
    mf = np.full(nb, np.nan); mb = np.full(nb, np.nan); rf = np.full(nb, np.nan); rb = np.full(nb, np.nan)
    rfs = np.full(nb, np.nan)                                   # front of the skin, rows under the chin
    for i in range(nb):
        sel = head & (co[:, 2] >= edges_z[i]) & (co[:, 2] < edges_z[i + 1])
        row = int(round(rt + (ztop - zc[i]) / k))
        xs_ = np.nonzero(pm[np.clip(row, 0, pm.shape[0] - 1)])[0]
        if sel.sum() < 5 or len(xs_) == 0:
            continue
        # the profile's front line is the face's centre line (nose, lips, chin): measure the model there too, else
        # wide flat cheeks hide a missing nose and chin
        mid = sel & (np.abs(sx - s_mid) < 0.15 * hw_half)
        if zc[i] < zchin:                                       # below the chin: the neck, not the collar
            mid &= skin_v
            if mid.sum() < 3:
                continue
        mf[i] = u[mid].max() if mid.sum() >= 3 else u[sel].max()
        mb[i] = u[sel].min()
        rf[i], rb[i] = -xs_.min() * k, -xs_.max() * k             # face on the left: smaller x = more forward
        if a.neck_skin and zc[i] < zchin:
            sk_ = np.nonzero(pskin[np.clip(row, 0, pm.shape[0] - 1)])[0]
            if len(sk_):
                rfs[i] = -sk_.min() * k
    ok = ~np.isnan(mf) & ~np.isnan(rf)
    if curl_out:
        # hair rows: the curls will add curl_out outward, so fit the smooth cap that much inside the outline
        z_e = ztop - (a.profile_eye - rt) * k if a.profile_eye is not None else zchin + 0.5 * head_h
        rb = rb + curl_out * np.clip((zc - zchin + 0.02 * head_h) / (0.08 * head_h), 0, 1)   # nape hair too
        rf = rf - curl_out * np.clip((zc - z_e - 0.15 * head_h) / (0.06 * head_h), 0, 1)
    # a row measured on a few stray vertices (a curl tip, the collar edge) is an outlier: median over 5 rows
    for arr in (mf, mb, rf, rb):
        arr[ok] = ndimage.median_filter(arr[ok], size=5, mode="nearest")
    # anchor: same mid-depth over the cranium rows (upper half), where both are hair-and-skull
    if a.profile_eye is not None and a.profile_anchor == "head":
        z_eye_a = ztop - (a.profile_eye - rt) * k
        band = ok & (zc > z_eye_a) & (zc < zmax - 0.1 * head_h)
        shift = np.mean(((mf + mb) / 2)[band]) - np.mean(((rf + rb) / 2)[band])
    elif a.profile_eye is not None:
        # anchor the front at the brow / eye band: a whole-face shift wrecks the projected photo
        z_eye = ztop - (a.profile_eye - rt) * k
        band = ok & (zc > z_eye - 0.02 * head_h) & (zc < z_eye + 0.12 * head_h)
        shift = np.mean(mf[band]) - np.mean(rf[band])
    else:
        cran = ok & (zc > zchin + 0.5 * head_h)
        shift = np.mean(((mf + mb) / 2)[cran]) - np.mean(((rf + rb) / 2)[cran])
    rf, rb = rf + shift, rb + shift
    if a.neck_skin:
        # skin rows under the chin: the neck line; rows where the collar hides the neck keep the last neck depth
        rfs = rfs + shift
        for i in range(nb - 2, -1, -1):
            if zc[i] < zchin and np.isnan(rfs[i]):
                rfs[i] = rfs[i + 1]
        n_neck = int(((zc < zchin) & ~np.isnan(rfs) & ok).sum())
        rf_skin = np.where((zc < zchin) & ~np.isnan(rfs), rfs, rf)
        print("neck: %d rows under the chin fitted to the profile's skin (collar front %.3f ahead of the neck)" % (
            n_neck, float(np.nanmax(np.where(zc < zchin, rf - rf_skin, np.nan)) / head_h) if n_neck else 0.0),
            flush=True)
    else:
        rf_skin = rf
    # the panel <-> model mapping, for --proj-profile / --proj-back: column = (shift - u) / k, row = rt + (ztop - z) / k
    pmap = {"k": k, "shift": shift, "rt": rt, "ztop": ztop, "zchin": zchin, "head_h": head_h, "fwd": fwd,
            "side": side, "s_mid": float(s_mid), "flip": a.profile_faces == "right", "curl_out": curl_out}
    dfr = np.where(ok, rf_skin - mf, 0.0)
    dbk = np.where(ok, rb - mb, 0.0)
    dfr = np.clip(ndimage.gaussian_filter1d(dfr, 1.0), np.where(zc < zchin, -0.3, -a.profile_max) * head_h,
                  a.profile_max * head_h)
    dbk = ndimage.gaussian_filter1d(dbk, 1.5)
    if not a.fit_neck:
        dbk = dbk * np.clip((zc - zchin) / (0.04 * head_h), 0, 1)      # the nape stays; the front carves the jaw
    dfr = dfr * np.clip((zc - zlow) / (0.03 * head_h), 0, 1)
    mfi = np.interp(co[:, 2], zc[ok], mf[ok])
    mbi = np.interp(co[:, 2], zc[ok], mb[ok])
    cen = (mfi + mbi) / 2
    span_ok = ((mfi - cen) > 0.12 * head_h) & ((cen - mbi) > 0.12 * head_h)   # degenerate rows move nothing
    tf = np.clip((u - cen) / (mfi - cen + 1e-9), 0, 1) ** a.profile_power * span_ok
    tb = np.clip((u - cen) / (mbi - cen + 1e-9), 0, 1) ** 2 * span_ok
    # the profile is the face's centre line; above the brow the outline is the hair cap, as wide as the head
    lat_w = a.profile_width
    if a.profile_eye is not None:
        z_eye0 = ztop - (a.profile_eye - rt) * k
        lat_w = a.profile_width + (1.0 - a.profile_width) * np.clip((co[:, 2] - z_eye0 - 0.12 * head_h) / (0.1 * head_h), 0, 1)
    lat = np.exp(-((sx - np.median(sx[head])) / (lat_w * hw_half)) ** 2)
    inz = np.clip((co[:, 2] - zlow) / (0.02 * head_h), 0, 1)
    # under the chin the skin moves both ways; the collar only back (a collar standing up to the jaw hides the neck)
    inz = np.where(co[:, 2] < zchin, inz * skin_v, inz)
    # --fit-neck: the back of the neck follows the profile too, skin only (the collar stays)
    wbk = np.where(co[:, 2] < zchin, skin_v * np.clip((co[:, 2] - zlow) / (0.04 * head_h), 0, 1), 1.0) \
        if a.fit_neck else 1.0
    du = inz * (tf * lat * np.interp(co[:, 2], zc, dfr) + wbk * tb * np.interp(co[:, 2], zc, dbk))
    du = np.clip(du, -0.3 * head_h, 0.3 * head_h)
    # a collar standing up in front of the neck (the reference shows neck skin there): push the cloth back to the
    # profile, rows under the chin only, never forward
    dcl = np.zeros(nb)
    for i in range(nb):
        if not ok[i] or zc[i] >= zchin - 0.02 * head_h:
            continue
        sel = head & (co[:, 2] >= edges_z[i]) & (co[:, 2] < edges_z[i + 1]) & ~skin_v & \
            (np.abs(sx - s_mid) < 0.5 * hw_half)
        if sel.sum() >= 3:
            dcl[i] = min(rf[i] - u[sel].max(), 0.0)
    dcl = ndimage.gaussian_filter1d(dcl, 1.0)
    dcl_v = np.interp(co[:, 2], zc, dcl)
    u_front = np.interp(co[:, 2], zc, np.where(ok & (dcl < 0), np.nan_to_num(rf) - dcl, 1e3))
    tcl = np.clip(1 - (u_front - u) / (0.08 * head_h), 0, 1) * ~skin_v * (co[:, 2] < zchin)
    du = du + tcl * dcl_v
    if (dcl < 0).any():
        print("collar pushed back up to %.0f %% of the head height" % (-100 * dcl.min() / head_h), flush=True)
    co = co + fwd[None] * du[:, None]
    if a.front_fit is not None and a.profile_eye is not None:
        # front view, width axis: scale each hair row about the face centre so each side meets the cut-out outline
        z_eye_f = ztop - (a.profile_eye - rt) * k
        cut_px = (ztop - zchin) / (a.front_chin - fy.min())          # model units per cut-out pixel (head scale)
        xcf = int(round(a.front_fit))
        sxn = co @ side
        nbf = 40
        ze = np.linspace(z_eye_f, zmax, nbf + 1)
        fl = np.full(nbf, np.nan); fr = np.full(nbf, np.nan)
        hcap = co[:, 2] > z_eye_f - 0.02 * head_h
        for i in range(nbf):
            zc_ = 0.5 * (ze[i] + ze[i + 1])
            y = int(round(fy.min() + (ztop - zc_) / cut_px))
            rowa = cut_a[np.clip(y, 0, cut_a.shape[0] - 1)] > 128
            if not rowa.any():
                continue
            xs_ = np.nonzero(rowa)[0]
            wl, wr = (xcf - xs_.min()) * cut_px - curl_out, (xs_.max() - xcf) * cut_px - curl_out
            sel = hcap & (co[:, 2] >= ze[i]) & (co[:, 2] < ze[i + 1])
            if sel.sum() < 10:
                continue
            ml, mr = s_mid - sxn[sel].min(), sxn[sel].max() - s_mid
            # which image side is which model side: the camera looks along -fwd, so image left = -side or +side
            fl[i], fr[i] = wl / max(ml, 1e-6), wr / max(mr, 1e-6)
        okf = ~np.isnan(fl)
        if okf.sum() >= 5:
            zcf = 0.5 * (ze[:-1] + ze[1:])
            # one factor per row: the mean of both sides (the head is made symmetric, the photo is not quite)
            ff = np.clip(ndimage.median_filter(((fl + fr) / 2)[okf], 5, mode="nearest"), 0.8, 1.2)
            fz_ = np.interp(co[:, 2], zcf[okf], ff)
            wz_ = np.clip((co[:, 2] - z_eye_f) / (0.08 * head_h), 0, 1)
            fz_ = 1 + (fz_ - 1) * wz_
            co = co + side[None] * ((sxn - s_mid) * (fz_ - 1))[:, None]
            print("front fit: hair width x %.2f..%.2f above the eyes" % (ff.min(), ff.max()), flush=True)
    if a.fill_face and a.profile_eye is not None and a.ear:
        # chubby cheeks and a full jaw: row by row, front half of the head, skin only
        ex_, ey_, ew_, eh_ = [float(v) for v in a.ear.split(",")]
        c_u = -ex_ * k + shift                                       # the ear sits at the head's depth centre
        z_eye = ztop - (a.profile_eye - rt) * k
        u_now, s_now = co @ fwd, co @ side - s_mid
        F_row = np.interp(co[:, 2], zc[ok], rf[ok])
        rows_w = np.zeros(len(co))
        zone_f = skin_v & (co[:, 2] < z_eye) & (co[:, 2] > zchin - 0.08 * head_h) & (u_now > c_u)
        # model half-width of the face per row (front part only: ears and hair excluded by depth)
        Wr = np.full(nb, np.nan)
        for i in range(nb):
            sel = zone_f & (co[:, 2] >= edges_z[i]) & (co[:, 2] < edges_z[i + 1]) & \
                (u_now > c_u + 0.25 * (np.interp(zc[i], zc[ok], rf[ok]) - c_u))
            if sel.sum() >= 8:
                Wr[i] = np.percentile(np.abs(s_now[sel]), 97)
        okw = ~np.isnan(Wr)
        if okw.sum() >= 3:
            Wsm = ndimage.median_filter(Wr[okw], 5, mode="nearest")
            rows_w = np.interp(co[:, 2], zc[okw], Wsm)
            D = np.maximum(F_row - c_u, 1e-3)
            du_ = u_now - c_u
            z_bot = np.full(len(co), zchin - 0.04 * head_h)
            front_w = np.zeros(len(co), bool)
            under = np.zeros(len(co), bool)
            if a.fill_front is not None:
                pxs = (ztop - zmin) / (fy.max() - fy.min())               # model units per cut-out pixel
                z_ear_bot = ztop - (ey_ + eh_ / 2 - rt) * k
                zr = np.linspace(zchin - 0.01 * head_h, z_ear_bot, 40)
                wr_ = np.full(len(zr), np.nan)
                xc = int(round(a.fill_front))
                for j, zz in enumerate(zr):
                    y = int(round(fy.min() + (ztop - zz) / pxs))
                    rowa = cut_a[np.clip(y, 0, cut_a.shape[0] - 1)] > 128
                    if not rowa[xc]:
                        continue
                    l_ = xc - np.argmin(rowa[xc::-1]) + 1 if not rowa[:xc + 1].all() else 0
                    r_ = xc + np.argmin(rowa[xc:]) - 1 if not rowa[xc:].all() else len(rowa) - 1
                    wr_[j] = (r_ - l_) / 2 * pxs
                okr = ~np.isnan(wr_)
                if okr.sum() >= 3:
                    wfront = np.interp(co[:, 2], zr[okr], ndimage.median_filter(wr_[okr], 3, mode="nearest"))
                    front_w = (co[:, 2] < z_ear_bot) & (co[:, 2] > zchin - 0.01 * head_h)
                    rows_w = np.where(front_w, wfront, rows_w)
                    # under the chin: a rounded underside (an ellipse quarter from the chin row down), not the neck
                    F_chin = np.interp(zchin, zc[ok], rf[ok])
                    W_chin = np.interp(zchin, zr[okr], wr_[okr])
                    q = np.clip((zchin - co[:, 2]) / (0.07 * head_h), 0, 1)
                    under = (co[:, 2] < zchin) & (q < 1)
                    ell = np.sqrt(1 - q ** 2)
                    D = np.where(under, np.maximum(D, (F_chin - c_u) * ell), D)
                    rows_w = np.where(under, W_chin * (0.7 + 0.3 * ell), rows_w)
                    z_bot = np.full(len(co), zchin - 0.08 * head_h)
                    # the chin underside is in shadow on the source image: not skin by colour, but not hair or cloth
                    lab_u = vert_lab()
                    ch_u = np.hypot(lab_u[:, 1], lab_u[:, 2])
                    hue_u = np.degrees(np.arctan2(lab_u[:, 2], lab_u[:, 1]))
                    shade = under & ~((lab_u[:, 0] < 22) & (ch_u < 12)) & (hue_u > 20) & (hue_u < 80) & (u_now > c_u)
                    zone_f = zone_f | shade
                    print("fill front: %d chin-underside vertices (%d of them shaded skin)" % (
                        int((under & zone_f).sum()), int((shade & ~skin_v).sum())), flush=True)
                    print("fill front: face half-width %.3f..%.3f below the ears (model %.3f..%.3f)" % (
                        np.nanmin(wr_), np.nanmax(wr_), np.nanmin(Wsm), np.nanmax(Wsm)), flush=True)
            if a.fill_jaw and a.fill_front is None:
                # the jaw keeps the cheek width down to the chin; its underside rises from the chin to the jaw corner
                rows_w = np.maximum(rows_w, a.fill_jaw * Wsm.max())
                z_bot = zchin - 0.06 * head_h + 0.10 * head_h * (1 - np.clip(du_ / D, 0, 1))
            pe = a.fill_face
            t = (np.abs(s_now / rows_w) ** pe + np.abs(du_ / D) ** pe + 1e-12) ** (-1.0 / pe)
            # below the ears the front silhouette is known: what sticks out of it is pulled in too
            grow = np.clip(t - 1, np.where(front_w, -0.3, 0.0), np.where(under, 3.0, 0.6)) * zone_f
            fz = np.clip((z_eye - co[:, 2]) / (0.06 * head_h), 0, 1) * \
                np.clip((co[:, 2] - z_bot) / (0.07 * head_h), 0, 1) ** 0.7     # a wide fade: no shelf at the jaw
            grow *= fz
            if under.any():
                uz = under & zone_f
                print("chin underside: t median %.2f, fz median %.2f, grow max %.2f, du/D median %.2f, |s|/W median %.2f"
                      % (np.median(t[uz]), np.median(fz[uz]), grow[uz].max(), np.median((du_ / D)[uz]),
                         np.median(np.abs(s_now / rows_w)[uz])), flush=True)
            dvec = (fwd[None] * du_[:, None] + side[None] * s_now[:, None]) * (0.9 * grow)[:, None]
            evf = np.zeros(len(me.edges) * 2, np.int64)
            me.edges.foreach_get("vertices", evf)
            evf = evf.reshape(-1, 2)
            Af = sparse.coo_matrix((np.ones(len(evf) * 2), (np.r_[evf[:, 0], evf[:, 1]], np.r_[evf[:, 1], evf[:, 0]])),
                                   (len(co), len(co))).tocsr()
            Af = sparse.diags(1.0 / np.maximum(np.asarray(Af.sum(1)).ravel(), 1)) @ Af
            for _ in range(6):
                dvec = Af @ dvec
            co = co + dvec
            # the push stretches and folds thin triangles (dark tick marks in renders): relax the filled skin
            moved_f = (Af @ (np.linalg.norm(dvec, axis=1) > 1e-4).astype(float)) > 0
            for _ in range(10):
                co = co + (moved_f * 0.5)[:, None] * (Af @ co - co)
            print("fill face: %d vertices pushed out, max %.3f (%.0f %% of the head height)" % (
                int((np.linalg.norm(dvec, axis=1) > 0.002).sum()), np.linalg.norm(dvec, axis=1).max(),
                100 * np.linalg.norm(dvec, axis=1).max() / head_h), flush=True)
    # round the jaw underside: carving leaves a flat shelf from the chin to the neck. Relax the skin there
    # (umbrella passes on the front half, from just below the chin line to a little above it)
    evj = np.zeros(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", evj)
    evj = evj.reshape(-1, 2)
    nvj = len(co)
    Aj = sparse.coo_matrix((np.ones(len(evj) * 2), (np.r_[evj[:, 0], evj[:, 1]], np.r_[evj[:, 1], evj[:, 0]])),
                           (nvj, nvj)).tocsr()
    Aj = sparse.diags(1.0 / np.maximum(np.asarray(Aj.sum(1)).ravel(), 1)) @ Aj
    # (kept below the chin line: relaxing across it lifts the chin underside)
    jaw = skin_v & (co[:, 2] > zchin - 0.16 * head_h) & (co[:, 2] < zchin - 0.02 * head_h) & ((co @ fwd) > cen)
    jw = np.clip(1 - np.abs(co[:, 2] - (zchin - 0.08 * head_h)) / (0.07 * head_h), 0, 1) * jaw
    for _ in range(8 if a.fill_front is not None else 25):   # the front fill already shapes a round underside
        co = co + (jw[:, None] * 0.6) * (Aj @ co - co)
    if a.symmetrize:
        from scipy.spatial import cKDTree as _KD
        hd = np.flatnonzero(co[:, 2] > zchin - 0.25 * head_h)
        wz = np.clip((co[hd, 2] - (zchin - 0.25 * head_h)) / (0.08 * head_h), 0, 1)   # fades into the shoulders
        for _ in range(a.symmetrize):
            ph = co[hd]
            mir = ph - 2 * ((ph @ side) - s_mid)[:, None] * side[None]
            j = _KD(ph).query(mir)[1]
            target = 0.5 * (ph + (ph[j] - 2 * ((ph[j] @ side) - s_mid)[:, None] * side[None]))
            co[hd] = ph + wz[:, None] * (target - ph)
        # a light relax: nearest-neighbour pairs on an uneven mesh leave a little grain
        for _ in range(2):
            co[hd] = co[hd] + (wz * 0.3)[:, None] * ((Aj @ co)[hd] - co[hd])
        print("symmetrize: %d head vertices, %d passes about the face plane" % (len(hd), a.symmetrize), flush=True)
    if a.fit_torso:
        # the panel's chest rows against the model's (both silhouettes, arms included): their mid-depth offset is how
        # far the head sits forward of the torso compared with the reference (gen 7: 0.11 of the head height, a
        # forward-craned head, and the side panel's collar and vest projected that far off). Move the head and neck
        # by it, fading out down the neck; then one registration maps the panel onto both head and torso
        ut = co @ fwd
        d_f, d_b = [], []
        for zz in np.linspace(zchin - 0.15 * head_h, zchin - 0.45 * head_h, 21):
            row = int(round(rt + (ztop - zz) / k))
            if row < 0 or row >= pm.shape[0] - 3:
                continue
            xs_ = np.nonzero(pm[row])[0]
            sel = np.abs(co[:, 2] - zz) < 0.01 * head_h
            if len(xs_) < 2 or not pm[row + 3].any() or sel.sum() < 20:   # rows above a cleared panel bottom only
                continue
            d_f.append(shift - xs_.min() * k - ut[sel].max())
            d_b.append(shift - xs_.max() * k - ut[sel].min())
        if len(d_f) >= 3:
            d_t = float(np.median(np.r_[d_f, d_b]))
            wt = np.clip((co[:, 2] - (zchin - 0.15 * head_h)) / (0.15 * head_h), 0, 1)
            wt = wt * wt * (3 - 2 * wt)                          # the whole head moves; the shoulders stay
            co = co - fwd[None] * (d_t * wt)[:, None]
            shift, rf, rb = shift - d_t, rf - d_t, rb - d_t
            mf, mb = mf - d_t, mb - d_t                          # the check plot: "before" in the moved frame
            pmap["shift"] = shift
            print("fit torso: %d chest rows, torso %.3f behind the head's place (front %.3f, back %.3f of the head "
                  "height): head moved %s" % (len(d_f), d_t / head_h, np.median(d_f) / head_h,
                                              np.median(d_b) / head_h, "back" if d_t > 0 else "forward"), flush=True)
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    # check sheet: profile curves (reference green, before grey, after red)
    u2 = co @ fwd
    af = np.full(nb, np.nan); ab = np.full(nb, np.nan)
    for i in range(nb):
        sel = head & (co[:, 2] >= edges_z[i]) & (co[:, 2] < edges_z[i + 1])
        if sel.sum() >= 5:
            mid = sel & (np.abs(co @ side - s_mid) < 0.15 * hw_half)
            af[i], ab[i] = (u2[mid].max() if mid.sum() >= 3 else u2[sel].max()), u2[sel].min()
    sc = 400 / head_h
    img_p = Image.new("RGB", (520, 460), "white")
    dr = ImageDraw.Draw(img_p)
    ox = 260 - sc * np.nanmean((rf + rb) / 2)
    for curve_f, curve_b, colr in ((rf, rb, (40, 160, 60)), (mf, mb, (150, 150, 150)), (af, ab, (210, 40, 40))):
        for cv in (curve_f, curve_b):
            pts = [(ox + sc * cv[i], 430 - sc * (zc[i] - zchin)) for i in range(nb) if not np.isnan(cv[i])]
            dr.line(pts, fill=colr, width=3)
    img_p.save(os.path.join(a.out, "profile_fit.png"))
    profile_log = {"rows": int(ok.sum()), "max_front_move": round(float(np.abs(dfr).max() / head_h), 3),
                   "max_back_move": round(float(np.abs(dbk).max() / head_h), 3)}
    print("profile fit: %s (shares of the head height); check %s" % (profile_log, "profile_fit.png"), flush=True)

    if a.ear:
        # ---- ears: the generator leaves a smooth bump. Sculpt, in the ear's own side-view ellipse, a raised helix
        # rim, the concha hollow (in front of and below the centre, toward the ear canal) and the antihelix ridge,
        # along the vertex normals, then shade the hollows so they read on the print and in renders
        ex, ey, ew, eh = [float(v) for v in a.ear.split(",")]
        eu, ez = -ex * k + shift, ztop - (ey - rt) * k
        ru, rz = ew / 2 * k, eh / 2 * k
        nrm = np.array([v.normal[:] for v in me.vertices])
        s0 = np.median(sx[head])
        sx = co @ side
        moved = 0
        ear_w = np.zeros(len(co))
        ear_cov = np.zeros(len(co))
        ear_specs = []
        for sgn in (1.0, -1.0):
            du_, dz_ = (co @ fwd - eu) / ru, (co[:, 2] - ez) / rz
            r = np.hypot(du_, dz_)
            out = sgn * (nrm @ side) > 0.25
            # outermost layer only: the ear's own surface, not the head behind it
            zone = out & (r < 1.15) & (sgn * (sx - s0) > 0)
            if a.ear_move:
                # the generator's ear: the most lateral skin within ~2.5 ear radii of the reference ear
                lat0 = sgn * (sx - s0)
                win = skin_v & (sgn * (nrm @ side) > 0) & (np.abs(du_) < 2.5) & (np.abs(dz_) < 2.2) & (lat0 > 0)
                if win.sum() > 30:
                    p70, p99 = np.percentile(lat0[win], [70, 99])
                    we = np.clip((lat0 - p70) / (p99 - p70 + 1e-9), 0, 1) ** 2 * win
                    cu_src = (we * (co @ fwd)).sum() / we.sum()
                    cz_src = (we * co[:, 2]).sum() / we.sum()
                    dmove = np.array([eu - cu_src, ez - cz_src])
                    rs = np.hypot((co @ fwd - cu_src) / ru, (co[:, 2] - cz_src) / rz)
                    wm = np.clip((2.4 - rs) / 1.2, 0, 1) ** 2 * (sgn * (sx - s0) > 0.3 * hw_half)
                    co = co + wm[:, None] * (fwd[None] * dmove[0] + np.array([0, 0, 1.0])[None] * dmove[1])
                    sx = co @ side
                    du_, dz_ = (co @ fwd - eu) / ru, (co[:, 2] - ez) / rz
                    r = np.hypot(du_, dz_)
                    zone = out & (r < 1.15) & (sgn * (sx - s0) > 0)
                    print("ear %+d moved by (%.3f, %.3f) = %.0f %% of the head height" % (
                        sgn, dmove[0], dmove[1], 100 * np.hypot(*dmove) / head_h), flush=True)
            if zone.sum() < 10:
                continue
            # round the outline first: generators grow ears into upright points (elf ears). Measure the skull side
            # just around the ear, and pull in whatever stands out more than a rounded ear allows
            lat_out = sgn * (sx - s0)
            ring_ = out & (r > 1.3) & (r < 1.8) & (lat_out > 0)
            if ring_.sum() > 10:
                base_s = np.percentile(lat_out[ring_], 60)
                allow = 0.55 * ru * np.sqrt(np.clip(1 - (r / 1.1) ** 2, 0, 1))
                over = out & (r < 1.8) & (lat_out > base_s + allow)
                pull = (lat_out - base_s - allow) * over
                if a.ear_move:
                    # a moved ear is a crumpled flap: rebuild it as a smooth shell (set, not only pulled in)
                    shell = (0.08 if a.ear_build else 0.6) * ru * np.clip(1 - (r / 1.05) ** 2, 0, 1) ** 0.35
                    wsh = np.clip((1.35 - r) / 0.3, 0, 1) * out * (lat_out > base_s - 0.3 * ru)
                    pull = np.where(wsh > 0, (lat_out - base_s - shell) * wsh, pull)
                co = co - (sgn * pull)[:, None] * side[None]
                if a.ear_move:
                    # the flap and the hair dragged along with it are lumpy: relax the ear zone before sculpting it
                    eve = np.zeros(len(me.edges) * 2, np.int64)
                    me.edges.foreach_get("vertices", eve)
                    eve = eve.reshape(-1, 2)
                    Ae = sparse.coo_matrix((np.ones(len(eve) * 2), (np.r_[eve[:, 0], eve[:, 1]],
                                            np.r_[eve[:, 1], eve[:, 0]])), (len(co), len(co))).tocsr()
                    Ae = sparse.diags(1.0 / np.maximum(np.asarray(Ae.sum(1)).ravel(), 1)) @ Ae
                    wr = np.clip((1.4 - r) / 0.3, 0, 1) * out * 0.7
                    for _ in range(12):
                        co = co + wr[:, None] * (Ae @ co - co)
                sx = co @ side
                print("ear %+d: %d vertices pulled into a round outline" % (sgn, int(over.sum())), flush=True)
                if a.ear_build:
                    ear_specs.append(dict(sgn=sgn, u=eu, z=ez, s=s0 + sgn * base_s, ru=ru, rz=rz))
            ang = np.arctan2(dz_, -du_)                      # 0 = toward the back of the head
            rim = np.exp(-((r - 0.82) / 0.13) ** 2)
            anti = 0.55 * np.exp(-((r - 0.5) / 0.1) ** 2) * (np.cos(ang - 0.6) > 0)   # upper back arc
            rc = np.hypot(du_ - 0.18, dz_ + 0.12) / 0.42                              # concha, front-low
            concha = np.exp(-rc ** 2)
            fade = np.clip((1.15 - r) / 0.25, 0, 1)
            prof_e = (rim + anti - 1.2 * concha) * fade * zone * (0.0 if a.ear_build else 1.0)
            co = co + nrm * (a.ear_depth * 2 * ru * prof_e)[:, None]
            ear_w = np.maximum(ear_w, np.clip(-prof_e, 0, 1))
            ear_cov = np.maximum(ear_cov, np.clip((1.1 - r) / 0.2, 0, 1) * (sgn * (sx - s0) > 0.3 * hw_half))
            moved += int((np.abs(prof_e) > 0.05).sum())
        me.vertices.foreach_set("co", co.astype(np.float32).ravel())
        at_e = [c for c in me.color_attributes if c.domain == "POINT"][0]
        buf = np.zeros(len(co) * 4, np.float32)
        at_e.data.foreach_get("color", buf)
        buf = buf.reshape(-1, 4)
        if a.ear_move:
            # the ear is skin all over: a moved ear drags hair colour and the old hairline along
            sk_col = np.median(buf[skin_v & (ear_cov == 0) & (co[:, 2] < ez) & (co[:, 2] > zchin), :3], axis=0)
            buf[:, :3] = buf[:, :3] * (1 - ear_cov[:, None]) + sk_col[None] * ear_cov[:, None]
            # the old ear's skin left in the hair above the new ear: paint it hair
            lab_h = rgb2lab(lin2srgb(buf[:, :3])[None])[0]
            hair_c = (lab_h[:, 0] < 30) & (np.hypot(lab_h[:, 1], lab_h[:, 2]) < 20) & (co[:, 2] > ez)
            if hair_c.sum() > 20:
                hcol = np.median(buf[hair_c, :3], axis=0)
                r_e = np.hypot((co @ fwd - eu) / ru, (co[:, 2] - ez) / rz)
                patch = skin_of(lab_h) & (r_e < 3.0) & (co[:, 2] > ez + 0.9 * rz) & (ear_cov == 0) & \
                    (np.abs(co @ side - s0) > 0.5 * hw_half)
                buf[patch, :3] = hcol
                print("ears: %d skin vertices left in the hair repainted" % int(patch.sum()), flush=True)
        buf[:, :3] *= (1 - (0.3 if a.ear_move else 0.45) * ear_w)[:, None]   # a darker hollow (linear colour)
        at_e.data.foreach_set("color", buf.ravel())
        me.update()
        print("ears: %d vertices sculpted at profile (%.0f, %.0f)" % (moved, ex, ey), flush=True)

if a.skin_even and a.profile:
    # ---- even skin on the face sides and under the jaw: the front photo only covers what faces the camera; the
    # rest keeps the generator's vertex colours, with baked shadows and smears. Average the skin there and lift
    # what is far darker than the face's own skin tone
    at_s = [c for c in me.color_attributes if c.domain == "POINT"][0]
    cs = np.zeros(len(me.vertices) * 4, np.float32)
    at_s.data.foreach_get("color", cs)
    cs = cs.reshape(-1, 4)
    co_s = np.array([v.co[:] for v in me.vertices])
    lab_s = vert_lab()
    chs = np.hypot(lab_s[:, 1], lab_s[:, 2])
    hue_s = np.degrees(np.arctan2(lab_s[:, 2], lab_s[:, 1]))
    hair_s = (lab_s[:, 0] < 30) & (chs < 18)
    cloth_s = hue_s > 82                                     # olive collar, not skin
    z_top = ztop - (a.profile_eye - rt) * k if a.profile_eye is not None else zchin + 0.5 * head_h
    region = (co_s[:, 2] > zchin - 0.14 * head_h) & (co_s[:, 2] < z_top) & ~hair_s & ~cloth_s & \
        ((co_s @ fwd) > np.median(co_s[head] @ fwd))
    sk = skin_of(lab_s) & region
    tone = np.median(cs[sk, :3], axis=0)
    ev_s = np.zeros(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", ev_s)
    ev_s = ev_s.reshape(-1, 2)
    keep = region[ev_s[:, 0]] & region[ev_s[:, 1]]
    ev_s = ev_s[keep]
    As = sparse.coo_matrix((np.ones(len(ev_s) * 2), (np.r_[ev_s[:, 0], ev_s[:, 1]], np.r_[ev_s[:, 1], ev_s[:, 0]])),
                           (len(cs), len(cs))).tocsr()
    deg = np.asarray(As.sum(1)).ravel()
    As = sparse.diags(1.0 / np.maximum(deg, 1)) @ As
    lum = cs[:, :3] @ np.array([0.2126, 0.7152, 0.0722])
    tl = tone @ np.array([0.2126, 0.7152, 0.0722])
    c3 = cs[:, :3].copy()
    dark = np.clip((0.6 * tl - lum) / (0.4 * tl), 0, 1) * region   # far darker than the skin tone: a baked shadow
    c3 = c3 * (1 - dark[:, None]) + tone[None] * dark[:, None]
    for _ in range(a.skin_even):
        c3 = np.where((region & (deg > 0))[:, None], 0.5 * c3 + 0.5 * (As @ c3), c3)
    cs[:, :3] = np.where(region[:, None], c3, cs[:, :3])
    at_s.data.foreach_set("color", cs.ravel())
    me.update()
    print("skin even: %d vertices, %d shadows lifted" % (int(region.sum()), int((dark > 0.2).sum())), flush=True)

if a.seams:
    # ---- skin / cloth seams: label skin by colour, subdivide around the boundary, groove it, lift the cloth lip
    def skin_lab():
        # "body" = skin, plus the hair at the nape (where hair meets the collar at the back)
        lab = vert_lab()
        zz = np.array([v.co.z for v in me.vertices])
        zc_ = zchin if a.profile else zz.min() + 0.6 * np.ptp(zz)
        nape = (lab[:, 0] < 30) & (np.hypot(lab[:, 1], lab[:, 2]) < 20) & (zz > zc_ - 0.08 * np.ptp(zz))
        # skin in shadow (under the jaw, behind the ear) is still skin: a groove there is a scratch across the face
        ch_ = np.hypot(lab[:, 1], lab[:, 2])
        hu_ = np.degrees(np.arctan2(lab[:, 2], lab[:, 1]))
        shadow = (hu_ > 20) & (hu_ < 80) & (ch_ > 8) & (ch_ < 35) & (lab[:, 0] < 45)
        return skin_of(lab) | nape | shadow

    def boundary(skin):
        ev = np.zeros(len(me.edges) * 2, np.int64)
        me.edges.foreach_get("vertices", ev)
        ev = ev.reshape(-1, 2)
        cross = skin[ev[:, 0]] != skin[ev[:, 1]]
        b = np.zeros(len(skin), bool)
        b[ev[cross].ravel()] = True
        # body only: on the face, skin meets eyes, brows and lips, which must not be grooved
        zz = np.array([v.co.z for v in me.vertices])
        zlim = zchin if a.profile else zz.min() + 0.6 * np.ptp(zz)
        b &= zz < zlim
        return b, ev

    skin = skin_lab()
    # tidy the label: drop specks (a few vertices) by majority over neighbours
    bnd, ev = boundary(skin)
    nv = len(skin)
    A = sparse.coo_matrix((np.ones(len(ev) * 2), (np.r_[ev[:, 0], ev[:, 1]], np.r_[ev[:, 1], ev[:, 0]])), (nv, nv)).tocsr()
    A = sparse.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ (A + sparse.identity(nv, format="csr"))
    sm = skin.astype(float)
    for _ in range(3):
        sm = A @ sm
    skin = sm > 0.5
    height = np.ptp(np.array([v.co.z for v in me.vertices]))
    width = 2.5 * a.seams * height
    co = np.array([v.co[:] for v in me.vertices])
    bnd, ev = boundary(skin)
    near = cKDTree(co[bnd]).query(co)[0] < 3 * width
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    sel = [e for e in bm.edges if near[e.verts[0].index] and near[e.verts[1].index]]
    mean_e = np.mean([e.calc_length() for e in sel]) if sel else 0
    cuts = int(np.clip(round(mean_e / width) - 1, 0, 3))
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=sel, cuts=cuts, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(me)
    bm.free()
    me.update()
    skin = skin_lab()
    bnd, ev = boundary(skin)
    nv = len(skin)
    A = sparse.coo_matrix((np.ones(len(ev) * 2), (np.r_[ev[:, 0], ev[:, 1]], np.r_[ev[:, 1], ev[:, 0]])), (nv, nv)).tocsr()
    A = sparse.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ (A + sparse.identity(nv, format="csr"))
    sm = skin.astype(float)
    for _ in range(3):
        sm = A @ sm
    skin = sm > 0.5
    bnd, ev = boundary(skin)
    co = np.array([v.co[:] for v in me.vertices])
    nrm = np.array([v.normal[:] for v in me.vertices])
    dist = cKDTree(co[bnd]).query(co)[0]
    groove = np.exp(-(dist / width) ** 2)
    lip = (~skin) * np.exp(-((dist - 1.6 * width) / (1.2 * width)) ** 2)     # the cloth edge stands proud
    disp = a.seams * height * (0.8 * lip - groove)
    defer_disp(nrm * disp[:, None])
    at_s = [c for c in me.color_attributes if c.domain == "POINT"][0]
    buf = np.zeros(nv * 4, np.float32)
    at_s.data.foreach_get("color", buf)
    buf = buf.reshape(-1, 4)
    buf[:, :3] *= (1 - 0.35 * groove)[:, None]                           # the groove reads in shadow
    at_s.data.foreach_set("color", buf.ravel())
    me.update()
    print("seams: %d boundary vertices, groove width %.3f, %d cuts" % (int(bnd.sum()), width, cuts), flush=True)

if a.curls:
    # ---- curly hair: subdivide the hair, then sculpt spiral curls with grooves between them, and shade the grooves
    def vcols():
        at = [c for c in me.color_attributes if c.domain == "POINT"][0]
        buf = np.zeros(len(me.vertices) * 4, np.float32)
        at.data.foreach_get("color", buf)
        return at, buf.reshape(-1, 4)

    def hair_mask():
        at, lin = vcols()
        lab = rgb2lab(lin2srgb(lin[:, :3])[None])[0]
        zz = np.array([v.co.z for v in me.vertices])
        z0, z1 = zz.min(), zz.max()
        dark = (lab[:, 0] < a.hair_l) & (np.hypot(lab[:, 1], lab[:, 2]) < 20) & (zz > z0 + 0.55 * (z1 - z0))
        # keep the big dark patches only: pupils, brows and lashes are dark too
        from scipy.sparse.csgraph import connected_components
        ev = np.zeros(len(me.edges) * 2, np.int64)
        me.edges.foreach_get("vertices", ev)
        ev = ev.reshape(-1, 2)
        ev = ev[dark[ev[:, 0]] & dark[ev[:, 1]]]
        g = sparse.coo_matrix((np.ones(len(ev)), (ev[:, 0], ev[:, 1])), (len(dark), len(dark)))
        _, lbl = connected_components(g, directed=False)
        sizes = np.bincount(lbl[dark], minlength=lbl.max() + 1)
        dark &= sizes[lbl] > 0.1 * dark.sum()
        return at, lin, lab, dark, z1 - z0

    at, lin, lab, dark, height = hair_mask()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    hv = set(np.flatnonzero(dark).tolist())
    faces = [f for f in bm.faces if sum(v.index in hv for v in f.verts) >= 2]
    edges = list({e for f in faces for e in f.edges})
    mean_edge = np.mean([e.calc_length() for e in edges]) if edges else 0
    cuts = int(np.clip(round(mean_edge / (a.curls * height / 3.0)), 0, 3))
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=edges, cuts=cuts, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(me)
    bm.free()
    me.update()
    at, lin, lab, dark, height = hair_mask()
    nv = len(me.vertices)
    ev = np.zeros(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", ev)
    ev = ev.reshape(-1, 2)
    A = sparse.coo_matrix((np.ones(len(ev) * 2), (np.r_[ev[:, 0], ev[:, 1]], np.r_[ev[:, 1], ev[:, 0]])), (nv, nv)).tocsr()
    A = A + sparse.identity(nv, format="csr")
    A = sparse.diags(1.0 / np.asarray(A.sum(1)).ravel()) @ A
    hw = dark.astype(float)
    for _ in range(4):
        hw = A @ hw                                     # soft edge at the hairline
    co = np.array([v.co[:] for v in me.vertices])
    nrm = np.array([v.normal[:] for v in me.vertices])
    r = a.curls * height
    # curl centres: greedy Poisson-disc over the hair vertices, random order, spacing 1.7 r
    rng = np.random.default_rng(7)
    cand = rng.permutation(np.flatnonzero(hw > 0.5))
    centres = []
    tree_c = None
    for i in cand:
        if centres and len(centres) % 64 == 0:
            tree_c = cKDTree(co[centres])
        if tree_c is not None and tree_c.query(co[i])[0] < 1.7 * r:
            continue
        if any(np.linalg.norm(co[i] - co[j]) < 1.7 * r for j in centres[-64 - len(centres) % 64:]):
            continue
        centres.append(i)
    centres = np.array(centres)
    dist, near = cKDTree(co[centres]).query(co, k=1)
    c_co, c_n = co[centres][near], nrm[centres][near]
    off = co - c_co
    off -= (off * c_n).sum(1, keepdims=True) * c_n          # in the curl's tangent plane
    t1 = np.cross(c_n, np.where(np.abs(c_n[:, 2:3]) < 0.9, [[0, 0, 1]], [[1, 0, 0]]))
    t1 /= np.linalg.norm(t1, axis=1, keepdims=True) + 1e-9
    t2 = np.cross(c_n, t1)
    phase = rng.uniform(0, 2 * np.pi, len(centres))[near]
    th = (np.arctan2((off * t2).sum(1), (off * t1).sum(1)) + phase) % (2 * np.pi)
    d = np.linalg.norm(off, axis=1) / r
    ring_r = 0.25 + 0.55 * th / (2 * np.pi)                # a spiral: the ring opens as it turns
    ring = np.exp(-((d - ring_r) / 0.17) ** 2)
    dome = np.clip(1 - d ** 2, 0, 1)
    prof = 0.35 * dome + 0.9 * ring - 0.8 * np.clip(d - 0.8, 0, 1)    # grooves between curls
    defer_disp(nrm * (a.curl_depth * height * prof * hw)[:, None])
    # the generator's painted blobs fight the sculpted curls: even the hair colour out first (mesh-smoothed)
    base = lab.copy()
    for _ in range(25):
        base = A @ base
    lab = lab + hw[:, None] * (base - lab)
    # colour: darker grooves, a soft sheen on the curl tops (what makes strands read at print size)
    lab[:, 0] += hw * (10.0 * ring - 8.0 * np.clip(d - 0.7, 0, 0.3) / 0.3 - 3.0)
    lab[:, 0] = np.clip(lab[:, 0], 2, 100)
    # baked specular streaks of the source image make curls look wet and glued: cap the hair lightness
    lab[:, 0] = np.where(hw > 0, (1 - hw) * lab[:, 0] + hw * np.minimum(lab[:, 0], 34.0), lab[:, 0])
    lin[:, :3] = srgb2lin(lab2rgb(lab[None])[0])
    at.data.foreach_set("color", lin.astype(np.float32).ravel())
    me.update()
    print("curls: %d curls of radius %.3f on %d hair vertices (%d cuts)" % (len(centres), r, int((hw > 0.5).sum()),
          cuts), flush=True)


def fuse(parts, label):
    """Join closed part solids into the figure. Not a boolean union: the exact boolean scrambles point attributes
    (colours and the pending sculpt displacement: a face split at the mouth, a plinth in coloured wedges). Each part
    is a closed solid sunk into the figure, so slicers print the overlap as one volume."""
    bpy.ops.object.select_all(action="DESELECT")
    for po in parts:
        po.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()
    bmc = bmesh.new()
    bmc.from_mesh(me)
    nm = sum(1 for e in bmc.edges if not e.is_manifold)
    bmc.free()
    print("%s fused: %d vertices, non-manifold edges %d" % (label, len(me.vertices), nm), flush=True)


def part_mesh(name, verts, faces, cols):
    pm_ = bpy.data.meshes.new(name)
    pm_.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    pm_.update()
    c0 = [c for c in me.color_attributes if c.domain == "POINT"][0]
    ca = pm_.color_attributes.new(c0.name, c0.data_type, "POINT")
    ca.data.foreach_set("color", np.c_[cols, np.ones(len(cols))].astype(np.float32).ravel())
    if me.attributes.get("pending_disp"):
        pm_.attributes.new("pending_disp", "FLOAT_VECTOR", "POINT")
    pm_.attributes.new("added_part", "INT", "POINT").data.foreach_set("value", np.ones(len(verts), np.int32))
    po = bpy.data.objects.new(name, pm_)
    ob.users_collection[0].objects.link(po)
    po.matrix_world = ob.matrix_world.copy()
    return po


if a.ear and a.ear_build and a.profile and ear_specs:
    # ---- modelled ears: a closed solid per ear, its outer face a height field over the ear's side-view oval
    # (polar grid), its inner face sunk into the skull; fused by a boolean union
    at_k = [c for c in me.color_attributes if c.domain == "POINT"][0]
    ck = np.zeros(len(me.vertices) * 4, np.float32)
    at_k.data.foreach_get("color", ck)
    ck = ck.reshape(-1, 4)[:, :3]
    cok = np.array([v.co[:] for v in me.vertices])
    labk = vert_lab()
    skk = skin_of(labk) & (cok[:, 2] < ear_specs[0]["z"]) & (cok[:, 2] > zchin)
    tone_e = np.median(ck[skk], axis=0) if skk.sum() > 20 else np.array([0.45, 0.22, 0.12])
    # the face around the ears is the projected photo: the ears take the photo's skin, not the generator's (paler,
    # yellower: the ears read as plastic add-ons, gen 7)
    ph_ = np.asarray(Image.open(a.cut).convert("RGBA")).astype(float) / 255
    ys_ph = np.nonzero(ph_[..., 3].max(1) > 0.5)[0]
    lab_ph = rgb2lab(ph_[..., :3])
    ch_ph = np.hypot(lab_ph[..., 1], lab_ph[..., 2])
    hu_ph = np.degrees(np.arctan2(lab_ph[..., 2], lab_ph[..., 1]))
    rows_ph = np.arange(ph_.shape[0])[:, None]
    skin_ph = (ph_[..., 3] > 0.5) & (lab_ph[..., 0] > 35) & (lab_ph[..., 0] < 85) & (ch_ph > 18) & (ch_ph < 62) & \
        (hu_ph > 38) & (hu_ph < 66) & (rows_ph < ys_ph.min() + 0.4 * (ys_ph.max() - ys_ph.min()))
    if skin_ph.sum() > 200:
        tone_e = srgb2lin(np.median(ph_[..., :3][skin_ph], axis=0))
        print("ears: photo skin tone %s (linear)" % np.round(tone_e, 3), flush=True)
    NR, NA = 26, 96
    parts = []
    for sp in ear_specs:
        sgn, ru, rz = sp["sgn"], sp["ru"], sp["rz"]
        tilt = math.radians(10)                     # faces a little forward
        n_e = sgn * side * math.cos(tilt) + fwd * math.sin(tilt)
        xb = -fwd - (-fwd @ n_e) * n_e
        xb /= np.linalg.norm(xb)
        yu = np.cross(n_e, xb)
        if yu[2] < 0:
            yu = -yu
        lean = math.radians(12)                     # the top leans back
        xb, yu = xb * math.cos(lean) - yu * math.sin(lean), yu * math.cos(lean) + xb * math.sin(lean)
        cen = sp["u"] * fwd + sp["s"] * side + np.array([0, 0, sp["z"]])
        T, sink = 0.42 * ru, 0.7 * ru
        rho = np.linspace(0, 1, NR + 1)[1:]
        th = np.linspace(0, 2 * np.pi, NA, endpoint=False)
        RHO, TH = np.meshgrid(rho, th, indexing="ij")
        X, Y = RHO * np.cos(TH), RHO * np.sin(TH)  # X toward the back, Y up
        X = X * (1 - 0.22 * np.clip(-Y, 0, 1))      # the lobe is narrower than the top
        deg = np.degrees(TH)
        front_low = np.exp(-(((deg - 195 + 180) % 360 - 180) / 40) ** 2)     # where the ear joins the cheek
        g = 1 - 0.9 * front_low
        rim = np.exp(-((RHO - 0.86) / 0.085) ** 2) * g
        scapha = np.exp(-((RHO - 0.69) / 0.065) ** 2) * g * (1 - np.exp(-(((deg - 270 + 180) % 360 - 180) / 30) ** 2))
        anti = np.exp(-((RHO - 0.5) / 0.08) ** 2) * np.clip(np.cos(TH - 0.5), 0, 1) ** 0.7
        conc = np.exp(-(np.hypot(X + 0.12, Y + 0.12) / 0.34) ** 2)
        tragus = np.exp(-(np.hypot(X + 0.62, Y + 0.12) / 0.16) ** 2)
        lobe = np.exp(-(np.hypot(X - 0.0, Y + 0.8) / 0.25) ** 2)
        edge = np.sqrt(np.clip((1 - RHO) / 0.09, 0, 1))
        H = T * np.clip(0.3 + 0.25 * np.sqrt(np.clip(1 - RHO ** 2, 0, 1)) + 0.7 * rim - 0.35 * scapha
                        + 0.4 * anti - 0.85 * conc + 0.45 * tragus + 0.25 * lobe, 0.04, None) * edge
        H = H + a.ear_flare * ru * np.clip((X + 0.3) / 1.3, 0, 1) * edge     # the back edge stands off the head
        def P(x, y, h):
            return cen[None] + (x * ru)[:, None] * xb[None] + (y * rz)[:, None] * yu[None] + h[:, None] * n_e[None]
        top = P(X.ravel(), Y.ravel(), H.ravel())
        bot = P(X.ravel(), Y.ravel(), np.full(X.size, -sink))
        cT, cB = cen + n_e * H[0].mean(), cen - n_e * sink
        verts = np.vstack([top, bot, cT[None], cB[None]])
        nTB = X.size
        iT, iB = nTB * 2, nTB * 2 + 1
        idx = lambda i, j: i * NA + (j % NA)
        faces = []
        for j in range(NA):
            faces.append((iT, idx(0, j), idx(0, j + 1)))
            faces.append((iB, nTB + idx(0, j + 1), nTB + idx(0, j)))
            for i in range(NR - 1):
                faces.append((idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)))
                faces.append((nTB + idx(i, j), nTB + idx(i, j + 1), nTB + idx(i + 1, j + 1), nTB + idx(i + 1, j)))
            i = NR - 1
            faces.append((idx(i, j), nTB + idx(i, j), nTB + idx(i, j + 1), idx(i, j + 1)))
        # winding: outward normals on the outer face for sgn +1; mirror flips them
        if np.dot(np.cross(xb, yu), n_e) < 0:
            faces = [f[::-1] for f in faces]
        shade = np.clip(1 - 0.45 * conc.ravel() - 0.2 * scapha.ravel(), 0.4, 1)
        cols = np.vstack([tone_e[None] * shade[:, None], np.repeat(tone_e[None] * 0.8, nTB + 2, 0)])
        parts.append(part_mesh("ear%+d" % sgn, verts, faces, cols))
    fuse(parts, "ears")

if a.plinth:
    # ---- clean plinth: a bevelled disc as tall and wide as the generator's base; the lumpy base is pressed inside it
    cop = np.array([v.co[:] for v in me.vertices])
    zp = cop[:, 2]
    Hf, z0p = np.ptp(zp), zp.min()
    low = zp < z0p + 0.12 * Hf
    cxy = np.median(cop[low][:, :2], 0)
    rp = np.hypot(*(cop[:, :2] - cxy).T)
    Rb = np.percentile(rp[zp < z0p + 0.03 * Hf], 97)
    nzp = np.array([v.normal.z for v in me.vertices])
    ring_p = low & (rp > 0.7 * Rb) & (rp < 1.0 * Rb) & (nzp > 0.7)
    z_top = z0p + np.median(zp[ring_p] - z0p)              # the top face of the base, around the feet
    Rc = 1.01 * np.percentile(rp[zp < z_top], 99)
    # the base's own lumps rise above its top face, as high as the shoes' toes. Keep the shoes: an ellipse per leg
    # (found on the trouser hems), reaching forward a shoe length; press everything else that is low
    fxy = fwd[:2] / np.linalg.norm(fwd[:2]) if a.profile else np.array([0.0, -1.0])
    sxy = np.array([-fxy[1], fxy[0]])
    legs = (zp > z_top + 0.07 * Hf) & (zp < z_top + 0.12 * Hf) & (rp < 0.9 * Rb)
    in_shoe = np.zeros(len(cop), bool)
    if legs.sum() > 40:
        ls = (cop[legs][:, :2] - cxy) @ sxy
        for half in (ls < np.median(ls), ls >= np.median(ls)):
            pts = cop[legs][half][:, :2]
            c_l = pts.mean(0)
            r_l = np.percentile(np.linalg.norm(pts - c_l, axis=1), 90)
            d_ = cop[:, :2] - (c_l + fxy * 0.45 * r_l)
            in_shoe |= ((d_ @ fxy) / (1.75 * r_l)) ** 2 + ((d_ @ sxy) / (1.2 * r_l)) ** 2 < 1
    press = (zp < z_top + 0.008 * Hf) | ((zp < z_top + 0.08 * Hf) & ~in_shoe)
    sc_r = np.where(press & (rp > 0.97 * Rc), 0.97 * Rc / np.maximum(rp, 1e-9), 1.0)
    cop[:, :2] = cxy + (cop[:, :2] - cxy) * sc_r[:, None]
    # squash, not clamp: clamped vertices land on one plane and an STL reader welds them into non-manifold edges
    cop[:, 2] = np.where(press, z_top - 0.003 * Hf - 0.05 * (z_top + 0.08 * Hf - zp), zp)
    me.vertices.foreach_set("co", cop.astype(np.float32).ravel())
    me.update()
    at_p = [c for c in me.color_attributes if c.domain == "POINT"][0]
    cp_ = np.zeros(len(me.vertices) * 4, np.float32)
    at_p.data.foreach_get("color", cp_)
    cp_ = cp_.reshape(-1, 4)[:, :3]
    pl_col = np.median(cp_[ring_p], axis=0)
    NAp, bev = 128, 0.012 * Hf
    th = np.linspace(0, 2 * np.pi, NAp, endpoint=False)
    prof_rz = [(0, z0p), (Rc - bev, z0p), (Rc, z0p + bev), (Rc, z_top - bev), (Rc - bev, z_top), (0, z_top)]
    verts, faces = [], []
    for rr, zz in prof_rz:
        for t_ in th:
            verts.append((cxy[0] + rr * math.cos(t_), cxy[1] + rr * math.sin(t_), zz))
    L = len(prof_rz)
    for i in range(L - 1):
        for j in range(NAp):
            faces.append((i * NAp + j, i * NAp + (j + 1) % NAp, (i + 1) * NAp + (j + 1) % NAp, (i + 1) * NAp + j))
    verts = np.array(verts)
    # collapse the two centre rings into single points
    verts[:NAp] = [cxy[0], cxy[1], z0p]
    verts[(L - 1) * NAp:] = [cxy[0], cxy[1], z_top]
    pmo = part_mesh("plinth", verts, faces, np.repeat(pl_col[None], len(verts), 0))
    bpy.context.view_layer.objects.active = pmo
    bpy.ops.object.select_all(action="DESELECT")
    pmo.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    print("plinth: radius %.3f, top %.3f (%.1f %% of the height)" % (Rc, z_top - z0p, 100 * (z_top - z0p) / Hf),
          flush=True)
    fuse([pmo], "plinth")

if a.taper_front is not None and a.profile:
    # ---- the lower face seen from the front: below the ears, each row's half-width is pulled in to the front
    # cut-out's (the run of pixels through column NOSE_X). The fills, the ear move and the generator leave the cheeks
    # and jaw wide (gen 7: +0.05 head heights at the mouth row). A lateral scale per row about the face plane: the
    # side profile does not change. Rows where the cut-out run includes the ears are wider than the model: no move.
    from scipy import ndimage
    co = np.array([v.co[:] for v in me.vertices])
    ap_t = np.zeros(len(co), np.int32)
    if me.attributes.get("added_part"):
        me.attributes["added_part"].data.foreach_get("value", ap_t)
    u_t, s_t = co @ fwd, co @ side - s_mid
    if a.ear:
        c_ut = -float(a.ear.split(",")[0]) * k + shift            # the ear sits at the head's depth centre
    else:
        c_ut = float(np.median(u_t[co[:, 2] > zchin]))
    pxs_t = (ztop - zmin) / (fy.max() - fy.min())                # model units per cut-out pixel
    z_lo, z_hi = zchin - 0.06 * head_h, zchin + 0.35 * head_h
    zt = np.linspace(z_lo, z_hi, 60)
    hb = 0.5 * (zt[1] - zt[0]) * 1.5
    xc_t = int(round(a.taper_front))
    zone_t = (ap_t == 0) & (co[:, 2] > z_lo - 0.05 * head_h) & (co[:, 2] < z_hi + 0.05 * head_h) & \
        (u_t > c_ut - 0.3 * head_h)
    tgt, mdl = np.full(len(zt), np.nan), np.full(len(zt), np.nan)
    if a.taper_panel:
        tp_path, tp_rows = a.taper_panel.rsplit("@", 1)
        tp_top, tp_chin = [float(v) for v in tp_rows.split(",")]
        tp_a = np.asarray(Image.open(tp_path).convert("RGBA"))[..., 3] > 128
        tgt = FS.panel_half_widths(tp_a, tp_top, tp_chin, (ztop - zt) / head_h) * head_h
    for j, zz in enumerate(zt):
        if not a.taper_panel:
            y = int(round(fy.min() + (ztop - zz) / pxs_t))
            rowa = cut_a[np.clip(y, 0, cut_a.shape[0] - 1)] > 128
            if rowa[xc_t]:
                l_ = xc_t - np.argmin(rowa[xc_t::-1]) + 1 if not rowa[:xc_t + 1].all() else 0
                r_ = xc_t + np.argmin(rowa[xc_t:]) - 1 if not rowa[xc_t:].all() else len(rowa) - 1
                tgt[j] = (r_ - l_) / 2 * pxs_t
        sel = zone_t & (np.abs(co[:, 2] - zz) < hb) & (u_t > c_ut - 0.1 * head_h)
        if sel.sum() >= 8:
            mdl[j] = np.percentile(np.abs(s_t[sel]), 99)
    okt = ~np.isnan(tgt) & ~np.isnan(mdl)
    # widening only below the ears: in the ears' rows the panel's run includes them, the model's does not
    if a.ear:
        ey_, eh_ = float(a.ear.split(",")[1]), float(a.ear.split(",")[3])
        z_ear_bot = ztop - (ey_ + 0.5 * eh_ - rt) * k
    else:
        z_ear_bot = zchin + 0.2 * head_h
    ratio = FS.taper_ratio(tgt, mdl, zt < z_ear_bot - 0.03 * head_h, lo=0.7, hi=max(1.0, a.taper_max), sigma=1.5)
    ratio[:2], ratio[-3:] = 1.0, 1.0
    ratio = ndimage.gaussian_filter1d(ratio, 1.0)
    r_v = np.interp(co[:, 2], zt, ratio, left=1.0, right=1.0)
    wu = np.clip((u_t - (c_ut - 0.3 * head_h)) / (0.2 * head_h), 0, 1) * zone_t
    s_new = s_t * (1 - wu * (1 - r_v))
    co = co + side[None] * (s_new - s_t)[:, None]
    evt = np.zeros(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", evt)
    evt = evt.reshape(-1, 2)
    At = sparse.coo_matrix((np.ones(len(evt) * 2), (np.r_[evt[:, 0], evt[:, 1]], np.r_[evt[:, 1], evt[:, 0]])),
                           (len(co), len(co))).tocsr()
    At = sparse.diags(1.0 / np.maximum(np.asarray(At.sum(1)).ravel(), 1)) @ At
    moved_t = (At @ (np.abs(s_new - s_t) > 1e-4).astype(float)) > 0
    for _ in range(4):                                           # relax the stretched triangles a little
        co = co + (moved_t * 0.4)[:, None] * (At @ co - co)
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    rr = ratio[okt] if okt.any() else np.ones(1)
    print("taper front: rows scaled to %.2f..%.2f of their width (%d vertices moved)" % (
        rr.min(), rr.max(), int((np.abs(s_new - s_t) > 1e-3).sum())), flush=True)


# ---------------------------------------------------------------- 2. projection of the reference photo
ref = Image.open(a.cut).convert("RGBA")
RW, RH = ref.size
alpha = np.asarray(ref)[..., 3]
ys, xs = np.nonzero(alpha > 128)
px0, px1, py0, py1 = xs.min(), xs.max(), ys.min(), ys.max()

cam = bpy.data.objects.new("refcam", bpy.data.cameras.new("refcam"))
K.col.objects.link(cam)
cam.data.lens = 62
loc = Vector(rep["ref_camera"])
if a.proj_ortho:
    zz_ = np.array([v.co.z for v in me.vertices])
    zmid_ = (zz_.min() + zz_.max()) / 2
    dxy = Vector((loc.x, loc.y, 0)).normalized()
    loc = Vector((0, 0, zmid_)) + dxy * 40.0          # far and level: facing tests see parallel rays
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.6 * (zz_.max() - zz_.min())
    cam.data.clip_end = 200
    cam.location = loc
    cam.rotation_euler = (Vector((0, 0, zmid_)) - loc).to_track_quat("-Z", "Y").to_euler()
else:
    cam.location = loc
    cam.rotation_euler = (Vector((0, 0, 1.6)) - loc).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = RW, RH
bpy.context.view_layer.update()



def cam_map():
    co = np.array([v.co[:] for v in me.vertices])
    nor = np.array([v.normal[:] for v in me.vertices])
    uvc = np.array([world_to_camera_view(scene, cam, Vector(c))[:2] for c in co])     # 0..1, origin bottom-left
    # frame on the generated figure only: an added plinth or ear changes the box and shifts the photo
    # frame on the figure as generated (saved before any sculpt): an added plinth or ear, or the old base squashed
    # into the plinth, changes the box and shifts the photo (features 8 % of the head too high)
    sub = co_frame
    if a.curls:
        # the curls (displaced later) raise the hair top: the photo's hair top belongs at the curled top, as in the
        # profile fit, else the whole face lands ~3 % of the head too low
        top_v = sub[np.argmax(sub[:, 2])] + [0, 0, 0.9 * a.curl_depth * np.ptp(sub[:, 2])]
        sub = np.vstack([sub, top_v[None]])
    uvf = np.array([world_to_camera_view(scene, cam, Vector(c))[:2] for c in sub])
    cx0, cx1 = uvf[:, 0].min(), uvf[:, 0].max()
    cy0, cy1 = uvf[:, 1].min(), uvf[:, 1].max()
    # the photo is not framed like the camera: map the camera silhouette box onto the photo's figure box (same
    # height, centres aligned), the way score.py aligns them
    s = (py1 - py0) / ((cy1 - cy0) * RH)
    pxu = ((uvc[:, 0] - (cx0 + cx1) / 2) * RW * s + (px0 + px1) / 2)                      # photo pixels
    pyu = (py1 - (uvc[:, 1] - cy0) * RH * s)
    if a.front_rows and a.profile:
        # --front-rows: each vertex's profile panel row (its height on the relief fitted to the profile) says
        # which photo row it should show; the camera puts photo rows linearly in height
        pr_, fr_ = np.array([[float(x) for x in q.split(":")] for q in a.front_rows.split(",")]).T
        order = np.argsort(pr_)
        pr_, fr_ = pr_[order], fr_[order]
        rows_v = pmap["rt"] + (pmap["ztop"] - co[:, 2]) / pmap["k"]
        lin = np.polyfit(co[:, 2], pyu, 1)                               # photo row of a height, here
        d_ = fr_ - np.polyval(lin, pmap["ztop"] - (pr_ - pmap["rt"]) * pmap["k"])
        span = 0.1 * pmap["head_h"] / pmap["k"]                          # 0.1 head heights, in panel rows
        taper = np.clip(1 - np.maximum(pr_[0] - rows_v, rows_v - pr_[-1]) / span, 0, 1)
        pyu = pyu + np.interp(rows_v, pr_, d_) * taper
        if not getattr(cam_map, "told", False):
            cam_map.told = True
            print("front rows: photo shifts %s px at profile rows %s" % (
                ", ".join("%+.1f" % v for v in d_), ", ".join("%.0f" % v for v in pr_)), flush=True)
    return co, nor, pxu, pyu


co, nor, pxu, pyu = cam_map()
if a.front_rows and a.profile:
    print("front rows: photo re-mapped on %d profile rows (%s)" % (len(a.front_rows.split(",")), a.front_rows),
          flush=True)
feats = []
if a.nose:
    nxp, nyp, nlen, _ = [float(v) for v in a.nose.split(",")]
    feats.append((nxp, nyp - 0.3 * nlen, 1.6 * nlen))
if a.mouth:
    mxp, myp, mw, _ = [float(v) for v in a.mouth.split(",")]
    feats.append((mxp, myp + 0.3 * mw, 1.2 * mw))
if feats:
    # refine the face around the features first: a nose tip or a lip edge needs vertices close together
    facing_cam = ((np.array(loc) - co) * nor).sum(1) > 0
    near_n = facing_cam & np.any([np.hypot(pxu - fx, pyu - fy_) < fr for fx, fy_, fr in feats], axis=0)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    sel = [e for e in bm.edges if near_n[e.verts[0].index] and near_n[e.verts[1].index]]
    bmesh.ops.subdivide_edges(bm, edges=sel, cuts=2, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(me)
    bm.free()
    me.update()
    co, nor, pxu, pyu = cam_map()
proj_uv = np.stack([pxu / RW, 1 - pyu / RH], 1)

tree = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
w = np.zeros(len(co))
for i, (c, n) in enumerate(zip(co, nor)):
    d = loc - Vector(c)
    dist = d.length
    d.normalize()
    facing = Vector(n).dot(d)
    if facing <= a.proj_facing:
        continue
    hit = tree.ray_cast(Vector(c) + d * 0.004, d, dist)
    if hit[0] is not None:
        continue
    xi, yi = int(np.clip(pxu[i], 0, RW - 1)), int(np.clip(pyu[i], 0, RH - 1))
    w[i] = min(1.0, (facing - a.proj_facing) / 0.35) * (alpha[yi, xi] / 255.0)
if me.attributes.get("added_part"):
    ap_w = np.zeros(len(co), np.int32)
    me.attributes["added_part"].data.foreach_get("value", ap_w)
    w[ap_w == 1] = 0.0                                         # modelled parts keep their own colour
print("projection covers %.0f %% of the vertices" % (100 * (w > 0.5).mean()), flush=True)

# image-to-3D models flatten what sticks out toward the camera (a nose seen from the side is a ridge at best):
# push the seen vertices around a photo point back toward the camera, along their own ray, with a smooth falloff
if a.bump:
    height = co[:, 2].max() - co[:, 2].min()
    seen = np.clip(w / 0.5, 0, 1)
    for b in a.bump:
        bx, by, depth, rad = [float(v) for v in b.split(",")]
        dshare = np.hypot(pxu - bx, pyu - by) / (py1 - py0)
        fall = np.exp(-(dshare / rad) ** 2 * 2.0) * seen
        ray = np.array(loc) - co
        ray /= np.linalg.norm(ray, axis=1, keepdims=True)
        co = co + ray * (depth * height * fall)[:, None]
        print("bump at (%.0f, %.0f): %d vertices moved, max %.3f" % (bx, by, (fall > 0.05).sum(),
              depth * height * fall.max()), flush=True)
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()

if a.nose:
    # nose seen from the front at (x, y) photo pixels; t runs 0 between the eyes .. 1 at the tip, > 1 under it
    nxp, nyp, nlen, ndepth = [float(v) for v in a.nose.split(",")]
    height = co[:, 2].max() - co[:, 2].min()
    seen = np.clip(w / 0.5, 0, 1)
    t = (pyu - (nyp - nlen)) / nlen
    dx = np.abs(pxu - nxp)
    half = nlen * (0.18 + 0.26 * np.clip(t, 0, 1))
    across = np.clip(1 - (dx / half) ** 2, 0, 1) ** 2
    along = np.where(t <= 1, 0.1 + 0.9 * np.clip(t, 0, 1) ** 2.4, np.exp(-((t - 1) / 0.22) ** 2))   # low bridge
    along = np.where(t < 0, np.exp(-(t / 0.15) ** 2) * 0.15, along)
    ridge = along * across
    tip = 0.4 * np.exp(-(np.hypot(dx, pyu - nyp) / (0.3 * nlen)) ** 2)        # a round button tip
    wings = 0.4 * np.exp(-(np.hypot(dx - 0.5 * nlen, pyu - (nyp + 0.1 * nlen)) / (0.2 * nlen)) ** 2)
    holes = -0.2 * np.exp(-(np.hypot(dx - 0.17 * nlen, pyu - (nyp + 0.2 * nlen)) / (0.08 * nlen)) ** 2)
    shape = np.maximum(ridge + tip, wings) + holes
    ray = np.array(loc) - co
    ray /= np.linalg.norm(ray, axis=1, keepdims=True)
    co = co + ray * (ndepth * height * shape * seen)[:, None]
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    print("nose: tip (%.0f, %.0f), %d vertices moved, tip out %.3f" % (nxp, nyp, int((shape * seen > 0.05).sum()),
          ndepth * height * (shape * seen).max()), flush=True)

if a.mouth or a.chin:
    # lips and chin: generators press them into the face plane. Relief toward the camera, as for the nose
    height = co[:, 2].max() - co[:, 2].min()
    seen = np.clip(w / 0.5, 0, 1)
    shape = np.zeros(len(co))
    mxp, myp, mw, mdepth = [float(v) for v in (a.mouth or "0,0,40,0").split(",")]
    if a.mouth:
        def ell(cx_, cy_, hx, hy):
            return np.clip(1 - ((pxu - cx_) / hx) ** 2 - ((pyu - cy_) / hy) ** 2, 0, 1) ** 1.5
        upper = 0.75 * ell(mxp, myp - 0.1 * mw, 0.5 * mw, 0.13 * mw)
        lower = 1.0 * ell(mxp, myp + 0.13 * mw, 0.42 * mw, 0.15 * mw)        # the pout
        line = -0.35 * np.exp(-((pyu - myp) / (0.025 * mw)) ** 2) * (np.abs(pxu - mxp) < 0.48 * mw)
        sulcus = -0.3 * np.exp(-((pyu - (myp + 0.33 * mw)) / (0.06 * mw)) ** 2) * np.exp(-((pxu - mxp) / (0.35 * mw)) ** 2)
        shape += np.maximum(upper, lower) + line + sulcus
    if a.chin:
        cxp, cyp, cdepth = [float(v) for v in a.chin.split(",")]
        ball = np.exp(-(np.hypot((pxu - cxp) / 1.2, pyu - cyp) / (0.38 * mw)) ** 2)
        if a.front_chin:                    # nothing below the chin line: a bump there reads as an Adam's apple
            ball *= np.clip((a.front_chin - pyu) / (0.12 * mw), 0, 1)
        shape += (cdepth / max(mdepth, 1e-6) if a.mouth else 1.0) * ball
        mdepth = mdepth if a.mouth else cdepth
    ray = np.array(loc) - co
    ray /= np.linalg.norm(ray, axis=1, keepdims=True)
    co = co + ray * (mdepth * height * shape * seen)[:, None]
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    print("mouth/chin: %d vertices moved, max out %.3f" % (int((np.abs(shape) * seen > 0.05).sum()),
          mdepth * height * (shape * seen).max()), flush=True)

# ---------------------------------------------------------------- 2a. final profile line (--profile-final)
# The profile fit ran on the generator's coarse mesh with a 5-row median and a smoothed move: it keeps the nose tip
# but fills the dip under the nose and the groove under the lower lip, and the sculpts above (placed on the front
# photo, whose nose and mouth can sit 0.02-0.03 head heights lower than the profile panel's) push the lips and chin
# out (gen 7: "nose flattened, lips too triangular"). Now that the face is refined, fit its centre line to the panel
# again, at the panel's own row resolution, from the brow to the chin.
if a.profile and a.profile_final and a.profile_eye is not None:
    from scipy import ndimage
    PF = pmap
    prf = np.asarray(Image.open(a.profile).convert("RGB")).astype(float) / 255
    pmf = np.linalg.norm(rgb2lab(prf) - [100, 0, 0], axis=2) > 10
    pmf = ndimage.binary_opening(pmf, np.ones((3, 3)))
    lbf, nlf = ndimage.label(pmf)
    pmf = ndimage.binary_fill_holes(lbf == 1 + np.argmax(ndimage.sum(pmf, lbf, range(1, nlf + 1))))
    if PF["flip"]:
        pmf = pmf[:, ::-1]
    kf, hf, rtf, ztf, zcf = PF["k"], PF["head_h"], float(a.profile_rows.split(",")[0]), PF["ztop"], PF["zchin"]
    z_eye_f = ztf - (a.profile_eye - rtf) * kf
    z_hi, z_lo = z_eye_f - 0.02 * hf, zcf + 0.005 * hf            # from just under the eye to the chin's underside
    me.update()
    co = np.array([v.co[:] for v in me.vertices])
    apf = np.zeros(len(co), np.int32)
    if me.attributes.get("added_part"):
        me.attributes["added_part"].data.foreach_get("value", apf)
    face_f = apf == 0                                            # the ears are modelled parts: they stay
    step = 0.004 * hf
    zg = np.arange(z_lo - 0.03 * hf, z_hi + 0.03 * hf, step)
    # the panel's front line on that grid (one panel row is ~0.003 of the head height)
    tgt = np.full(len(zg), np.nan)
    for j, zz in enumerate(zg):
        row = int(round(rtf + (ztf - zz) / kf))
        xs_ = np.nonzero(pmf[np.clip(row, 0, pmf.shape[0] - 1)])[0]
        if len(xs_):
            tgt[j] = PF["shift"] - xs_.min() * kf
    wz_g = np.clip((zg - (z_lo - 0.03 * hf)) / (0.03 * hf), 0, 1) * np.clip(((z_hi + 0.03 * hf) - zg) / (0.03 * hf), 0, 1)
    moved_tot = np.zeros(len(co))
    for it in range(4):
        uf_, sf_ = co @ PF["fwd"], co @ PF["side"] - PF["s_mid"]
        strip = face_f & (np.abs(sf_) < 0.04 * hf)
        if a.pf_band > 0.6:
            cur = FS.robust_front(uf_[strip], co[strip, 2], zg, a.pf_band * step, top_n=3)
        else:
            cur = np.full(len(zg), np.nan)
            for j, zz in enumerate(zg):
                sel = strip & (np.abs(co[:, 2] - zz) < 0.6 * step)
                if sel.sum() >= 2:
                    cur[j] = uf_[sel].max()
        okg = ~np.isnan(cur) & ~np.isnan(tgt)
        if okg.sum() < 10:
            break
        dl = np.zeros(len(zg))
        dl[okg] = np.clip(tgt[okg] - cur[okg], -0.08 * hf, 0.08 * hf)
        dl = ndimage.gaussian_filter1d(dl, a.pf_sigma) * wz_g
        front_z = np.interp(co[:, 2], zg[okg], cur[okg])
        # the move: full on the centre line at the front, fading across the face (lips and philtrum are ~0.25 of
        # the head wide) and into the depth (cheeks and jaw behind the front line keep their shape)
        w_lat = np.exp(-(sf_ / (0.11 * hf)) ** 2)
        w_dep = np.clip(1 - (front_z - uf_) / (0.12 * hf), 0, 1) ** 2
        # only surfaces that face forward follow the front line: pulled forward, the chin's underside folded into a
        # thin fin below the chin (gen 8 v4, seen on the clay profile)
        if a.pf_facing:
            me.vertices.foreach_set("co", co.astype(np.float32).ravel())
            me.update()
            nrm_f = np.array([v.normal[:] for v in me.vertices])
        w_fwd = np.clip((nrm_f @ PF["fwd"] - 0.15) / 0.35, 0, 1) if a.pf_facing else 1.0
        du = np.interp(co[:, 2], zg, dl) * w_lat * w_dep * face_f * w_fwd
        co = co + PF["fwd"][None] * du[:, None]
        moved_tot += np.abs(du)
        if it == 0:
            print("profile final: centre line off the panel by up to %.3f of the head height (%d rows)" % (
                np.abs(dl).max() / hf, int(okg.sum())), flush=True)
    # a light relax of what moved, along the surface only (the silhouette stays): folded slivers shade as dark ticks
    evf2 = np.zeros(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", evf2)
    evf2 = evf2.reshape(-1, 2)
    Af2 = sparse.coo_matrix((np.ones(len(evf2) * 2), (np.r_[evf2[:, 0], evf2[:, 1]], np.r_[evf2[:, 1], evf2[:, 0]])),
                            (len(co), len(co))).tocsr()
    Af2 = sparse.diags(1.0 / np.maximum(np.asarray(Af2.sum(1)).ravel(), 1)) @ Af2
    mv = np.clip(moved_tot / (0.01 * hf), 0, 1) * 0.3
    for _ in range(2):
        lap = Af2 @ co - co
        lap -= (lap @ PF["fwd"])[:, None] * PF["fwd"][None]      # slide across, never out of the silhouette
        co = co + mv[:, None] * lap
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    uf_ = co @ PF["fwd"]
    res = []
    for j, zz in enumerate(zg):
        sel = face_f & (np.abs(co @ PF["side"] - PF["s_mid"]) < 0.04 * hf) & (np.abs(co[:, 2] - zz) < 0.6 * step)
        if sel.sum() >= 2 and not np.isnan(tgt[j]) and wz_g[j] >= 1:
            res.append(abs(tgt[j] - uf_[sel].max()))
    print("profile final: %d vertices moved, residual median %.3f, max %.3f of the head height" % (
        int((moved_tot > 1e-4 * hf).sum()), np.median(res) / hf if res else -1, np.max(res) / hf if res else -1),
        flush=True)

# ---------------------------------------------------------------- 2a''. lower head carved on both axes (--carve-lower)
# Widths per row (the X axis) left the jaw running straight down into the collar, and a thin fin under the chin (the
# row fits push the last vertices of each row to the panel's line). The panels say more: seen from the front the skin
# narrows from the jaw to a neck, seen from the side the chin's underside rises to the neck. Every vertex between the
# ears' bottom and the panel's collar is brought inside both skin outlines at once: a half superellipse per row, the
# face panel's half-width across, the profile panel's skin front in depth (centred on the head's depth centre).
# Shrink only; the moves are diffused over the mesh so the jaw's underside is a curve, not a shelf.
if a.carve_lower and a.profile:
    import face_axes as FA
    from scipy import ndimage
    PC = pmap
    cl_path, cl_rows = a.carve_lower.rsplit("@", 1)
    cl_top, cl_chin = [float(v) for v in cl_rows.split(",")]
    me.update()
    co = np.array([v.co[:] for v in me.vertices])
    n_ = len(co)
    apc = np.zeros(n_, np.int32)
    if me.attributes.get("added_part"):
        me.attributes["added_part"].data.foreach_get("value", apc)
    lab_c = vert_lab()
    hair_c = (lab_c[:, 0] < a.hair_l + 8) & (np.hypot(lab_c[:, 1], lab_c[:, 2]) < 22)
    skin_c = skin_of(lab_c)
    hh_c, zc_c, zt_c = PC["head_h"], PC["zchin"], PC["ztop"]
    u_c, s_c, z_c = co @ PC["fwd"], co @ PC["side"] - PC["s_mid"], co[:, 2]
    head_uc = float(np.median(u_c[(z_c > zc_c) & (z_c < zt_c)]))
    # the face panel: skin component, its rows as head shares
    fp = np.asarray(Image.open(cl_path).convert("RGB")).astype(float) / 255
    kf = FA.classify(rgb2lab(fp))
    lf = rgb2lab(fp)[..., 0]
    mf_ = FA.measure_face(kf, lf, cl_top, cl_chin)
    comp_f = FS.skin_component(kf, (mf_["eye"] + 0.15 * (cl_chin - cl_top), mf_["cx"]),
                               lips_until=(mf_["mouth"] or cl_chin) + 0.06 * (cl_chin - cl_top),
                               shade=FS.shaded_skin(rgb2lab(fp)))
    # the profile panel (already flipped to face left with the fit): its skin component
    lab_p = rgb2lab(pr if not PC["flip"] else pr[:, ::-1])
    kp = FA.classify(lab_p)
    rows_nose = int(round(PC["rt"] + (zt_c - (zc_c + 0.25 * hh_c)) / PC["k"]))
    fr_p = np.flatnonzero(kp[rows_nose] == FA.SKIN)
    comp_p = FS.skin_component(kp, (rows_nose, fr_p[0] + 3 if len(fr_p) else kp.shape[1] // 3),
                               lips_until=PC["rt"] + (zt_c - (zc_c + 0.05 * hh_c)) / PC["k"],
                               shade=FS.shaded_skin(lab_p))
    if a.ear:
        ey_c, eh_c = float(a.ear.split(",")[1]), float(a.ear.split(",")[3])
        z_hi_c = zt_c - (ey_c + 0.5 * eh_c - PC["rt"]) * PC["k"]
    else:
        z_hi_c = zc_c + 0.2 * hh_c
    z_lo_c = zc_c - 0.3 * hh_c                                   # moved to the panel's collar top below
    zg = np.linspace(z_hi_c, z_lo_c, 90)                         # top to bottom
    sh = (zt_c - zg) / hh_c                                      # head shares
    fpx = cl_chin - cl_top
    A_ = FS.skin_half_widths(comp_f, cl_top + sh * fpx, mf_["cx"],
                             hidden=np.isin(kf, (FA.RED, FA.CLOTH, FA.HAIR))) * hh_c / fpx
    fr_ = FS.skin_fronts(comp_p, PC["rt"] + (zt_c - zg) / PC["k"])
    F_ = PC["shift"] - fr_ * PC["k"]                             # model u of the profile's skin front
    # rows where the collar hides the neck keep the last neck size; the collar's top row on the face panel
    collar_row = next((float(r) for r in range(int(cl_chin), kf.shape[0])
                       if kf[r, int(mf_["cx"])] in (FA.RED, FA.CLOTH)), float(kf.shape[0]))
    z_collar = zt_c - (collar_row - cl_top) / fpx * hh_c
    A_, F_ = FS.hold_last(A_), FS.hold_last(F_)
    z_lo_c = max(z_lo_c, z_collar - 0.02 * hh_c)                 # the collar and the chest keep their shape
    A_ = ndimage.gaussian_filter1d(A_, 1.5, mode="nearest")
    F_ = ndimage.gaussian_filter1d(F_, 1.5, mode="nearest")
    B_ = np.maximum(F_ - head_uc, 0.05 * hh_c)
    # zg decreases: interpolate on the reversed grid
    A_v = np.interp(z_c, zg[::-1], A_[::-1])
    B_v = np.interp(z_c, zg[::-1], B_[::-1])
    # the collar rises beside the neck (a V at the centre): cloth is carved only above its highest row
    col_rows = [c for c in mf_["collar"] if c is not None]
    z_collar_hi = zt_c - (min(col_rows) - cl_top) / fpx * hh_c if col_rows else z_collar
    # dark vertices in front of the ears are baked shadow under the jaw, not hair: carved too (the fin under the
    # chin was painted dark and escaped); behind the head's depth centre dark is the nape hair, kept
    hair_c &= u_c < head_uc
    zone = (apc == 0) & ~hair_c & (z_c < z_hi_c + 0.02 * hh_c) & (z_c > z_lo_c) & (skin_c | (z_c > z_collar_hi))
    w_c = np.clip((z_hi_c - z_c) / (0.06 * hh_c), 0, 1) * np.clip((z_c - z_lo_c) / (0.03 * hh_c), 0, 1) * zone
    du_c = u_c - head_uc
    if os.environ.get("CARVE_DEBUG"):
        for zz, a_, b_ in list(zip(zg, A_, B_))[::6]:
            sel_ = zone & (np.abs(z_c - zz) < 0.01 * hh_c)
            print("  carve row %.3f: target half-width %.3f front %.3f | model %.3f %.3f (%d vertices)" % (
                (zt_c - zz) / hh_c, a_ / hh_c, b_ / hh_c,
                np.abs(s_c[sel_]).max() / hh_c if sel_.any() else np.nan,
                du_c[sel_].max() / hh_c if sel_.any() else np.nan, int(sel_.sum())), flush=True)
    evc = np.zeros(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", evc)
    evc = evc.reshape(-1, 2)
    Ac = sparse.coo_matrix((np.ones(len(evc) * 2), (np.r_[evc[:, 0], evc[:, 1]], np.r_[evc[:, 1], evc[:, 0]])),
                           (n_, n_)).tocsr()
    Ac = sparse.diags(1.0 / np.maximum(np.asarray(Ac.sum(1)).ravel(), 1)) @ Ac
    co0 = co.copy()

    def carve(c):
        u_, s_ = c @ PC["fwd"] - head_uc, c @ PC["side"] - PC["s_mid"]
        z_ = c[:, 2]
        A_z = np.interp(z_, zg[::-1], A_[::-1])
        B_z = np.interp(z_, zg[::-1], B_[::-1])
        f = 1 - w_c * (1 - FS.carve_factor(s_, u_, A_z, B_z, a.carve_power))
        return c + PC["side"][None] * (s_ * (f - 1))[:, None] + \
            PC["fwd"][None] * np.where(u_ > 0, u_ * (f - 1), 0.0)[:, None]

    # carve, relax, carve again: the result lies inside both outlines and its underside is a curve, not a shelf
    relax_w = 0.5 * np.clip(Ac @ (w_c > 0).astype(float) * 2, 0, 1) * (apc == 0)
    for _ in range(5):
        co = carve(co)
        for _ in range(3):
            co = co + relax_w[:, None] * (Ac @ co - co)
    co = carve(co)
    moved_c = np.linalg.norm(co - co0, axis=1) > 1e-4
    big = np.linalg.norm(co - co0, axis=1).max() / hh_c
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    print("carve lower: %d vertices moved, up to %.3f head heights; neck half-width %.3f, collar at share %.3f" % (
        int(moved_c.sum()), big, float(np.nanmin(A_)) / hh_c, (zt_c - z_collar) / hh_c), flush=True)

# ---------------------------------------------------------------- 2a'. smoothing per body part (--part-smooth)
# The row-by-row fits above (profile, fills, taper, final line) move whole height bands: on a coarse generated mesh
# the bands show as horizontal stripes and creases. Box modellers avoid them by building each part from a coarse cage
# and subdividing it last; the equivalent here is a Taubin low-pass with its own strength per part (Taubin keeps the
# volume, unlike plain Laplacian passes). Curled hair, the modelled ears and the plinth never move.
if a.part_smooth and a.profile:
    PS = pmap
    strengths = {kv.split("=")[0].strip(): float(kv.split("=")[1]) for kv in a.part_smooth.split(",") if "=" in kv}
    me.update()
    co = np.array([v.co[:] for v in me.vertices])
    n_ = len(co)
    aps = np.zeros(n_, np.int32)
    if me.attributes.get("added_part"):
        me.attributes["added_part"].data.foreach_get("value", aps)
    lab_s = vert_lab()
    hair_s = (lab_s[:, 0] < a.hair_l + 8) & (np.hypot(lab_s[:, 1], lab_s[:, 2]) < 22)
    skin_s = skin_of(lab_s)
    free = (aps == 0) & ~hair_s
    hh_s, zc_s, zt_s = PS["head_h"], PS["zchin"], PS["ztop"]
    u_s, s_s = co @ PS["fwd"], co @ PS["side"] - PS["s_mid"]
    z_s = co[:, 2]
    head_u = float(np.median(u_s[(z_s > zc_s) & (z_s < zt_s)]))  # the head's depth centre (about the ears)
    z_eye_s = zt_s - (a.profile_eye - PS["rt"]) * PS["k"] if a.profile_eye is not None else zc_s + 0.45 * hh_s

    def band(z0, z1, ramp=0.04):
        r = ramp * hh_s
        return np.clip((z_s - z0) / r + 1, 0, 1) * np.clip((z1 - z_s) / r + 1, 0, 1)

    front = np.clip((u_s - head_u) / (0.08 * hh_s) + 0.5, 0, 1)
    masks = {
        "face": band(zc_s, z_eye_s + 0.04 * hh_s) * front * (np.abs(s_s) < 0.3 * hh_s),
        "jaw": band(zc_s - 0.1 * hh_s, zc_s + 0.3 * hh_s) * np.clip((u_s - head_u) / (0.1 * hh_s) + 1, 0, 1),
        "neck": band(zc_s - 0.28 * hh_s, zc_s - 0.02 * hh_s) * skin_s,
        "body": band(z_s.min() - 1, zc_s - 0.22 * hh_s) * ~skin_s,
    }
    masks = {kk: m_ * free for kk, m_ in masks.items()}
    passes_s, top_s = FS.part_weights(masks, strengths, n_)
    if top_s > 0:
        evs = np.zeros(len(me.edges) * 2, np.int64)
        me.edges.foreach_get("vertices", evs)
        evs = evs.reshape(-1, 2)
        As = sparse.coo_matrix((np.ones(len(evs) * 2), (np.r_[evs[:, 0], evs[:, 1]], np.r_[evs[:, 1], evs[:, 0]])),
                               (n_, n_)).tocsr()
        As = sparse.diags(1.0 / np.maximum(np.asarray(As.sum(1)).ravel(), 1)) @ As
        co2 = FS.taubin(co, As, passes_s / top_s, int(round(top_s)))
        me.vertices.foreach_set("co", co2.astype(np.float32).ravel())
        me.update()
        print("part smooth: " + ", ".join("%s %d vertices (%g passes)" % (kk, int((m_ > 0.5).sum()), strengths.get(kk, 0))
                                          for kk, m_ in masks.items()) +
              "; moved up to %.4f of the head height" % (np.linalg.norm(co2 - co, axis=1).max() / hh_s), flush=True)

# ---------------------------------------------------------------- 2b. side and back panels of a view sheet
# The front photo only grazes the sides of the head: the cheeks, jaw, ears and side hair come out as stretched
# streaks, and the back of the head keeps the generator's guess. A view sheet shows them: each panel is projected
# orthographically along its own axis onto the head surfaces that face it and see it (ray cast), on hair and skin
# only (on both sides: a vertex of hair or skin, a panel pixel of hair or skin), then all views are blended by facing
# (the most frontal view wins: weight x facing^4) and the result is mixed with the vertex colours by the best weight.
extra = []                                               # (uv layer, image path, weight, facing, uv)
if a.profile and (a.proj_profile or a.proj_back):
    from scipy import ndimage
    me.update()
    co = np.array([v.co[:] for v in me.vertices])
    nor = np.array([v.normal[:] for v in me.vertices])
    tree2 = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    ap_w2 = np.zeros(len(co), np.int32)
    if me.attributes.get("added_part"):
        me.attributes["added_part"].data.foreach_get("value", ap_w2)
    def classes(lab, hair_l, light_hair=False):
        """0 none, 1 hair, 2 skin, 3 red cloth, 4 olive / khaki cloth, 5 cream: a panel pixel only paints a vertex
        of the same class (skin onto hair made orange patches at the temples, gen 7)"""
        L_, ch_ = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
        hu_ = np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))
        cl = np.zeros(L_.shape, np.int8)
        cl[(L_ > 75) & (ch_ < 15)] = 5
        cl[(hu_ > 70) & (hu_ < 115) & (ch_ > 6) & (ch_ < 45) & (L_ > 30)] = 4
        cl[(L_ > 25) & (L_ < 88) & (ch_ > 12) & (ch_ <= 62) & (hu_ > 28) & (hu_ <= 70)] = 2
        cl[((ch_ > 62) & (hu_ > 10) & (hu_ < 50) & (L_ < 72)) | ((L_ < 45) & (ch_ > 40) & (hu_ > 12) & (hu_ < 45))] = 3
        hair = (L_ < hair_l) & (ch_ < 22) & ~((hu_ > 70) & (ch_ > 10))
        if light_hair:                                   # photo highlights on curls: light but nearly grey
            hair |= (L_ < 75) & (ch_ < 14) & ~((hu_ > 70) & (ch_ > 8))
        cl[hair] = 1
        return cl

    cls_v = classes(vert_lab(), a.hair_l + 10)
    PM = pmap
    head_v = (cls_v > 0) & (ap_w2 == 0)
    mrows = [float(v) for v in a.proj_max_rows.split(",")] if a.proj_max_rows else [None, None]
    frows = [float(v) for v in a.proj_free_rows.split(",")] if a.proj_free_rows else [None, None]

    def panel_prep(path, max_row, keep_light=None):
        """panel colours with the hair highlights capped (as on the front photo) and a soft hair-and-skin mask"""
        im = np.asarray(Image.open(path).convert("RGB")).astype(float) / 255
        lab = rgb2lab(im)
        L_, ch_ = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
        hu_ = np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))
        fig = np.linalg.norm(lab - [100, 0, 0], axis=2) > 10
        fig = ndimage.binary_opening(fig, np.ones((3, 3)))
        lb_, n_ = ndimage.label(fig)
        fig = ndimage.binary_fill_holes(lb_ == 1 + np.argmax(ndimage.sum(fig, lb_, range(1, n_ + 1))))
        if max_row is not None:
            fig[int(max_row):] = False
        cl = classes(lab, 42, light_hair=True)
        inner = ndimage.binary_erosion(fig, np.ones((5, 5)))
        ramp = np.ones(fig.shape)
        if max_row is not None:                          # fade out above the cut: no seam line across the cloth
            rows_ = np.arange(fig.shape[0])[:, None]
            ramp = np.clip((max_row - rows_) / 30.0, 0, 1) * np.ones((1, fig.shape[1]))
        okf = {0: ndimage.gaussian_filter(inner.astype(float), 1.5) * inner * ramp}
        for c_ in range(1, 6):
            m_ = ndimage.binary_opening(fig & (cl == c_), np.ones((3, 3)))
            okf[c_] = ndimage.gaussian_filter(m_.astype(float), 1.5) * inner * ramp
        capm = fig & (ch_ < 18) & (L_ > 34) & (cl == 1)
        if keep_light is not None:
            capm &= ~keep_light
        lab[..., 0] = np.where(capm, 34 + 0.15 * (L_ - 34), L_)
        return np.clip(lab2rgb(lab) * 255, 0, 255).astype(np.uint8), okf, fig

    def project_axis(dirs, px, py, okm, free_row=None, also=None):
        """weight and facing of an orthographic projection along each direction in dirs (toward the camera);
        okm: soft mask per class, a vertex reads the mask of its own class (below free_row: any class, okm[0])"""
        Hh, Ww = okm[1].shape
        wv, fv = np.zeros(len(co)), np.zeros(len(co))
        free = (py >= free_row) & (ap_w2 == 0) if free_row is not None else np.zeros(len(co), bool)
        cand_v = head_v | free
        if also is not None:
            cand_v = cand_v | also
        for dvec in dirs:
            facing = nor @ dvec
            dv = Vector(dvec.tolist())
            for i in np.flatnonzero((facing > a.proj_facing) & cand_v):
                if not (0 <= px[i] < Ww and 0 <= py[i] < Hh):
                    continue
                c = Vector(co[i])
                if tree2.ray_cast(c + dv * 0.004, dv, 50.0)[0] is not None:
                    continue
                ci = 0 if free[i] else cls_v[i]
                if ci == 0 and not free[i]:
                    continue
                wv[i] = min(1.0, (facing[i] - a.proj_facing) / 0.35) * okm[ci][int(py[i]), int(px[i])]
                fv[i] = facing[i]
        return wv, fv

    if a.proj_profile:
        rt_, rc_ = [float(v) for v in a.profile_rows.split(",")]
        side_max = mrows[0] if mrows[0] is not None else rc_ + 0.03 * (rc_ - rt_)
        pim0 = np.asarray(Image.open(a.profile).convert("RGB"))
        keep = np.zeros(pim0.shape[:2], bool)                  # the white of the eye is not a hair highlight
        if a.profile_eye is not None:
            ey = int(a.profile_eye)
            eh = int(0.07 * (rc_ - rt_))
            ex1 = int(float(a.ear.split(",")[0]) - float(a.ear.split(",")[2])) if a.ear else pim0.shape[1] // 3
            if a.profile_faces == "right":
                keep[max(0, ey - eh):ey + eh, pim0.shape[1] - ex1:] = True
            else:
                keep[max(0, ey - eh):ey + eh, :ex1] = True
        img_s, ok_s, _ = panel_prep(a.profile, side_max, keep)
        Hs, Ws = ok_s[1].shape
        xs_ = (PM["shift"] - co @ PM["fwd"]) / PM["k"]
        if PM["flip"]:
            xs_ = Ws - 1 - xs_
        ys_ = PM["rt"] + (PM["ztop"] - co[:, 2]) / PM["k"]
        ears_v = None
        if a.proj_ears and me.attributes.get("added_part"):
            ears_v = (ap_w2 == 1) & (co[:, 2] > PM["zchin"]) & (cls_v == 2)    # the modelled ears, not the plinth
        wv, fv = project_axis([PM["side"], -PM["side"]], xs_, ys_, ok_s, frows[0], ears_v)
        pth = os.path.join(a.out, "_proj_side.png")
        Image.fromarray(img_s).save(pth)
        extra.append(("proj_side", pth, wv, fv, np.stack([xs_ / Ws, 1 - ys_ / Hs], 1)))
        print("profile panel projected on %d vertices (both sides)" % int((wv > 0.5).sum()), flush=True)

    if a.proj_back:
        img_b, ok_b, fig_b = panel_prep(a.proj_back, mrows[1])
        Hb, Wb = ok_b[1].shape
        s_ = co @ PM["side"]
        z_ = co[:, 2]
        # model outline seen from behind, per height: half-width about the face plane, curls included (they are
        # displaced later, outward, on the hair)
        zb = np.linspace(PM["zchin"], PM["ztop"] - PM["curl_out"], 91)
        zcb = (zb[:-1] + zb[1:]) / 2
        hw_m = np.full(len(zcb), np.nan)
        for j in range(len(zcb)):
            sel = (z_ >= zb[j]) & (z_ < zb[j + 1]) & (ap_w2 == 0)
            if sel.sum() > 5:
                hw_m[j] = np.abs(s_[sel] - PM["s_mid"]).max() + PM["curl_out"]
        zcb = np.r_[zcb, PM["ztop"]]
        hw_m = np.r_[hw_m, 0.0]
        rows_b = np.nonzero(fig_b.any(1))[0]
        hw_p = np.full(Hb, np.nan)
        cx_p = np.full(Hb, np.nan)
        for y in rows_b:
            xx = np.nonzero(fig_b[y])[0]
            hw_p[y], cx_p[y] = (xx.max() - xx.min()) / 2, (xx.max() + xx.min()) / 2
        top_b = rows_b.min()
        best = (np.inf, PM["k"], top_b)
        for kb in PM["k"] * np.linspace(0.8, 1.25, 46):
            for ty in np.arange(top_b - 20, top_b + 21, 1.0):
                yy = np.round(ty + (PM["ztop"] - zcb) / kb).astype(int)
                okr = ~np.isnan(hw_m) & (yy >= 0) & (yy < Hb)
                okr[okr] &= ~np.isnan(hw_p[yy[okr]])
                if okr.sum() < 0.6 * len(zcb):
                    continue
                cost = np.mean(np.abs(hw_p[yy[okr]] - hw_m[okr] / kb)) / (np.nanmax(hw_m) / kb)
                cost += 0.5 * (1 - okr.mean())
                if cost < best[0]:
                    best = (cost, kb, ty)
        cost_b, kb, ty = best
        yy = np.round(ty + (PM["ztop"] - zcb) / kb).astype(int)
        okr = (yy >= 0) & (yy < Hb)
        cxb = float(np.nanmedian(cx_p[yy[okr]]))
        xb_ = cxb - (s_ - PM["s_mid"]) / kb                     # from behind, the figure's right is the image right
        yb_ = ty + (PM["ztop"] - z_) / kb
        wv, fv = project_axis([-PM["fwd"]], xb_, yb_, ok_b, frows[1])
        pth = os.path.join(a.out, "_proj_back.png")
        Image.fromarray(img_b).save(pth)
        extra.append(("proj_back", pth, wv, fv, np.stack([xb_ / Wb, 1 - yb_ / Hb], 1)))
        print("back panel: scale %.3f of the profile's, top row %.0f (panel %d), outline error %.3f of the half-width; "
              "projected on %d vertices" % (kb / PM["k"], ty, top_b, cost_b, int((wv > 0.5).sum())), flush=True)

    # blend: the most frontal view wins; the vertex colours keep what no view covers
    dvf = np.array(loc) - co
    dvf /= np.linalg.norm(dvf, axis=1, keepdims=True)
    raws = [w] + [e[2] for e in extra]
    facs = [np.clip((nor * dvf).sum(1), 0, 1)] + [e[3] for e in extra]
    qs = [r * f ** 4 for r, f in zip(raws, facs)]
    Wc, Qs = np.max(raws, axis=0), np.sum(qs, axis=0)
    den = 1 - Wc
    factors = []
    for qk in qs:
        om = np.where(Qs > 1e-9, Wc * qk / np.maximum(Qs, 1e-9), 0.0)
        den = den + om
        factors.append(np.where(den > 1e-9, om / np.maximum(den, 1e-9), 0.0))
    w_mix = factors[0]
    print("view blend: front %.0f %%, %s of the vertices" % (100 * (factors[0] > 0.5).mean(), ", ".join(
        "%s %.0f %%" % (e[0], 100 * (f > 0.5).mean()) for e, f in zip(extra, factors[1:]))), flush=True)
else:
    w_mix = w

proj = me.uv_layers.new(name="proj")
loop_v = np.empty(len(me.loops), dtype=np.int64)
me.loops.foreach_get("vertex_index", loop_v)
proj.data.foreach_set("uv", proj_uv[loop_v].astype(np.float32).ravel())
wa = me.color_attributes.new("projw", "FLOAT_COLOR", "POINT")
wa.data.foreach_set("color", np.repeat(w_mix[:, None], 4, 1).astype(np.float32).ravel())
for (nm_, _, _, _, uv_), f_ in zip(extra, factors[1:] if extra else []):
    lay_ = me.uv_layers.new(name=nm_)
    lay_.data.foreach_set("uv", uv_[loop_v].astype(np.float32).ravel())
    wa_ = me.color_attributes.new(nm_ + "_w", "FLOAT_COLOR", "POINT")
    wa_.data.foreach_set("color", np.repeat(f_[:, None], 4, 1).astype(np.float32).ravel())
vcol_name = [c.name for c in me.color_attributes if c.name != "projw" and not c.name.endswith("_w")][0]

proj_src = os.path.abspath(a.cut)
if a.curls and a.front_chin:
    # the source image's hair highlights are white streaks once projected on sculpted curls: cap the lightness of
    # the low-chroma pixels above the hairline band (top half of the head) before projecting
    ph = np.asarray(Image.open(a.cut).convert("RGBA")).astype(float)
    lab_p = rgb2lab(ph[..., :3] / 255)
    rows = np.arange(ph.shape[0])[:, None]
    top_h = py0 + 0.5 * (a.front_chin - py0)
    capm = (np.hypot(lab_p[..., 1], lab_p[..., 2]) < 18) & (rows < top_h) & (lab_p[..., 0] > 34)
    lab_p[..., 0] = np.where(capm, 34 + 0.15 * (lab_p[..., 0] - 34), lab_p[..., 0])
    ph[..., :3] = np.clip(lab2rgb(lab_p) * 255, 0, 255)
    proj_src = os.path.join(a.out, "_proj_src.png")
    Image.fromarray(ph.astype(np.uint8)).save(proj_src)
img = bpy.data.images.load(proj_src)
m = bpy.data.materials.new("projected")
m.use_nodes = True
nt = m.node_tree
pr = nt.nodes["Principled BSDF"]
uvn = nt.nodes.new("ShaderNodeUVMap")
uvn.uv_map = "proj"
tx = nt.nodes.new("ShaderNodeTexImage")
tx.image = img
tx.extension = "EXTEND"
nt.links.new(uvn.outputs["UV"], tx.inputs["Vector"])
vc = nt.nodes.new("ShaderNodeVertexColor")
vc.layer_name = vcol_name
wn = nt.nodes.new("ShaderNodeVertexColor")
wn.layer_name = "projw"
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
nt.links.new(wn.outputs["Color"], mix.inputs["Factor"])
nt.links.new(vc.outputs["Color"], mix.inputs[6])
nt.links.new(tx.outputs["Color"], mix.inputs[7])
last_mix = mix
for nm_, pth_, _, _, _ in extra:                            # side / back panels, mixed in by their own factors
    uvx = nt.nodes.new("ShaderNodeUVMap")
    uvx.uv_map = nm_
    txx = nt.nodes.new("ShaderNodeTexImage")
    txx.image = bpy.data.images.load(pth_)
    txx.extension = "EXTEND"
    nt.links.new(uvx.outputs["UV"], txx.inputs["Vector"])
    wx = nt.nodes.new("ShaderNodeVertexColor")
    wx.layer_name = nm_ + "_w"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(wx.outputs["Color"], mx.inputs["Factor"])
    nt.links.new(last_mix.outputs[2], mx.inputs[6])
    nt.links.new(txx.outputs["Color"], mx.inputs[7])
    last_mix = mx
nt.links.new(last_mix.outputs[2], pr.inputs["Base Color"])
if a.finish in ("rubber", "figurine"):
    # soft vinyl / rubber: satin, weak specular, no varnish. No sheen and no subsurface: glTF does not carry
    # subsurface, and KHR_materials_sheen comes back as Sheen Weight 1.0 with a white tint, a milky veil.
    pr.inputs["Roughness"].default_value = 0.6 if a.finish == "rubber" else 0.8
    pr.inputs["Specular IOR Level"].default_value = 0.35 if a.finish == "rubber" else 0.15
    pr.inputs["Coat Weight"].default_value = 0.0
    pr.inputs["Sheen Weight"].default_value = 0.0
    pr.inputs["Subsurface Weight"].default_value = 0.0
else:
    pr.inputs["Roughness"].default_value = 0.42
    pr.inputs["Coat Weight"].default_value = 0.25
me.materials.clear()
me.materials.append(m)

# ---------------------------------------------------------------- 3. bake to one texture, export
bake_uv = me.uv_layers.new(name="bake")
me.uv_layers.active = bake_uv
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003)
bpy.ops.object.mode_set(mode="OBJECT")
if me.attributes.get("pending_disp"):
    pd = np.zeros(len(me.vertices) * 3, np.float32)
    me.attributes["pending_disp"].data.foreach_get("vector", pd)
    cb = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", cb)
    me.vertices.foreach_set("co", cb + pd)
    me.attributes.remove(me.attributes["pending_disp"])
    me.update()
    print("sculpt displacement applied after the unwrap (max %.3f)" % np.abs(pd).max(), flush=True)
baked = bpy.data.images.new(a.name + "_baked", a.tex, a.tex)
tb = nt.nodes.new("ShaderNodeTexImage")
tb.image = baked
for n in nt.nodes:
    n.select = False
tb.select = True
nt.nodes.active = tb
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=8, use_clear=True)
baked.filepath_raw = os.path.join(a.out, a.name + "_baked.png")
baked.file_format = "PNG"
baked.save()
# fill every unbaked texel with the nearest baked colour: smart UV on a noisy mesh makes many tiny islands, and the
# renderer's filtering pulls the black gutter into them (dark specks along island edges)
from scipy import ndimage
tex = np.asarray(Image.open(baked.filepath_raw).convert("RGB"))
empty = tex.sum(2) == 0
idx = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
tex = tex[idx[0], idx[1]]
Image.fromarray(tex).save(baked.filepath_raw)
baked.reload()
print("gutter filled: %.0f %% of the texels" % (100 * empty.mean()), flush=True)
print("baked", a.tex, flush=True)

# final material: baked texture on the bake UVs only
for n in list(nt.nodes):
    if n not in (pr, nt.nodes["Material Output"], tb):
        nt.nodes.remove(n)
uvb = nt.nodes.new("ShaderNodeUVMap")
uvb.uv_map = "bake"
nt.links.new(uvb.outputs["UV"], tb.inputs["Vector"])
nt.links.new(tb.outputs["Color"], pr.inputs["Base Color"])
me.uv_layers.remove(me.uv_layers["proj"])
for nm_ in ("proj_side", "proj_back"):
    if me.uv_layers.get(nm_):
        me.uv_layers.remove(me.uv_layers[nm_])
for c in list(me.color_attributes):
    me.color_attributes.remove(c)
if me.attributes.get("added_part"):
    me.attributes.remove(me.attributes["added_part"])
bpy.data.objects.remove(cam)
ob.name = a.name

bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(a.out, a.name + ".glb"), use_selection=True, export_apply=True)
mm = a.height_mm / 3.4
ob.scale = (mm, mm, mm)
bpy.ops.wm.stl_export(filepath=os.path.join(a.out, "%s_%dmm.stl" % (a.name, a.height_mm)), export_selected_objects=True,
                      apply_modifiers=True)
ob.scale = (1, 1, 1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, a.name + ".blend"))
json.dump({"dropped_verts": len(drop), "filled_boundary_edges": holes_before, "non_manifold_after": nonman_after,
           "watertight": nonman_after == 0, "projection_share": round(float((w > 0.5).mean()), 3),
           "height_mm": a.height_mm, "finish": a.finish, "smooth_passes": a.smooth,
           "palette": palette_log, "cloth_hue": a.cloth_hue, "folds": a.folds, "fold_depth": a.fold_depth,
           "cloth_share": round(fold_share, 3),
           "chin_share_from_top": round(float((zmax - zchin) / (zmax - zmin)), 4) if a.profile else None}, open(os.path.join(a.out, "correction.json"), "w"), indent=1)
print("exported", flush=True)
