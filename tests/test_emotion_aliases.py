import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "colab"))

from emotion_aliases import normalize_emotion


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
