# NOVA VIDEO AI — CPU Edition

NOVA has two distinct CPU workflows. **Use the Blender story renderer for the main 3D story pipeline.** The lightweight preview panel is optional and has a much smaller feature set.

## 1. Main workflow: Blender CPU story renderer

This workflow renders a structured JSON story as procedural 3D stickman scenes, then adds offline speech and optional subtitles.

In a new Google Colab notebook, select a CPU runtime and run:

```python
from google.colab import drive
drive.mount("/content/drive")

!if [ -d /content/nova-video-ai/.git ]; then git -C /content/nova-video-ai pull origin main; else git clone https://github.com/yogyajunaidi-beep/nova-video-ai.git /content/nova-video-ai; fi
%cd /content/nova-video-ai
!sudo apt-get update -qq
!sudo apt-get install -y blender ffmpeg espeak-ng
!python colab/render_nova.py --project colab/sample_project.json --out /content/drive/MyDrive/NOVA_VIDEO_AI/outputs
```

The final MP4, intermediate audio/subtitle files, rendered frames, and Blender project are written to the output folder. Replace `colab/sample_project.json` with your own JSON story file to render a different story.

### Story project basics

A project contains a top-level `judul`, optional `fps` and `ukuran`, and an `adegan` array. Each scene can include fields such as `durasi`, `narasi`, `latar`, `waktu`, `tokoh`, `benda`, `teks`, and `balon`. The sample project and integration fixture show concrete examples; unsupported fields from other story-package formats are not automatically implemented.

The renderer uses Blender's CPU Workbench engine. Total story duration is limited to 60 seconds. Longer clips, higher frame rates, and complex scenes can take substantial time on free Colab CPU resources. Colab sessions may disconnect, so keep outputs in Google Drive.

## 2. Optional lightweight preview panel

For a quick action preview rather than a multi-scene story, run this in Colab after mounting Drive and cloning the repository:

```python
!pip -q install matplotlib numpy imageio-ffmpeg ipywidgets
import sys
sys.path.insert(0, "/content/nova-video-ai/colab")
from cpu_app import build_ui
build_ui()
```

This panel uses Matplotlib's 3D plotting interface and a fixed stickman skeleton. Supported actions are walk, run, wave, jump, dance, sit, and idle. It currently uses a studio-style background; it does not implement Blender scenes, story characters, dialogue, props, or the full story-package format.

## No paid or GPU fallback

Both CPU workflows avoid paid APIs, paid servers, subscriptions, secret keys, and automatic GPU/paid fallbacks. The older diffusion experiments in `colab/app.py` and `colab/run_nova.py` are separate legacy GPU paths and are not needed for the CPU workflows.
