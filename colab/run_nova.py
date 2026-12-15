"""Generate a short local NOVA video with AnimateDiff on a Colab GPU.

No API key or paid service is required. First run installs the inference libraries.
The initial model download is several GB and may need to be repeated after a
Colab runtime reset because the model cache is kept on the temporary runtime.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

OUTPUT_DIR = Path("/content/drive/MyDrive/NOVA_VIDEO_AI/outputs")
OUTPUT_FILE = OUTPUT_DIR / "NOVA_video_pertama.mp4"
MODEL_ID = "Lykon/dreamshaper-8"
MOTION_ID = "guoyww/animatediff-motion-adapter-v1-5-2"

# Conservative first-generation preset for a 15 GB Tesla T4.
PROMPT = (
    "A cute red sailboat moving slowly across a calm ocean at golden hour, "
    "gentle waves, warm sunlight, colorful stylized 3D animation, "
    "smooth motion, beautiful composition"
)
NEGATIVE_PROMPT = "low quality, blurry, distorted, flicker, watermark, text"
WIDTH = 512
HEIGHT = 512
FRAMES = 16
STEPS = 8
FPS = 8
SEED = 42


def install_dependencies() -> None:
    print("[NOVA] Menyiapkan pustaka video (hanya jika belum tersedia)...", flush=True)
    subprocess.check_call(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-q",
            "diffusers==0.30.3",
            "transformers==4.44.2",
            "accelerate==0.34.2",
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
        install_dependencies()
        import torch

    if not torch.cuda.is_available():
        raise RuntimeError(
            "GPU tidak aktif. Di Colab pilih Runtime > Change runtime type > T4 GPU."
        )

    gpu_name = torch.cuda.get_device_name(0)
    print(f"[NOVA] GPU terdeteksi: {gpu_name}", flush=True)
    print("[NOVA] Mode lokal gratis: AnimateDiff + Stable Diffusion 1.5.", flush=True)

    install_dependencies()

    from diffusers import AnimateDiffPipeline, DDIMScheduler, MotionAdapter
    from diffusers.utils import export_to_video

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    torch.cuda.empty_cache()

    print("[NOVA] Mengunduh/memuat motion adapter (sekitar 1.8 GB fp16)...", flush=True)
    adapter = MotionAdapter.from_pretrained(
        MOTION_ID,
        torch_dtype=torch.float16,
        variant="fp16",
    )

    print("[NOVA] Mengunduh/memuat model gambar dasar...", flush=True)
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

    # Keep most weights in system RAM and move active modules to the T4 as needed.
    pipe.enable_vae_slicing()
    pipe.enable_vae_tiling()
    pipe.enable_model_cpu_offload()
    pipe.enable_attention_slicing("max")

    print(
        f"[NOVA] Membuat video {WIDTH}x{HEIGHT}, {FRAMES} frame, {STEPS} langkah. "
        "Proses dapat memakan waktu cukup lama.",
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

    frames = result.frames[0]
    export_to_video(frames, str(OUTPUT_FILE), fps=FPS)

    if not OUTPUT_FILE.exists() or OUTPUT_FILE.stat().st_size < 1024:
        raise RuntimeError("Video tidak berhasil disimpan atau file hasil terlalu kecil.")

    print("[NOVA] BERHASIL: video AI tersimpan.")
    print(f"[NOVA] Lokasi: {OUTPUT_FILE}")
    print(f"[NOVA] Ukuran: {OUTPUT_FILE.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
