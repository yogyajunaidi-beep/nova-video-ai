# NOVA VIDEO AI — CPU Edition (3D Stickman)

NOVA CPU Edition is a lightweight procedural 3D stickman animator. It runs on a Colab CPU session and does not download a neural video model or require a GPU or paid API.

## Start in one Colab cell

Open a new Google Colab notebook, keep the runtime on **CPU**, then paste and run this single cell:

```python
from google.colab import drive
drive.mount("/content/drive")

!if [ -d /content/nova-video-ai/.git ]; then git -C /content/nova-video-ai pull origin main; else git clone https://github.com/yogyajunaidi-beep/nova-video-ai.git /content/nova-video-ai; fi
!pip -q install matplotlib numpy imageio-ffmpeg ipywidgets

import sys
sys.path.insert(0, "/content/nova-video-ai/colab")
from cpu_app import build_ui
build_ui()
```

The panel lets you enter an action prompt, choose 2–60 seconds, choose 30 or 60 FPS, and render an MP4. Output is saved in `MyDrive/NOVA_VIDEO_AI/outputs/`.

## Supported action keywords

- Walk / berjalan
- Run / berlari
- Wave / melambai
- Jump / melompat
- Dance / menari
- Sit / duduk
- Other prompts create an idle standing pose.

## Character consistency and source

The current version uses one fixed procedural stickman skeleton, proportions, and material/color setup defined in Python. The same design is reused across renders; it does not yet download a third-party character asset from the internet. This gives consistent proportions but is not a detailed production-grade 3D character model.

## Important distinction and limits

This is **procedural 3D animation, not unrestricted neural text-to-video**. The prompt selects from a fixed set of motion families; arbitrary actions, realistic environments, detailed props, and complex interactions are not implemented. The scene currently uses a simple studio floor and a single stickman.

- Target duration: 2–60 seconds.
- Output frame rate: 30 or 60 FPS (60-second clips contain 1,800 or 3,600 frames).
- The renderer evaluates poses at each output frame; 60 FPS and long durations can take a long time on free CPU runtime.
- CPU render time and session availability depend on Colab's allocated resources. No runtime duration or successful 60-second render is guaranteed until tested.
- Completed MP4 files are saved in Google Drive, but save frequently because Colab sessions can disconnect.
- No GPU, paid API, paid server, secret key, or automatic paid fallback is used.

The earlier experimental GPU diffusion prototype remains in `colab/app.py`. Use `colab/cpu_app.py` for the CPU version.
