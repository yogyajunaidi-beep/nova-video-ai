# NOVA VIDEO AI — Google Colab

GitHub stores the source code; Google Colab runs the video model on its temporary GPU session.

## Open the NOVA prompt interface

1. Open the NOVA notebook/runtime in Google Colab and choose **Runtime → Change runtime type → T4 GPU** (if available).
2. Run this single cell:

```python
from google.colab import drive
drive.mount("/content/drive")
!git -C /content/nova-video-ai pull origin main
!python /content/nova-video-ai/colab/app.py
```

3. Wait for the model to load. Open the Gradio public link printed by Colab.
4. Enter a prompt, choose a visual style, and tap **Buat Video**.
5. The MP4 is saved in Google Drive at `MyDrive/NOVA_VIDEO_AI/outputs/NOVA_video_terbaru.mp4`.

## Current limitations

- This first interface uses AnimateDiff + Stable Diffusion 1.5. It is an experimental short-clip generator, not a universal high-fidelity video model.
- Output is 512×512, 16 frames (about 2 seconds), 8 FPS.
- The model may interpret prompts imperfectly; style selection is prompt guidance, not a guarantee.
- Initial setup downloads model files and installs packages. This can take time.
- The Gradio link and GPU are temporary and only work while the Colab session is alive. Free Colab usage, RAM, VRAM, and session limits apply.
- No paid video API, Agnes API key, or automatic paid fallback is used.
- The share link can be opened by anyone who has it; do not enter private or sensitive information.
