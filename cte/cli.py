"""Command-line interface for claude-trajectory-eval.

Usage:
    python -m cte score <transcript.jsonl> [options]

Options:
    --reference PATH     JSON reference spec for tool-selection correctness
    --token-budget N     billable-token budget; enables the token pass/fail gate
    --loop-min N         minimum loop score to pass (default 80)
    --error-max F        maximum tool error rate to pass, 0..1 (default 0.10)
    --correctness-min N  minimum correctness score to pass when a reference is given (default 70)
    --html PATH          also write a self-contained HTML report
    --md PATH            also write a Markdown report
    --quiet              suppress the text report on stdout

Exit code is 0 on PASS, 1 on FAIL, 2 on a usage/IO error, so it gates CI.
"""

from __future__ import annotations

import argparse
import os
import sys

from .evaluate import evaluate, Thresholds
from . import report as report_mod


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cte",
        description="Score a Claude tool-use transcript's trajectory (deterministic, offline).",
    )
    sub = parser.add_subparsers(dest="command")

    score = sub.add_parser("score", help="score a transcript .jsonl file")
    score.add_argument("transcript", help="path to a Claude transcript .jsonl")
    score.add_argument("--reference", default=None, help="JSON reference spec")
    score.add_argument("--token-budget", type=int, default=None, dest="token_budget")
    score.add_argument("--loop-min", type=float, default=80.0, dest="loop_min")
    score.add_argument("--error-max", type=float, default=0.10, dest="error_max")
    score.add_argument("--correctness-min", type=float, default=70.0, dest="correctness_min")
    score.add_argument("--html", default=None, help="write an HTML report to this path")
    score.add_argument("--md", default=None, help="write a Markdown report to this path")
    score.add_argument("--quiet", action="store_true", help="suppress stdout text report")
    return parser


def run_score(args) -> int:
    thresholds = Thresholds(
        loop_min=args.loop_min,
        error_max=args.error_max,
        correctness_min=args.correctness_min,
    )
    try:
        ev = evaluate(
            args.transcript,
            reference_path=args.reference,
            token_budget=args.token_budget,
            thresholds=thresholds,
        )
    except FileNotFoundError as exc:
        print(f"error: file not found: {exc.filename}", file=sys.stderr)
        return 2
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not args.quiet:
        print(report_mod.render_text(ev))

    def _ensure_parent(path: str) -> None:
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)

    if args.html:
        _ensure_parent(args.html)
        with open(args.html, "w", encoding="utf-8") as handle:
            handle.write(report_mod.render_html(ev))
        if not args.quiet:
            print(f"\nwrote HTML report: {args.html}")
    if args.md:
        _ensure_parent(args.md)
        with open(args.md, "w", encoding="utf-8") as handle:
            handle.write(report_mod.render_markdown(ev))
        if not args.quiet:
            print(f"wrote Markdown report: {args.md}")

    return 0 if ev.passed else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "score":
        return run_score(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
