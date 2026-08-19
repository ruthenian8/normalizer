"""
Tests for the full normalizer.pipeline.Normalizer — end-to-end tests.

Covers all phenomena from the problem statement.
"""

from __future__ import annotations

import json
import os
import tempfile

import pytest

from normalizer.pipeline import Normalizer, normalize


@pytest.fixture(scope="module")
def norm():
    return Normalizer()


class TestEditorialCleanup:
    def test_stress_mark_removed(self, norm):
        result = norm.normalize_line("сло\u0301во")
        assert "\u0301" not in result
        assert "слово" in result


class TestChCluster:
    def test_ptichka(self, norm):
        assert "птичка" in norm.normalize_line("птичцка")

    def test_pechku(self, norm):
        assert "печку" in norm.normalize_line("печцку")

    def test_chasov(self, norm):
        assert "часов" in norm.normalize_line("чцасов")

    def test_nochyu(self, norm):
        assert "ночью" in norm.normalize_line("ночцью")

    def test_chai(self, norm):
        assert "чай" in norm.normalize_line("чцай")

    def test_vatochki(self, norm):
        assert "ваточки" in norm.normalize_line("ваточцки")

    def test_otvechal(self, norm):
        assert "отвечал" in norm.normalize_line("отвечцал")


class TestVF:
    def test_fsyo(self, norm):
        assert norm.normalize_line("фсё") == "всё"

    def test_f_preposition(self, norm):
        result = norm.normalize_line("ф каждый дом")
        assert result.startswith("в")

    def test_ftornik(self, norm):
        assert "вторник" in norm.normalize_line("фторник")

    def test_tserkov(self, norm):
        assert "церковь" in norm.normalize_line("церкофь")

    def test_genuine_fartuk_unchanged(self, norm):
        assert norm.normalize_line("фартук") == "фартук"


class TestLexicalGeneral:
    def test_nedelya(self, norm):
        assert "неделя" in norm.normalize_line("ниделя")

    def test_ranshe(self, norm):
        assert "раньше" in norm.normalize_line("раньши")

    def test_posle(self, norm):
        assert "после" in norm.normalize_line("посли")

    def test_chego(self, norm):
        assert "чего" in norm.normalize_line("чиво")

    def test_chto(self, norm):
        assert "что" in norm.normalize_line("чо")

    def test_yego(self, norm):
        assert "его" in norm.normalize_line("ево")

    def test_mozhet(self, norm):
        assert "может" in norm.normalize_line("можит")

    def test_prazdnik(self, norm):
        assert "праздник" in norm.normalize_line("празьник")


class TestDomainLexicon:
    def test_strashnaya(self, norm):
        assert "страшная" in norm.normalize_line("стращная")

    def test_kladbishe(self, norm):
        assert "кладбище" in norm.normalize_line("кладбищо")


class TestReflexive:
    def test_poluchaetsa(self, norm):
        assert "получается" in norm.normalize_line("получаетца")

    def test_gotovimsi(self, norm):
        assert "готовимся" in norm.normalize_line("готовимси")

    def test_molyatsa(self, norm):
        assert "молятся" in norm.normalize_line("моляца")


class TestNeNi:
    def test_ni_znayu(self, norm):
        result = norm.normalize_line("ни знаю")
        assert "не знаю" in result

    def test_ni_pomnyu(self, norm):
        result = norm.normalize_line("ни помню")
        assert "не помню" in result

    def test_ni_razu_preserved(self, norm):
        result = norm.normalize_line("ни разу")
        assert "ни разу" in result

    def test_ni_odin_preserved(self, norm):
        result = norm.normalize_line("ни один")
        assert "ни один" in result


class TestPunctuationPreservation:
    def test_comma_preserved(self, norm):
        result = norm.normalize_line("слово, другое")
        assert "," in result

    def test_brackets_preserved(self, norm):
        result = norm.normalize_line("[ЕС:] слово")
        assert "[ЕС:]" in result

    def test_quotes_preserved(self, norm):
        result = norm.normalize_line("«текст»")
        assert "«" in result and "»" in result


class TestConservativeMode:
    def test_high_confidence_rewrite_applied(self, norm):
        # ниделя → неделя has weight 0.0 — should apply in conservative mode
        result = norm.normalize_line("ниделя", mode="conservative")
        assert "неделя" in result

    def test_low_confidence_rewrite_skipped(self, norm):
        # тибе → тебе has weight 0.5 — should still apply in conservative mode
        # (threshold is < 1.0)
        result = norm.normalize_line("тибе", mode="conservative")
        assert "тебе" in result


class TestAuditMode:
    def test_returns_normalisation_result(self, norm):
        from normalizer.pipeline import NormalisationResult

        result = norm.normalize_line("ниделя", mode="audit")
        assert isinstance(result, NormalisationResult)

    def test_audit_text_is_normalised(self, norm):
        from normalizer.pipeline import NormalisationResult

        result = norm.normalize_line("ниделя", mode="audit")
        assert isinstance(result, NormalisationResult)
        assert "неделя" in result.text

    def test_audit_traces_present(self, norm):
        from normalizer.pipeline import NormalisationResult

        result = norm.normalize_line("ниделя", mode="audit")
        assert isinstance(result, NormalisationResult)
        assert len(result.traces) > 0

    def test_audit_to_dict(self, norm):
        from normalizer.pipeline import NormalisationResult

        result = norm.normalize_line("ниделя", mode="audit")
        assert isinstance(result, NormalisationResult)
        d = result.to_dict()
        assert "text" in d
        assert "traces" in d


class TestJsonlIO:
    def test_normalize_jsonl(self, norm, tmp_path):
        input_file = tmp_path / "in.jsonl"
        output_file = tmp_path / "out.jsonl"
        record = {"id": "1", "text": "ниделя"}
        input_file.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
        norm.normalize_jsonl(input_file, output_file)
        with open(output_file, encoding="utf-8") as fh:
            out = json.loads(fh.readline())
        assert "normalized" in out
        assert "неделя" in out["normalized"]


class TestConvenienceFunction:
    def test_normalize_one_liner(self):
        assert "неделя" in normalize("ниделя")


class TestFromPrecompiled:
    def test_from_precompiled_works(self, tmp_path):
        # Create a dummy models dir; from_precompiled falls back to defaults
        n = Normalizer.from_precompiled(tmp_path)
        assert "неделя" in n.normalize_line("ниделя")


class TestRegressionTranscriptLines:
    """Freeze expected outputs for representative transcript lines."""

    @pytest.mark.parametrize(
        "input_text, expected_substring",
        [
            ("фсё хорошо", "всё"),
            ("ни знаю что делать", "не знаю"),
            ("получаетца хорошо", "получается"),
            ("в каждый дом", "в каждый дом"),
            ("птичцка поёт", "птичка"),
            ("стращная неделя", "страшная"),
            ("церкофь большая", "церковь"),
            # Phonetic "+"/"_" markers glued inside a word must be removed
            # and the halves rejoined before further processing.
            ("ничц+ево", "ничего"),
            ("чц+его", "чего"),
            ("Не_т", "Нет"),
            ("Коне_чно", "Конечно"),
            # Bracketed elicitation notes glued to a word must not gain
            # spurious surrounding spaces.
            ("Заго[в]еньё", "Заго[в]еньё"),
            # Exact-match lexicon entries must preserve sentence-initial
            # capitalisation instead of forcing lowercase.
            ("Один день лета.", "Один день лета."),
            # Literal backslash stress marks must be stripped.
            ("сло\\во", "слово"),
            ("узна\\ть", "узнать"),
            # Word-final "у%" (non-syllabic "л" glide) must become "л".
            ("быу%", "был"),
            ("пришёу%", "пришёл"),
            ("узна\\у%", "узнал"),
        ],
    )
    def test_regression(self, norm, input_text, expected_substring):
        result = norm.normalize_line(input_text)
        assert expected_substring in result, f"{input_text!r} → {result!r}"


class TestFullDialectTranscript:
    """End-to-end regression test for a full dialect transcript sample
    combining backslash stress marks, "%"-flagged non-syllabic "л", the
    "_" phonetic marker, ellipsis, dashes and quotes."""

    RAW = (
        "Выхожу\\, не могу\\ узна\\ть, ду\\маю, что за дере\\вня-то ле\\ший "
        "знат. Го\\рки-то не ви\\дно, а Маре\\нник-то ви\\дно, э\\то… свою\\ "
        "дере\\вню не узна\\у%. Ну вот кака\\я ерунда\\. Ну вот сижу\\, не "
        "зна\\ю, чё… заку\\риу%. Пото\\м дак ведь он бочко\\м да оди\\н "
        "уча\\сток-то испа\\хан быу%. О\\чень. Бочко\\м э\\то вчера\\ паха\\у% "
        "сам же… то\\чно Маре\\нник. Подошё\\у%, два\\дцать ме\\тров го\\рка. "
        "Прихожу\\ – Рого\\зина Ва\\лька жива\\ – на огоро\\де на меня\\ "
        "глаза\\ дак вы\\тараш_ила: «Ты, – гът, – чё де\\лаешь?» Я гърю: "
        "«Чай пить пришё\\у%». Она\\ гът: «Отку\\да?» – «Из ле\\су». Она\\ "
        "ча\\йник поста\\вила, налива\\ет. «Дак ты то\\чно ча\\ю попи\\ть?»"
    )

    def test_no_leftover_editorial_marks(self, norm):
        result = norm.normalize_line(self.RAW)
        assert "\\" not in result
        assert "%" not in result
        assert "_" not in result

    def test_lyu_vocalisation_restored(self, norm):
        result = norm.normalize_line(self.RAW).lower()
        for word in ("узнал", "закурил", "был", "пахал", "подошёл", "пришёл"):
            assert word in result, f"expected {word!r} in {result!r}"

    def test_dashes_and_quotes_preserved(self, norm):
        result = norm.normalize_line(self.RAW)
        assert "—" in result
        assert "«" in result and "»" in result

