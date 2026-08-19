"""
editorial.py — Unicode and editorial mark cleanup (Layer 1).

Removes prosodic/editorial annotations (stress marks, combining macron-like
characters, backslash stress marks, asterisks, in-word ``+``/``_`` phonetic
markers, ``у%`` non-syllabic "л" markers), normalises quotes, hyphens,
ellipsis and whitespace so that downstream modules see a clean Cyrillic
surface string.
"""

import re
import unicodedata

# Unicode combining mark categories that are editorial annotations.
_COMBINING_TO_DELETE = frozenset(
    [
        "\u0300",  # combining grave accent
        "\u0301",  # combining acute accent  (stress mark)
        "\u0302",  # combining circumflex
        "\u0303",  # combining tilde
        "\u0304",  # combining macron
        "\u0306",  # combining breve
        "\u0307",  # combining dot above
        "\u0308",  # combining diaeresis
        "\u030B",  # combining double acute
        "\u030C",  # combining caron
        "\u0311",  # combining inverted breve
        "\u0323",  # combining dot below
        "\u0325",  # combining ring below
        "\u0331",  # combining macron below
    ]
)

# Zero-width and invisible characters to delete.
_INVISIBLE_TO_DELETE = frozenset(
    [
        "\u200b",  # zero width space
        "\u200c",  # zero width non-joiner
        "\u200d",  # zero width joiner
        "\uFEFF",  # BOM / zero width no-break space
        "\u00ad",  # soft hyphen
    ]
)

# Character-level replacements applied after combining-mark removal.
_CHAR_REPLACEMENTS: list[tuple[str, str]] = [
    # En-dash → em-dash
    ("\u2013", "\u2014"),
    # Typographic quote pairs → «»
    ("\u201c", "«"),
    ("\u201d", "»"),
    ("\u201e", "«"),
    ("\u201f", "»"),
    # Apostrophe-like artifacts
    ("\u2018", "'"),
    ("\u2019", "'"),
]


def clean_text(text: str) -> str:
    """Apply full editorial cleanup to *text*.

    Steps:
    1. Compose to NFC so that standard Cyrillic digraphs (ё = U+0451,
       й = U+0439, etc.) are represented as single precomposed code points.
    2. Delete remaining combining marks (category Mn) — these are editorial
       annotations such as stress marks, macrons, etc.  Because step 1 has
       already precomposed all *legitimate* Cyrillic diacritics, no Mn
       characters belonging to standard letters survive into this step.
    3. Delete zero-width / invisible characters.
    4. Apply character-level replacements (dashes, quotes).
    5. Replace literal ``...`` with ``…``.
    6. Delete editorial asterisks (those not surrounded by alphanumerics
       on both sides — i.e. not multiplication signs in formulae), rejoin
       in-word ``+``/``_`` phonetic markers, restore word-final ``у%``
       (non-syllabic "л") to ``л``, and delete literal backslash stress
       marks glued after a letter.
    7. Collapse runs of whitespace.
    """
    # Step 1: NFC composition — precomposes ё, й, etc.
    text = unicodedata.normalize("NFC", text)

    # Step 2 & 3: filter out unwanted characters
    chars: list[str] = []
    for ch in text:
        cat = unicodedata.category(ch)
        # Drop all combining marks (Mn) — stress marks, macrons, etc.
        # Standard Cyrillic diacritics were precomposed in step 1.
        if cat == "Mn":
            continue
        if ch in _INVISIBLE_TO_DELETE:
            continue
        chars.append(ch)
    text = "".join(chars)

    # Step 4: character-level replacements
    for src, dst in _CHAR_REPLACEMENTS:
        text = text.replace(src, dst)

    # Step 5: literal ellipsis
    text = text.replace("...", "…")

    # Step 6: delete standalone asterisks (editorial marks, not in math)
    # Remove * that is not between two word characters.
    text = re.sub(r"(?<!\w)\*(?!\w)", "", text)
    # Also remove * that appears to be a diacritic within a word
    # (surrounded by Cyrillic letters).
    text = re.sub(r"(?<=[а-яёА-ЯЁ])\*(?=[а-яёА-ЯЁ])", "", text)

    # Step 6b: delete in-word phonetic markers ``+`` and ``_``.
    # Dialect transcripts mark an affricate/drawled pronunciation with a
    # ``+`` or ``_`` glued between two letters of the same word (e.g.
    # ``чц+ево`` for "чего", ``не_т`` for "нет").  These are not
    # tokenisation boundaries: delete the marker so the two halves are
    # re-joined into a single word before tokenisation/lexicon lookup.
    text = re.sub(r"(?<=[а-яёА-ЯЁ])[+_](?=[а-яёА-ЯЁ])", "", text)

    # Step 6c: delete literal backslash stress marks.
    # Some transcripts mark stress with a plain backslash glued right
    # after the stressed letter (e.g. "сло\во") instead of a combining
    # acute accent.  Delete it wherever it directly follows a Cyrillic
    # letter, regardless of what follows (letter, punctuation, space).
    # This must run before the "у%" rule below, since the backslash may
    # sit between the stressed vowel and a following "у%" marker
    # (e.g. "узна\у%").
    text = re.sub(r"(?<=[а-яёА-ЯЁ])\\", "", text)

    # Step 6d: word-final non-syllabic "л" marker.
    # Some transcripts render the coda "л" (as in "был", "пришёл") as a
    # non-syllabic "у" glide, flagged with a trailing "%" (e.g. "быу%" for
    # "был", "пришёу%" for "пришёл").  Restore the standard "л" spelling.
    text = re.sub(r"(?<=[а-яёА-ЯЁ])у%", "л", text)

    # Step 7: collapse whitespace
    text = re.sub(r"[ \t]+", " ", text)
    text = text.strip()

    return text
