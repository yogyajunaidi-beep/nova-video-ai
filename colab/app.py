"""NOVA VIDEO AI: simple Gradio interface for AnimateDiff on Google Colab."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

os.environ["USE_TF"] = "0"
os.environ["USE_FLAX"] = "0"

MODEL_ID = "stable-diffusion-v1-5/stable-diffusion-v1-5"
MOTION_ID = "guoyww/animatediff-motion-adapter-v1-5-2"
OUTPUT_DIR = Path("/content/drive/MyDrive/NOVA_VIDEO_AI/outputs")
NEGATIVE_PROMPT = (
    "low quality, blurry, distorted, deformed, extra limbs, duplicate people, "
    "text, watermark, flicker, inconsistent character, noisy, abstract"
)

def install_dependencies() -> None:
    subprocess.check_call([
        sys.executable, "-m", "pip", "install", "-q",
        "--only-binary=tokenizers",
        "diffusers==0.33.1",
        "transformers==4.51.3",
        "tokenizers==0.21.1",
        "accelerate==1.6.0",
        "safetensors",
        "imageio",
        "imageio-ffmpeg",
        "gradio",
    ])

def build_pipeline():
    import torch
    from diffusers import AnimateDiffPipeline, DDIMScheduler, MotionAdapter

    if not torch.cuda.is_available():
        raise RuntimeError("GPU belum aktif. Di Colab pilih Runtime > Change runtime type > T4 GPU.")
    print(f"[NOVA] GPU: {torch.cuda.get_device_name(0)}", flush=True)

    adapter = MotionAdapter.from_pretrained(
        MOTION_ID, torch_dtype=torch.float16, variant="fp16"
    )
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
    return pipe

def main() -> None:
    if not Path("/content/drive/MyDrive").exists():
        raise RuntimeError("Google Drive belum terpasang. Jalankan drive.mount('/content/drive') di sel Colab.")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    install_dependencies()
    import gradio as gr
    import torch
    from diffusers.utils import export_to_video

    print("[NOVA] Memuat model pertama kali. Tunggu sampai selesai...", flush=True)
    pipe = build_pipeline()
    print("[NOVA] Siap menerima prompt.", flush=True)

    def generate(prompt: str, style: str, steps: int):
        prompt = (prompt or "").strip()
        if len(prompt) < 5:
            raise gr.Error("Tulis deskripsi video minimal 5 karakter.")
        style_prefix = {
            "Stickman 2D": "simple clean 2D stick figure animation, black line art, white background, ",
            "Kartun 2D": "clean colorful 2D cartoon animation, ",
            "Anime": "2D anime animation, ",
            "Fantasi sinematik": "cinematic fantasy animated scene, ",
        }[style]
        final_prompt = style_prefix + prompt
        filename = OUTPUT_DIR / "NOVA_video_terbaru.mp4"
        print(f"[NOVA] Prompt: {final_prompt}", flush=True)
        try:
            with torch.inference_mode():
                result = pipe(
                    prompt=final_prompt,
                    negative_prompt=NEGATIVE_PROMPT,
                    width=512,
                    height=512,
                    num_frames=16,
                    num_inference_steps=int(steps),
                    guidance_scale=7.5,
                    generator=torch.Generator(device="cpu").manual_seed(123),
                )
            export_to_video(result.frames[0], str(filename), fps=8)
            if not filename.exists() or filename.stat().st_size < 10_000:
                raise RuntimeError("File video gagal dibuat atau ukurannya terlalu kecil.")
            return str(filename), f"Berhasil dibuat: {filename.name} ({filename.stat().st_size:,} bytes)"
        except Exception as exc:
            raise gr.Error(f"Proses gagal: {exc}") from exc

    with gr.Blocks(title="NOVA VIDEO AI") as demo:
        gr.Markdown(
            "# ✨ NOVA VIDEO AI\n"
            "Tulis ide video, pilih gaya, lalu tekan **Buat Video**. "
            "Hasil disimpan otomatis ke Google Drive."
        )
        prompt = gr.Textbox(
            label="Deskripsi video",
            lines=4,
            placeholder="Contoh: satu stickman hitam berjalan dari kiri ke kanan, lalu melambaikan tangan.",
            value="one black stickman walking from left to right, then waving, full body visible",
        )
        style = gr.Dropdown(
            choices=["Stickman 2D", "Kartun 2D", "Anime", "Fantasi sinematik"],
            value="Stickman 2D",
            label="Gaya visual",
        )
        steps = gr.Radio(
            choices=[16, 20, 25],
            value=20,
            label="Kualitas / waktu proses (lebih tinggi biasanya lebih lama)",
        )
        create = gr.Button("🎬 Buat Video", variant="primary")
        video = gr.Video(label="Hasil video", format="mp4")
        status = gr.Textbox(label="Status", interactive=False)
        create.click(generate, inputs=[prompt, style, steps], outputs=[video, status])
        gr.Markdown(
            "**Catatan:** versi awal ini menghasilkan klip pendek 2 detik, 512×512. "
            "Gaya dan gerakan belum selalu akurat. Tautan aplikasi hanya aktif selama sesi Colab berjalan."
        )

    demo.queue().launch(share=True, debug=True)

if __name__ == "__main__":
    main()
