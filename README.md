# NOVA VIDEO AI

NOVA is an experimental, open-source video-generation project. GitHub stores the source; Google Colab provides a temporary runtime.

## One-cell launch in Google Colab

Open a Colab notebook, select **Runtime → Change runtime type → T4 GPU** when available, then run this cell:

```python
from google.colab import drive
drive.mount("/content/drive")
!if [ -d /content/nova-video-ai/.git ]; then git -C /content/nova-video-ai pull origin main; else git clone https://github.com/yogyajunaidi-beep/nova-video-ai.git /content/nova-video-ai; fi
!python /content/nova-video-ai/colab/app.py
```

Wait for model loading and open the Gradio public link printed in the output. Use the page to enter a prompt, choose a style and aspect ratio, and generate a clip. No editing of Python source is needed for ordinary generations.

## Features currently implemented

- Prompt-based text-to-video interface.
- Prompt presets for Stickman 2D, Cartoon 2D, Anime, and Cinematic Fantasy.
- Landscape, portrait, and square output dimensions.
- Three inference-step settings.
- Unique output filenames and a recent-output history.
- Automatic saving to Google Drive: `MyDrive/NOVA_VIDEO_AI/outputs/`.

## Current engine limits — read before use

- Engine: AnimateDiff motion adapter + Stable Diffusion 1.5.
- Current output: 16 frames at 8 FPS (about 2 seconds).
- Image-to-video is **not implemented yet**.
- Long-duration generation, advanced camera controls, and guaranteed style fidelity are **not implemented**.
- Style choices guide the prompt; they do not guarantee a particular visual result.
- The first run installs packages and downloads model files. It can take a long time.
- GPU availability, memory, free Colab quotas, and session timeouts are controlled by Colab. A T4 is not guaranteed.
- Gradio share links are temporary and accessible to anyone who has the link. Do not enter private or sensitive information.
- No Agnes key, paid video API, paid server, or automatic paid fallback is used. Free service limits still apply.

## Development direction

The next milestones are image-to-video support, reliable job state/history, duration controls with model-aware limits, and a more complete backend. Features are not advertised as available until implemented and tested.
