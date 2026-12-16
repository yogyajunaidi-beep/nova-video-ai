"""Normalize Indonesian emotion labels used by NOVA's stickman rig."""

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


def normalize_emotion(expression):
    """Return a canonical emotion label from Indonesian aliases."""
    raw = str(expression or "netral").strip().lower().replace(" ", "_")
    return EMOTION_ALIASES.get(raw, raw)
