# NOVA VIDEO AI — Text to Video

NOVA is focused on **text-to-video generation**. GitHub stores the source code; Google Colab provides a temporary GPU runtime.

## Start NOVA with one Colab cell

Open Google Colab, select **Runtime → Change runtime type → T4 GPU** if available, then run:

```python
from google.colab import drive
drive.mount("/content/drive")
!if [ -d /content/nova-video-ai/.git ]; then git -C /content/nova-video-ai pull origin main; else git clone https://github.com/yogyajunaidi-beep/nova-video-ai.git /content/nova-video-ai; fi
!python /content/nova-video-ai/colab/app.py
```

Wait for the model to load and open the temporary Gradio link printed by Colab. For each video, enter a prompt and choose the available settings in the web interface. No source-code editing is needed for normal use.

## Current text-to-video controls

- Free-form text prompt describing subject, action, setting, mood, lighting, and camera movement.
- Prompt style guidance: free prompt, Stickman 2D, Cartoon 2D, Anime, Cinematic Fantasy, and 3D CGI-style animation.
- The 3D option guides the 2D diffusion video model toward a 3D-rendered appearance; it does not create editable 3D geometry or guarantee true 3D consistency.
- Aspect ratio presets: landscape 16:9, portrait 9:16, square 1:1.
- Inference steps: 16, 20, or 25.
- Seed value to reproduce the same random starting variation.
- Unique MP4 filenames, displayed output, and recent generation history.
- Automatic Google Drive storage at `MyDrive/NOVA_VIDEO_AI/outputs/`.

## Engine and known limits

- Engine: AnimateDiff motion adapter + Stable Diffusion 1.5.
- Current clip length: 16 frames at 8 FPS (about 2 seconds).
- Current image dimensions: 512×512, 576×320, or 320×576 depending on selected ratio.
- The style options guide the text prompt; they do not guarantee the visual style.
- Motion and prompt adherence are experimental. This is not yet a high-fidelity universal video model.
- Longer duration and higher resolution are not enabled because they may exceed free GPU memory.
- First run installs dependencies and downloads model files; it can take a while.
- GPU availability, RAM/VRAM, usage quotas, and session timeout are controlled by Colab. A T4 is not guaranteed.
- The Gradio link is temporary and accessible to anyone who has it. Do not enter private information.
- No paid video API, paid server, Agnes key, or automatic paid fallback is used.

Only features listed as implemented above should be considered available. Text-to-video quality and reliability must be evaluated with real generated clips before being called production-ready.
