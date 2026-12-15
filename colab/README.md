# NOVA VIDEO AI — Google Colab GPU setup

This guide connects the NOVA project to the open-source Wan2.1 Text-to-Video 1.3B model.

## Current target

- First engine: Wan2.1 T2V-1.3B (text-to-video, 480p).
- Runtime target: a free Colab NVIDIA T4 GPU, using model offload and the T5 CPU option.
- Image-to-video is **not enabled in this first setup**. The official Wan2.1 I2V checkpoint is 14B, so it is a separate hardware-feasibility task and must not be advertised as supported on a free T4 until verified.
- Colab free GPU access and session duration are limited. This is an interactive development runtime, not an always-on free hosting service.

## One-cell setup and generation

After opening a Colab notebook and selecting Runtime > Change runtime type > T4 GPU, run this cell. It clones the official Wan2.1 repository, installs its requirements, downloads the 1.3B text-to-video checkpoint, and generates one short 480p clip.

```python
import os
from pathlib import Path

WORK = Path("/content")
WAN_DIR = WORK / "Wan2.1"
MODEL_DIR = WORK / "Wan2.1-T2V-1.3B"
OUTPUT_DIR = Path("/content/drive/MyDrive/NOVA_VIDEO_AI/outputs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Clone official Wan2.1 source.
if not WAN_DIR.exists():
    os.system("git clone https://github.com/Wan-Video/Wan2.1.git /content/Wan2.1")

# Install official dependencies.
os.chdir(WAN_DIR)
os.system("pip install -r requirements.txt")
os.system('pip install "huggingface_hub[cli]"')

# Download the official 1.3B text-to-video checkpoint.
if not (MODEL_DIR / "config.json").exists():
    os.system(
        'huggingface-cli download Wan-AI/Wan2.1-T2V-1.3B '
        '--local-dir /content/Wan2.1-T2V-1.3B'
    )

# Change this prompt to describe the video you want.
prompt = "A cinematic shot of a small red sailboat moving slowly across a calm ocean at golden hour, realistic lighting"

# Generate a short 480p clip with memory-saving options.
command = (
    'python generate.py --task t2v-1.3B --size 832*480 '
    '--ckpt_dir /content/Wan2.1-T2V-1.3B '
    '--offload_model True --t5_cpu --sample_shift 8 '
    '--sample_guide_scale 6 '
    f'--prompt "{prompt}"'
)
status = os.system(command)

print("Wan generation exit code:", status)
print("Look for the generated MP4 in the Wan2.1 output folder, then copy it to:", OUTPUT_DIR)
```

## Important

- The first run downloads several gigabytes of model files and Python dependencies.
- Do not add API keys or paid services. Prompt extension is intentionally not used because the official guide's DashScope prompt extension requires an API key.
- If Colab reports CUDA out-of-memory or disconnects, reduce the workload or retry in a fresh runtime; do not upgrade to a paid tier automatically.
- Check the official Wan2.1 repository for current install instructions and model license terms before commercial use: https://github.com/Wan-Video/Wan2.1
