"""Lightweight Indonesian text-to-mouth cue estimation for NOVA.

This is a grapheme-position timing heuristic, not phoneme recognition or audio analysis.
"""
import re


def estimate_mouth_cues(text):
    """Return approximate vowel and bilabial-closure cues for Indonesian dialogue."""
    source = str(text or "").lower()
    if not source:
        return []

    # Use character offsets rather than evenly spacing every nucleus. This
    # preserves rough word/gap spacing while remaining explicitly heuristic.
    nuclei = list(re.finditer(r"ai|au|oi|[aiueo]", source))
    cues = []
    for match in nuclei:
        nucleus = match.group(0)
        at = match.start() / max(1, len(source))
        if nucleus in ("ai", "au", "oi"):
            first, second = {
                "ai": ("A", "I"),
                "au": ("A", "U"),
                "oi": ("O", "I"),
            }[nucleus]
            cues.append({"at": at, "shape": first})
            second_at = (match.start() + 0.5) / max(1, len(source))
            cues.append({"at": second_at, "shape": second})
            continue
        if nucleus == "a":
            shape = "A"
        elif nucleus == "o":
            shape = "O"
        elif nucleus == "u":
            shape = "U"
        else:
            shape = "I"
        cues.append({"at": at, "shape": shape})

    # M/B/P require both lips to meet. Character offsets place closure cues
    # near the consonant in the written dialogue, not at an acoustic timestamp.
    for match in re.finditer(r"[mbp]", source):
        cues.append({
            "at": match.start() / max(1, len(source)),
            "shape": "CLOSED",
        })

    # At equal positions closure takes precedence over a vowel shape.
    cues.sort(key=lambda cue: (cue["at"], cue["shape"] == "CLOSED"))
    return cues
