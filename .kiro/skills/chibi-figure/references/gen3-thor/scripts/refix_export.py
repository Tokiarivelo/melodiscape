import sys, os
sys.path.insert(0, "/home/user/melodiscape/.kiro/skills/chibi-figure")
import bpy
src, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src)
for o in list(bpy.data.objects):
    if o.type == "MESH" and (o.is_shadow_catcher or o.name.startswith("floor")):
        bpy.data.objects.remove(o)
os.makedirs(out, exist_ok=True)
import chibi_kit as K
K.col = bpy.context.scene.collection
K.export(out)
print("meshes", len([o for o in bpy.data.objects if o.type == "MESH"]))
