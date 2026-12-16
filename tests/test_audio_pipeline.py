import json
import wave
from colab.audio_pipeline import (
    build_audio, collect_utterances, srt_timestamp, silent_project_duration
)


def test_collect_narration_and_character_dialogue():
    project = {"adegan": [{
        "narasi": "Halo semua.",
        "tokoh": [
            {"id": "a", "bicara": "Apa kabar?"},
            {"id": "b", "bicara": {"teks": "Baik."}},
            {"id": "c", "bicara": ""}
        ]
    }]}
    rows = collect_utterances(project)
    assert [row["speaker"] for row in rows] == ["Narator", "a", "b"]
    assert [row["text"] for row in rows] == ["Halo semua.", "Apa kabar?", "Baik."]


def test_srt_timestamp_rounding():
    assert srt_timestamp(61.234) == "00:01:01,234"


def test_scene_dialogue_balloons_use_character_speaker():
    project = {"adegan": [{
        "narasi": "Pembuka.",
        "tokoh": [{"id": "hero", "bicara": "Jangan diulang."}],
        "balon": [{"oleh": "hero", "teks": "Ayo pergi!"}]
    }]}
    rows = collect_utterances(project)
    assert [row["text"] for row in rows] == ["Pembuka.", "Ayo pergi!"]
    assert rows[1]["speaker"] == "hero"


def test_silent_project_duration():
    assert silent_project_duration({"adegan": [{"durasi": 2}, {"dur": 3}]}) == 5


def test_silent_project_builds_valid_silence_and_empty_srt(tmp_path, monkeypatch):
    project_path = tmp_path / "silent.json"
    project_path.write_text(json.dumps({"adegan": [{"durasi": 1.5}]}), encoding="utf-8")
    monkeypatch.setattr("colab.audio_pipeline.shutil.which", lambda name: "/usr/bin/ffmpeg")
    result = build_audio(project_path, tmp_path / "out")
    assert result["segments"] == 0
    assert result["silent"] is True
    assert result["duration_seconds"] == 1.5
    with wave.open(result["audio"], "rb") as audio:
        assert audio.getnframes() == 33075
        assert audio.getnchannels() == 1
    assert open(result["subtitles"], encoding="utf-8").read() == ""
