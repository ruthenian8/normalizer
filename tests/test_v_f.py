"""
Tests for normalizer.v_f — в / ф dialect-spelling normalisation.

Spec cases from the problem statement (§8.3):
    фсё      → всё
    фсе      → все
    фсем     → всем
    фсего    → всего
    фсякие   → всякие
    ф        → в     (preposition)
    фторник  → вторник
    фставали → вставали
    церкофь  → церковь
    против   → против  (no change — already standard)
    годоф    → годов
    пирогоф  → пирогов
    потолкоф → потолков
    полов    → полов   (already standard; -ов ending)

Adversarial cases:
    фартук   → фартук  (genuine ф — must NOT be rewritten)
    факт     → факт    (genuine ф — must NOT be rewritten)
    философ  → философ (genuine ф — must NOT be rewritten)
"""

import pytest

from normalizer.v_f import normalize_token


def best(token: str) -> str:
    return normalize_token(token)[0][0]


class TestWordInitialFs:
    def test_fsyo(self):
        assert best("фсё") == "всё"

    def test_fse(self):
        assert best("фсе") == "все"

    def test_fsem(self):
        assert best("фсем") == "всем"

    def test_fsego(self):
        assert best("фсего") == "всего"

    def test_fsyakie(self):
        assert best("фсякие") == "всякие"


class TestPreposition:
    def test_standalone_f(self):
        assert best("ф") == "в"


class TestLexicalOverrides:
    def test_ftornik(self):
        assert best("фторник") == "вторник"

    def test_fstavali(self):
        assert best("фставали") == "вставали"

    def test_tserkov(self):
        assert best("церкофь") == "церковь"

    def test_protif(self):
        assert best("протиф") == "против"


class TestGenitiveSuffix:
    def test_godof(self):
        result = normalize_token("годоф")
        forms = [f for f, _ in result]
        assert "годов" in forms

    def test_pirogof(self):
        result = normalize_token("пирогоф")
        forms = [f for f, _ in result]
        assert "пирогов" in forms

    def test_potolkof(self):
        result = normalize_token("потолкоф")
        forms = [f for f, _ in result]
        assert "потолков" in forms


class TestAdversarial:
    def test_fartuk_unchanged(self):
        assert best("фартук") == "фартук"

    def test_fakt_unchanged(self):
        assert best("факт") == "факт"

    def test_filosof_unchanged(self):
        assert best("философ") == "философ"

    def test_standard_word_unchanged(self):
        # всё is already correct
        assert best("всё") == "всё"


class TestWeights:
    def test_fs_rewrite_beats_identity(self):
        cands = normalize_token("фсё")
        weights = {f: w for f, w in cands}
        assert weights["всё"] < weights.get("фсё", 999)
