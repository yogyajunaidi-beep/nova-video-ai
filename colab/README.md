# NOVA VIDEO AI — Google Colab

GitHub is the single source of truth for NOVA code. Colab is only the temporary GPU runtime.

## Run NOVA from one notebook cell

1. Open a new Google Colab notebook.
2. Select **Runtime → Change runtime type → T4 GPU** (if available).
3. Paste this short cell and run it. Do not paste older code fragments from chat.

```python
from google.colab import drive
drive.mount("/content/drive")

import os
import subprocess
import sys

repo = "/content/nova-video-ai"

if not os.path.isdir(repo):
    subprocess.run(
        ["git", "clone", "https://github.com/yogyajunaidi-beep/nova-video-ai.git", repo],
        check=True
    )
else:
    subprocess.run(["git", "-C", repo, "pull", "origin", "main"], check=True)

os.chdir(repo)
subprocess.run([sys.executable, "colab/run_nova.py"], check=True)
```

The runner, installation steps, model download, generation command, and output check are maintained in `colab/run_nova.py` on GitHub. Do not manually edit those steps in Colab.

## First engine and limits

- Initial engine: Wan2.1 T2V-1.3B, text-to-video, 480p.
- Intended first runtime: free Colab NVIDIA T4 with model offload and T5 CPU.
- Image-to-video is not enabled in this first setup.
- Free Colab GPU availability and session duration are limited. This is not always-on hosting.
- The model download is several gigabytes and may take time.
- Output target: `MyDrive/NOVA_VIDEO_AI/outputs/NOVA_video_pertama.mp4`.

## Important

A T4 being detected does not guarantee the model will fit or generation will complete. The runner reports an error rather than claiming success if the expected MP4 is missing. Do not upgrade to a paid tier automatically.

Never put passwords, access tokens, or private credentials in this public repository. Review the official Wan2.1 repository and model license before commercial use: https://github.com/Wan-Video/Wan2.1
