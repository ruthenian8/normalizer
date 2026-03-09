"""
tokenizer.py — Deterministic, reversible tokeniser (Layer 2).

Token classes:
    WORD     — Cyrillic words (with approved in-word hyphens)
    PUNCT    — commas, periods, colons, semicolons, parentheses, etc.
    QUOTE    — « » " " and variants
    BRACKET  — [ ] spans (elicitation prompts, metadata)
    DASH     — - or —
    ELLIPSIS — … or ...
    LABEL    — speaker tags like [ЕС:]
    SPACE    — whitespace runs (preserved for detokenisation)
    OTHER    — anything else (digits, Latin, etc.)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class TokenType(str, Enum):
    WORD = "WORD"
    PUNCT = "PUNCT"
    QUOTE = "QUOTE"
    BRACKET = "BRACKET"
    DASH = "DASH"
    ELLIPSIS = "ELLIPSIS"
    LABEL = "LABEL"
    SPACE = "SPACE"
    OTHER = "OTHER"


@dataclass
class Token:
    text: str
    type: TokenType
    # Position in the original string (character offset, before tokenisation)
    start: int = field(default=0, compare=False)

    def __str__(self) -> str:
        return self.text


# Ordered patterns: first match wins.
_PATTERNS: list[tuple[TokenType, str]] = [
    # Speaker label like [ЕС:] or [ИИ:]  — must come before BRACKET
    (TokenType.LABEL, r"\[[А-ЯЁ]{1,4}:\]"),
    # Bracket spans — must come before PUNCT
    (TokenType.BRACKET, r"\[[^\]]*\]"),
    # Ellipsis
    (TokenType.ELLIPSIS, r"…|\.{3}"),
    # Typographic quotes
    (TokenType.QUOTE, r"[«»\u201c\u201d\u201e\u201f\u2018\u2019\"\']"),
    # Em-dash / en-dash / standalone hyphen
    (TokenType.DASH, r"—|\u2013|(?<![а-яёА-ЯЁ])-(?![а-яёА-ЯЁ])"),
    # Cyrillic words, including hyphenated compounds
    (TokenType.WORD, r"[а-яёА-ЯЁ]+(?:-[а-яёА-ЯЁ]+)*"),
    # Punctuation
    (TokenType.PUNCT, r"[,\.!?;:\(\)\[\]\{\}]"),
    # Whitespace
    (TokenType.SPACE, r"\s+"),
    # Fallback
    (TokenType.OTHER, r"\S"),
]

_MASTER_RE = re.compile(
    "|".join(f"(?P<T{i}_{tt.value}>{pat})" for i, (tt, pat) in enumerate(_PATTERNS)),
    flags=re.UNICODE,
)


def tokenize(text: str) -> list[Token]:
    """Split *text* into a list of :class:`Token` objects."""
    tokens: list[Token] = []
    for m in _MASTER_RE.finditer(text):
        # Identify which group matched
        for key, value in m.groupdict().items():
            if value is not None and key.startswith("T"):
                # key is like "T0_LABEL"
                tt_name = key.split("_", 1)[1]
                tokens.append(Token(text=value, type=TokenType(tt_name), start=m.start()))
                break
    return tokens


def detokenize(tokens: list[Token]) -> str:
    """Reconstruct text from token list.

    SPACE tokens are used verbatim to restore the original spacing.
    If a SPACE token is absent between two non-SPACE tokens the
    detokeniser inserts a single space.
    """
    parts: list[str] = []
    prev_type: TokenType | None = None
    for tok in tokens:
        if tok.type == TokenType.SPACE:
            parts.append(tok.text)
            prev_type = TokenType.SPACE
            continue
        # Insert a space when two non-space tokens are adjacent and the
        # preceding token was not a space.
        if (
            prev_type is not None
            and prev_type != TokenType.SPACE
            and prev_type != TokenType.DASH
            and tok.type not in (TokenType.PUNCT, TokenType.DASH)
        ):
            parts.append(" ")
        parts.append(tok.text)
        prev_type = tok.type
    return "".join(parts)
