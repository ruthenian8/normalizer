"""
protection.py — Token protection layer (Layer 3).

Tokens that match protected classes are returned as-is (identity output
with weight 0.0) without any further rewriting.

Protected classes:
* Tokens from lexicon/protected_words.tsv
* Tokens from lexicon/names.tsv and lexicon/toponyms.tsv
* Tokens of type LABEL, BRACKET, PUNCT, QUOTE, DASH, ELLIPSIS, SPACE
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from normalizer.tokenizer import Token, TokenType

# Canonical data directory (sibling of this file's parent directory)
_LEXICON_DIR = Path(__file__).parent.parent / "lexicon"

# Token types that are always protected (no linguistic rewriting).
_PROTECTED_TYPES: frozenset[str] = frozenset(
    ["LABEL", "BRACKET", "PUNCT", "QUOTE", "DASH", "ELLIPSIS", "SPACE", "OTHER"]
)


def _load_word_list(path: Path) -> frozenset[str]:
    if not path.exists():
        return frozenset()
    words: set[str] = set()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # Take first field if tab-separated
            words.add(line.split("\t")[0].lower())
    return frozenset(words)


class ProtectionLayer:
    """Identifies tokens that must not be rewritten beyond editorial cleanup."""

    def __init__(self, lexicon_dir: Path | None = None) -> None:
        base = lexicon_dir or _LEXICON_DIR
        self._words = (
            _load_word_list(base / "protected_words.tsv")
            | _load_word_list(base / "names.tsv")
            | _load_word_list(base / "toponyms.tsv")
        )

    def is_protected(self, token: "Token") -> bool:
        """Return True when *token* must not be rewritten."""
        from normalizer.tokenizer import TokenType

        if token.type.value in _PROTECTED_TYPES:
            return True
        return token.text.lower() in self._words

    def protect_all_words(self, enabled: bool) -> None:
        """Toggle conservative-mode blanket protection of unknown words."""
        self._protect_all = enabled

    # Convenience: accept a plain string (used in tests and sequence rules).
    def is_protected_word(self, word: str) -> bool:
        return word.lower() in self._words
