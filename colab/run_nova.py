"""Generate a short local NOVA stickman video with AnimateDiff on a Colab GPU."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

# This pipeline uses PyTorch only; avoid importing the unrelated TensorFlow backend.
os.environ["USE_TF"] = "0"
os.environ["USE_FLAX"] = "0"

OUTPUT_DIR = Path("/content/drive/MyDrive/NOVA_VIDEO_AI/outputs")
OUTPUT_FILE = OUTPUT_DIR / "NOVA_stickman_berjalan.mp4"
MODEL_ID = "stable-diffusion-v1-5/stable-diffusion-v1-5"
MOTION_ID = "guoyww/animatediff-motion-adapter-v1-5-2"

PROMPT = (
    "A simple classic 2D stick figure character, one single black stickman, "
    "large clean circular head, thin straight black line body, two thin line arms "
    "and two thin line legs, full body visible, centered in the frame, "
    "walking cycle from left to right, alternating legs and swinging opposite arms, "
    "clear readable walking pose, consistent character design, "
    "pure plain white background, minimalist black line drawing, "
    "high contrast, clean smooth lines, simple educational animation"
)
NEGATIVE_PROMPT = (
    "photorealistic, 3D, detailed human, clothes, face details, multiple characters, "
    "extra arms, extra legs, extra head, broken limbs, messy sketch, "
    "colored background, scenery, text, watermark, blurry, noisy, abstract, flicker"
)
WIDTH, HEIGHT = 512, 512
FRAMES, STEPS, FPS = 16, 25, 8
SEED = 123


def install_dependencies() -> None:
    print(f"[NOVA] Python: {sys.version.split()[0]}", flush=True)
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

    import torch

    if not torch.cuda.is_available():
        raise RuntimeError("GPU tidak aktif. Pilih Runtime > Change runtime type > T4 GPU.")

    print(f"[NOVA] GPU: {torch.cuda.get_device_name(0)}", flush=True)
    install_dependencies()

    from diffusers import AnimateDiffPipeline, DDIMScheduler, MotionAdapter
    from diffusers.utils import export_to_video

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    torch.cuda.empty_cache()

    print("[NOVA] Memuat motion adapter AnimateDiff...", flush=True)
    adapter = MotionAdapter.from_pretrained(
        MOTION_ID, torch_dtype=torch.float16, variant="fp16"
    )

    print("[NOVA] Memuat checkpoint resmi Stable Diffusion 1.5...", flush=True)
    pipe = AnimateDiffPipeline.from_pretrained(
        MODEL_ID,
        motion_adapter=adapter,
        torch_dtype=torch.float16,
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
        f"[NOVA] Membuat animasi stickman {WIDTH}x{HEIGHT}, "
        f"{FRAMES} frame, {STEPS} langkah...",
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
            guidance_scale=7.5,
            generator=torch.Generator(device="cpu").manual_seed(SEED),
        )

    export_to_video(result.frames[0], str(OUTPUT_FILE), fps=FPS)
    if not OUTPUT_FILE.exists() or OUTPUT_FILE.stat().st_size < 10_000:
        raise RuntimeError("Hasil video terlalu kecil atau gagal disimpan.")

    print("[NOVA] Video AI stickman tersimpan.")
    print(f"[NOVA] Lokasi: {OUTPUT_FILE}")
    print(f"[NOVA] Ukuran: {OUTPUT_FILE.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
