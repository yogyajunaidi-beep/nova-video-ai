#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-command NOVA pipeline: offline speech -> Blender CPU video -> muxed MP4."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from audio_pipeline import build_audio


def target_duration(video_duration, audio_duration):
    """Keep the mux long enough for both streams; subtitles must not set duration."""
    return max(float(video_duration), float(audio_duration))


def probe_duration(ffprobe, path):
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True
    )
    return float(result.stdout.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--voice", default="id")
    parser.add_argument("--rate", type=int, default=155)
    args = parser.parse_args()

    blender = shutil.which(args.blender)
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not blender or not ffmpeg or not ffprobe:
        raise RuntimeError("NOVA membutuhkan Blender, FFmpeg, dan FFprobe.")
    project_path = Path(args.project).resolve()
    output = Path(args.out).resolve()
    output.mkdir(parents=True, exist_ok=True)
    with project_path.open(encoding="utf-8") as stream:
        project = json.load(stream)

    audio = build_audio(project_path, output, voice=args.voice, rate=args.rate)
    # Pass measured speech timings to Blender without modifying the user's source JSON.
    render_project = dict(project)
    render_project["_nova_dialog_timeline"] = audio.get("dialogue_timeline", [])
    render_project["_nova_scene_durations"] = audio.get("scene_durations", [])
    timeline_project_path = output / "_NOVA_render_project.json"
    timeline_project_path.write_text(json.dumps(render_project, ensure_ascii=False), encoding="utf-8")
    blender_command = [
        blender, "-b", "-t", "4", "--python",
        str(Path(__file__).with_name("blender_story.py")),
        "--", "--project", str(timeline_project_path), "--out", str(output)
    ]
    subprocess.run(blender_command, check=True)
    title = str(project.get("judul", "NOVA_Stickman")).replace(" ", "_")
    silent_video = output / (title + ".mp4")
    if not silent_video.is_file() or silent_video.stat().st_size == 0:
        raise RuntimeError("Renderer Blender tidak menghasilkan MP4.")
    video_duration = probe_duration(ffprobe, silent_video)
    audio_duration = float(audio["duration_seconds"])
    final_video = output / (title + "_FINAL.mp4")

    filters = []
    audio_filters = []
    if audio_duration > video_duration:
        filters.append(f"tpad=stop_mode=clone:stop_duration={audio_duration-video_duration:.3f}")
    elif video_duration > audio_duration:
        audio_filters.append(f"apad=pad_dur={video_duration-audio_duration:.3f}")
    subtitles_enabled = bool(audio.get("subtitles_enabled", True))
    command = [ffmpeg, "-y", "-i", str(silent_video), "-i", audio["audio"]]
    if subtitles_enabled:
        command += ["-i", audio["subtitles"]]
    if filters:
        command += ["-vf", ",".join(filters)]
    if audio_filters:
        command += ["-af", ",".join(audio_filters)]
    command += ["-map", "0:v:0", "-map", "1:a:0"]
    if subtitles_enabled:
        command += ["-map", "2:0"]
    command += [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
    ]
    if subtitles_enabled:
        command += ["-c:s", "mov_text"]
    # Explicitly set the intended duration. Do not use -shortest here:
    # an SRT subtitle stream may end before the video/audio and truncate the MP4.
    mux_duration = target_duration(video_duration, audio_duration)
    command += [
        "-t", f"{mux_duration:.3f}", "-movflags", "+faststart", str(final_video)
    ]
    subprocess.run(command, check=True)
    final_duration = probe_duration(ffprobe, final_video)
    if not final_video.is_file() or final_video.stat().st_size == 0:
        raise RuntimeError("Mux audio-video gagal menghasilkan MP4 final.")
    print(json.dumps({
        "video": str(final_video),
        "audio": audio["audio"],
        "subtitles": audio["subtitles"],
        "video_duration": round(video_duration, 3),
        "speech_duration": round(audio_duration, 3),
        "final_duration": round(final_duration, 3),
        "subtitle_track": "mov_text"
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
