"""Run NOVA's first Wan2.1 text-to-video generation in Google Colab.

This script is intentionally centralized in GitHub so users do not need to
paste or edit long Python fragments in notebook cells.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

WORK = Path("/content")
WAN_DIR = WORK / "Wan2.1"
MODEL_DIR = WORK / "Wan2.1-T2V-1.3B"
OUTPUT_DIR = Path("/content/drive/MyDrive/NOVA_VIDEO_AI/outputs")
OUTPUT_FILE = OUTPUT_DIR / "NOVA_video_pertama.mp4"

PROMPT = (
    "A cinematic red sailboat moving slowly across a calm ocean at golden hour, "
    "realistic water reflections, smooth camera movement"
)


def run(args: list[str], cwd: Path | None = None) -> None:
    print("\n[NOVA] Running:", " ".join(map(str, args)), flush=True)
    process = subprocess.Popen(
        args,
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert process.stdout is not None
    for output_line in process.stdout:
        print(output_line, end="", flush=True)
    return_code = process.wait()
    if return_code != 0:
        raise RuntimeError(
            f"[NOVA] Perintah gagal dengan kode {return_code}: {' '.join(map(str, args))}"
        )


def main() -> None:
    if not Path("/content/drive/MyDrive").exists():
        raise RuntimeError(
            "Google Drive belum terpasang. Jalankan drive.mount('/content/drive') "
            "di sel Colab terlebih dahulu."
        )

    if shutil.which("nvidia-smi") is None:
        raise RuntimeError("GPU NVIDIA tidak terdeteksi. Pilih runtime GPU di Colab.")

    run(["nvidia-smi"])

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    fresh_wan_checkout = not WAN_DIR.exists()
    if fresh_wan_checkout:
        run(["git", "clone", "https://github.com/Wan-Video/Wan2.1.git", str(WAN_DIR)])

    requirements = WAN_DIR / "requirements.txt"
    if not requirements.exists():
        raise RuntimeError("Repositori Wan2.1 tidak lengkap: requirements.txt tidak ditemukan.")

    # Wan's official requirements include flash_attn, which often needs a
    # CUDA/C++ source build and is not required here: Wan2.1 has a PyTorch
    # scaled_dot_product_attention fallback when FlashAttention is absent.
    # Keep Colab's preinstalled torch/torchvision; do not trigger a huge reinstall.
    if fresh_wan_checkout:
        skipped = {"flash_attn", "gradio", "torch", "torchvision"}
        install_lines = []
        for line in requirements.read_text(encoding="utf-8").splitlines():
            package = line.strip().split(";", 1)[0].split(">", 1)[0].split("=", 1)[0].split("<", 1)[0].strip()
            if line.strip() and not line.lstrip().startswith("#") and package not in skipped:
                install_lines.append(line)
        filtered_requirements = WORK / "nova_wan_requirements.txt"
        filtered_requirements.write_text("\n".join(install_lines) + "\n", encoding="utf-8")
        run([sys.executable, "-m", "pip", "install", "-r", str(filtered_requirements)])
        run([sys.executable, "-m", "pip", "install", "-U", "huggingface_hub"])
    else:
        print("[NOVA] Repositori Wan sudah ada; melewati instalasi ulang dependensi.", flush=True)

    if not (MODEL_DIR / "config.json").exists():
        run([
            "hf", "download", "Wan-AI/Wan2.1-T2V-1.3B",
            "--local-dir", str(MODEL_DIR),
        ])

    generator = WAN_DIR / "generate.py"
    if not generator.exists():
        raise RuntimeError("File generate.py tidak ditemukan pada repositori Wan2.1.")

    command = [
        sys.executable, str(generator),
        "--task", "t2v-1.3B",
        "--size", "832*480",
        "--frame_num", "9",
        "--sample_steps", "8",
        "--ckpt_dir", str(MODEL_DIR),
        "--offload_model", "True",
        "--t5_cpu",
        "--sample_shift", "8",
        "--sample_guide_scale", "6",
        "--save_file", str(OUTPUT_FILE),
        "--prompt", PROMPT,
    ]

    run(command, cwd=WAN_DIR)

    if not OUTPUT_FILE.is_file() or OUTPUT_FILE.stat().st_size == 0:
        raise RuntimeError(
            "Proses selesai tetapi MP4 tidak ditemukan. Periksa log Wan2.1 di atas."
        )

    print("\n[NOVA] BERHASIL: video MP4 sudah dibuat.")
    print(f"[NOVA] Lokasi: {OUTPUT_FILE}")
    print(f"[NOVA] Ukuran: {OUTPUT_FILE.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
