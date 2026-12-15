"""Compare a model with every head panel of a view sheet (face, profile, back, 3/4): render the model's head at each
panel's angle, framed like the panel (its hair-top and chin rows on the same rows), and lay out panel | render pairs.

~/.venvs/bpy/bin/python sheet_compare.py MODEL.glb OUT_DIR --rot-z 90 --chin-share 0.37 \
    --panel face=face.png,0,7,340 --panel profile=profile.png,90,12,347 --panel back=back.png,180,7,340 \
    [--panel threeq=threeq.png,35,9,345] [--exposure -0.6] [--res 2] [--clay]
--rot-z: the model's face azimuth (inspect_mesh.py's ref azimuth; 0 = facing -Y, 90 = facing +X).
--panel NAME=PATH,AZ,TOP,CHIN: a panel on white, the view azimuth from the face (90 = the figure's left side, seen
  with the face on the image left; 180 = the back), and its hair-top and chin rows (estimate them on the back view).
--chin-share: chin height as a share of the figure from the top (correct_mesh.py writes chin_share_from_top).
Writes OUT_DIR/<name>.png (level orthographic render, white studio) and OUT_DIR/compare.png.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # chibi_kit
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import chibi_kit as K  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("model")
ap.add_argument("out")
ap.add_argument("--rot-z", type=float, default=0.0)
ap.add_argument("--chin-share", type=float, required=True)
ap.add_argument("--panel", action="append", required=True)
ap.add_argument("--exposure", type=float, default=-0.6)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--res", type=float, default=1.5, help="render size as a multiple of the panel size")
ap.add_argument("--clay", action="store_true", help="grey clay, no texture: judge the shape alone")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(a.out, exist_ok=True)

K.new_scene()
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=a.model)
obs = [o for o in scene.objects if o.type == "MESH"]
if a.clay:
    clay = bpy.data.materials.new("clay")
    clay.use_nodes = True
    bsdf = clay.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.3, 0.3, 0.3, 1)
    bsdf.inputs["Roughness"].default_value = 0.7
    for o in obs:
        o.data.materials.clear()
        o.data.materials.append(clay)
zs = [(o.matrix_world @ v.co).z for o in obs for v in o.data.vertices]
zmax, zmin = max(zs), min(zs)
zchin = zmax - a.chin_share * (zmax - zmin)
head_h = zmax - zchin
K.studio_white()
scene.view_settings.exposure = a.exposure
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = a.samples
scene.cycles.use_denoising = True
cam_data = bpy.data.cameras.new("cmp")
cam = bpy.data.objects.new("cmp", cam_data)
K.col.objects.link(cam)
scene.camera = cam
cam_data.type = "ORTHO"
cam_data.clip_end = 100

pairs = []
for spec in a.panel:
    name, rest = spec.split("=", 1)
    path, az, top, chin = rest.rsplit(",", 3)
    az, top, chin = float(az), float(top), float(chin)
    pim = Image.open(path).convert("RGB")
    PW, PH = pim.size
    upp = head_h / (chin - top)                       # model units per panel pixel
    z_c = zmax - (PH / 2 - top) * upp                 # the panel's centre row, on the model
    r = math.radians(a.rot_z + az)
    d = Vector((math.sin(r), -math.cos(r), 0))
    right = Vector((math.cos(r), math.sin(r), 0))     # image right, seen from the camera
    # the head's centre column: the panel's head rows against the model's head vertices, so neither is cut
    cols = [x for y in range(int(top), int(chin)) for x in range(PW) if min(pim.getpixel((x, y))) < 230]
    c_p = (min(cols) + max(cols)) / 2 if cols else PW / 2
    ss = [right.dot(o.matrix_world @ v.co) for o in obs for v in o.data.vertices if (o.matrix_world @ v.co).z > zchin]
    off = (min(ss) + max(ss)) / 2 - (c_p - PW / 2) * upp
    aim = Vector((0, 0, z_c)) + right * off
    loc = aim + d * 20
    cam.location = loc
    cam.rotation_euler = (aim - loc).to_track_quat("-Z", "Y").to_euler()
    K.RIG.rotation_euler = (0, 0, math.atan2(loc.x, -loc.y))   # the light rig turns with the camera
    cam_data.ortho_scale = max(PW, PH) * upp
    scene.render.resolution_x, scene.render.resolution_y = int(PW * a.res), int(PH * a.res)
    fp = os.path.join(a.out, name + ".png")
    scene.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    rgba = Image.open(fp).convert("RGBA")
    flat = Image.new("RGB", rgba.size, "white")
    flat.paste(rgba, (0, 0), rgba)                    # transparent film (shadow catcher) onto white
    flat.save(fp)
    pairs.append((name, pim, flat.resize((PW, PH), Image.LANCZOS), top, chin))
    print("rendered", name, flush=True)

gap = 12
W = sum(2 * p[1].width + gap for p in pairs) + gap * len(pairs)
Hh = max(p[1].height for p in pairs) + 30
sheet = Image.new("RGB", (W, Hh), "white")
dr = ImageDraw.Draw(sheet)
x = 0
for name, pim, rim, top, chin in pairs:
    for j, im in enumerate((pim, rim)):
        sheet.paste(im, (x, 30))
        for row, col in ((top, (0, 160, 255)), (chin, (0, 160, 255))):
            dr.line([(x, 30 + row), (x + im.width, 30 + row)], fill=col, width=1)
        dr.text((x + 6, 8), "%s %s" % (name, "reference" if j == 0 else "model"), fill=(0, 0, 0))
        x += im.width + (gap if j == 0 else 2 * gap)
sheet.save(os.path.join(a.out, "compare.png"))
print("sheet", os.path.join(a.out, "compare.png"), flush=True)
