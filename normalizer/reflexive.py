"""
reflexive.py — Reflexive and colloquial morphology repair (Layer 6).

Licensed rewrites:
* ``-етца``  → ``-ется``   (получаетца → получается)
* ``-итца``  → ``-ится``   (крутитца → крутится)
* ``-ытца``  → ``-ыться``  (weight 0.5 — less certain)
* ``-имси``  → ``-имся``   (готовимси → готовимся)
* ``-ямси``  → ``-ямся``   (смеямси → смеямся)
* ``-ца``    → ``-тся``    (weight 1.0 — only with prior evidence)
* ``-тца``   → ``-ться``   (weight 1.0 — licensed but broad)

Constraints:
* Blanket ``тца → ться`` is NOT applied; all rewrites require the word
  to end in the specified suffix and have a minimal base length.
* The module returns multiple weighted candidates when the rewrite is
  uncertain.

Special case from corpus:
* ``моляца`` → ``молятся``   (lexical)
* ``мечетца`` → ``мечется``  (handled by lexical_general via ch_cluster)
"""

from __future__ import annotations

import re

# Minimum base length before a suffix can be stripped (avoids over-short forms)
_MIN_BASE = 3

# Ordered list of (suffix_in, suffix_out, weight)
# Lower weight = higher confidence
_RULES: list[tuple[str, str, float]] = [
    ("етца",  "ется",  0.0),
    ("итца",  "ится",  0.0),
    ("ютца",  "ются",  0.0),
    ("ятца",  "ятся",  0.0),
    ("имси",  "имся",  0.0),
    ("ямси",  "ямся",  0.0),
    ("ымси",  "ымся",  0.5),
    ("ытца",  "ыться", 0.5),
    ("ться",  "ться",  0.0),   # already standard — identity at low cost
    # Broader patterns at higher weight (require corpus evidence)
    ("тца",   "ться",  1.0),
    ("ца",    "тся",   1.5),
]

# Lexical overrides for opaque reflexive forms
_LEXICAL: dict[str, tuple[str, float]] = {
    "моляца":    ("молятся", 0.0),
    "молятца":   ("молятся", 0.0),
    "смеяца":    ("смеяться", 0.0),
    "бояца":     ("бояться", 0.0),
    "стараяца":  ("стараться", 0.5),
}


def normalize_token(token: str) -> list[tuple[str, float]]:
    """Return normalised candidates for *token* sorted by ascending weight."""
    lower = token.lower()
    candidates: list[tuple[str, float]] = []

    # 1. Lexical overrides
    if lower in _LEXICAL:
        tgt, w = _LEXICAL[lower]
        candidates.append((tgt, w))

    # 2. Suffix rules
    for suffix_in, suffix_out, weight in _RULES:
        if lower.endswith(suffix_in):
            base = lower[: -len(suffix_in)]
            if len(base) >= _MIN_BASE:
                rewritten = base + suffix_out
                candidates.append((_restore_case(token, rewritten), weight))

    # 3. Identity fallback
    candidates.append((token, 5.0))

    seen: dict[str, float] = {}
    for form, w in candidates:
        if form not in seen or w < seen[form]:
            seen[form] = w
    return sorted(seen.items(), key=lambda kv: kv[1])


def _restore_case(original: str, rewritten: str) -> str:
    if original and original[0].isupper() and rewritten:
        return rewritten[0].upper() + rewritten[1:]
    return rewritten
