# NOVA VIDEO AI

NOVA is a free, CPU-first project for creating stylized 3D stickman animation and short narrated stories.

## Recommended path: CPU Edition

Use the Google Colab CPU workflow in [colab/README.md](colab/README.md). It uses procedural 3D animation and does not require a GPU, paid API, paid server, subscription, or secret key.

The Colab panel supports text prompts, 2–60 second duration settings, and 30/60 FPS output. These are configuration limits, **not a promise that every long/high-FPS render will finish quickly**. Free Colab sessions have limited and variable CPU resources and may disconnect.

## Story renderer

The Blender-based renderer in `colab/blender_story.py` is the procedural 3D story pipeline. It supports a structured JSON project with multiple scenes and characters, procedural environments, action/pose animation, timed on-screen text, simple dialogue balloons, and basic timed props. The companion `colab/render_nova.py` combines the rendered video with offline speech and optional subtitles.

See the renderer source and [integration smoke fixture](tests/blender_smoke.json) for the current machine-readable example. The fixture is an integration check, not a complete feature specification.

## Important limitations

- This is **procedural 3D animation, not unrestricted neural text-to-video**. Prompt words select from supported action families; they do not provide unrestricted semantic understanding.
- Environments and props are assembled from simple procedural geometry. They are not photorealistic or automatically generated detailed worlds.
- Indonesian speech uses an offline synthetic voice; it is not a natural human voice or phoneme-accurate lip-sync.
- Some fields in the original story-package format are not implemented yet. Unsupported camera moves, effects, comic panels, and advanced dialogue styling should not be assumed to work.
- Long clips, 60 FPS rendering, and larger scenes may be slow on free CPU runtimes. Colab availability and session duration are outside NOVA's control.

## Experimental legacy prototype

`colab/app.py` contains an earlier GPU diffusion prototype. It is separate from the recommended CPU workflow and is not required by NOVA CPU Edition.

## No paid fallback

The CPU workflow does not switch to a paid service, paid API, hosted server, or GPU-only fallback.
