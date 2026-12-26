---
name: photo-to-object
description: Turn a photo of an object (furniture, mug, toy, tool, decoration...) into a 3D model at its real-world size for Blender (GLB and .blend) with photo2object, and place it in a scene. Use when the user wants a 3D model of a thing from a photo, or a prop for a Blender scene at the right scale. For people use photo2avatar.
argument-hint: "[photo path]"
---

# Photo to an object at its real size

An image-to-3D model gives a shape without a unit. Your part is the size: look at the photo, find out how big the
thing is, and say how sure that is. The `build_object` tool does the rest.

## Steps

1. **Look at the photo.** One object, whole, on a plain background is best. If several things stand out, note the
   pixel box of the one that is meant. If it is cut off by the photo's edge, say that the hidden part will be a guess.
2. **Collect sizes**, best first. Width, height and depth are the object's own, as it stands:
   - *measured*: a length from the user. Ask once; one number is enough.
   - *product*: the exact model is known (a name, a label, the user says so): look up the maker's dimensions and keep
     the link. A similar-looking product does not count.
   - *reference*: an A4 sheet, a bank card or something else of known size lies on the same surface. If it stands or is held beside the object, write `upright card=...`.
     Give the two ends of its longest side in pixels.
   - *typical*: always add this as a range, from what you know about such things. It catches mistakes in the others.
   Pixels count in the upright photo at its full size. You may be looking at a smaller copy: get the real width and
   height first and scale your numbers.
3. **First use**: call `check_setup` and pass on what it says is missing. Installing system software is up to the user.
4. **Build**: `build_object(photo, name=..., measured=[...], typical=[...])`. It takes a few minutes, the first time also
   7.5 GB of downloads: say so before.
5. **Check the report.**
   - `conflicts`: two sizes disagree. Ask the user which is right and build again with `reuse_shape=true`; that is quick.
   - `warnings` and `camera.fit` below 0.85: the shape does not match the photo. Try another `seed`.
   - `colour_from.guessed`: the share of the surface the photo does not show. Say so if it is large.
6. **Hand over**: the paths, the size in cm, and where it came from. Call a size from *typical* or *reference* an
   estimate. `preview.html` shows the object beside a person of 1.70 m.

## Into an open Blender scene

With a Blender connector, look at the scene first (its unit scale, what is there), then import and place:

```python
import bpy
bpy.ops.import_scene.gltf(filepath=r"<report glb>")
ob = bpy.context.selected_objects[0]
ob.location = bpy.context.scene.cursor.location      # its origin is in the middle of its underside
```

The model is in metres. If the scene's unit scale is not 1, divide by it instead of guessing. Do not scale the object by eye to make it
fit: if it looks wrong beside other things, one of the sizes is wrong. When photo2object runs in WSL and Blender in
Windows, turn the path round with `wslpath -w`.

Without a connector, the user can append the object from `model.blend`, where it is marked as an asset.
