# NOVA VIDEO AI

NOVA includes a free **CPU Edition for procedural 3D stickman animation** and an experimental GPU diffusion prototype.

## Recommended: CPU 3D Stickman Edition

Use this edition for a free Google Colab CPU runtime. It renders a stylized 3D stickman from supported prompt action keywords and exports MP4 to Google Drive. It does not need a GPU, neural video model download, paid API, or secret key.

Follow the one-cell setup instructions in [colab/README.md](colab/README.md).

Supported first-version actions: walk, run, wave, jump, dance, and sit (English and Indonesian keywords). Duration is 2–8 seconds at 12 FPS.

**Important:** This is procedural 3D animation, not unrestricted neural text-to-video. It currently animates one stickman in a simple studio scene; arbitrary characters, realistic environments, and complex prompt-following are not implemented.

## Experimental GPU prototype

`colab/app.py` contains the earlier AnimateDiff + Stable Diffusion 1.5 Gradio prototype. It requires a compatible GPU and should not be confused with the CPU edition. GPU availability and Colab policies/quotas are outside NOVA's control.

No paid API, paid server, Agnes key, or automatic paid fallback is used by the CPU edition.
