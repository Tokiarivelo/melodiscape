"""Paints a set and writes its file: `set.glb` = the panorama of what is far, and the pieces near the figure with their light in their colours. Nothing is lit in the browser: a phone draws it for the price of one picture.

From this folder, with the Python that has bpy:
$PY bake.py OUT_DIR NAME [--wide 5120] [--samples 6] [--light 32] [--quick]
    writes OUT_DIR/NAME/set.glb, pano.jpg and view.jpg (what the viewer's camera sees behind the figure); --quick: a small one to look at (under a minute)."""
import argparse
import io
import json
import math
import struct
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "chibi-animate")]
import kit  # noqa: E402
import sets  # noqa: E402
from motion.glb import Writer  # noqa: E402

EYE = 0.62                      # where the panorama is seen from, in heights of the figure
LOW, HIGH = -24.0, 52.0         # degrees of the panorama; under and above, its last row goes on
DOME = 40.0
FADE = (5.2, 7.8)               # where the real floor gives way to the painted one
FLOOR, PLAN = 8.0, 1536         # the floor has a picture of its own, seen from above: this far on each side, that many points
TRIANGLES = 100_000
LONGEST = 0.34                  # no edge of a real piece is longer: its light is kept at its points


def soft(c):
    """Light to a picture: straight up to 0.6, then it bends and never reaches 1."""
    c = np.maximum(np.nan_to_num(c), 0)
    return np.where(c < 0.6, c, 0.6 + 0.4 * (1 - np.exp(-(c - 0.6) / 0.4)))


def srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)


def flat(ob):
    """Lines and rings laid on the floor belong to its picture."""
    z = [(ob.matrix_world @ v.co).z for v in ob.data.vertices]
    return max(z) < 0.08 and min(z) > -0.1


def filled(plan, least=0.38):
    """Where a stone or a post stood, the floor seen from above is a black hole: no spot is darker than a share of what lies around it."""
    n = 16
    b = plan.shape[0] // n
    mid = np.median(plan[:b * n, :b * n].reshape(n, b, n, b, 3).transpose(0, 2, 1, 3, 4).reshape(n, n, -1, 3), 2)
    pad = np.pad(mid, ((1, 1), (1, 1), (0, 0)), "edge")
    mid = np.median(np.stack([pad[i:i + n, j:j + n] for i in range(3) for j in range(3)]), 0)
    at = np.clip((np.arange(plan.shape[0]) + 0.5) / b - 0.5, 0, n - 1.001)
    i, k = at.astype(int), (at % 1)[:, None]
    rows_ = mid[i] * (1 - k[..., None]) + mid[i + 1] * k[..., None]
    return np.maximum(plan, least * (rows_[:, i] * (1 - k) + rows_[:, i + 1] * k))


def cycles(scene, samples):
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "CPU", samples, True, 0.06
    c.use_denoising, c.max_bounces, c.caustics_reflective, c.caustics_refractive = True, 3, False, False
    c.sample_clamp_indirect = 4.0
    scene.view_settings.view_transform = "Standard"


def picture(scene, cam, w, h, path):
    """Renders and answers linear light, top row first."""
    scene.camera = cam
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.image_settings.file_format, r.image_settings.color_depth, r.filepath = "OPEN_EXR", "16", str(path)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(path))
    im.colorspace_settings.name = "Non-Color"
    px = np.array(im.pixels[:], np.float32).reshape(h, w, -1)[::-1, :, :3]
    bpy.data.images.remove(im)
    path.unlink()
    return px


def cut(ob):
    """Edges too long for light kept at points are cut."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    flat = [e for e in bm.edges if any(not f.smooth for f in e.link_faces)]
    bmesh.ops.split_edges(bm, edges=flat)
    if not ob.name.startswith("floor"):
        for _ in range(6):
            long = [e for e in bm.edges if e.calc_length() > LONGEST]
            if not long:
                break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def bake(scene, obs, samples):
    """Light at every point of each object, {name: (n, 3)}. One mesh for all, in one go: every bake loads the whole scene again."""
    points, faces, mats, which, smooth, first = [], [], [], [], [], {}
    for name, ob in obs.items():
        me, n = ob.data, sum(map(len, points))
        first[name] = (n, n + len(me.vertices))
        points.append([tuple(ob.matrix_world @ v.co) for v in me.vertices])
        for m in me.materials:
            if m not in mats:
                mats.append(m)
        for p in me.polygons:
            faces.append([k + n for k in p.vertices])
            which.append(mats.index(me.materials[p.material_index]))
            smooth.append(p.use_smooth)
    me = bpy.data.meshes.new("light")
    me.from_pydata([p for q in points for p in q], [], faces)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", which)
    me.polygons.foreach_set("use_smooth", smooth)
    me.color_attributes.active_color = me.color_attributes.new("light", "FLOAT_COLOR", "POINT")
    me.update()
    all_ = bpy.data.objects.new("light", me)
    scene.collection.objects.link(all_)
    for ob in obs.values():
        ob.hide_render = True
    scene.cycles.samples, scene.cycles.use_adaptive_sampling = samples, False
    bpy.context.view_layer.update()
    for o in bpy.context.selected_objects:
        o.select_set(False)
    all_.select_set(True)
    bpy.context.view_layer.objects.active = all_
    b = scene.render.bake
    b.use_pass_glossy, b.use_pass_transmission, b.use_pass_direct, b.use_pass_indirect, b.use_pass_diffuse, b.use_pass_emit = False, True, True, True, True, True
    bpy.ops.object.bake(type="COMBINED", target="VERTEX_COLORS")
    a = me.color_attributes["light"]
    c = np.empty(len(a.data) * 4, np.float32)
    a.data.foreach_get("color", c)
    c = c.reshape(-1, 4)[:, :3]
    return {name: c[i:j] for name, (i, j) in first.items()}


def web(v):
    return np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)


def dome(cols=96):
    """The inside of a ball: the panorama between LOW and HIGH, its edges beyond."""
    up = [-90, -50, *np.linspace(LOW, HIGH, 15), 70, 90]
    p, uv = [], []
    for e in up:
        for j in range(cols + 1):
            az, el = math.tau * j / cols - math.pi, math.radians(e)                          # left to right, the middle of the picture is behind the figure
            p.append((math.sin(az) * math.cos(el) * DOME, EYE + math.sin(el) * DOME, -math.cos(az) * math.cos(el) * DOME))
            uv.append((j / cols, min(0.999, max(0.001, (HIGH - e) / (HIGH - LOW)))))
    n = cols + 1
    f = [t for i in range(len(up) - 1) for j in range(cols) for t in ((i * n + j, i * n + j + 1, (i + 1) * n + j + 1), (i * n + j, (i + 1) * n + j + 1, (i + 1) * n + j))]
    return np.array(p), np.array(uv), np.array(f)


def write(path, pieces, jpegs, told, span):
    W = Writer()
    g = dict(asset=dict(version="2.0", generator="chibi-decor"), scene=0, nodes=[], meshes=[], extensionsUsed=["KHR_materials_unlit", "KHR_mesh_quantization"], extensionsRequired=["KHR_mesh_quantization"])
    unlit = dict(extensions=dict(KHR_materials_unlit={}))
    g["materials"] = [dict(name="sky", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0)), **unlit), dict(name="set", doubleSided=True, **unlit),
                      dict(name="floor", alphaMode="BLEND", doubleSided=True, pbrMetallicRoughness=dict(baseColorTexture=dict(index=1)), **unlit), dict(name="beam", alphaMode="BLEND", doubleSided=True, **unlit)]
    p, uv, f = dome()
    g["nodes"].append(dict(name="sky", mesh=0))
    g["meshes"].append(dict(primitives=[dict(attributes=dict(POSITION=W.put(p, 5126, 34962, bounds=True), TEXCOORD_0=W.put(uv, 5126, 34962)), indices=W.index(f, len(p)), material=0)]))
    for name, (v, f, c, about, extra) in pieces.items():
        mid, half = (v.max(0) + v.min(0)) / 2, max(1e-4, (v.max(0) - v.min(0)).max() / 2)
        q = dict(POSITION=W.padded((v - mid) / half, 5122, 32767, bounds=True), COLOR_0=W.put(np.round(np.clip(c, 0, 1) * 65535), 5123, 34962, True))
        beam = bool(extra.get("beam"))
        if name == "floor":                                                                  # x to the right, the back of the place at the top of the picture
            q["TEXCOORD_0"] = W.put(np.stack([0.5 + v[:, 0] / span / 2, 0.5 + v[:, 2] / span / 2], 1), 5126, 34962)
        g["meshes"].append(dict(primitives=[dict(attributes=q, indices=W.index(f, len(v)), material=3 if beam else 2 if name == "floor" else 1)]))
        g["nodes"].append(dict(name=name, translation=about.tolist(), extras=extra, children=[len(g["nodes"]) + 1]))
        g["nodes"].append(dict(name=name + ".shape", mesh=len(g["meshes"]) - 1, translation=mid.tolist(), scale=[half] * 3))
    child = {c for n in g["nodes"] for c in n.get("children", [])}
    g["scenes"] = [dict(nodes=[i for i in range(len(g["nodes"])) if i not in child], extras=dict(set=told))]
    while len(W.out) % 4:
        W.out.append(0)
    g["images"], g["samplers"], g["textures"] = [], [dict(wrapS=10497, wrapT=33071, magFilter=9729, minFilter=9987)], []
    for jpeg in jpegs:
        while len(W.out) % 4:
            W.out.append(0)
        W.views.append(dict(buffer=0, byteOffset=len(W.out), byteLength=len(jpeg)))
        W.out.extend(jpeg)
        g["textures"].append(dict(source=len(g["images"]), sampler=0))
        g["images"].append(dict(bufferView=len(W.views) - 1, mimeType="image/jpeg"))
    g["bufferViews"], g["accessors"] = W.views, W.accessors
    while len(W.out) % 4:
        W.out.append(0)
    g["buffers"] = [dict(byteLength=len(W.out))]
    j = json.dumps(g, separators=(",", ":"), default=float).encode()
    j += b" " * (-len(j) % 4)
    path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(j) + len(W.out), len(j), 0x4E4F534A) + j + struct.pack("<II", len(W.out), 0x004E4942) + bytes(W.out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("name")
    ap.add_argument("--wide", type=int, default=5120)
    ap.add_argument("--samples", type=int, default=6)
    ap.add_argument("--light", type=int, default=32)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--quick", action="store_true")
    o = ap.parse_args()
    t0 = time.time()
    s = getattr(sets, o.name)()
    near = s.build()
    scene = s.scene
    out = o.out / o.name
    out.mkdir(parents=True, exist_ok=True)
    cycles(scene, 24)
    if o.threads:
        scene.render.threads_mode, scene.render.threads = "FIXED", o.threads
    cam = bpy.data.cameras.new("eye")
    view = bpy.data.objects.new("eye", cam)
    scene.collection.objects.link(view)

    # What the viewer's camera sees, to be looked at first.
    cam.angle = math.radians(44)
    view.location, view.rotation_euler = (0, -4.6, 0.80), (math.radians(90 - 1.5), 0, 0)
    small = picture(scene, view, *((640, 360) if o.quick else (960, 540)), out / "view.exr")
    Image.fromarray((srgb(soft(small)) * 255 + 0.5).astype(np.uint8)).save(out / "view.jpg", quality=90)
    print(o.name, "view", round(time.time() - t0), "s", flush=True)
    if o.quick:
        return

    for ob in near.values():
        cut(ob)
    count = sum(len(ob.data.polygons) for ob in near.values())
    print(o.name, count, "triangles", flush=True)
    if count > TRIANGLES:
        sys.exit(f"{o.name}: {count} triangles, {TRIANGLES} at most")

    # The floor from above, alone in the picture, with the shadows of all the rest.
    others = [ob for ob in scene.objects if ob.type == "MESH" and ob is not near["floor"] and ob.visible_camera and not flat(ob)]
    for ob in others:
        ob.visible_camera = False
    edge = np.abs(np.array([v.co[:2] for v in near["floor"].data.vertices])).max(0)
    ends = edge.min() < FLOOR                                                                 # a terrace, a pier: smaller than the picture of a ground without end
    span = max(FLOOR, float(edge.max())) if ends else FLOOR
    cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", span * 2, 20
    view.location, view.rotation_euler = (0, 0, 6), (0, 0, 0)
    scene.cycles.samples = o.samples
    side = PLAN if o.wide > 2048 else PLAN // 4
    plan = picture(scene, view, side, side, out / "plan.exr")
    # From above a floor has none of the shine it has when the eye is low: it takes the tone it has in the first picture.
    h, w = small.shape[:2]
    seen, above = small[round(h * 0.75):, round(w * 0.3):round(w * 0.7)], plan[round(side * (0.5 - 1.1 / span / 2)):round(side * (0.5 + 1.4 / span / 2)), round(side * (0.5 - 1 / span / 2)):round(side * (0.5 + 1 / span / 2))]
    tone = np.clip(np.median(seen.reshape(-1, 3), 0) / np.maximum(np.median(above.reshape(-1, 3), 0), 1e-4), 0.8, getattr(s, "tone", 3.0))
    plan = filled(plan * tone)
    print(o.name, "floor tone", np.round(tone, 2).tolist(), flush=True)
    under = Image.fromarray((srgb(soft(plan)) * 255 + 0.5).astype(np.uint8))
    for ob in others:
        ob.visible_camera = True
    cam.clip_end = 1000
    print(o.name, "floor", round(time.time() - t0), "s", flush=True)

    # The panorama: the real pieces are not in it, their shadows are.
    for name, ob in near.items():
        ob.visible_camera = name == "floor"
    cam.type = "PANO"
    at = cam if hasattr(cam, "panorama_type") else cam.cycles
    at.panorama_type = "EQUIRECTANGULAR"
    at.latitude_min, at.latitude_max, at.longitude_min, at.longitude_max = math.radians(LOW), math.radians(HIGH), -math.pi, math.pi
    view.location, view.rotation_euler = (0, 0, EYE), (math.radians(90), 0, 0)
    scene.cycles.samples = o.samples
    pano = picture(scene, view, o.wide, round(o.wide * (HIGH - LOW) / 360), out / "pano.exr")
    # Seen from the inside: the file wants the image as the eye sees it, left to right.
    im = Image.fromarray((srgb(soft(pano)) * 255 + 0.5).astype(np.uint8))
    im.save(out / "pano.jpg", quality=86, optimize=True, progressive=True)
    print(o.name, "panorama", round(time.time() - t0), "s", flush=True)

    pieces = {}
    light = bake(scene, {k: v for k, v in near.items() if k != "floor" and not s.near[k].get("beam")}, o.light)
    print(o.name, "light", round(time.time() - t0), "s", flush=True)
    for name, ob in near.items():
        beam = s.near[name].get("beam")
        c = None if beam else np.ones((len(ob.data.vertices), 3)) if name == "floor" else soft(light[name])
        me = ob.data
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        f = np.array([p.vertices[:] for p in me.polygons])
        alpha = np.ones(len(v))
        if name == "floor":
            k = np.clip((np.hypot(v[:, 0], v[:, 1]) - FADE[0]) / (FADE[1] - FADE[0]), 0, 1)
            if not ends:                                      # a terrace that ends before has an edge of its own
                alpha = 1 - k * k * (3 - 2 * k)
        extra = dict(s.near[name])
        about = web(np.array([extra.pop("about")]))[0]
        if "spin" in extra:
            turns, (x, y, z) = extra["spin"]
            extra["spin"] = [turns, x, z, -y]
        if beam:
            c, alpha = np.tile(s.shine[s.parts[name][0][1]], (len(v), 1)), np.asarray(s.extras[name](v + np.array(s.near[name]["about"])))
        extra["reach"] = round(float(np.linalg.norm(v, axis=1).max()), 3)
        pieces[name] = (web(v), f, np.column_stack([c, alpha]), about, extra)
    a, b = round(side * (0.5 - 1.5 / span / 2)), round(side * (0.5 + 1.5 / span / 2))
    told = dict(name=o.name, eye=EYE, ground=[round(float(k), 4) for k in np.median(soft(plan[a:b, a:b]).reshape(-1, 3), 0)], haze=[round(float(k), 4) for k in kit.lin(s.haze)[:3]],
                lamps={k: [round(float(c), 4) for c in kit.lin(v)[:3]] for k, v in s.lamps.items()}, drift=s.drift)
    jpegs = []
    for picture_ in (im, under):
        buffer = io.BytesIO()
        picture_.save(buffer, "JPEG", quality=84, optimize=True, progressive=True)
        jpegs.append(buffer.getvalue())
    from light import main as lighten                                                       # fewer triangles and fewer pieces, the same picture

    write(out / "set.glb", pieces, jpegs, told, span)
    lighten(out / "set.glb")
    print(o.name, "%.2f MB" % ((out / "set.glb").stat().st_size / 1e6), round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
