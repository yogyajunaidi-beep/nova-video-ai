import json
from colab.audio_pipeline import collect_utterances, srt_timestamp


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
