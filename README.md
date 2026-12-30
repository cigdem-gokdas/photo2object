<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/hero-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="art/hero-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/hero-dark.svg">
    <img src="art/hero-light.svg" width="860" alt="photo2object. One photo of an object in, a 3D model at its real size out, ready for Blender. It says where the size comes from. A mug made of dots stands beside a ruler that grows to its height.">
</picture>

# photo2object

[Türkçe](README.tr.md)

Image-to-3D models return a shape without a unit: a mug and a wardrobe come out equally big. photo2object finds the real size, says where the number comes from, and gives Blender a model in metres. It is the sibling of [photo2avatar](https://github.com/cigdem-gokdas/photo2avatar), for things instead of people.

<img src="docs/examples.jpg" width="860" alt="Two rows, a mug with a bank card and a chair: the photo on the left, the 3D model in the middle, the model from behind on the right">

Both photos are renders of objects with known sizes, so the result can be checked:

| | Given | Found (width x height x depth) | True |
|---|---|---|---|
| Mug | a bank card on the table | 10.8 x 9.5 x 7.8 cm | 11.3 x 9.5 x 8.1 cm |
| Chair | its height, 82 cm | 44 x 82 x 44 cm | 44 x 82 x 44 cm |

## Run it

You need Linux or WSL, an NVIDIA GPU with 8 GB, Blender 4.2 or newer, 15 GB of free disk and [uv](https://docs.astral.sh/uv/). The first build downloads about 7.7 GB of model weights and keeps half of it.

```bash
git clone https://github.com/cigdem-gokdas/photo2object && cd photo2object
uv sync --extra triposg
uv run photo2object doctor           # says what is missing and how to fix it
uv run photo2object build chair.jpg --measured height=82cm
```

A build takes about a minute and a half and 6.3 GB of memory on an RTX 4060 with 8 GB.

| You get | |
|---|---|
| `model.glb` | the model in metres |
| `model.blend` | one object, origin on the floor, marked as an asset |
| `preview.html` | the model beside a person of 1.70 m; loads three.js from the internet |
| `report.json` | the size, its source and how much colour was guessed |

## Where the size comes from

Give at least one. The most trusted sets the scale, the others check it, and a contradiction is reported.

| Trust | Option | What it is |
|---|---|---|
| 1. Measured | `--measured height=75cm` | one length you took yourself is enough |
| 2. Product | `--product width=60cm` | published dimensions of this exact model |
| 3. Reference | `--reference card=120,340,260,428` | a bank card, A4, A5 or letter sheet, or a known length on the same surface: the two ends of its longest side, in pixels |
| 4. Typical | `--typical height=70cm..80cm` | what such things usually measure |

The shape is scaled evenly, never stretched to fit. Without a measurement the size is an estimate, and the report gives its range.

## With Claude

Claude looks at the photo, says what the object is, collects the sizes and builds the model. With a Blender connector it also places it in the open scene. Set `PHOTO2OBJECT_PROJECT` to the folder you installed above, then:

```text
/plugin marketplace add cigdem-gokdas/photo2object
/plugin install photo2object@photo2object
```

## How it works

<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/flow-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="art/flow-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/flow-dark.svg">
    <img src="art/flow-light.svg" width="860" alt="From photo to model: cut-out with BiRefNet, shape with TripoSG, colour from the photo, then the real size from a length or a reference you give, and a GLB and .blend in metres">
</picture>

1. **Cut-out.** BiRefNet separates the object; `--box` picks one of several.
2. **Shape.** TripoSG makes the whole surface, the unseen side included.
3. **Colour.** The shape is turned until its outline fits the photo. What the camera saw gets the photo's colours, the rest is taken from the symmetric half or the nearest seen surface.
4. **Size.** The rules above, then a GLB and a `.blend` in metres.

## Tech stack

| Part | Technology | What it does here |
|---|---|---|
| Cut-out | BiRefNet, ONNX Runtime | separates the object from the background |
| Shape | TripoSG, PyTorch | the 3D surface |
| Camera, colour, size | NumPy, SciPy, trimesh | fit to the photo, texture and scale |
| Finish | Blender | UVs and the `.blend` file |
| Claude | skill and MCP server | recognises the object and collects sizes |
| Quality | pytest, Ruff, GitHub Actions | tests on every push |

## Limits

- What the photo does not show is a guess, in shape and in colour. A view from the front and a little above, showing one side, works best.
- Glass, mirrors, wires and very thin parts come out badly.
- Light and shadows in the photo stay in the colours.
- An object is one mesh: drawers do not open.

**Want to help?** [CONTRIBUTING.md](CONTRIBUTING.md) lists what nobody has tried yet, and what is missing.

## License

[Apache 2.0](LICENSE). If you redistribute it, keep the [NOTICE](NOTICE) file. Model weights are downloaded, not included: [TripoSG](https://huggingface.co/VAST-AI/TripoSG) (MIT, with [DINOv2](https://github.com/facebookresearch/dinov2), Apache 2.0) and [BiRefNet](https://github.com/ZhengPeng7/BiRefNet) (MIT).
