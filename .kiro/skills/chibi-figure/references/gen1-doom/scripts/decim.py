import bpy, sys
bpy.ops.wm.open_mainfile(filepath="final4/chibi.blend")
tot=0
for o in bpy.data.objects:
    if o.type=='MESH':
        n=len(o.data.polygons)
        if n>3000:
            m=o.modifiers.new("d","DECIMATE"); m.ratio=max(0.05,min(1, 150000/ max(1,sum(len(x.data.polygons) for x in bpy.data.objects if x.type=='MESH'))))
        bpy.context.view_layer.objects.active=o
for o in bpy.data.objects:
    if o.type=='MESH':
        for m in list(o.modifiers):
            if m.type=='DECIMATE':
                with bpy.context.temp_override(object=o): bpy.ops.object.modifier_apply(modifier=m.name)
        tot+=len(o.data.polygons)
print("faces",tot)
bpy.ops.export_scene.gltf(filepath="site/chibi.glb",export_format='GLB',use_selection=False,export_apply=True,export_draco_mesh_compression_enable=False,export_normals=True,export_texcoords=False,export_draco_mesh_compression_level=6)
