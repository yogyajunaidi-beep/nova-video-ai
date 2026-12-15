"""Generate a short local NOVA video with AnimateDiff on a Colab GPU."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

# AnimateDiff uses PyTorch. Prevent Transformers from importing the unrelated
# TensorFlow backend, which can fail in Colab's preinstalled TF/ml_dtypes stack.
os.environ["USE_TF"] = "0"
os.environ["USE_FLAX"] = "0"

OUTPUT_DIR = Path("/content/drive/MyDrive/NOVA_VIDEO_AI/outputs")
OUTPUT_FILE = OUTPUT_DIR / "NOVA_video_pertama.mp4"
MODEL_ID = "Lykon/dreamshaper-8"
MOTION_ID = "guoyww/animatediff-motion-adapter-v1-5-2"

PROMPT = (
    "A cute red sailboat moving slowly across a calm ocean at golden hour, "
    "gentle waves, warm sunlight, colorful stylized 3D animation, "
    "smooth motion, beautiful composition"
)
NEGATIVE_PROMPT = "low quality, blurry, distorted, flicker, watermark, text"
WIDTH, HEIGHT = 512, 512
FRAMES, STEPS, FPS = 16, 8, 8
SEED = 42


def install_dependencies() -> None:
    """Use wheels compatible with Colab's Python 3.13; never compile tokenizers."""
    print(f"[NOVA] Python: {sys.version.split()[0]}", flush=True)
    print("[NOVA] Memasang versi pustaka yang kompatibel...", flush=True)
    subprocess.check_call(
        [
            sys.executable, "-m", "pip", "install", "-q",
            "--only-binary=tokenizers",
            "diffusers==0.33.1",
            "transformers==4.51.3",
            "tokenizers==0.21.1",
            "accelerate==1.6.0",
            "safetensors",
            "imageio",
            "imageio-ffmpeg",
        ]
    )


def main() -> None:
    if not Path("/content/drive/MyDrive").exists():
        raise RuntimeError(
            "Google Drive belum terpasang. Jalankan drive.mount('/content/drive') dahulu."
        )

    try:
        import torch
    except ImportError:
        raise RuntimeError(
            "PyTorch tidak ditemukan di runtime Colab. Buat runtime T4 GPU baru lalu jalankan ulang."
        ) from None

    if not torch.cuda.is_available():
        raise RuntimeError(
            "GPU tidak aktif. Di Colab pilih Runtime > Change runtime type > T4 GPU."
        )

    print(f"[NOVA] GPU terdeteksi: {torch.cuda.get_device_name(0)}", flush=True)
    install_dependencies()

    from diffusers import AnimateDiffPipeline, DDIMScheduler, MotionAdapter
    from diffusers.utils import export_to_video

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    torch.cuda.empty_cache()

    print("[NOVA] Memuat motion adapter...", flush=True)
    adapter = MotionAdapter.from_pretrained(
        MOTION_ID,
        torch_dtype=torch.float16,
        variant="fp16",
    )

    print("[NOVA] Memuat model Stable Diffusion 1.5...", flush=True)
    pipe = AnimateDiffPipeline.from_pretrained(
        MODEL_ID,
        motion_adapter=adapter,
        torch_dtype=torch.float16,
        variant="fp16",
        use_safetensors=True,
    )

    pipe.scheduler = DDIMScheduler.from_config(
        pipe.scheduler.config,
        clip_sample=False,
        timestep_spacing="linspace",
        beta_schedule="linear",
        steps_offset=1,
    )
    pipe.enable_vae_slicing()
    pipe.enable_vae_tiling()
    pipe.enable_model_cpu_offload()
    pipe.enable_attention_slicing("max")

    print(
        f"[NOVA] Generasi lokal {WIDTH}x{HEIGHT}, {FRAMES} frame, {STEPS} langkah...",
        flush=True,
    )
    with torch.inference_mode():
        result = pipe(
            prompt=PROMPT,
            negative_prompt=NEGATIVE_PROMPT,
            width=WIDTH,
            height=HEIGHT,
            num_frames=FRAMES,
            num_inference_steps=STEPS,
            guidance_scale=7.0,
            generator=torch.Generator(device="cpu").manual_seed(SEED),
        )

    export_to_video(result.frames[0], str(OUTPUT_FILE), fps=FPS)
    if not OUTPUT_FILE.exists() or OUTPUT_FILE.stat().st_size < 1024:
        raise RuntimeError("Video tidak berhasil disimpan atau file hasil terlalu kecil.")

    print("[NOVA] BERHASIL: video AI tersimpan.")
    print(f"[NOVA] Lokasi: {OUTPUT_FILE}")
    print(f"[NOVA] Ukuran: {OUTPUT_FILE.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
