"""
cli.py — Command-line interface for dialnorm.

Usage:
    dialnorm normalize input.jsonl > output.jsonl
    dialnorm audit     input.jsonl > audit.jsonl
    dialnorm evaluate  gold.tsv pred.tsv
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _cmd_normalize(args: argparse.Namespace) -> None:
    from normalizer.pipeline import Normalizer

    n = Normalizer()
    mode = args.mode
    for line in sys.stdin if args.input == "-" else open(args.input, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        record = json.loads(line)
        raw = record.get("text", "")
        result = n.normalize_line(raw, mode=mode)
        if hasattr(result, "to_dict"):
            record["normalized"] = result.text
            record["audit"] = result.to_dict()
        else:
            record["normalized"] = result
        print(json.dumps(record, ensure_ascii=False))


def _cmd_audit(args: argparse.Namespace) -> None:
    args.mode = "audit"
    _cmd_normalize(args)


def _cmd_evaluate(args: argparse.Namespace) -> None:
    """Simple token-accuracy evaluation against a gold TSV.

    Gold TSV format: source<TAB>gold_normalised
    Pred TSV format: source<TAB>predicted
    """
    gold: dict[str, str] = {}
    with open(args.gold, encoding="utf-8") as fh:
        for line in fh:
            parts = line.strip().split("\t")
            if len(parts) >= 2:
                gold[parts[0]] = parts[1]

    pred: dict[str, str] = {}
    with open(args.pred, encoding="utf-8") as fh:
        for line in fh:
            parts = line.strip().split("\t")
            if len(parts) >= 2:
                pred[parts[0]] = parts[1]

    total = correct = 0
    for key, gold_text in gold.items():
        if key not in pred:
            continue
        gold_tokens = gold_text.split()
        pred_tokens = pred[key].split()
        for g, p in zip(gold_tokens, pred_tokens):
            total += 1
            if g == p:
                correct += 1

    acc = correct / total if total else 0.0
    print(f"Token accuracy: {correct}/{total} = {acc:.4f}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dialnorm",
        description="Normaliser for Russian dialectal speech transcripts.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # normalize
    p_norm = sub.add_parser("normalize", help="Normalise JSONL input.")
    p_norm.add_argument(
        "input",
        nargs="?",
        default="-",
        help="Input JSONL file (default: stdin).",
    )
    p_norm.add_argument(
        "--mode",
        choices=["strict", "conservative", "audit"],
        default="strict",
    )
    p_norm.set_defaults(func=_cmd_normalize)

    # audit
    p_audit = sub.add_parser("audit", help="Normalise with per-token trace.")
    p_audit.add_argument("input", nargs="?", default="-")
    p_audit.set_defaults(func=_cmd_audit)

    # evaluate
    p_eval = sub.add_parser("evaluate", help="Evaluate predictions against gold.")
    p_eval.add_argument("gold", help="Gold TSV (source<TAB>gold).")
    p_eval.add_argument("pred", help="Predictions TSV (source<TAB>pred).")
    p_eval.set_defaults(func=_cmd_evaluate)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
