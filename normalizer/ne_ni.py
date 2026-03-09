"""
ne_ni.py — Sequence-level negation-particle normalisation (Layer 8).

Goal: correct dialectal ``ни`` used as standard ``не`` before specific verb
forms, while preserving genuine ``ни`` polarity items.

Strategy:
1. Load high-confidence multiword mappings from ``lexicon/multiword.tsv``
   (e.g. ``ни знаю`` → ``не знаю``).
2. Apply a productive rule: when ``ни`` immediately precedes a token that
   looks like an inflected verb form (a heuristic verb list), replace
   ``ни`` → ``не`` (weight 1.0 — lower confidence than the lexicon).

Preserved polarity items (``ни`` must NOT be rewritten):
* ``ни разу``
* ``ни у кого``
* ``ни один`` / ``ни одного`` / ``ни одному`` ...
* ``ни за что``
* ``ни к чему``
* ``ни с кем``
* ``ни в коем``
* ``ни при чём``
* ``ни то ни сё``
"""

from __future__ import annotations

import re
from pathlib import Path

_MULTIWORD_PATH = Path(__file__).parent.parent / "lexicon" / "multiword.tsv"

# Polarity-item context: when these words follow ни, do NOT rewrite.
_POLARITY_ITEMS: frozenset[str] = frozenset(
    [
        "разу", "один", "одного", "одному", "одним", "одной",
        "одна", "одно", "у", "за", "к", "с", "в", "при",
        "чему", "кого", "кому", "кем", "чём", "что",
        "то",
    ]
)

# Verb-like endings heuristic (for productive rule)
_VERB_ENDINGS = re.compile(
    r"(?:ю|у|ешь|ишь|ет|ит|ем|им|ете|ите|ут|ют|ат|ят|"
    r"л|ла|ло|ли|"
    r"йди|йдёт|идёт|иду)$",
    re.UNICODE,
)


def _load_multiword(path: Path) -> dict[tuple[str, ...], tuple[str, float]]:
    """Load multiword mappings as (src_tokens) → (target_phrase, weight)."""
    table: dict[tuple[str, ...], tuple[str, float]] = {}
    if not path.exists():
        return table
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            src_tokens = tuple(parts[0].lower().split())
            tgt = parts[1]
            weight = float(parts[2]) if len(parts) >= 3 else 0.0
            table[src_tokens] = (tgt, weight)
    return table


_MULTIWORD_TABLE: dict[tuple[str, ...], tuple[str, float]] = _load_multiword(
    _MULTIWORD_PATH
)


def apply_sequence_rules(
    tokens: list[str],
) -> list[tuple[list[str], float]]:
    """Apply sequence-level negation rules to a list of word tokens.

    Returns a list with one element: ``(rewritten_tokens, total_weight_delta)``.
    The caller may compare with the identity candidate.
    """
    result = list(tokens)
    weight_delta = 0.0

    i = 0
    while i < len(result):
        if result[i].lower() != "ни":
            i += 1
            continue

        # Check polarity-item preservation
        next_word = result[i + 1].lower() if i + 1 < len(result) else ""
        if next_word in _POLARITY_ITEMS:
            i += 1
            continue

        # Try multiword lookup (bigram only for now)
        bigram = (result[i].lower(), next_word)
        if bigram in _MULTIWORD_TABLE:
            tgt_phrase, w = _MULTIWORD_TABLE[bigram]
            tgt_tokens = tgt_phrase.split()
            result[i : i + 2] = tgt_tokens
            weight_delta += w
            i += len(tgt_tokens)
            continue

        # Productive rule: ни + verb-like token → не + verb
        if next_word and _VERB_ENDINGS.search(next_word):
            result[i] = "не"
            weight_delta += 1.0
            i += 1
            continue

        i += 1

    return [(result, weight_delta)]
