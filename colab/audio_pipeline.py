#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline Indonesian speech track and SRT builder for NOVA.

Uses eSpeak NG (CPU/offline). Character profiles vary pitch/speed as a
temporary distinction; they are not separate human voice identities.
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path


def collect_utterances(project):
    items = []
    for scene_index, scene in enumerate(project.get("adegan", []), 1):
        narration = str(scene.get("narasi", "")).strip()
        if narration:
            items.append({"speaker": "Narator", "text": narration, "voice": "narrator"})
        cast = scene.get("tokoh", [])
        actor_ids = []
        actor_voice = {}
        balloons = scene.get("balon", [])
        has_balloons = isinstance(balloons, list) and bool(balloons)
        if isinstance(cast, list):
            actor_ids = [str(a.get("id", f"tokoh_{i}")) for i, a in enumerate(cast, 1)
                         if isinstance(a, dict)]
            actor_voice = {actor_id: f"character_{i}" for i, actor_id in
                           enumerate(dict.fromkeys(actor_ids), 1)}
            for actor_index, actor in enumerate(cast, 1):
                if not isinstance(actor, dict):
                    continue
                dialogue = "" if has_balloons else actor.get("bicara", "")
                if isinstance(dialogue, dict):
                    dialogue = dialogue.get("teks", dialogue.get("text", ""))
                dialogue = str(dialogue).strip() if dialogue else ""
                if dialogue:
                    actor_id = str(actor.get("id", f"tokoh_{actor_index}"))
                    items.append({
                        "speaker": actor_id,
                        "text": dialogue,
                        "voice": actor_voice[actor_id],
                    })
        # The source story format also supports scene-level dialogue balloons.
        # Use them when present; otherwise actor.bicara remains the fallback.
        if has_balloons:
            for balloon_index, balloon in enumerate(balloons, 1):
                if not isinstance(balloon, dict):
                    continue
                text = str(balloon.get("teks", "")).strip()
                if not text:
                    continue
                speaker_id = str(balloon.get("oleh", "Narator"))
                voice = actor_voice.get(speaker_id, "character_1")
                items.append({"speaker": speaker_id, "text": text, "voice": voice})
    return items


def wav_duration(path):
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / float(wav.getframerate())


def srt_timestamp(seconds):
    millis = max(0, round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def build_audio(project_path, output_dir, voice="id", rate=155, gap=0.25):
    engine = shutil.which("espeak-ng")
    ffmpeg = shutil.which("ffmpeg")
    if not engine or not ffmpeg:
        raise RuntimeError("NOVA audio membutuhkan espeak-ng dan ffmpeg.")
    with open(project_path, encoding="utf-8") as stream:
        project = json.load(stream)
    utterances = collect_utterances(project)
    if not utterances:
        raise ValueError("Tidak ada narasi atau dialog pada proyek.")
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    subtitle_rows = []
    concat_rows = []
    cursor = 0.0

    with tempfile.TemporaryDirectory(prefix="nova-audio-") as temp:
        temp_dir = Path(temp)
        for index, utterance in enumerate(utterances, 1):
            wav_path = temp_dir / f"line_{index:04}.wav"
            # Pitch/speed variations are a lightweight character cue, not
            # independent voice models.
            if utterance["voice"] == "narrator":
                pitch, speed = 48, rate
            else:
                actor_number = int(utterance["voice"].rsplit("_", 1)[1])
                pitch = max(28, min(72, 42 + actor_number * 9))
                speed = max(125, min(185, rate + (actor_number % 3 - 1) * 8))
            subprocess.run([
                engine, "-v", voice, "-s", str(speed), "-p", str(pitch),
                "-w", str(wav_path), utterance["text"]
            ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            duration = wav_duration(wav_path)
            if duration <= 0:
                raise RuntimeError(f"Audio kosong pada baris {index}.")
            start = cursor
            end = start + duration
            subtitle_rows.append(
                f"{index}\n{srt_timestamp(start)} --> {srt_timestamp(end)}\n"
                f"{utterance['speaker']}: {utterance['text']}\n"
            )
            concat_rows.append(wav_path)
            cursor = end
            if index < len(utterances) and gap > 0:
                silence_path = temp_dir / f"silence_{index:04}.wav"
                with wave.open(str(wav_path), "rb") as source:
                    params = source.getparams()
                silence_frames = int(params.framerate * gap)
                with wave.open(str(silence_path), "wb") as silence:
                    silence.setparams(params._replace(nframes=0))
                    silence.writeframes(b"\\x00" * silence_frames * params.nchannels * params.sampwidth)
                concat_rows.append(silence_path)
                cursor += gap

        concat_file = temp_dir / "concat.txt"
        concat_file.write_text(
            "".join(f"file '{p.as_posix()}'\n" for p in concat_rows),
            encoding="utf-8"
        )
        audio_path = output / "NOVA_Voice.wav"
        subprocess.run([
            ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i",
            str(concat_file), "-c:a", "pcm_s16le", str(audio_path)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    subtitle_path = output / "NOVA_Subtitles.srt"
    subtitle_path.write_text("\n".join(subtitle_rows), encoding="utf-8")
    return {"audio": str(audio_path), "subtitles": str(subtitle_path),
            "duration_seconds": round(cursor, 3),
            "segments": len(utterances)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--voice", default="id")
    parser.add_argument("--rate", type=int, default=155)
    args = parser.parse_args()
    result = build_audio(args.project, args.out, args.voice, args.rate)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
