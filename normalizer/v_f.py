"""
v_f.py — в / ф dialect-spelling normalisation (Layer 4b).

Safe rewrites applied in order:
1. Word-initial ``фс`` → ``вс``   (фсё → всё, фсе → все, etc.)
2. Word-initial ``фт`` → ``вт``   (фторник → вторник)
3. Word-initial ``фст`` → ``вст``  (фставали → вставали)
4. Word-final ``кофь`` → ``ковь``  (церкофь → церковь)
5. Standalone token ``ф`` → ``в``  (preposition)
6. Lexical overrides from dialect_to_standard.tsv
7. Licensed suffix: word-final ``-оф`` → ``-ов`` (genitive plural)

Constraints:
* ``ф → в`` is NEVER applied globally.
* Genuine ``ф`` words (``фартук``, ``факт``, ``философ``, …) are
  unaffected because they do not match any of the above patterns.
"""

from __future__ import annotations

import re
from pathlib import Path

_LEXICON_PATH = Path(__file__).parent.parent / "lexicon" / "dialect_to_standard.tsv"

# Words that start with genuine ф that must not be rewritten.
_GENUINE_F_WORDS: frozenset[str] = frozenset(
    [
        "фартук", "факт", "факты", "фактов", "фактически",
        "философ", "философия", "философии", "философов",
        "фото", "фотография", "фотографии",
        "форма", "формы", "форме", "форму", "форм",
        "физика", "физики", "физику",
        "флаг", "флага", "флагу", "флаги", "флагов",
        "фрукт", "фрукты", "фруктов",
        "февраль", "февраля", "феврале",
        "фонарь", "фонаря", "фонарей",
        "футбол", "футбола",
        "фамилия", "фамилии",
        "финн", "финны",
        "фиолетовый",
    ]
)

# Lexical overrides loaded from file (в/ф-related entries)
_LEXICAL_OVERRIDES: dict[str, tuple[str, float]] = {}


def _load_overrides(path: Path) -> None:
    if not path.exists():
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            src, tgt = parts[0].lower(), parts[1]
            weight = float(parts[2]) if len(parts) >= 3 else 0.0
            # Load entries relevant to this module (start/end with ф or in list)
            if src.startswith("ф") or src.endswith("фь") or src == "протиф":
                _LEXICAL_OVERRIDES[src] = (tgt, weight)


_load_overrides(_LEXICON_PATH)


def normalize_token(token: str) -> list[tuple[str, float]]:
    """Return normalised candidates for *token* sorted by ascending weight."""
    lower = token.lower()
    candidates: list[tuple[str, float]] = []

    # Block: genuine ф words — identity only
    if lower in _GENUINE_F_WORDS:
        return [(token, 0.0)]

    # 1. Exact lexical override
    if lower in _LEXICAL_OVERRIDES:
        tgt, w = _LEXICAL_OVERRIDES[lower]
        candidates.append((_restore_case(token, tgt), w))

    # 2. Standalone preposition ф → в
    if lower == "ф":
        candidates.append((_restore_case(token, "в"), 0.0))

    # 3. Word-initial фс → вс
    if lower.startswith("фс") and lower not in _GENUINE_F_WORDS:
        rewritten = "вс" + lower[2:]
        candidates.append((_restore_case(token, rewritten), 0.0))

    # 4. Word-initial фто → вто
    if lower.startswith("фто") and lower not in _GENUINE_F_WORDS:
        rewritten = "вто" + lower[3:]
        candidates.append((_restore_case(token, rewritten), 0.0))

    # 5. Word-initial фст → вст
    if lower.startswith("фст") and lower not in _GENUINE_F_WORDS:
        rewritten = "вст" + lower[3:]
        candidates.append((_restore_case(token, rewritten), 0.0))

    # 6. Word-final кофь → ковь  (e.g. церкофь → церковь)
    if lower.endswith("кофь"):
        rewritten = lower[:-4] + "ковь"
        candidates.append((_restore_case(token, rewritten), 0.0))

    # 7. Word-final протиф → против  (handled by lexical, but safety net)
    if lower == "протиф":
        candidates.append((_restore_case(token, "против"), 0.0))

    # 8. Licensed suffix -оф → -ов (weight 0.5 — productive but uncertain)
    # Only apply when the word ends in consonant+оф (genitive plural pattern)
    if (
        len(lower) > 3
        and lower.endswith("оф")
        and not lower.endswith("ооф")
        and lower not in _GENUINE_F_WORDS
    ):
        rewritten = lower[:-2] + "ов"
        candidates.append((_restore_case(token, rewritten), 0.5))

    # 9. Identity fallback
    candidates.append((token, 5.0))

    # Deduplicate keeping lowest weight
    seen: dict[str, float] = {}
    for form, w in candidates:
        if form not in seen or w < seen[form]:
            seen[form] = w
    return sorted(seen.items(), key=lambda kv: kv[1])


def _restore_case(original: str, rewritten: str) -> str:
    """Apply capitalisation of *original* to *rewritten*."""
    if original and original[0].isupper() and rewritten:
        return rewritten[0].upper() + rewritten[1:]
    return rewritten
