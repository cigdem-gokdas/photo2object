"""Decimate, unwrap and bake each texel's point and normal (glTF axes, y up; NaN where there is no surface).

    blender -b --factory-startup -P unwrap.py -- raw.glb out_dir faces texture
"""

import os
import sys

import bpy
import numpy as np


def bake(ob, name, size):
    img = bpy.data.images.new(name, size, size, float_buffer=True, alpha=True)
    img.colorspace_settings.name = "Non-Color"
    m = bpy.data.materials.new("bake")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    geo, add = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    add.inputs[1].default_value = (4.0, 4.0, 4.0)            # so that empty texels can be told from zero
    emit, tex = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(geo.outputs[name], add.inputs[0])
    nt.links.new(add.outputs[0], emit.inputs["Color"])
    nt.links.new(emit.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    nt.nodes.active = tex
    ob.data.materials.clear()
    ob.data.materials.append(m)
    bpy.ops.object.bake(type="EMIT", margin=0)
    px = np.empty(size * size * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(size, size, 4)[::-1, :, :3]
    v = px - 4.0
    v[px.sum(-1) < 1.0] = np.nan
    return v @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], np.float32)      # (x, y, z) -> (x, z, -y)


def main():
    src, out, faces, size = sys.argv[sys.argv.index("--") + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    ob = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    for o in bpy.context.scene.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    n = len(ob.data.polygons)
    if n > int(faces):
        md = ob.modifiers.new("fewer", "DECIMATE")
        md.ratio = int(faces) / n
        md.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.ops.object.shade_smooth_by_angle(angle=0.7)          # edges of boxes and tables stay sharp
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 1
    np.savez(os.path.join(out, "texels.npz"), pos=bake(ob, "Position", int(size)), nrm=bake(ob, "Normal", int(size)))
    ob.data.materials.clear()
    ob.data.materials.append(bpy.data.materials.new("Surface"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "unwrapped.glb"), export_format="GLB")


main()
