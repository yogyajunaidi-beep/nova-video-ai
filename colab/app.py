"""NOVA VIDEO AI: text-to-video application for a temporary Google Colab GPU session."""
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
    "Bebas / sesuai prompt": "",
    "Stickman 2D": "simple clean 2D stick figure animation, black line art, white background, ",
    "Kartun 2D": "clean colorful 2D cartoon animation, ",
    "Anime": "2D anime animation, ",
    "Fantasi sinematik": "cinematic fantasy animated scene, ",
    "Animasi 3D CGI": "high-quality 3D CGI animated film, fully three-dimensional characters and environment, realistic depth and perspective, detailed 3D models, physically based materials, soft cinematic lighting, smooth 3D character animation, clear subject, one continuous readable action, not a 2D illustration, ",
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

    print("[NOVA] Memuat model text-to-video. Pertama kali dapat memakan waktu.", flush=True)
    pipe = build_pipeline()
    print("[NOVA] Siap menerima prompt text-to-video.", flush=True)

    def generate(prompt: str, style: str, ratio: str, steps: int, seed: int):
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
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = OUTPUT_DIR / f"NOVA_{stamp}.mp4"
        print(f"[NOVA] Prompt: {final_prompt}", flush=True)
        try:
            with torch.inference_mode():
                result = pipe(
                    prompt=final_prompt, negative_prompt=NEGATIVE_PROMPT,
                    width=width, height=height, num_frames=16,
                    num_inference_steps=int(steps), guidance_scale=7.5,
                    generator=torch.Generator(device="cpu").manual_seed(int(seed)),
                )
            export_to_video(result.frames[0], str(filename), fps=8)
            if not filename.exists() or filename.stat().st_size < 10_000:
                raise RuntimeError("File video gagal dibuat atau ukurannya terlalu kecil.")
            return str(filename), f"Selesai: {filename.name} — {filename.stat().st_size:,} bytes", list_history()
        except Exception as exc:
            raise gr.Error(f"Gagal membuat video: {exc}") from exc

    with gr.Blocks(title="NOVA VIDEO AI", theme=gr.themes.Soft()) as demo:
        gr.Markdown(
            "# ✨ NOVA VIDEO AI — TEXT TO VIDEO\n"
            "Ubah deskripsi teks menjadi klip video. Tulis adegan dan gerakan yang kamu inginkan, "
            "lalu tekan **Buat Video**."
        )
        with gr.Row():
            with gr.Column():
                prompt = gr.Textbox(
                    label="Prompt video", lines=6,
                    placeholder="Jelaskan subjek, aksi, latar, suasana, pencahayaan, dan gerakan kamera.",
                    value="One black stickman walking from left to right, then waving, full body visible, clean white background",
                )
                style = gr.Dropdown(
                    list(STYLE_PREFIXES), value="Bebas / sesuai prompt",
                    label="Gaya visual (pilih Animasi 3D CGI untuk gaya tiga dimensi)",
                )
                ratio = gr.Dropdown(
                    ["Landscape 16:9", "Portrait 9:16", "Persegi 1:1"],
                    value="Landscape 16:9", label="Rasio video",
                )
                steps = gr.Radio([16, 20, 25], value=20, label="Langkah generasi (lebih tinggi biasanya lebih lama)")
                seed = gr.Number(value=123, precision=0, label="Seed (angka untuk mengulang variasi)")
                create = gr.Button("🎬 Buat Video", variant="primary")
            with gr.Column():
                video = gr.Video(label="Hasil video", format="mp4")
                status = gr.Textbox(label="Status", interactive=False)
        gr.Markdown("### 🗂️ 10 video terakhir")
        history = gr.Textbox(value=list_history(), label="Riwayat di Google Drive", lines=7, interactive=False)
        create.click(
            generate, inputs=[prompt, style, ratio, steps, seed],
            outputs=[video, status, history],
        )
        gr.Markdown(
            "**Gaya 3D:** pilihan Animasi 3D CGI memberi arahan visual CGI 3D pada model. Mesin dasar tetap AnimateDiff + Stable Diffusion 1.5, sehingga ini adalah tampilan video bergaya 3D, bukan pembuatan model/mesh 3D sungguhan dan hasilnya belum dijamin konsisten. "
            "**Spesifikasi mesin saat ini:** 16 frame, 8 FPS (sekitar 2 detik), "
            "resolusi 512×512 atau ukuran rasio yang dipilih. Model AnimateDiff + Stable Diffusion 1.5 "
            "bersifat eksperimental; hasil gerakan dan kepatuhan prompt tidak selalu akurat. "
            "Durasi dan resolusi lebih tinggi belum diaktifkan karena batas memori GPU gratis. "
            "Tautan aplikasi sementara aktif selama sesi Colab; siapa pun yang memiliki tautan dapat membukanya."
        )
    demo.queue().launch(share=True, debug=True)

if __name__ == "__main__":
    main()
