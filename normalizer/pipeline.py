"""
pipeline.py — Main Normalizer class.

Processing order (mirrors the architecture specification):
1. editorial.clean_text          — Unicode / markup cleanup
2. tokenizer.tokenize            — deterministic tokenisation
3. protection.ProtectionLayer    — identify protected tokens
4. per-token normalisation cascade:
   a. ch_cluster.normalize_token  — чц+ clusters
   b. v_f.normalize_token          — в/ф
   c. lexical_general              — core dialect lexicon
   d. lexical_holidays             — domain lexicon
   e. reflexive.normalize_token   — reflexive morphology
   f. endings.normalize_token     — productive endings
5. ranking.select_best            — choose best candidate per token
6. ne_ni.apply_sequence_rules     — sequence-level negation
7. tokenizer.detokenize           — reassemble text

Modes:
    strict      — one best normalised string (default)
    conservative — only high-confidence rewrites (weight < 1.0)
    audit       — normalised text + per-token trace
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from normalizer import editorial, ch_cluster, v_f, reflexive, endings
from normalizer import ne_ni, ranking as rank_mod
from normalizer.lexical_general import LexicalGeneral
from normalizer.lexical_holidays import LexicalHolidays
from normalizer.protection import ProtectionLayer
from normalizer.tokenizer import Token, TokenType, detokenize, tokenize

_DEFAULT_LEXICON_DIR = Path(__file__).parent.parent / "lexicon"


@dataclass
class TokenTrace:
    """Audit record for a single token."""

    original: str
    cleaned: str
    candidates: list[tuple[str, float]]
    chosen: str
    is_identity: bool
    module: str = ""


@dataclass
class NormalisationResult:
    """Result returned when mode='audit'."""

    text: str
    traces: list[TokenTrace] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "traces": [
                {
                    "original": t.original,
                    "cleaned": t.cleaned,
                    "candidates": t.candidates,
                    "chosen": t.chosen,
                    "is_identity": t.is_identity,
                    "module": t.module,
                }
                for t in self.traces
            ],
        }


class Normalizer:
    """Finite-state normaliser for Russian dialectal speech transcripts."""

    def __init__(
        self,
        lexicon_dir: Path | None = None,
        *,
        normalize_inside_brackets: bool = True,
        preserve_brackets: bool = True,
    ) -> None:
        lex_dir = lexicon_dir or _DEFAULT_LEXICON_DIR
        self._protection = ProtectionLayer(lex_dir)
        self._lex_general = LexicalGeneral(lex_dir)
        self._lex_holidays = LexicalHolidays(lex_dir)
        self._normalize_inside_brackets = normalize_inside_brackets
        self._preserve_brackets = preserve_brackets

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def normalize_line(
        self,
        text: str,
        *,
        mode: str = "strict",
        options: dict[str, Any] | None = None,
    ) -> str | NormalisationResult:
        """Normalise a single transcript line.

        Parameters
        ----------
        text:
            Input UTF-8 text.
        mode:
            ``'strict'`` (default), ``'conservative'``, or ``'audit'``.
        options:
            Reserved for future use.

        Returns
        -------
        str
            Normalised text (modes *strict* and *conservative*).
        NormalisationResult
            When mode is ``'audit'``.
        """
        conservative = mode == "conservative"
        audit = mode == "audit"

        # Layer 1: editorial cleanup
        cleaned = editorial.clean_text(text)

        # Layer 2: tokenise
        tokens = tokenize(cleaned)

        # Layers 3–6: per-token normalisation
        result_tokens: list[Token] = []
        traces: list[TokenTrace] = []

        for tok in tokens:
            # Non-word tokens pass through unchanged
            if tok.type != TokenType.WORD:
                result_tokens.append(tok)
                continue

            # Layer 3: protection check
            if self._protection.is_protected(tok):
                result_tokens.append(tok)
                if audit:
                    traces.append(
                        TokenTrace(
                            original=tok.text,
                            cleaned=tok.text,
                            candidates=[(tok.text, 0.0)],
                            chosen=tok.text,
                            is_identity=True,
                            module="protection",
                        )
                    )
                continue

            # Layers 4–6: collect candidates from all modules
            cands, module_name = self._normalize_word(tok.text, conservative)

            chosen = rank_mod.select_best(cands)
            new_tok = Token(text=chosen, type=tok.type, start=tok.start)
            result_tokens.append(new_tok)

            if audit:
                traces.append(
                    TokenTrace(
                        original=tok.text,
                        cleaned=tok.text,
                        candidates=cands,
                        chosen=chosen,
                        is_identity=(chosen.lower() == tok.text.lower()),
                        module=module_name,
                    )
                )

        # Layer 7: sequence-level rules (ne_ni) on word tokens only
        word_tokens = [t for t in result_tokens if t.type == TokenType.WORD]
        word_texts = [t.text for t in word_tokens]
        rewritten_seqs = ne_ni.apply_sequence_rules(word_texts)
        best_seq, _w = rewritten_seqs[0]

        # Splice rewritten words back into result_tokens
        word_idx = 0
        for i, tok in enumerate(result_tokens):
            if tok.type == TokenType.WORD:
                if word_idx < len(best_seq):
                    result_tokens[i] = Token(
                        text=best_seq[word_idx],
                        type=tok.type,
                        start=tok.start,
                    )
                word_idx += 1

        # Layer 8: detokenise
        normalised = detokenize(result_tokens)

        if audit:
            return NormalisationResult(text=normalised, traces=traces)
        return normalised

    def normalize_jsonl(
        self,
        input_path: str | Path,
        output_path: str | Path,
        *,
        mode: str = "strict",
    ) -> None:
        """Normalise a JSONL file line-by-line.

        Each JSON record must have a ``"text"`` field.  The normalised
        record is written to *output_path* with an added ``"normalized"``
        field (and ``"audit"`` in audit mode).
        """
        with (
            open(input_path, encoding="utf-8") as fin,
            open(output_path, "w", encoding="utf-8") as fout,
        ):
            for line in fin:
                line = line.strip()
                if not line:
                    continue
                record = json.loads(line)
                raw = record.get("text", "")
                result = self.normalize_line(raw, mode=mode)
                if isinstance(result, NormalisationResult):
                    record["normalized"] = result.text
                    record["audit"] = result.to_dict()
                else:
                    record["normalized"] = result
                fout.write(json.dumps(record, ensure_ascii=False) + "\n")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _normalize_word(
        self, word: str, conservative: bool
    ) -> tuple[list[tuple[str, float]], str]:
        """Run all token-level modules and return merged candidates."""
        _CONFIDENCE_THRESHOLD = 1.0  # conservative mode cutoff

        all_cands: list[tuple[str, float]] = []
        last_module = "identity"

        # Module order follows the architecture specification.
        modules = [
            ("ch_cluster",      ch_cluster.normalize_token),
            ("v_f",             v_f.normalize_token),
            ("lexical_general", self._lex_general.normalize_token),
            ("lexical_holidays", self._lex_holidays.normalize_token),
            ("reflexive",       reflexive.normalize_token),
            ("endings",         endings.normalize_token),
        ]

        for mod_name, fn in modules:
            cands = fn(word)
            # Filter by confidence in conservative mode
            if conservative:
                cands = [(f, w) for f, w in cands if w < _CONFIDENCE_THRESHOLD or f == word]
            all_cands.extend(cands)

        # Merge and add identity fallback
        all_cands.append((word, 5.0))
        merged = rank_mod.merge_candidates(all_cands)

        # Determine which module contributed the winning form
        best = rank_mod.select_best(merged)
        for mod_name, fn in modules:
            cands = fn(word)
            for f, _w in cands:
                if f == best and f != word:
                    last_module = mod_name
                    break

        return merged, last_module

    # ------------------------------------------------------------------
    # Alternative constructor
    # ------------------------------------------------------------------

    @classmethod
    def from_precompiled(cls, models_dir: str | Path) -> "Normalizer":
        """Construct a Normalizer using pre-compiled resources.

        Looks for a ``lexicon/`` directory next to *models_dir*.  Falls back
        to the package's built-in lexicon when none is found.  Reserved for
        future pynini FST binary loading.
        """
        lexicon_dir = Path(models_dir).parent / "lexicon"
        if not lexicon_dir.is_dir():
            lexicon_dir = None  # use package default
        return cls(lexicon_dir=lexicon_dir)


# ---------------------------------------------------------------------------
# Module-level convenience
# ---------------------------------------------------------------------------


def normalize(text: str, *, mode: str = "strict") -> str:
    """Convenience one-liner: normalise *text* and return a string."""
    n = Normalizer()
    result = n.normalize_line(text, mode=mode)
    if isinstance(result, NormalisationResult):
        return result.text
    return result  # type: ignore[return-value]
