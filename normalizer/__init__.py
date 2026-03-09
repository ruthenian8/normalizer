"""
normalizer — Finite-state normaliser for Russian dialectal speech transcripts.

Exports:
    Normalizer  — main processing class
    normalize   — convenience one-liner
"""

from normalizer.pipeline import Normalizer, normalize

__all__ = ["Normalizer", "normalize"]
