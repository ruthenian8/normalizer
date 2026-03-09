"""
endings.py — Productive ending and agreement repairs (Layer 7).

Conservative module: prefer lexicon entries from lexical_general when
available.  Only generate productive candidates for forms not already
covered.

Current rules:
* ``-оф`` → ``-ов``  (genitive plural of nouns, weight 0.5)
  Constraint: apply only when the stem is ≥ 3 characters and ends in a
  consonant (not a vowel+ф pattern which would suggest a genuine ф word).
"""

from __future__ import annotations

import re

# Cyrillic vowels
_VOWELS = frozenset("аеёиоуыьъэюяАЕЁИОУЫЬЪЭЮЯ")
_CONSONANTS = frozenset("бвгджзйклмнпрстфхцчшщБВГДЖЗЙКЛМНПРСТФХЦЧШЩ")

_MIN_STEM = 3


def normalize_token(token: str) -> list[tuple[str, float]]:
    """Return candidates for productive ending repairs."""
    lower = token.lower()
    candidates: list[tuple[str, float]] = []

    # Rule: word-final -оф → -ов (genitive plural)
    if lower.endswith("оф") and len(lower) > _MIN_STEM + 2:
        stem = lower[:-2]
        # Only apply if the character before 'о' is a consonant
        if stem and stem[-1] in _CONSONANTS:
            rewritten = stem + "ов"
            if lower[0].isupper():
                rewritten = rewritten[0].upper() + rewritten[1:]
            candidates.append((rewritten, 0.5))

    # Identity fallback
    candidates.append((token, 5.0))

    seen: dict[str, float] = {}
    for form, w in candidates:
        if form not in seen or w < seen[form]:
            seen[form] = w
    return sorted(seen.items(), key=lambda kv: kv[1])
