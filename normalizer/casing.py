"""
casing.py — shared helper for restoring source-token capitalisation.
"""

from __future__ import annotations


def restore_case(original: str, rewritten: str) -> str:
    """Apply the capitalisation of *original* to *rewritten*.

    If *original* starts with an uppercase letter, the first letter of
    *rewritten* is capitalised too; otherwise *rewritten* is returned as-is.
    """
    if original and original[0].isupper() and rewritten:
        return rewritten[0].upper() + rewritten[1:]
    return rewritten
