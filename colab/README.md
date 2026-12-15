# NOVA VIDEO AI — Google Colab

GitHub is the source of truth for NOVA code. Colab is used only to connect Google Drive and run the lightweight client.

## Run NOVA

1. Open the existing Colab notebook.
2. Keep Google Drive mounted, or run the first line below to mount it.
3. Run this single cell:

```python
from google.colab import drive; drive.mount("/content/drive")
!git -C /content/nova-video-ai pull origin main
!python /content/nova-video-ai/colab/run_nova.py
```

The script asks for the Agnes API key using a hidden password-style prompt. Paste the key there; it is not printed, saved in the repository, or written to a file. Never paste the key into a notebook code cell or GitHub file.

## Cloud video engine

- Provider: Agnes AI API.
- Model: `agnes-video-2.5-flash`.
- First preset: text-to-video, 5 seconds, 720P, 16:9.
- Output: `MyDrive/NOVA_VIDEO_AI/outputs/NOVA_video_pertama.mp4`.
- Generation runs on the provider's cloud, not on the Colab GPU. The old Wan2.1 checkpoint is left untouched in the Colab runtime.

## Cost and availability

The Flash model has been listed as a limited-time free/promotion model in public model references. This can change. Check the model and quota shown in your Agnes account before submitting. The script does not switch to a paid model or automatically upgrade anything. Shared free queues can be busy or reject requests, and usage limits may apply.

Do not share your API key. If it is exposed, revoke it in the provider dashboard and create a new one.
