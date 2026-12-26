# photo2object

**One photo of an object in, a 3D model at its real-world size out, ready for Blender.**

[![CI](https://github.com/cigdem-gokdas/photo2object/actions/workflows/ci.yml/badge.svg)](https://github.com/cigdem-gokdas/photo2object/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

[Türkçe](README.tr.md)

The sibling of [photo2avatar](https://github.com/cigdem-gokdas/photo2avatar), for things instead of people.

Image-to-3D models return a shape without a unit: a mug and a wardrobe come out equally big. photo2object finds the
real size, says where the number comes from, and gives Blender a model in metres.

![A mug and a chair: the photo, the model, and the model from behind](docs/examples.jpg)

*Left the photo, then the model from the front and from behind. Both photos are renders of objects with known sizes:*

| | Given | Found (width x height x depth) | True |
|---|---|---|---|
| Mug | a bank card on the table | 10.8 x 9.5 x 7.8 cm | 11.3 x 9.5 x 8.1 cm |
| Chair | its height, 82 cm | 44 x 82 x 44 cm | 44 x 82 x 44 cm |

A build takes about a minute and a half on an RTX 4060 with 8 GB, and 6.3 GB of memory.

```bash
photo2object build chair.jpg --measured height=82cm --typical height=75cm..95cm
```

You get `model.glb`, `model.blend` (one object, origin on the floor, marked as an asset), `preview.html` (the model,
and a person of 1.70 m to compare it with; loads three.js from the internet) and `report.json`.

## Where the size comes from

At least one is needed. The most trusted sets the scale; the others check it, and a contradiction is reported.

| | Option | |
|---|---|---|
| Measured | `--measured height=75cm` | one length you took yourself is enough |
| Product | `--product width=60cm` | published dimensions of this exact model |
| Reference | `--reference card=120,340,260,428` | a bank card, A4 or A5 sheet, letter paper or a known length on the same surface: the two ends of its longest side, in pixels |
| Typical | `--typical height=70cm..80cm` | what such things usually measure |

The shape is scaled evenly, never stretched to fit. Without a measurement the size is an estimate; the report gives its
range. A reference that stands or is held beside the object is written `"upright card=..."`; it counts only if it is about
as far from the camera as the object.

## With Claude

The plugin has a skill and an MCP server. Claude looks at the photo, says what the object is, collects the sizes, builds the
model, and with a Blender connector places it in the open scene.

```
/plugin marketplace add cigdem-gokdas/photo2object
/plugin install photo2object@photo2object
```

The plugin uses a photo2object that is already installed (below): set `PHOTO2OBJECT_PROJECT` to its folder.

## Install

Linux or WSL, an NVIDIA GPU with 8 GB and the CUDA toolkit (`nvcc`), Blender 4.2 or newer, [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/cigdem-gokdas/photo2object && cd photo2object
uv sync --extra triposg
uv run photo2object doctor
```

The first build downloads about 7.7 GB of model weights and keeps half of it. Weights that photo2avatar has already
downloaded are used.

## How it works

1. **Cut-out**: BiRefNet separates the object; `--box` picks one of several.
2. **Shape**: TripoSG makes the whole surface, the unseen side included.
3. **Camera**: the shape is turned until its outline fits the cut-out; that says which pixel lies where.
4. **Colour**: the photo where the camera saw the surface, the other half of a symmetric object, and for the rest the
   colours of the nearest seen surface. The report says how much was guessed.
5. **Size**: the rules above, then GLB and `.blend` in metres.

## Limits

- What the photo does not show is a guess, in shape and in colour. A view from the front and a little above, showing
  one side, works best.
- Glass, mirrors, wires and very thin parts come out badly.
- Light and shadows in the photo stay in the colours.
- An object is one mesh: drawers do not open.

## Roadmap

- [ ] Benchmark on objects with known dimensions
- [ ] Several photos of one object
- [ ] Colab notebook and Hugging Face Space

## License

Code: [Apache 2.0](LICENSE). If you redistribute it, keep the [NOTICE](NOTICE) file; a link back is appreciated.
Model weights are downloaded, not included: [TripoSG](https://huggingface.co/VAST-AI/TripoSG) (MIT, with
[DINOv2](https://github.com/facebookresearch/dinov2), Apache 2.0) and
[BiRefNet](https://github.com/ZhengPeng7/BiRefNet) (MIT).
