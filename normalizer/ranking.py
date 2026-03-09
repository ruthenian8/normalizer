"""
ranking.py — Candidate selection (Layer 9).

Given a list of ``(form, weight)`` candidates, selects the best (lowest
weight) form.  In the future this module may integrate an n-gram language
model to resolve remaining ambiguities.
"""

from __future__ import annotations


def select_best(candidates: list[tuple[str, float]]) -> str:
    """Return the candidate form with the lowest weight.

    Ties are broken by lexicographic order for determinism.
    """
    if not candidates:
        raise ValueError("Empty candidate list")
    return min(candidates, key=lambda kv: (kv[1], kv[0]))[0]


def merge_candidates(
    *candidate_lists: list[tuple[str, float]],
) -> list[tuple[str, float]]:
    """Merge multiple candidate lists, keeping the lowest weight per form."""
    seen: dict[str, float] = {}
    for lst in candidate_lists:
        for form, w in lst:
            if form not in seen or w < seen[form]:
                seen[form] = w
    return sorted(seen.items(), key=lambda kv: kv[1])
