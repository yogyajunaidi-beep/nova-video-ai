import json
import wave
from colab.lip_sync import estimate_mouth_cues
from colab.audio_pipeline import (
    build_audio, collect_utterances, srt_timestamp, silent_project_duration,
    subtitles_enabled
)


def test_collect_narration_and_character_dialogue():
    project = {"adegan": [{"narasi": "Halo semua.", "tokoh": [
        {"id": "a", "bicara": "Apa kabar?"},
        {"id": "b", "bicara": {"teks": "Baik."}}, {"id": "c", "bicara": ""}
    ]}]}
    rows = collect_utterances(project)
    assert [row["speaker"] for row in rows] == ["Narator", "a", "b"]
    assert [row["text"] for row in rows] == ["Halo semua.", "Apa kabar?", "Baik."]


def test_srt_timestamp_rounding():
    assert srt_timestamp(61.234) == "00:01:01,234"


def test_scene_dialogue_balloons_use_character_speaker():
    project = {"adegan": [{"narasi": "Pembuka.",
        "tokoh": [{"id": "hero", "bicara": "Jangan diulang."}],
        "balon": [{"oleh": "hero", "teks": "Ayo pergi!"}]}]}
    rows = collect_utterances(project)
    assert [row["text"] for row in rows] == ["Pembuka.", "Ayo pergi!"]
    assert rows[1]["speaker"] == "hero"


def test_silent_project_duration():
    assert silent_project_duration({"adegan": [{"durasi": 2}, {"dur": 3}]}) == 5


def test_missing_scene_duration_uses_renderer_fallback():
    project = {"adegan": [{"narasi": "Stickman berjalan santai di taman."}]}
    assert silent_project_duration(project) == 4.0


def test_audio_pipeline_accepts_scene_without_explicit_duration(tmp_path, monkeypatch):
    import subprocess
    project_path = tmp_path / "implicit_duration.json"
    project_path.write_text(json.dumps({
        "adegan": [{"narasi": "Stickman berjalan santai di taman."}]
    }), encoding="utf-8")
    monkeypatch.setattr("colab.audio_pipeline.shutil.which",
                        lambda name: "ffmpeg" if name == "ffmpeg" else "espeak-ng")
    def fake_run(command, **kwargs):
        if "-w" in command:
            path = command[command.index("-w") + 1]
            with wave.open(path, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(22050)
                wav.writeframes(b"\x00\x00" * 22050)
        return subprocess.CompletedProcess(command, 0)
    monkeypatch.setattr("colab.audio_pipeline.subprocess.run", fake_run)
    monkeypatch.setattr("colab.audio_pipeline.wav_duration", lambda path: 1.0)
    result = build_audio(project_path, tmp_path / "out")
    assert result["duration_seconds"] == 4.0
    assert result["scene_durations"] == [4.0]


def test_subtitle_setting_matches_story_package_format():
    assert subtitles_enabled({"subtitle": False}) is False
    assert subtitles_enabled({"subtitle": True}) is True
    assert subtitles_enabled({}) is True


def test_silent_project_builds_valid_silence_and_empty_srt(tmp_path, monkeypatch):
    project_path = tmp_path / "silent.json"
    project_path.write_text(json.dumps({"adegan": [{"durasi": 1.5}]}), encoding="utf-8")
    monkeypatch.setattr("colab.audio_pipeline.shutil.which", lambda name: "ffmpeg" if name == "ffmpeg" else None)
    import subprocess
    def fake_ffmpeg(command, **kwargs):
        output_path = command[-1]
        with wave.open(output_path, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(22050)
            wav.writeframes(b"\x00\x00" * 33075)
        return subprocess.CompletedProcess(command, 0)
    monkeypatch.setattr("colab.audio_pipeline.subprocess.run", fake_ffmpeg)
    result = build_audio(project_path, tmp_path / "out")
    assert result["segments"] == 0 and result["silent"] is True
    assert result["duration_seconds"] == 1.5
    with wave.open(result["audio"], "rb") as audio:
        assert audio.getnframes() == 33075 and audio.getnchannels() == 1
    assert open(result["subtitles"], encoding="utf-8").read() == ""



def test_voiced_project_also_enforces_sixty_second_limit(tmp_path, monkeypatch):
    project_path = tmp_path / "too_long.json"
    project_path.write_text(json.dumps({
        "adegan": [{"durasi": 31}, {"durasi": 30}],
        "narasi": "Tidak boleh diproses."
    }), encoding="utf-8")
    monkeypatch.setattr("colab.audio_pipeline.shutil.which", lambda name: "/usr/bin/ffmpeg")
    import pytest
    with pytest.raises(ValueError, match="60 detik"):
        build_audio(project_path, tmp_path / "out")



def test_mux_duration_covers_longer_audio_or_video():
    from colab.render_nova import target_duration
    assert target_duration(10, 12.5) == 12.5
    assert target_duration(15, 12.5) == 15
    assert target_duration(10, 10) == 10



def test_dialogue_timeline_keeps_scene_and_balloon_identity():
    project = {"adegan": [
        {"narasi": "Pembuka.", "balon": [
            {"oleh": "hero", "teks": "Halo!"},
            {"oleh": "teman", "teks": "Hai!"}
        ]},
        {"narasi": "Penutup."}
    ]}
    rows = collect_utterances(project)
    assert [(r["scene_index"], r["kind"], r.get("balloon_index")) for r in rows] == [
        (0, "narration", None), (0, "balloon", 0),
        (0, "balloon", 1), (1, "narration", None)
    ]



def test_scene_duration_expands_when_speech_exceeds_scene(tmp_path, monkeypatch):
    import subprocess
    monkeypatch.setattr("colab.audio_pipeline.estimate_espeak_mouth_cues", lambda *a, **k: [])
    project_path = tmp_path / "dialogue.json"
    project_path.write_text(json.dumps({"adegan": [
        {"durasi": 1, "narasi": "Halo.", "balon": [
            {"oleh": "hero", "teks": "Percakapan panjang."}
        ]},
        {"durasi": 2, "narasi": "Adegan berikutnya."}
    ]}), encoding="utf-8")
    monkeypatch.setattr("colab.audio_pipeline.shutil.which",
                        lambda name: "ffmpeg" if name == "ffmpeg" else "espeak-ng")
    def fake_run(command, **kwargs):
        if "-w" in command:
            path = command[command.index("-w") + 1]
            with wave.open(path, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(22050)
                wav.writeframes(b"\x00\x00" * 22050 * 2)
        return subprocess.CompletedProcess(command, 0)
    monkeypatch.setattr("colab.audio_pipeline.subprocess.run", fake_run)
    monkeypatch.setattr("colab.audio_pipeline.wav_duration", lambda path: 2.0)
    result = build_audio(project_path, tmp_path / "out", gap=0)
    assert result["scene_durations"] == [4.0, 2.0]
    assert result["dialogue_timeline"][0]["start"] == 0.0
    assert result["dialogue_timeline"][1]["start"] >= 2.0
    assert result["dialogue_timeline"][0]["text"] == "Halo."
    assert result["dialogue_timeline"][1]["text"] == "Percakapan panjang."
    assert result["dialogue_timeline"][0]["mouth_cue_source"] == "text_fallback"
    assert result["dialogue_timeline"][0]["mouth_cues"]



def test_indonesian_dialogue_estimates_vowel_mouth_shapes():
    cues = estimate_mouth_cues("Halo dunia!")
    assert [cue["shape"] for cue in cues] == ["A", "O", "U", "I", "A"]
    assert [cue["at"] for cue in cues] == [1 / 15, 3 / 15, 6 / 15, 8 / 15, 9 / 15]



def test_indonesian_diphthongs_transition_between_mouth_shapes():
    def vowel_shapes(text):
        return [cue["shape"] for cue in estimate_mouth_cues(text)
                if cue["shape"] != "CLOSED"]
    assert vowel_shapes("pantai") == ["A", "A", "I"]
    assert vowel_shapes("pulau") == ["U", "A", "U"]
    assert vowel_shapes("amboi") == ["A", "O", "I"]

def test_cue_timing_tracks_character_positions_and_word_gaps():
    cues = estimate_mouth_cues("a   u")
    assert [cue["at"] for cue in cues if cue["shape"] != "CLOSED"] == [0.0, 4 / 5]


def test_punctuation_adds_pause_before_following_cues():
    comma = [cue["at"] for cue in estimate_mouth_cues("a,u")
             if cue["shape"] == "U"]
    period = [cue["at"] for cue in estimate_mouth_cues("a.u")
              if cue["shape"] == "U"]
    plain = [cue["at"] for cue in estimate_mouth_cues("a u")
             if cue["shape"] == "U"]
    assert plain == [2 / 3]
    assert comma == [4 / 5]
    assert period == [6 / 7]
    assert plain[0] < comma[0] < period[0]


def test_empty_or_consonant_only_dialogue_has_no_vowel_cues():
    assert estimate_mouth_cues("") == []
    assert all(cue["shape"] == "CLOSED" for cue in estimate_mouth_cues("hmmm"))


def test_bilabial_consonants_add_closed_mouth_cues():
    cues = estimate_mouth_cues("mama bapa papa")
    assert [cue["shape"] for cue in cues].count("CLOSED") >= 3
    assert all(0.0 <= cue["at"] <= 1.0 for cue in cues)
    for index in range(1, len(cues)):
        if cues[index]["at"] == cues[index - 1]["at"]:
            assert cues[index]["shape"] == "CLOSED"


def test_audio_timed_phoneme_cues_follow_measured_wav_duration(tmp_path, monkeypatch):
    import subprocess
    project_path = tmp_path / "phoneme_timing.json"
    project_path.write_text(json.dumps({"adegan": [
        {"durasi": 2, "narasi": "Mama pergi."}
    ]}), encoding="utf-8")
    monkeypatch.setattr("colab.audio_pipeline.shutil.which",
                        lambda name: "ffmpeg" if name == "ffmpeg" else "espeak-ng")

    def fake_run(command, **kwargs):
        if "-w" in command:
            path = command[command.index("-w") + 1]
            with wave.open(path, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(22050)
                wav.writeframes(b"\\x00\\x00" * 22050 * 2)
        return subprocess.CompletedProcess(command, 0)

    measured = []
    monkeypatch.setattr("colab.audio_pipeline.subprocess.run", fake_run)
    monkeypatch.setattr("colab.audio_pipeline.wav_duration",
                        lambda path: measured.append(path) or 2.0)

    def fake_phoneme_events(text, voice, rate, pitch, duration_seconds):
        assert duration_seconds == 2.0
        assert voice == "id" and rate == 155 and pitch == 48
        return [{"at": 0.125, "shape": "A"}, {"at": 0.875, "shape": "CLOSED"}]

    monkeypatch.setattr("colab.audio_pipeline.estimate_espeak_mouth_cues",
                        fake_phoneme_events)
    result = build_audio(project_path, tmp_path / "out", gap=0)
    item = result["dialogue_timeline"][0]
    assert measured
    assert item["end"] - item["start"] == 2.0
    assert item["mouth_cue_source"] == "espeak_phoneme_events"
    assert item["mouth_cues"] == [
        {"at": 0.125, "shape": "A"},
        {"at": 0.875, "shape": "CLOSED"},
    ]
    assert all(0.0 <= cue["at"] <= 1.0 for cue in item["mouth_cues"])
