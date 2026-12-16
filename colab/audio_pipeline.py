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
try:
    from .phoneme_alignment import estimate_espeak_mouth_cues
    from .lip_sync import estimate_mouth_cues
except ImportError:  # direct script execution from the colab directory
    from phoneme_alignment import estimate_espeak_mouth_cues
    from lip_sync import estimate_mouth_cues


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


def scene_duration_seconds(scene):
    """Return explicit scene duration or the renderer's narration-based fallback."""
    value = scene.get("durasi", scene.get("dur"))
    if value is None:
        words = len(str(scene.get("narasi", "")).split())
        value = max(4.0, min(9.0, words * 0.42))
    duration = float(value)
    if duration <= 0:
        raise ValueError("Durasi adegan harus lebih dari 0.")
    return duration


def silent_project_duration(project):
    total = sum(scene_duration_seconds(scene) for scene in project.get("adegan", []))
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
    scenes = project.get("adegan", [])
    base_durations = [scene_duration_seconds(sc) for sc in scenes]
    if not base_durations:
        raise ValueError("Proyek harus memiliki setidaknya satu adegan.")
    if sum(base_durations) > 60:
        raise ValueError("Total durasi proyek melebihi batas NOVA 60 detik.")
    utterances = collect_utterances(project)
    captions = subtitles_enabled(project)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    subtitle_path = output / "NOVA_Subtitles.srt"
    audio_path = output / "NOVA_Voice.wav"

    engine = shutil.which("espeak-ng") if utterances else None
    if utterances and not engine:
        raise RuntimeError("NOVA membutuhkan espeak-ng untuk membuat narasi/dialog.")
    subtitle_rows, concat_rows, dialogue_timeline = [], [], []
    scene_durations = list(base_durations)
    cursor = 0.0
    sample_rate = 22050

    def append_silence(temp_dir, index, seconds):
        frames = int(round(max(0.0, seconds) * sample_rate))
        path = temp_dir / f"silence_{index:04}.wav"
        with wave.open(str(path), "wb") as silence:
            silence.setnchannels(1)
            silence.setsampwidth(2)
            silence.setframerate(sample_rate)
            silence.writeframes(b"\x00\x00" * frames)
        concat_rows.append(path)

    with tempfile.TemporaryDirectory(prefix="nova-audio-") as temp:
        temp_dir = Path(temp)
        grouped = {i: [] for i in range(len(scenes))}
        for utterance in utterances:
            grouped.setdefault(int(utterance.get("scene_index", 0)), []).append(utterance)

        line_index = 0
        for scene_index, scene in enumerate(scenes):
            scene_start = cursor
            scene_speech_end = scene_start
            rows = grouped.get(scene_index, [])
            for utterance in rows:
                line_index += 1
                wav_path = temp_dir / f"line_{line_index:04}.wav"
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
                    raise RuntimeError(f"Audio kosong pada baris {line_index}.")
                start = scene_speech_end
                end = start + duration
                timeline_item = {key: utterance[key] for key in
                                 ("scene_index", "kind", "balloon_index") if key in utterance}
                mouth_cues = estimate_espeak_mouth_cues(
                    utterance["text"], voice=voice, rate=speed, pitch=pitch,
                    duration_seconds=duration
                )
                cue_source = "espeak_phoneme_events" if mouth_cues else "text_fallback"
                if not mouth_cues:
                    mouth_cues = estimate_mouth_cues(utterance["text"])
                timeline_item.update({"start": round(start, 3), "end": round(end, 3),
                                      "speaker": utterance["speaker"], "text": utterance["text"],
                                      "mouth_cues": mouth_cues,
                                      "mouth_cue_source": cue_source})
                dialogue_timeline.append(timeline_item)
                if captions:
                    subtitle_rows.append(
                        f"{line_index}\n{srt_timestamp(start)} --> {srt_timestamp(end)}\n"
                        f"{utterance['speaker']}: {utterance['text']}\n")
                if start > scene_speech_end:
                    append_silence(temp_dir, line_index, start - scene_speech_end)
                concat_rows.append(wav_path)
                scene_speech_end = end
                if gap > 0 and utterance is not rows[-1]:
                    append_silence(temp_dir, line_index + 5000, gap)
                    scene_speech_end += gap

            elapsed = scene_speech_end - scene_start
            scene_durations[scene_index] = max(base_durations[scene_index], elapsed)
            padding = scene_durations[scene_index] - elapsed
            if padding > 0:
                append_silence(temp_dir, scene_index + 9000, padding)
            cursor = scene_start + scene_durations[scene_index]

        if cursor > 60.0:
            raise ValueError("Durasi audio/adegan setelah sinkronisasi melebihi batas NOVA 60 detik.")
        if concat_rows:
            concat_file = temp_dir / "concat.txt"
            concat_file.write_text("".join(f"file '{p.as_posix()}'\n" for p in concat_rows),
                                   encoding="utf-8")
            subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i",
                            str(concat_file), "-c:a", "pcm_s16le", str(audio_path)],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        else:
            frames = int(round(cursor * sample_rate))
            with wave.open(str(audio_path), "wb") as silence:
                silence.setnchannels(1)
                silence.setsampwidth(2)
                silence.setframerate(sample_rate)
                silence.writeframes(b"\x00\x00" * frames)

    subtitle_path.write_text("\n".join(subtitle_rows), encoding="utf-8")
    return {"audio": str(audio_path), "subtitles": str(subtitle_path),
            "duration_seconds": round(cursor, 3), "segments": len(utterances),
            "silent": not bool(utterances), "subtitles_enabled": captions,
            "dialogue_timeline": dialogue_timeline,
            "scene_durations": [round(d, 3) for d in scene_durations]}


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
