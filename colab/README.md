# NOVA VIDEO AI — Google Colab

GitHub is the source of truth for NOVA code. Colab runs the local video model on its assigned GPU.

## Run NOVA

1. In Colab, select **Runtime → Change runtime type → T4 GPU**.
2. Mount Google Drive if it is not already mounted.
3. Run this cell:

```python
from google.colab import drive; drive.mount("/content/drive")
!git -C /content/nova-video-ai pull origin main
!python /content/nova-video-ai/colab/run_nova.py
```

No Agnes API key or paid API is used.

## Local video engine

- Video pipeline: AnimateDiff with Stable Diffusion 1.5.
- Motion adapter: `guoyww/animatediff-motion-adapter-v1-5-2`.
- Base checkpoint: `Lykon/dreamshaper-8`.
- First preset: 512×512, 16 frames, 8 inference steps, 8 FPS.
- Output: `MyDrive/NOVA_VIDEO_AI/outputs/NOVA_video_pertama.mp4`.

The runner enables VAE slicing/tiling, attention slicing, and model CPU offload to reduce GPU memory use. This can make generation slower. A T4 run is not guaranteed: Colab RAM, VRAM, session limits, and package compatibility can still cause failures.

The first run installs Python packages and downloads several GB of model files. Downloads are cached in the temporary Colab runtime, so they may need to be repeated after a runtime reset. No model files are written to this GitHub repository.

## Cost and privacy

The code uses open model files and the Colab GPU. It does not call Agnes, use a paid video API, or automatically upgrade to a paid service. Colab itself may impose free-tier usage limits.

Generated MP4 files are saved to Google Drive at the path above.
