"""Deterministic trajectory scorers. No network, no API keys.

Three scores, each on a 0-100 scale where higher is better:

- loop_score        : penalizes repeated identical / near-identical tool calls.
- token_score       : reported informationally; becomes a pass/fail only when a
                      --token-budget is supplied. Absent a budget it is a raw ratio.
- tool_correctness  : requires a reference spec (see reference.py). Absent one it
                      is None (reported as n/a), never faked.

The loop and token scorers need no reference, so a stranger can score their own
transcript with zero setup.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from .parser import Trajectory, ToolCall


def _canonical(call: ToolCall) -> str:
    """A stable signature for a tool call: name + sorted-key input JSON."""
    try:
        payload = json.dumps(call.tool_input, sort_keys=True, default=str)
    except (TypeError, ValueError):
        payload = str(call.tool_input)
    return f"{call.name}::{payload}"


@dataclass
class LoopResult:
    total_calls: int
    duplicate_calls: int          # calls beyond the first in any repeated group
    consecutive_repeats: int      # back-to-back identical calls (worst kind)
    score: float
    offenders: list[tuple[str, int]] = field(default_factory=list)  # (signature, count)


def score_loops(traj: Trajectory, top_n: int = 5) -> LoopResult:
    total = len(traj.calls)
    if total == 0:
        return LoopResult(0, 0, 0, 100.0, [])

    sigs = [_canonical(c) for c in traj.calls]
    counts = Counter(sigs)
    duplicate_calls = sum(count - 1 for count in counts.values() if count > 1)

    consecutive = 0
    for i in range(1, len(sigs)):
        if sigs[i] == sigs[i - 1]:
            consecutive += 1

    # Score: fraction of calls that were NOT wasted duplicates, with back-to-back
    # repeats counted double (they are the clearest thrash signal).
    penalty = duplicate_calls + consecutive
    score = max(0.0, 100.0 * (1.0 - penalty / total))

    offenders = [
        (sig, count) for sig, count in counts.most_common(top_n) if count > 1
    ]
    return LoopResult(total, duplicate_calls, consecutive, round(score, 1), offenders)


@dataclass
class TokenResult:
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_creation_tokens: int
    billable_tokens: int
    total_tokens: int
    tokens_per_call: float
    budget: int | None
    score: float | None           # only meaningful when a budget is given
    within_budget: bool | None


def score_tokens(traj: Trajectory, budget: int | None = None) -> TokenResult:
    calls = max(1, len(traj.calls))
    billable = traj.billable_tokens
    tpc = billable / calls

    score = None
    within = None
    if budget is not None and budget > 0:
        # 100 if at/under budget, decaying linearly to 0 at 2x budget.
        ratio = billable / budget
        score = round(max(0.0, min(100.0, (2.0 - ratio) * 100.0)), 1)
        within = billable <= budget

    return TokenResult(
        input_tokens=traj.input_tokens,
        output_tokens=traj.output_tokens,
        cache_read_tokens=traj.cache_read_tokens,
        cache_creation_tokens=traj.cache_creation_tokens,
        billable_tokens=billable,
        total_tokens=traj.total_tokens,
        tokens_per_call=round(tpc, 1),
        budget=budget,
        score=score,
        within_budget=within,
    )


@dataclass
class ErrorResult:
    calls_with_result: int
    error_calls: int
    error_rate: float             # 0..1 over calls that returned a result


def score_errors(traj: Trajectory) -> ErrorResult:
    with_result = [c for c in traj.calls if c.has_result]
    n = len(with_result)
    errors = sum(1 for c in with_result if c.is_error)
    rate = (errors / n) if n else 0.0
    return ErrorResult(n, errors, round(rate, 3))


def tool_counts(traj: Trajectory) -> list[tuple[str, int]]:
    return Counter(c.name for c in traj.calls).most_common()
