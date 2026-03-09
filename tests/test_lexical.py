"""
Tests for normalizer.lexical_general and normalizer.lexical_holidays.

Spec cases from the problem statement (§8.4, §8.7):
    ниделя   → неделя
    раньши   → раньше
    посли    → после
    чиво     → чего
    чо/чё    → что
    ево      → его
    дет      → дед
    можит    → может
    празьник → праздник
    тибе     → тебе   (weighted)

Domain:
    стращная  → страшная
    радосная  → радостная
    кладбищо  → кладбище
"""

import pytest

from normalizer.lexical_general import LexicalGeneral
from normalizer.lexical_holidays import LexicalHolidays


@pytest.fixture(scope="module")
def lex():
    return LexicalGeneral()


@pytest.fixture(scope="module")
def lex_hol():
    return LexicalHolidays()


def best(module, token):
    return module.normalize_token(token)[0][0]


class TestGeneralLexicon:
    def test_nedelya(self, lex):
        assert best(lex, "ниделя") == "неделя"

    def test_ranshe(self, lex):
        assert best(lex, "раньши") == "раньше"

    def test_posle(self, lex):
        assert best(lex, "посли") == "после"

    def test_chivo(self, lex):
        assert best(lex, "чиво") == "чего"

    def test_chevo(self, lex):
        assert best(lex, "чево") == "чего"

    def test_cho(self, lex):
        assert best(lex, "чо") == "что"

    def test_che(self, lex):
        assert best(lex, "чё") == "что"

    def test_yevo(self, lex):
        assert best(lex, "ево") == "его"

    def test_det(self, lex):
        assert best(lex, "дет") == "дед"

    def test_mozhit(self, lex):
        assert best(lex, "можит") == "может"

    def test_praznik(self, lex):
        assert best(lex, "празьник") == "праздник"

    def test_tibe(self, lex):
        assert best(lex, "тибе") == "тебе"


class TestDomainLexicon:
    def test_strashnaya(self, lex_hol):
        assert best(lex_hol, "стращная") == "страшная"

    def test_radostnaya_short(self, lex_hol):
        assert best(lex_hol, "радосна") == "радостная"

    def test_radostnaya_long(self, lex_hol):
        assert best(lex_hol, "радосная") == "радостная"

    def test_kladbishe(self, lex_hol):
        assert best(lex_hol, "кладбищо") == "кладбище"


class TestIdentityForUnknown:
    def test_unknown_word_unchanged(self, lex):
        result = lex.normalize_token("незнакомоеслово")
        assert result[0][0] == "незнакомоеслово"
