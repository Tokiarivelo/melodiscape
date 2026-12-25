"""Studio renders of a .blend: soft key and window glints, white backdrop, any view and close-up on one sheet.

~/.venvs/bpy/bin/python -m morpho.render FIGURE.blend OUT.png [--shots front,quarter,...] [--res 900] [--samples 48]
    [--clay] [--hide curls,hair_mass]     (from ai/)
"""
import argparse
import math
import os

import bpy  # noqa: I001
from mathutils import Matrix, Quaternion, Vector

# name: (azimuth, elevation, centre, height seen, width / height)
SHOTS = {"front": (0, 4, (4, 0, 492), 1230, 0.58), "quarter": (38, 5, (4, 0, 492), 1230, 0.58), "side": (90, 4, (4, 0, 492), 1230, 0.58),
         "back": (180, 5, (4, 0, 492), 1230, 0.58), "back_quarter": (140, 5, (4, 0, 492), 1230, 0.58), "side_l": (-90, 4, (4, 0, 492), 1230, 0.58),
         "face": (0, 2, (-5, -20, 775), 340, 0.95), "head": (0, 2, (-8, 0, 850), 480, 0.95), "head_quarter": (38, 3, (-8, 0, 850), 480, 0.95),
         "head_side": (90, 2, (-8, 0, 850), 480, 0.95), "head_back": (180, 3, (-8, 0, 850), 480, 0.95), "ear": (75, 2, (150, 20, 780), 170, 0.95),
         "eye": (4, 2, (50, -120, 785), 120, 1.4), "collar": (0, 8, (6, -40, 595), 230, 1.3), "knit": (0, 2, (4, -100, 440), 190, 1.3),
         "hand": (25, 3, (165, 0, 300), 210, 0.9), "hand_side": (90, 3, (165, 0, 300), 210, 0.9), "shoes": (22, 16, (4, -30, 30), 330, 1.35),
         "legs": (30, 5, (4, 0, 170), 400, 0.95)}


def shots():
    """The figure's views: the whole of it always fits; a character's own close-ups are in its scene ("shots")."""
    import json
    P = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box]
    lo, hi = [[f(p[i] for p in P) for i in range(3)] for f in (min, max)]
    own = bpy.context.scene.get("shots")
    if not own:
        return SHOTS
    c, h = tuple((a + b) / 2 for a, b in zip(lo, hi)), (hi[2] - lo[2]) * 1.06
    w = max(0.58, 1.06 * max(hi[0] - lo[0], hi[1] - lo[1]) / h)
    out = {k: (v[0], v[1], c, h, w) for k, v in SHOTS.items() if v[3] == 1230}
    out.update({k: (v[0], v[1], tuple(v[2]), v[3], v[4]) for k, v in json.loads(own).items()})
    return out


def studio():
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(o)
    w = bpy.data.worlds.new("studio")
    sc.world = w
    w.use_nodes = True
    t = w.node_tree
    bg = t.nodes["Background"]
    lp = t.nodes.new("ShaderNodeLightPath")
    mx = t.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (0.56, 0.57, 0.60, 1)
    mx.inputs["B"].default_value = (0.035, 0.035, 0.04, 1)       # what shines sees a dark room, not a white one
    t.links.new(lp.outputs["Is Glossy Ray"], mx.inputs["Factor"])
    t.links.new(mx.outputs["Result"], bg.inputs[0])
    drawn = sc.get("rig") == "drawn"                          # a drawing's own light: cool from the image's left, warm from its right, a dark room for the steel
    if drawn:
        mx.inputs["A"].default_value = (0.40, 0.40, 0.43, 1)
        mx.inputs["B"].default_value = (0.020, 0.018, 0.022, 1)
    if sc.get("rig") in ("right", "left"):                    # a drawing lit from its right (or its left): the other side falls in a warm shade
        mx.inputs["A"].default_value = (0.47, 0.47, 0.49, 1)
    if sc.get("rig") == "painted":                            # the light is in the paint already (drawnpaint): an even room, a little relief
        mx.inputs["A"].default_value = (0.92, 0.92, 0.94, 1)
        mx.inputs["B"].default_value = (0.10, 0.10, 0.11, 1)
    if "drawn_room" in bpy.data.images:                       # what shines sees the drawing's own room, which stays with the camera: the figure turns, the reflections slide on it
        env, mp, tc = t.nodes.new("ShaderNodeTexEnvironment"), t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeTexCoord")
        env.image, mp.name = bpy.data.images["drawn_room"], "turn"
        gain = t.nodes.new("ShaderNodeMix")
        gain.data_type, gain.blend_type = "RGBA", "MULTIPLY"
        gain.inputs["Factor"].default_value, gain.inputs["B"].default_value = 1.0, (2.5, 2.5, 2.5, 1)
        t.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        t.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        t.links.new(env.outputs["Color"], gain.inputs["A"])
        t.links.new(gain.outputs["Result"], mx.inputs["B"])
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.use_persistent_data = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    piv = bpy.data.objects.new("rig", None)
    sc.collection.objects.link(piv)
    piv.location = shots()["front"][2]
    lights = [((-900, -1500, 1050), 17, 620, (1, 1, 1)), ((1300, -1150, 250), 5, 1000, (1, 1, 1)), ((700, 1300, 900), 17, 700, (1, 1, 1)), ((-900, 1100, 500), 7, 700, (1, 1, 1))]
    if drawn:
        lights = [((-1300, -1350, 900), 15, 560, (0.80, 0.93, 1.0)), ((1500, -700, 700), 13, 480, (1.0, 0.80, 0.62)), ((1300, 900, 1100), 9, 500, (1.0, 0.86, 0.72)),
                  ((-1300, 700, 900), 7, 500, (0.75, 0.90, 1.0)), ((200, -1700, 300), 3.2, 1100, (1.0, 0.95, 0.92))]
    if sc.get("rig") in ("right", "left"):
        lights = [((1150, -1450, 1000), 22, 560, (1, 0.98, 0.95)), ((-1300, -1150, 250), 3.2, 1000, (1, 0.96, 0.93)), ((700, 1300, 900), 14, 700, (1, 1, 1)), ((-900, 1100, 500), 6, 700, (1, 1, 1))]
        if sc.get("rig") == "left":
            lights = [((-x, y, z), *rest) for (x, y, z), *rest in lights]
    if sc.get("rig") == "painted":
        lights = [((-900, -1500, 1050), 9, 700, (0.95, 0.98, 1.0)), ((1300, -1000, 500), 5, 900, (1.0, 0.95, 0.90)), ((700, 1300, 900), 5, 700, (1, 1, 1)), ((-900, 1100, 500), 4, 700, (1, 1, 1))]
    for loc, en, size, tint in lights:
        l = bpy.data.lights.new("l", "AREA")
        l.energy = en * 1.0e6
        l.size = size
        l.color = tint
        o = bpy.data.objects.new("l", l)
        sc.collection.objects.link(o)
        o.parent = piv
        o.location = loc
        o.visible_glossy = False if "drawn_room" in bpy.data.images else loc[0] not in (1300, -1300) if not drawn else loc[0] != 200                      # the fill lights the face, the eyes do not mirror it
        o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end, cam.data.clip_start = 1e5, 1
    cam.data.sensor_fit = "VERTICAL"
    return piv, cam


def shoot(piv, cam, shot, path, res, samples, far=0, roll=0.0, axes=None):
    """far: a longer lens (units); roll: the camera leans with the head (degrees); axes: its right, up and back."""
    from PIL import Image
    sc = bpy.context.scene
    az, el, c, span, asp = shot
    D = far or max(span * 4.1, 1100)
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    if axes is not None:
        d = Vector(axes[2])
    cam.location = Vector(c) + d * D
    cam.rotation_euler = (d.to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))).to_euler()
    if axes is not None:
        cam.rotation_euler = Matrix([list(q) for q in zip(*axes)]).to_euler()
    cam.data.angle_y = 2 * math.atan(span / 2 / D)
    piv.rotation_euler = (0, 0, a)
    turn = sc.world.node_tree.nodes.get("turn")
    if turn:
        turn.inputs["Rotation"].default_value = (0, 0, -a)
    sc.render.resolution_y, sc.render.resolution_x = res, int(res * asp)
    sc.cycles.samples = samples
    sc.render.filepath = path + ".tmp.png"
    bpy.ops.render.render(write_still=True)
    im = Image.open(path + ".tmp.png").convert("RGBA")
    bg = Image.new("RGBA", im.size, (246, 246, 247, 255))
    bg.alpha_composite(im)
    os.remove(path + ".tmp.png")
    return bg.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("out")
    ap.add_argument("--shots", default="front,quarter,side,back")
    ap.add_argument("--res", type=int, default=900)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--clay", action="store_true")
    ap.add_argument("--hide", default="")
    a = ap.parse_args()
    from PIL import Image
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    for o in bpy.data.objects:
        o.hide_render = o.name in a.hide.split(",")
    piv, cam = studio()
    views = shots()
    if a.clay:
        m = bpy.data.materials.new("clay")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
        bpy.context.view_layer.material_override = m
    ims = [shoot(piv, cam, views[s], a.out, a.res, a.samples) for s in a.shots.split(",")]
    o = Image.new("RGB", (sum(i.width for i in ims), a.res))
    x = 0
    for i in ims:
        o.paste(i, (x, 0))
        x += i.width
    o.save(a.out)


if __name__ == "__main__":
    main()
