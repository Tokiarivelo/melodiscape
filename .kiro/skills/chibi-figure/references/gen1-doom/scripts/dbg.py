import bpy
from mathutils import Vector
for o in bpy.context.scene.objects:
    if o.type=='MESH' and o.name.split('.')[0] in ('head','forehead_plate','face_plate','mouth_plate','chin_plate','cheek_plate','eye_frame','mouthback'):
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        mn=[min(v[i] for v in bb) for i in range(3)]; mx=[max(v[i] for v in bb) for i in range(3)]
        print(o.name,len(o.data.vertices),[round(a,2) for a in mn],[round(a,2) for a in mx])
