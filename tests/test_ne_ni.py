"""
Tests for normalizer.ne_ni — sequence-level negation-particle normalisation.

Spec cases from the problem statement (§8.5):
    ни знаю   → не знаю
    ни помню  → не помню
    ни хожу   → не хожу
    ни иду    → не иду
    ни бывала → не бывала
    ни сразу  → не сразу

Preserved polarity items (must NOT be rewritten):
    ни разу
    ни у кого
    ни один
    ни за что
    ни к чему
"""

import pytest

from normalizer.ne_ni import apply_sequence_rules


def seq(tokens: list[str]) -> list[str]:
    """Apply sequence rules and return the best token list."""
    results = apply_sequence_rules(tokens)
    return results[0][0]


class TestMultiwordMappings:
    def test_ni_znayu(self):
        assert seq(["я", "ни", "знаю"]) == ["я", "не", "знаю"]

    def test_ni_pomnyu(self):
        assert seq(["я", "ни", "помню"]) == ["я", "не", "помню"]

    def test_ni_khozhu(self):
        assert seq(["ни", "хожу"]) == ["не", "хожу"]

    def test_ni_idu(self):
        assert seq(["ни", "иду"]) == ["не", "иду"]

    def test_ni_byvala(self):
        assert seq(["ни", "бывала"]) == ["не", "бывала"]

    def test_ni_srazu(self):
        assert seq(["ни", "сразу"]) == ["не", "сразу"]


class TestPolarityPreservation:
    def test_ni_razu_preserved(self):
        assert seq(["ни", "разу"]) == ["ни", "разу"]

    def test_ni_u_kogo_preserved(self):
        # ни у — 'у' is a polarity-item context word
        assert seq(["ни", "у", "кого"]) == ["ни", "у", "кого"]

    def test_ni_odin_preserved(self):
        assert seq(["ни", "один"]) == ["ни", "один"]

    def test_ni_za_chto_preserved(self):
        assert seq(["ни", "за", "что"]) == ["ни", "за", "что"]

    def test_ni_k_chemu_preserved(self):
        assert seq(["ни", "к", "чему"]) == ["ни", "к", "чему"]

    def test_standalone_ni_preserved(self):
        # ни at end of sequence — no following word — stays as is
        assert seq(["ни"]) == ["ни"]


class TestNoRewrite:
    def test_ne_unchanged(self):
        # Already correct не should not be touched
        assert seq(["не", "знаю"]) == ["не", "знаю"]

    def test_no_ni_unchanged(self):
        assert seq(["я", "знаю"]) == ["я", "знаю"]
