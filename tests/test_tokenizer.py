"""
Tests for normalizer.tokenizer — deterministic tokenisation and detokenisation.
"""

from normalizer.tokenizer import detokenize, tokenize


class TestRoundTrip:
    """detokenize(tokenize(text)) must reproduce text exactly when no
    normalisation is applied: SPACE tokens capture every whitespace run,
    so no space should ever be synthesised between adjacent non-SPACE
    tokens that were glued together in the source."""

    def test_plain_sentence(self):
        text = "Шоб коровы не разбегались."
        assert detokenize(tokenize(text)) == text

    def test_bracket_glued_to_word(self):
        text = "Заго[в]еньё, дак пирог."
        assert detokenize(tokenize(text)) == text

    def test_ellipsis_glued_to_word(self):
        text = "коровы д… из стада"
        assert detokenize(tokenize(text)) == text

    def test_label_and_bracket(self):
        text = "[БТН:] Шоб коровы д… из стада не разбегались."
        assert detokenize(tokenize(text)) == text

    def test_quotes_glued(self):
        text = "назывался «обход»?"
        assert detokenize(tokenize(text)) == text
