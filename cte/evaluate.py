"""Aggregate the scorers into one Evaluation with an overall PASS/FAIL verdict."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .parser import Trajectory, parse_file
from .scorers import (
    LoopResult,
    TokenResult,
    ErrorResult,
    score_loops,
    score_tokens,
    score_errors,
    tool_counts,
)
from .reference import CorrectnessResult, load_reference, score_correctness


@dataclass
class Thresholds:
    loop_min: float = 80.0        # loop_score must be >= this to pass
    error_max: float = 0.10       # error_rate must be <= this to pass
    correctness_min: float = 70.0  # only checked when a reference is given
    # token gate only applies when a budget is supplied (within_budget)


@dataclass
class Evaluation:
    session_id: str
    loops: LoopResult
    tokens: TokenResult
    errors: ErrorResult
    correctness: CorrectnessResult | None
    tool_counts: list[tuple[str, int]]
    thresholds: Thresholds
    reasons: list[str]

    @property
    def passed(self) -> bool:
        return len(self.reasons) == 0


def evaluate(
    path: str,
    reference_path: str | None = None,
    token_budget: int | None = None,
    thresholds: Thresholds | None = None,
) -> Evaluation:
    thresholds = thresholds or Thresholds()
    traj: Trajectory = parse_file(path)

    loops = score_loops(traj)
    tokens = score_tokens(traj, budget=token_budget)
    errors = score_errors(traj)

    correctness = None
    if reference_path:
        reference = load_reference(reference_path)
        correctness = score_correctness(traj, reference)

    reasons: list[str] = []
    if loops.score < thresholds.loop_min:
        reasons.append(
            f"loop score {loops.score} below minimum {thresholds.loop_min} "
            f"({loops.duplicate_calls} duplicate, {loops.consecutive_repeats} back-to-back)"
        )
    if errors.error_rate > thresholds.error_max:
        reasons.append(
            f"tool error rate {errors.error_rate:.1%} above maximum {thresholds.error_max:.0%}"
        )
    if tokens.within_budget is False:
        reasons.append(
            f"billable tokens {tokens.billable_tokens} over budget {tokens.budget}"
        )
    if correctness is not None and correctness.score < thresholds.correctness_min:
        reasons.append(
            f"tool-selection correctness {correctness.score} below minimum "
            f"{thresholds.correctness_min}"
        )
        if correctness.forbidden_used:
            reasons.append(f"forbidden tools used: {', '.join(correctness.forbidden_used)}")

    return Evaluation(
        session_id=traj.session_id or "(unknown)",
        loops=loops,
        tokens=tokens,
        errors=errors,
        correctness=correctness,
        tool_counts=tool_counts(traj),
        thresholds=thresholds,
        reasons=reasons,
    )
