"""The finished GLB as a .blend: one object in metres, its origin on the floor, marked as an asset.

    blender -b --factory-startup -P finish.py -- model.glb model.blend name
"""

import sys

import bpy

src, out, name = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = "METRIC"
bpy.ops.import_scene.gltf(filepath=src)
ob = next(o for o in bpy.context.scene.objects if o.type == "MESH")
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
for o in list(bpy.context.scene.objects):
    if o is not ob:
        bpy.data.objects.remove(o)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
ob.name = ob.data.name = name
ob.asset_mark()
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SIZE", *(round(x, 4) for x in ob.dimensions))
