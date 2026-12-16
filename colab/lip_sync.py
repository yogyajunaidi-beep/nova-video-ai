"""Lightweight Indonesian text-to-mouth cue estimation for NOVA.

This is a grapheme-based timing heuristic, not phoneme recognition or audio analysis.
"""
import re


def estimate_mouth_cues(text):
    """Return evenly distributed vowel-shape cues for Indonesian dialogue text."""
    nuclei = re.findall(r"[aiueo]+", str(text or "").lower())
    cues = []
    for index, nucleus in enumerate(nuclei):
        if "a" in nucleus:
            shape = "A"
        elif "o" in nucleus:
            shape = "O"
        elif "u" in nucleus:
            shape = "U"
        else:
            shape = "I"
        cues.append({"at": (index + 0.5) / len(nuclei), "shape": shape})
    return cues
