# photo2object

**One photo of an object in, a clean 3D model at its real-world size out, ready for Blender.**

[![CI](https://github.com/cigdem-gokdas/photo2object/actions/workflows/ci.yml/badge.svg)](https://github.com/cigdem-gokdas/photo2object/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

[Türkçe](README.tr.md)

> Status: skeleton. Only `doctor` works today; `build` does not produce models yet.

The sibling of [photo2avatar](https://github.com/cigdem-gokdas/photo2avatar), for things instead of people.

Image-to-3D models return a shape without a unit: a mug and a wardrobe come out equally big. photo2object is
meant to find the real size, say where the number comes from, and hand Blender a model in metres.

## How the size will be found

The most trusted source sets the scale, the others check it. When they disagree, you get asked.

1. **Measured**: you give one length, such as `height 75 cm`.
2. **Product**: published dimensions, when the exact model is known.
3. **Reference**: something of known size next to the object, such as an A4 sheet or a bank card.
4. **Depth**: metric depth estimated from the photo.
5. **Typical**: what such objects usually measure, as a range.

Without a measurement the size is an estimate, and it will be labelled as one. The shape is scaled evenly,
never stretched to fit.

## Roadmap

- [x] Skeleton: command line, `doctor`, size rules
- [ ] `build`: cut-out, shape, clean mesh, texture, GLB and `.blend`
- [ ] Real-world size, with source and range
- [ ] Claude Code skill and MCP server; placing objects in an open Blender scene
- [ ] Browser preview with a human figure for scale
- [ ] Benchmark on objects with known dimensions, Colab, Hugging Face Space

```bash
git clone https://github.com/cigdem-gokdas/photo2object && cd photo2object
uv sync
uv run photo2object doctor
```

## License

Code: [Apache 2.0](LICENSE). If you redistribute it, keep the [NOTICE](NOTICE) file; a link back is appreciated. Model weights are not included and keep their own licenses.
