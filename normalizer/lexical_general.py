"""
lexical_general.py — Core dialect-to-standard lexicon (Layer 5a).

Loads ``lexicon/dialect_to_standard.tsv`` and ``lexicon/ambiguous.tsv``
and provides per-token candidate lookup.
"""

from __future__ import annotations

from pathlib import Path

_BASE = Path(__file__).parent.parent / "lexicon"


def _load_tsv(path: Path) -> dict[str, list[tuple[str, float]]]:
    """Load a TSV lexicon file into a dict mapping source → list of (target, weight)."""
    mapping: dict[str, list[tuple[str, float]]] = {}
    if not path.exists():
        return mapping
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
            mapping.setdefault(src, []).append((tgt, weight))
    return mapping


class LexicalGeneral:
    """Lookup table for high-frequency dialect→standard mappings."""

    def __init__(self, lexicon_dir: Path | None = None) -> None:
        base = lexicon_dir or _BASE
        d2s = _load_tsv(base / "dialect_to_standard.tsv")
        amb = _load_tsv(base / "ambiguous.tsv")
        # Merge: ambiguous entries supplement dialect_to_standard
        self._table: dict[str, list[tuple[str, float]]] = d2s
        for src, entries in amb.items():
            if src not in self._table:
                self._table[src] = entries
            else:
                # Merge avoiding duplicates
                existing = {t for t, _ in self._table[src]}
                for tgt, w in entries:
                    if tgt not in existing:
                        self._table[src].append((tgt, w))

    def candidates(self, token: str) -> list[tuple[str, float]]:
        """Return (target, weight) candidates for *token* or empty list."""
        entries = self._table.get(token.lower(), [])
        return [(_restore_case(token, tgt), w) for tgt, w in entries]

    def normalize_token(self, token: str) -> list[tuple[str, float]]:
        """Return all candidates including identity fallback."""
        cands = self.candidates(token)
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
