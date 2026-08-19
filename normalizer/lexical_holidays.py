"""
lexical_holidays.py — Church and holiday domain lexicon (Layer 5b).

Loads ``lexicon/domain_church.tsv`` for high-confidence domain-specific
normalisation (e.g. ``стращная`` → ``страшная``).

Constraints:
* Theological re-titling (e.g. renaming feast days) is out of scope.
* ``паскальная`` is kept as a weighted ambiguous case.
"""

from __future__ import annotations

from pathlib import Path

_LEXICON_PATH = Path(__file__).parent.parent / "lexicon" / "domain_church.tsv"


def _load(path: Path) -> dict[str, list[tuple[str, float]]]:
    table: dict[str, list[tuple[str, float]]] = {}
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
            src = parts[0].lower()
            tgt = parts[1]
            weight = float(parts[2]) if len(parts) >= 3 else 0.0
            table.setdefault(src, []).append((tgt, weight))
    return table


class LexicalHolidays:
    """Domain lexicon for church/holiday vocabulary."""

    def __init__(self, lexicon_dir: Path | None = None) -> None:
        base = lexicon_dir or _LEXICON_PATH.parent
        self._table = _load(base / "domain_church.tsv")

    def normalize_token(self, token: str) -> list[tuple[str, float]]:
        lower = token.lower()
        cands: list[tuple[str, float]] = [
            (_restore_case(token, tgt), w) for tgt, w in self._table.get(lower, [])
        ]
        cands.append((token, 5.0))
        seen: dict[str, float] = {}
        for form, w in cands:
            if form not in seen or w < seen[form]:
                seen[form] = w
        return sorted(seen.items(), key=lambda kv: kv[1])


def _restore_case(original: str, rewritten: str) -> str:
    """Apply the capitalisation of *original* to *rewritten*."""
    if original and original[0].isupper() and rewritten:
        return rewritten[0].upper() + rewritten[1:]
    return rewritten
