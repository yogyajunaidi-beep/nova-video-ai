from colab.phoneme_alignment import (
    estimate_espeak_mouth_cues, phoneme_events_to_mouth_cues
)


def test_ipa_phoneme_events_map_to_vowel_and_bilabial_shapes():
    cues = phoneme_events_to_mouth_cues([
        {"phoneme": "a", "audio_position": 100},
        {"phoneme": "m", "audio_position": 250},
        {"phoneme": "i", "audio_position": 400},
        {"phoneme": "u", "audio_position": 700},
    ], 1.0)
    assert cues == [
        {"at": 0.1, "shape": "A"},
        {"at": 0.25, "shape": "CLOSED"},
        {"at": 0.4, "shape": "I"},
        {"at": 0.7, "shape": "U"},
    ]


def test_phoneme_event_positions_are_clamped_to_audio_duration():
    cues = phoneme_events_to_mouth_cues([
        {"phoneme": "a", "audio_position": -20},
        {"phoneme": "p", "audio_position": 1200},
    ], 1.0)
    assert cues == [
        {"at": 0.0, "shape": "A"},
        {"at": 1.0, "shape": "CLOSED"},
    ]


def test_espeak_library_returns_audio_timed_indonesian_cues_when_available():
    import pytest
    from colab import phoneme_alignment
    if phoneme_alignment._load_library() is None:
        pytest.skip("eSpeak NG shared library is installed only in integration-smoke")
    cues = estimate_espeak_mouth_cues(
        "Mama pergi ke pantai.", voice="id", rate=155, pitch=48,
        duration_seconds=2.0
    )
    # This test is run in integration-smoke after espeak-ng is installed.
    assert cues, "eSpeak NG did not return phoneme events"
    assert any(cue["shape"] in {"A", "I", "O", "U"} for cue in cues)
    assert all(0.0 <= cue["at"] <= 1.0 for cue in cues)
