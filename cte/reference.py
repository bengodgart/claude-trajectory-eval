"""Optional reference-based tool-selection correctness.

A reference spec is a small JSON file the user writes for a task, e.g.:

    {
      "expected_tools": ["Read", "Edit", "Bash"],
      "expected_sequence": ["Read", "Edit", "Bash"],
      "forbidden_tools": ["WebSearch"]
    }

All three fields are optional:
- expected_tools    -> set precision / recall / F1 over tool NAMES used.
- expected_sequence -> ordering correctness via longest-common-subsequence ratio.
- forbidden_tools   -> any use of these is penalized.

Absent a reference, tool-selection correctness is reported as n/a (None), never
invented. This keeps the "run on your own data with zero setup" path honest.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from .parser import Trajectory


@dataclass
class CorrectnessResult:
    precision: float | None
    recall: float | None
    f1: float | None
    sequence_ratio: float | None
    forbidden_used: list[str]
    score: float                  # 0..100 blended, penalized by forbidden use


def load_reference(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("reference spec must be a JSON object")
    return data


def _lcs_len(a: list[str], b: list[str]) -> int:
    """Length of the longest common subsequence of two lists."""
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    for x in a:
        curr = [0]
        for j, y in enumerate(b):
            if x == y:
                curr.append(prev[j] + 1)
            else:
                curr.append(max(prev[j + 1], curr[-1]))
        prev = curr
    return prev[-1]


def score_correctness(traj: Trajectory, reference: dict[str, Any]) -> CorrectnessResult:
    actual_seq = [c.name for c in traj.calls]
    actual_set = set(actual_seq)

    precision = recall = f1 = None
    expected_tools = reference.get("expected_tools")
    if isinstance(expected_tools, list) and expected_tools:
        expected_set = set(map(str, expected_tools))
        true_pos = len(actual_set & expected_set)
        precision = true_pos / len(actual_set) if actual_set else 0.0
        recall = true_pos / len(expected_set) if expected_set else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )

    sequence_ratio = None
    expected_sequence = reference.get("expected_sequence")
    if isinstance(expected_sequence, list) and expected_sequence:
        exp = list(map(str, expected_sequence))
        lcs = _lcs_len(actual_seq, exp)
        sequence_ratio = lcs / len(exp) if exp else 0.0

    forbidden = reference.get("forbidden_tools") or []
    forbidden_used = sorted(actual_set & set(map(str, forbidden)))

    # Blend whatever signals exist; forbidden usage subtracts hard.
    parts = [v for v in (f1, sequence_ratio) if v is not None]
    base = (sum(parts) / len(parts)) if parts else 0.0
    penalty = 0.25 * len(forbidden_used)
    score = round(max(0.0, min(1.0, base - penalty)) * 100.0, 1)

    return CorrectnessResult(
        precision=None if precision is None else round(precision, 3),
        recall=None if recall is None else round(recall, 3),
        f1=None if f1 is None else round(f1, 3),
        sequence_ratio=None if sequence_ratio is None else round(sequence_ratio, 3),
        forbidden_used=forbidden_used,
        score=score,
    )
