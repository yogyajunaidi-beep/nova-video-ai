# NOVA VIDEO AI

NOVA is a free, CPU-first project for creating stylized 3D stickman animations and short narrated stories.

## Recommended path: Blender CPU story renderer

Use the structured story pipeline in [colab/README.md](colab/README.md). It runs Blender in background mode on CPU and combines the rendered animation with offline Indonesian speech and optional subtitles. It does not require a GPU, paid API, paid server, subscription, or secret key.

The story renderer accepts a JSON project with multiple scenes, characters, procedural environments, action/pose animation, timed text, dialogue balloons, and simple props. See [colab/sample_project.json](colab/sample_project.json) and [tests/blender_smoke.json](tests/blender_smoke.json) for examples. The smoke fixture is an integration check, not a complete feature specification.

## Optional lightweight preview panel

[colab/cpu_app.py](colab/cpu_app.py) is a separate, lightweight Matplotlib stickman preview. It supports a small fixed set of actions (walk, run, wave, jump, dance, sit, idle) and a studio-style background. It is not the Blender story renderer and does not support the full story-package format.

## Important limitations

- NOVA's Blender pipeline is **procedural 3D animation, not unrestricted neural text-to-video**. Prompt words and story fields select from supported action families; they do not provide unrestricted semantic understanding.
- Environments and props are assembled from simple procedural geometry. They are not photorealistic or automatically generated detailed worlds.
- Indonesian speech uses an offline synthetic voice; it is not a natural human voice or phoneme-accurate lip-sync. Character voice profiles currently vary pitch/speed rather than providing distinct voice identities.
- Some fields in the original story-package format are not implemented. Unsupported camera moves, effects, comic panels, and advanced dialogue styling should not be assumed to work.
- The renderer currently enforces a maximum total story duration of 60 seconds. Long clips, 60 FPS rendering, and larger scenes may be slow on free CPU runtimes. Colab availability and session duration are outside NOVA's control.
- CI verifies source checks and a complete CPU integration render, but rendered visual quality still needs manual review.

## Experimental legacy prototype

`colab/app.py` and `colab/run_nova.py` contain earlier GPU diffusion experiments. They are separate from the recommended CPU workflow and are not required by NOVA CPU Edition.

## No paid fallback

The recommended CPU workflow does not switch to a paid service, paid API, hosted server, or GPU-only fallback.
