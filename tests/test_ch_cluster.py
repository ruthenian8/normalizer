"""
Tests for normalizer.ch_cluster — чц+ affricate-notation normalisation.

Spec cases from the problem statement (§8.2):
    птичцка  → птичка
    печцку   → печку
    чцасов   → часов
    ночцью   → ночью
    чцай     → чай
    ваточцки → ваточки
    отвечцал → отвечал
    отвечцай → отвечай
    мечцетца → мечетца  (then reflexive module handles → мечется)
"""

import pytest

from normalizer.ch_cluster import normalize_token


def best(token: str) -> str:
    """Return the top candidate for *token*."""
    return normalize_token(token)[0][0]


class TestCoreClusterRewrites:
    def test_ptichka(self):
        assert best("птичцка") == "птичка"

    def test_ptichki(self):
        assert best("птичцки") == "птички"

    def test_pechku(self):
        assert best("печцку") == "печку"

    def test_chasov(self):
        assert best("чцасов") == "часов"

    def test_nochyu(self):
        assert best("ночцью") == "ночью"

    def test_chai(self):
        assert best("чцай") == "чай"

    def test_vatochki(self):
        assert best("ваточцки") == "ваточки"

    def test_otvechal(self):
        assert best("отвечцал") == "отвечал"

    def test_otvechair(self):
        assert best("отвечцай") == "отвечай"

    def test_mechetsya_intermediate(self):
        # чц cluster in мечцетца should be cleaned to мечетца
        # (reflexive module then handles → мечется)
        result = best("мечцетца")
        assert result == "мечетца"


class TestLexicalOverrides:
    def test_chetvert_lexical(self):
        # чцитьверк → четверг via lexical override after чц→ч produces читьверк
        result = best("чцитьверк")
        assert result == "четверг"


class TestIdentityFallback:
    def test_word_without_cluster_unchanged(self):
        # Words without чц should not be rewritten
        result = normalize_token("птица")
        forms = [f for f, _ in result]
        # identity must be present
        assert "птица" in forms
        # the best candidate is identity
        assert result[0][0] == "птица"

    def test_chisty(self):
        # чистый has ч but not чц — must not be rewritten
        assert best("чистый") == "чистый"


class TestWeights:
    def test_cluster_rewrite_lower_weight_than_identity(self):
        cands = normalize_token("чцай")
        weights = {f: w for f, w in cands}
        assert weights["чай"] < weights.get("чцай", 999)
