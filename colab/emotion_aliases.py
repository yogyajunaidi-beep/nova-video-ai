"""Normalize Indonesian emotion labels and expose tested facial profiles."""

EMOTION_ALIASES = {
    "bahagia": "senang",
    "ceria": "gembira",
    "riang": "gembira",
    "kecewa": "sedih",
    "murung": "sedih",
    "patah_hati": "sedih",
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

# Head rotation, left/right brow offsets, mouth scale and mouth Y rotation.
# Facial profiles are deliberately independent of body/limb pose animation.
EMOTION_FACIAL_PROFILES = {
    "senang": ((0.12, -0.10, -0.08), (0.035, 0.035), (0.11, 0.025, 0.065), 0.0),
    "gembira": ((0.12, -0.10, -0.08), (0.035, 0.035), (0.11, 0.025, 0.065), 0.0),
    "sedih": ((-0.22, 0.12, 0.04), (-0.035, -0.035), (0.09, 0.025, 0.018), 3.141592653589793),
    "marah": ((0.04, 0.0, 0.18), (-0.025, -0.025), (0.12, 0.025, 0.022), 0.0),
    "takut": ((-0.16, -0.08, -0.12), (0.055, 0.055), (0.055, 0.025, 0.075), 0.0),
    "terkejut": ((0.18, 0.0, 0.0), (0.075, 0.075), (0.055, 0.025, 0.075), 0.0),
    "bingung": ((0.0, 0.0, 0.22), (0.055, -0.025), (0.105, 0.025, 0.035), 0.0),
    "netral": ((0.0, 0.0, 0.0), (0.0, 0.0), (0.105, 0.025, 0.035), 0.0),
}


def normalize_emotion(expression):
    """Return a canonical emotion label from Indonesian aliases."""
    raw = str(expression or "netral").strip().lower().replace(" ", "_")
    return EMOTION_ALIASES.get(raw, raw)


def emotion_facial_profile(expression):
    """Return immutable facial parameters for a normalized emotion."""
    emotion = normalize_emotion(expression)
    return EMOTION_FACIAL_PROFILES.get(emotion, EMOTION_FACIAL_PROFILES["netral"])
