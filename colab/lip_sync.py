"""Lightweight Indonesian text-to-mouth cue estimation for NOVA.

This is a grapheme-based timing heuristic, not phoneme recognition or audio analysis.
"""
import re


def estimate_mouth_cues(text):
    """Return approximate vowel and bilabial-closure cues for Indonesian dialogue."""
    source = str(text or "").lower()
    nuclei = list(re.finditer(r"ai|au|oi|[aiueo]", source))
    cues = []
    for index, match in enumerate(nuclei):
        nucleus = match.group(0)
        if nucleus in ("ai", "au", "oi"):
            first, second = {
                "ai": ("A", "I"),
                "au": ("A", "U"),
                "oi": ("O", "I"),
            }[nucleus]
            cues.append({"at": index / len(nuclei), "shape": first})
            cues.append({"at": (index + 0.5) / len(nuclei), "shape": second})
            continue
        if nucleus == "a":
            shape = "A"
        elif nucleus == "o":
            shape = "O"
        elif nucleus == "u":
            shape = "U"
        else:
            shape = "I"
        cues.append({"at": index / len(nuclei), "shape": shape})

    # M/B/P require both lips to meet. This positional cue is deliberately
    # approximate because text timing is not acoustic phoneme alignment.
    for match in re.finditer(r"[mbp]", source):
        preceding = sum(1 for nucleus in nuclei if nucleus.start() < match.start())
        cues.append({
            "at": preceding / len(nuclei) if nuclei else 0.0,
            "shape": "CLOSED",
        })

    # Keep deterministic ordering; at equal positions closure takes precedence.
    cues.sort(key=lambda cue: (cue["at"], cue["shape"] == "CLOSED"))
    return cues
