"""NOVA VIDEO AI prompt interface for a temporary Google Colab GPU session."""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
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
STYLE_PREFIXES = {
    "Stickman 2D": "simple clean 2D stick figure animation, black line art, white background, ",
    "Kartun 2D": "clean colorful 2D cartoon animation, ",
    "Anime": "2D anime animation, ",
    "Fantasi sinematik": "cinematic fantasy animated scene, ",
}

def install_dependencies() -> None:
    subprocess.check_call([
        sys.executable, "-m", "pip", "install", "-q",
        "--only-binary=tokenizers",
        "diffusers==0.33.1", "transformers==4.51.3",
        "tokenizers==0.21.1", "accelerate==1.6.0",
        "safetensors", "imageio", "imageio-ffmpeg", "gradio",
    ])

def build_pipeline():
    import torch
    from diffusers import AnimateDiffPipeline, DDIMScheduler, MotionAdapter

    if not torch.cuda.is_available():
        raise RuntimeError("GPU belum aktif. Di Colab pilih Runtime > Change runtime type > T4 GPU.")
    print(f"[NOVA] GPU: {torch.cuda.get_device_name(0)}", flush=True)
    adapter = MotionAdapter.from_pretrained(MOTION_ID, torch_dtype=torch.float16, variant="fp16")
    pipe = AnimateDiffPipeline.from_pretrained(
        MODEL_ID, motion_adapter=adapter, torch_dtype=torch.float16, use_safetensors=True
    )
    pipe.scheduler = DDIMScheduler.from_config(
        pipe.scheduler.config, clip_sample=False, timestep_spacing="linspace",
        beta_schedule="linear", steps_offset=1,
    )
    pipe.enable_vae_slicing()
    pipe.enable_vae_tiling()
    pipe.enable_model_cpu_offload()
    pipe.enable_attention_slicing("max")
    return pipe

def list_history() -> str:
    files = sorted(OUTPUT_DIR.glob("NOVA_*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)[:10]
    if not files:
        return "Belum ada video tersimpan."
    return "\n".join(f"- {p.name} ({p.stat().st_size:,} bytes)" for p in files)

def main() -> None:
    if not Path("/content/drive/MyDrive").exists():
        raise RuntimeError("Google Drive belum terpasang. Jalankan drive.mount('/content/drive') di sel Colab.")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    install_dependencies()

    import gradio as gr
    import torch
    from diffusers.utils import export_to_video

    print("[NOVA] Mengunduh/memuat model. Proses pertama kali dapat memakan waktu.", flush=True)
    pipe = build_pipeline()
    print("[NOVA] Mesin siap.", flush=True)

    def generate(prompt: str, style: str, ratio: str, steps: int):
        prompt = (prompt or "").strip()
        if len(prompt) < 5:
            raise gr.Error("Tulis deskripsi video minimal 5 karakter.")
        dimensions = {
            "Persegi 1:1": (512, 512),
            "Landscape 16:9": (576, 320),
            "Portrait 9:16": (320, 576),
        }
        width, height = dimensions[ratio]
        final_prompt = STYLE_PREFIXES[style] + prompt
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = OUTPUT_DIR / f"NOVA_{stamp}.mp4"
        print(f"[NOVA] Memproses: {final_prompt}", flush=True)
        try:
            with torch.inference_mode():
                result = pipe(
                    prompt=final_prompt, negative_prompt=NEGATIVE_PROMPT,
                    width=width, height=height, num_frames=16,
                    num_inference_steps=int(steps), guidance_scale=7.5,
                    generator=torch.Generator(device="cpu").manual_seed(int(datetime.now().timestamp()) % 2**31),
                )
            export_to_video(result.frames[0], str(filename), fps=8)
            if not filename.exists() or filename.stat().st_size < 10_000:
                raise RuntimeError("File video gagal dibuat atau ukurannya terlalu kecil.")
            return str(filename), f"Berhasil: {filename.name} — {filename.stat().st_size:,} bytes", list_history()
        except Exception as exc:
            raise gr.Error(f"Gagal membuat video: {exc}") from exc

    with gr.Blocks(title="NOVA VIDEO AI", theme=gr.themes.Soft()) as demo:
        gr.Markdown(
            "# ✨ NOVA VIDEO AI\n"
            "Masukkan ide, pilih pengaturan, lalu tekan **Buat Video**. "
            "Video tersimpan otomatis ke Google Drive."
        )
        with gr.Row():
            with gr.Column():
                prompt = gr.Textbox(
                    label="Deskripsi video", lines=5,
                    placeholder="Contoh: satu stickman hitam berjalan dari kiri ke kanan lalu melambaikan tangan.",
                    value="one black stickman walking from left to right, then waving, full body visible",
                )
                style = gr.Dropdown(list(STYLE_PREFIXES), value="Stickman 2D", label="Gaya visual")
                ratio = gr.Dropdown(
                    ["Landscape 16:9", "Portrait 9:16", "Persegi 1:1"],
                    value="Landscape 16:9", label="Rasio video",
                )
                steps = gr.Radio([16, 20, 25], value=20, label="Detail generasi (lebih tinggi = lebih lama)")
                create = gr.Button("🎬 Buat Video", variant="primary")
            with gr.Column():
                video = gr.Video(label="Hasil video", format="mp4")
                status = gr.Textbox(label="Status", interactive=False)
        gr.Markdown("### 🗂️ Riwayat video terbaru")
        history = gr.Textbox(value=list_history(), label="Tersimpan di Google Drive", lines=6, interactive=False)
        create.click(generate, inputs=[prompt, style, ratio, steps], outputs=[video, status, history])
        gr.Markdown(
            "**Batas versi ini:** text-to-video, klip sekitar 2 detik (16 frame, 8 FPS). "
            "Image-to-video, durasi panjang, dan beberapa model gaya belum diaktifkan karena perlu mesin/model tambahan. "
            "Pilihan gaya adalah arahan prompt, bukan jaminan hasil. "
            "Tautan Gradio hanya hidup selama sesi Colab aktif; jangan masukkan informasi rahasia."
        )
    demo.queue().launch(share=True, debug=True)

if __name__ == "__main__":
    main()
