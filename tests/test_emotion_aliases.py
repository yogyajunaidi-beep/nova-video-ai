import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "colab"))

from emotion_aliases import normalize_emotion, emotion_facial_profile


def test_indonesian_emotion_aliases():
    cases = {
        "bahagia": "senang",
        "ceria": "gembira",
        "riang": "gembira",
        "kecewa": "sedih",
        "murung": "sedih",
        "patah hati": "sedih",
        "kesal": "marah",
        "geram": "marah",
        "jengkel": "marah",
        "cemas": "takut",
        "panik": "takut",
        "khawatir": "takut",
        "gugup": "takut",
        "heran": "terkejut",
        "kaget": "terkejut",
        "tercengang": "terkejut",
        "ragu": "bingung",
        "bingung": "bingung",
        "netral": "netral",
    }
    for source, expected in cases.items():
        assert normalize_emotion(source) == expected


def test_emotion_normalization_handles_case_whitespace_and_defaults():
    assert normalize_emotion("  BAHAGIA  ") == "senang"
    assert normalize_emotion("patah hati") == "sedih"
    assert normalize_emotion(None) == "netral"
    assert normalize_emotion("") == "netral"
    assert normalize_emotion("curious") == "curious"



def test_facial_profiles_are_defined_and_distinct_for_core_emotions():
    emotions = ("senang", "sedih", "marah", "takut", "terkejut", "bingung", "netral")
    profiles = {emotion: emotion_facial_profile(emotion) for emotion in emotions}
    assert all(len(profile) == 4 for profile in profiles.values())
    assert len({repr(profile) for profile in profiles.values()}) == len(emotions)


def test_emotion_aliases_share_their_canonical_facial_profile():
    assert emotion_facial_profile("bahagia") == emotion_facial_profile("senang")
    assert emotion_facial_profile("panik") == emotion_facial_profile("takut")
    assert emotion_facial_profile("kecewa") == emotion_facial_profile("sedih")
    assert emotion_facial_profile("unknown-expression") == emotion_facial_profile("netral")
