"""
ch_cluster.py — чц+ / affricate-notation normalisation (Layer 4a).

The transcription convention uses the digraph ``чц`` (optionally followed
by a marker) to represent the affricate /tʃ/.  The safe rule is:

    чц → ч   (anywhere in a word)

Lexical overrides handle opaque cases where simple cluster deletion is
insufficient (e.g. ``чцитьверк`` → ``четверг``).
"""

from __future__ import annotations

import re
from pathlib import Path

_LEXICON_PATH = Path(__file__).parent.parent / "lexicon" / "dialect_to_standard.tsv"

# Pairs that require full-word lexical lookup before the general rule.
_LEXICAL_OVERRIDES: dict[str, tuple[str, float]] = {}


def _load_overrides(path: Path) -> None:
    """Populate *_LEXICAL_OVERRIDES* from the shared dialect lexicon."""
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
            # Only load entries that contain чц (this module's concern)
            if "чц" in src:
                _LEXICAL_OVERRIDES[src] = (tgt, weight)


_load_overrides(_LEXICON_PATH)

# Pattern for the чц digraph (possibly repeated ц: чцц… → ч)
_CLUSTER_RE = re.compile(r"чц+", re.UNICODE)


def normalize_token(token: str) -> list[tuple[str, float]]:
    """Return normalised candidates for *token*.

    Returns a list of ``(candidate, weight)`` pairs sorted by ascending
    weight.  Identity is always included as the highest-weight fallback.
    """
    lower = token.lower()
    candidates: list[tuple[str, float]] = []

    # 1. Exact lexical override (highest confidence)
    if lower in _LEXICAL_OVERRIDES:
        tgt, w = _LEXICAL_OVERRIDES[lower]
        candidates.append((_restore_case(token, tgt), w))

    # 2. General rule: replace чц (+ any extra ц) with ч
    if _CLUSTER_RE.search(lower):
        rewritten = _CLUSTER_RE.sub("ч", lower)
        # Check if the rewritten form is itself an override
        if rewritten in _LEXICAL_OVERRIDES:
            tgt2, w2 = _LEXICAL_OVERRIDES[rewritten]
            candidates.append((_restore_case(token, tgt2), w2))
        else:
            # Restore original casing pattern if the input was capitalised
            candidates.append((_restore_case(token, rewritten), 0.5))

    # 3. Identity fallback
    candidates.append((token, 5.0))

    # Deduplicate while keeping lowest weight per candidate form
    seen: dict[str, float] = {}
    for form, w in candidates:
        if form not in seen or w < seen[form]:
            seen[form] = w
    return sorted(seen.items(), key=lambda kv: kv[1])


def _restore_case(original: str, rewritten: str) -> str:
    """Apply the capitalisation of *original* to *rewritten*."""
    if original and original[0].isupper() and rewritten:
        return rewritten[0].upper() + rewritten[1:]
    return rewritten
