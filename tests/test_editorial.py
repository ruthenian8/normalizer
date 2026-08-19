"""
Tests for normalizer.editorial — Unicode and editorial mark cleanup.
"""

import unicodedata

import pytest

from normalizer.editorial import clean_text


class TestStressMarkRemoval:
    def test_removes_combining_acute(self):
        # Combining acute U+0301 (stress mark)
        text = "сло\u0301во"
        assert clean_text(text) == "слово"

    def test_removes_multiple_stress_marks(self):
        text = "а\u0301 б\u0301"
        assert clean_text(text) == "а б"

    def test_removes_combining_macron(self):
        text = "сло\u0304во"
        assert clean_text(text) == "слово"

    def test_removes_combining_grave(self):
        text = "сло\u0300во"
        assert clean_text(text) == "слово"


class TestAsteriskRemoval:
    def test_removes_asterisk_inside_word(self):
        text = "сло*во"
        assert clean_text(text) == "слово"

    def test_removes_standalone_asterisk(self):
        # The asterisk is deleted; surrounding spaces are collapsed to one.
        text = "слово * другое"
        assert clean_text(text) == "слово другое"

    def test_preserves_normal_words(self):
        text = "слово"
        assert clean_text(text) == "слово"


class TestEllipsisNormalisation:
    def test_three_dots_to_ellipsis(self):
        assert clean_text("ну...") == "ну…"

    def test_already_ellipsis_unchanged(self):
        assert clean_text("ну…") == "ну…"


class TestDashNormalisation:
    def test_en_dash_to_em_dash(self):
        assert clean_text("слово \u2013 слово") == "слово — слово"


class TestQuoteNormalisation:
    def test_typographic_double_quotes(self):
        assert clean_text("\u201cтекст\u201d") == "«текст»"


class TestWhitespace:
    def test_collapses_multiple_spaces(self):
        assert clean_text("слово   другое") == "слово другое"

    def test_strips_leading_trailing(self):
        assert clean_text("  слово  ") == "слово"


class TestNoChange:
    def test_clean_cyrillic_unchanged(self):
        text = "всё хорошо"
        assert clean_text(text) == text

    def test_punctuation_preserved(self):
        text = "слово, другое."
        assert clean_text(text) == text


class TestBackslashStressMarkRemoval:
    """Some transcripts mark stress with a literal backslash glued right
    after the stressed letter (e.g. "сло\\во") instead of a combining
    acute accent."""

    def test_backslash_mid_word(self):
        assert clean_text("сло\\во") == "слово"

    def test_backslash_before_punctuation(self):
        assert clean_text("узна\\ть, ду\\маю,") == "узнать, думаю,"

    def test_backslash_before_space(self):
        assert clean_text("могу\\ узнать") == "могу узнать"


class TestNonSyllabicLMarker:
    """"у%" at the end of a word marks the non-syllabic "л" glide (e.g.
    "быу%" for "был", "пришёу%" for "пришёл") and must be restored to "л"."""

    def test_byu_percent(self):
        assert clean_text("быу%") == "был"

    def test_prishyou_percent(self):
        assert clean_text("пришёу%") == "пришёл"

    def test_combined_with_backslash(self):
        # Backslash stress mark glued right before the "у%" marker.
        assert clean_text("узна\\у%") == "узнал"


class TestPhoneticMarkerRemoval:
    """"+"/"_" glued between letters mark affricate/drawled pronunciation
    (e.g. "чц+ево" for "чего", "не_т" for "нет") and must be deleted so the
    surrounding halves rejoin into a single word."""

    def test_plus_marker_removed(self):
        assert clean_text("ничц+ево") == "ничцево"

    def test_underscore_marker_removed(self):
        assert clean_text("не_т") == "нет"

    def test_underscore_marker_removed_mid_word(self):
        assert clean_text("коне_чно") == "конечно"

    def test_standalone_plus_not_removed(self):
        # Not glued between Cyrillic letters — leave untouched.
        assert clean_text("2 + 2") == "2 + 2"
