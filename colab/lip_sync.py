"""Lightweight Indonesian text-to-mouth cue estimation for NOVA.

This is a grapheme-position timing heuristic, not phoneme recognition or audio analysis.
"""
import re


def _timing_position(source, offset):
    """Map a character offset onto a pause-weighted, normalized text timeline."""
    pause_after = {",": 2.0, ";": 3.0, ":": 3.0,
                   ".": 4.0, "?": 4.0, "!": 4.0}
    whole = int(offset)
    fraction = float(offset) - whole
    elapsed = float(whole)
    for char in source[:whole]:
        elapsed += pause_after.get(char, 0.0)
    if fraction:
        elapsed += fraction * (1.0 + pause_after.get(source[whole], 0.0))
    total = float(len(source)) + sum(pause_after.get(char, 0.0) for char in source)
    return elapsed / max(1.0, total)


def estimate_mouth_cues(text):
    """Return approximate vowel and bilabial-closure cues for Indonesian dialogue."""
    source = str(text or "").lower()
    if not source:
        return []

    # Character offsets preserve word spacing. Punctuation adds heuristic
    # pause weight so later cues follow longer written pauses.
    nuclei = list(re.finditer(r"ai|au|oi|[aiueo]", source))
    cues = []
    for match in nuclei:
        nucleus = match.group(0)
        at = _timing_position(source, match.start())
        if nucleus in ("ai", "au", "oi"):
            first, second = {
                "ai": ("A", "I"),
                "au": ("A", "U"),
                "oi": ("O", "I"),
            }[nucleus]
            cues.append({"at": at, "shape": first})
            second_at = _timing_position(source, match.start() + 0.5)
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
            "at": _timing_position(source, match.start()),
            "shape": "CLOSED",
        })

    # At equal positions closure takes precedence over a vowel shape.
    cues.sort(key=lambda cue: (cue["at"], cue["shape"] == "CLOSED"))
    return cues
