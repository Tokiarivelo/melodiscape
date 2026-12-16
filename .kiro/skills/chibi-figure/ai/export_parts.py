"""Export a part-built figure (build_head.py / build_body.py output) as GLB (vertex colours), STL in mm and .blend.

~/.venvs/bpy/bin/python export_parts.py PLY_OR_PARTS_DIR... OUT_DIR --name boy [--height-mm 120]
Each PLY becomes one object named after its file (skull, hair, ears, vest, hand_l...), one closed shell each: the STL
holds them all and a slicer prints the overlaps as one volume. Head units become millimetres so that the whole figure
(plinth included) is --height-mm tall; Z up, the face toward -Y in Blender's front view (the parts' +X).
"""
import argparse
import glob
import os

import bpy


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("out")
    ap.add_argument("--name", default="figure")
    ap.add_argument("--height-mm", type=float, default=120.0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = []
    for p in a.inputs:
        files += sorted(glob.glob(os.path.join(p, "*.ply"))) if os.path.isdir(p) else [p]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = bpy.data.materials.new("vertex_colour")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.8
    bs.inputs["Specular IOR Level"].default_value = 0.15
    ca = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    mat.node_tree.links.new(ca.outputs["Color"], bs.inputs["Base Color"])
    obs = []
    for p in files:
        bpy.ops.wm.ply_import(filepath=p)
        ob = bpy.context.selected_objects[0]
        ob.name = os.path.splitext(os.path.basename(p))[0]
        ca.layer_name = ob.data.color_attributes[0].name
        ob.data.materials.append(mat)
        obs.append(ob)
    zs = [(ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices]
    k = a.height_mm / (max(zs) - min(zs))
    for ob in obs:
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        ob.rotation_euler = (0, 0, -1.5707963)                    # parts' +X (the face) to Blender's -Y
        ob.scale = (k, k, k)
        ob.location = (0, 0, -min(zs) * k)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    bpy.ops.export_scene.gltf(filepath=os.path.join(a.out, a.name + ".glb"), export_format="GLB",
                              export_apply=True)
    bpy.ops.wm.stl_export(filepath=os.path.join(a.out, "%s_%dmm.stl" % (a.name, round(a.height_mm))),
                          export_selected_objects=False, global_scale=1.0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, a.name + ".blend"))
    print("exported %d parts, %.1f mm per head unit" % (len(obs), k))


if __name__ == "__main__":
    import sys
    sys.argv = [sys.argv[0]] + sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv
    main()
