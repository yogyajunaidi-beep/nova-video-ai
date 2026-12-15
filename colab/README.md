# NOVA VIDEO AI — CPU Edition (3D Stickman)

NOVA CPU Edition is a **procedural 3D stickman text-to-animation renderer**. It runs on a Colab CPU session and does not download a neural video model or require a GPU/API key.

## Start in one Colab cell

Open a new Google Colab notebook, keep the runtime on **CPU** (do not select GPU), then paste and run this single cell:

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

After the cell finishes, use the NOVA panel: enter a prompt, choose duration and quality, then tap **Buat Animasi 3D**. The MP4 is saved in Google Drive at `MyDrive/NOVA_VIDEO_AI/outputs/`.

## Supported motion words

The first version recognizes these action families in Indonesian and English:
- Walk / berjalan
- Run / berlari
- Wave / melambai
- Jump / melompat
- Dance / menari
- Sit / duduk
- Other prompts produce an idle standing pose.

## Important distinction

This CPU edition is **not neural text-to-video**. It is a lightweight procedural 3D stickman renderer that interprets action keywords from the prompt and creates a 3D skeletal animation. It is designed to run without GPU and without paid services. It does not yet generate arbitrary characters, realistic environments, complex object interactions, or unrestricted motion from natural language. The current background is a simple studio floor.

## Current limits

- Duration: 2–8 seconds.
- Output: MP4, 12 FPS.
- Character: one stylized 3D stickman.
- Prompt interpretation: a fixed set of supported action keywords.
- CPU rendering time depends on the Colab CPU allocation and selected quality.
- Colab free sessions can disconnect or have resource limits; save completed MP4s in Drive.
- No paid API, paid server, secret key, GPU, or automatic paid fallback is used.

The previous GPU diffusion app remains in `colab/app.py`; use `colab/cpu_app.py` for this CPU edition.
