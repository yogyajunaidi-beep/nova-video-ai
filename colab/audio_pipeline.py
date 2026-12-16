#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline Indonesian speech track and SRT builder for NOVA.

Uses eSpeak NG (CPU/offline). Character profiles vary pitch/speed as a
temporary distinction; they are not separate human voice identities.
"""
import argparse
import json
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path


def collect_utterances(project):
    items = []
    for scene_index, scene in enumerate(project.get("adegan", [])):
        narration = str(scene.get("narasi", "")).strip()
        if narration:
            items.append({"speaker": "Narator", "text": narration, "voice": "narrator",
                          "scene_index": scene_index, "kind": "narration"})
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
                    items.append({"speaker": actor_id, "text": dialogue,
                                  "voice": actor_voice[actor_id], "scene_index": scene_index,
                                  "kind": "actor_dialogue"})
        if has_balloons:
            for balloon_index, balloon in enumerate(balloons):
                if not isinstance(balloon, dict):
                    continue
                line = str(balloon.get("teks", "")).strip()
                if not line:
                    continue
                speaker_id = str(balloon.get("oleh", "Narator"))
                items.append({"speaker": speaker_id, "text": line,
                              "voice": actor_voice.get(speaker_id, "character_1"),
                              "scene_index": scene_index, "kind": "balloon",
                              "balloon_index": balloon_index})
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


def subtitles_enabled(project):
    """The story-package format uses subtitle=false to disable captions."""
    return project.get("subtitle", True) is not False


def silent_project_duration(project):
    total = 0.0
    for scene in project.get("adegan", []):
        value = scene.get("durasi", scene.get("dur"))
        if value is None:
            words = len(str(scene.get("narasi", "")).split())
            value = max(4.0, min(9.0, words * 0.42))
        duration = float(value)
        if duration <= 0:
            raise ValueError("Durasi adegan harus lebih dari 0.")
        total += duration
    if total <= 0:
        raise ValueError("Proyek tanpa dialog harus memiliki adegan berdurasi positif.")
    if total > 60:
        raise ValueError("Total durasi proyek melebihi batas NOVA 60 detik.")
    return total


def build_audio(project_path, output_dir, voice="id", rate=155, gap=0.25):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("NOVA audio membutuhkan ffmpeg.")
    with open(project_path, encoding="utf-8") as stream:
        project = json.load(stream)
    # Enforce the same 60-second project ceiling for voiced and silent stories.
    project_duration = silent_project_duration(project)
    utterances = collect_utterances(project)
    captions = subtitles_enabled(project)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    subtitle_path = output / "NOVA_Subtitles.srt"
    audio_path = output / "NOVA_Voice.wav"

    if not utterances:
        duration = silent_project_duration(project)
        sample_rate = 22050
        frames = int(round(duration * sample_rate))
        with wave.open(str(audio_path), "wb") as silence:
            silence.setnchannels(1)
            silence.setsampwidth(2)
            silence.setframerate(sample_rate)
            silence.writeframes(b"\x00\x00" * frames)
        subtitle_path.write_text("", encoding="utf-8")
        return {"audio": str(audio_path), "subtitles": str(subtitle_path),
                "duration_seconds": round(duration, 3), "segments": 0,
                "silent": True, "subtitles_enabled": captions}

    engine = shutil.which("espeak-ng")
    if not engine:
        raise RuntimeError("NOVA membutuhkan espeak-ng untuk membuat narasi/dialog.")
    subtitle_rows, concat_rows, dialogue_timeline = [], [], []
    cursor = 0.0
    with tempfile.TemporaryDirectory(prefix="nova-audio-") as temp:
        temp_dir = Path(temp)
        for index, utterance in enumerate(utterances, 1):
            wav_path = temp_dir / f"line_{index:04}.wav"
            if utterance["voice"] == "narrator":
                pitch, speed = 48, rate
            else:
                actor_number = int(utterance["voice"].rsplit("_", 1)[1])
                pitch = max(28, min(72, 42 + actor_number * 9))
                speed = max(125, min(185, rate + (actor_number % 3 - 1) * 8))
            subprocess.run([engine, "-v", voice, "-s", str(speed), "-p", str(pitch),
                            "-w", str(wav_path), utterance["text"]],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            duration = wav_duration(wav_path)
            if duration <= 0:
                raise RuntimeError(f"Audio kosong pada baris {index}.")
            start, end = cursor, cursor + duration
            timeline_item = {key: utterance[key] for key in ("scene_index", "kind", "balloon_index") if key in utterance}
            timeline_item.update({"start": round(start, 3), "end": round(end, 3), "speaker": utterance["speaker"]})
            dialogue_timeline.append(timeline_item)
            if captions:
                subtitle_rows.append(
                    f"{index}\n{srt_timestamp(start)} --> {srt_timestamp(end)}\n"
                    f"{utterance['speaker']}: {utterance['text']}\n")
            concat_rows.append(wav_path)
            cursor = end
            if index < len(utterances) and gap > 0:
                silence_path = temp_dir / f"silence_{index:04}.wav"
                with wave.open(str(wav_path), "rb") as source:
                    params = source.getparams()
                silence_frames = int(params.framerate * gap)
                with wave.open(str(silence_path), "wb") as silence:
                    silence.setparams(params._replace(nframes=0))
                    silence.writeframes(b"\x00" * silence_frames * params.nchannels * params.sampwidth)
                concat_rows.append(silence_path)
                cursor += gap
        concat_file = temp_dir / "concat.txt"
        concat_file.write_text("".join(f"file '{p.as_posix()}'\n" for p in concat_rows),
                               encoding="utf-8")
        subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i",
                        str(concat_file), "-c:a", "pcm_s16le", str(audio_path)],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if cursor > 60.0:
        raise ValueError("Durasi audio narasi/dialog melebihi batas NOVA 60 detik.")
    subtitle_path.write_text("\n".join(subtitle_rows), encoding="utf-8")
    return {"audio": str(audio_path), "subtitles": str(subtitle_path),
            "duration_seconds": round(cursor, 3), "segments": len(utterances),
            "silent": False, "subtitles_enabled": captions, "dialogue_timeline": dialogue_timeline}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--voice", default="id")
    parser.add_argument("--rate", type=int, default=155)
    args = parser.parse_args()
    print(json.dumps(build_audio(args.project, args.out, args.voice, args.rate),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
