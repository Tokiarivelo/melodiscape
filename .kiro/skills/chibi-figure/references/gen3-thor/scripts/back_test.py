import sys, json, math, bpy
sys.path.insert(0, "/home/user/melodiscape/.kiro/skills/chibi-figure")
import chibi_kit as K
out, glb, samples = sys.argv[-3], sys.argv[-2], int(sys.argv[-1])
rep = json.load(open("gen/tripo_256/inspect/report.json"))
K.new_scene()
bpy.ops.import_scene.gltf(filepath=glb)
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
K.studio_white()
loc = rep["ref_camera"]; az = math.degrees(math.atan2(loc[0], -loc[1])) + 160
r = math.radians(az)
K.VIEWS.update({"back%d" % samples: (8.0 * math.sin(r), -8.0 * math.cos(r), 2.6)})
K.render_views(out, ["back%d" % samples], samples=samples, res=640, target_z=1.6)
