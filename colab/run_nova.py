"""Generate a short NOVA video through Agnes AI cloud API.

The API key is requested with getpass and is never written to disk or logs.
"""
from __future__ import annotations

import getpass
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_ROOT = "https://apihub.agnes-ai.com"
MODEL = "agnes-video-2.5-flash"
OUTPUT_DIR = Path("/content/drive/MyDrive/NOVA_VIDEO_AI/outputs")
OUTPUT_FILE = OUTPUT_DIR / "NOVA_video_pertama.mp4"
PROMPT = (
    "A cinematic red sailboat moving slowly across a calm ocean at golden hour, "
    "realistic water reflections, gentle waves, smooth camera movement, "
    "beautiful natural lighting"
)


def request_json(url: str, api_key: str, method: str = "GET", payload: dict | None = None) -> dict:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise RuntimeError(f"Agnes API HTTP {exc.code}: {detail}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Tidak dapat menghubungi Agnes API: {exc.reason}") from None


def main() -> None:
    if not Path("/content/drive/MyDrive").exists():
        raise RuntimeError("Google Drive belum terpasang. Pasang Drive sebelum menjalankan NOVA.")

    api_key = os.environ.get("AGNES_API_KEY", "").strip()
    if not api_key:
        api_key = getpass.getpass("Masukkan Agnes API key (input tersembunyi): ").strip()
    if not api_key:
        raise RuntimeError("API key kosong. NOVA tidak mengirim permintaan.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("[NOVA] Mengirim permintaan ke Agnes AI cloud...", flush=True)
    created = request_json(
        f"{API_ROOT}/v1/videos",
        api_key,
        method="POST",
        payload={
            "model": MODEL,
            "prompt": PROMPT,
            "mode": "text",
            "seconds": "5",
            "size": "720P",
            "aspect_ratio": "16:9",
            "n": 1,
        },
    )

    video_id = created.get("video_id")
    if not video_id:
        raise RuntimeError(
            "Respons Agnes tidak memuat video_id: "
            + json.dumps(created, ensure_ascii=False)[:1200]
        )

    print("[NOVA] Tugas diterima. ID:", video_id, flush=True)
    poll_url = (
        f"{API_ROOT}/agnesapi?"
        + urllib.parse.urlencode({"video_id": video_id, "model_name": MODEL})
    )
    deadline = time.time() + 30 * 60
    result = {}

    while time.time() < deadline:
        time.sleep(10)
        result = request_json(poll_url, api_key)
        status = str(result.get("status", "")).lower()
        progress = result.get("progress")
        print(f"[NOVA] Status: {status or 'menunggu'} | Progres: {progress if progress is not None else '-'}", flush=True)

        if status == "completed":
            break
        if status == "failed":
            raise RuntimeError("Generasi gagal: " + str(result.get("error", result))[:1200])
    else:
        raise RuntimeError("Waktu tunggu 30 menit habis. Periksa status tugas di Agnes Platform.")

    video_url = result.get("url")
    if not video_url:
        raise RuntimeError("Status selesai, tetapi URL video tidak tersedia.")

    print("[NOVA] Mengunduh hasil MP4 ke Google Drive...", flush=True)
    download_request = urllib.request.Request(
        video_url,
        headers={"Authorization": f"Bearer {api_key}"},
    )
    try:
        with urllib.request.urlopen(download_request, timeout=180) as response:
            data = response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Gagal mengunduh video (HTTP {exc.code}).") from None

    if not data or data[:64].lstrip().startswith((b"{", b"<")):
        raise RuntimeError("Unduhan kosong atau berisi respons teks, bukan file video.")
    OUTPUT_FILE.write_bytes(data)
    if OUTPUT_FILE.stat().st_size < 1024:
        OUTPUT_FILE.unlink(missing_ok=True)
        raise RuntimeError("File hasil terlalu kecil; unduhan dianggap tidak valid.")

    print("[NOVA] BERHASIL: video tersimpan.")
    print(f"[NOVA] Lokasi: {OUTPUT_FILE}")
    print(f"[NOVA] Ukuran: {OUTPUT_FILE.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
