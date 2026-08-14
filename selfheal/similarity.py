"""Small, dependency-free string/set similarity helpers used by the healing engine.

No ML, no external API - this is deliberately a heuristic ("scripted AI") scorer,
not an LLM. difflib.SequenceMatcher gives a cheap, good-enough text similarity
ratio without pulling in a fuzzy-matching dependency.
"""
from __future__ import annotations

import difflib


def text_similarity(a: str | None, b: str | None) -> float:
    """Ratio in [0, 1] of how similar two strings are, case/whitespace-insensitive."""
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a.strip().lower(), b.strip().lower()).ratio()


def class_overlap(a_classes: list[str], b_classes: list[str]) -> float:
    """Jaccard similarity between two sets of CSS class tokens."""
    a, b = set(a_classes), set(b_classes)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)
