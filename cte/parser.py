"""Parse a Claude Code / Claude tool-use transcript (.jsonl) into a Trajectory.

The transcript format (as written by Claude Code under ~/.claude/projects/*.jsonl):
- one JSON object per line, keyed by `type` (assistant, user, system, ...)
- `assistant` lines carry `message.content[]` (items of type text / thinking / tool_use)
  and `message.usage` (input_tokens, output_tokens, cache_read_input_tokens,
  cache_creation_input_tokens).
- `user` lines carry `message.content[]` including `tool_result` items keyed by
  `tool_use_id`, each optionally flagged `is_error`.

We reconstruct the ordered list of tool calls, attach each call's result (and whether
it errored), and attach the token usage of the assistant turn that issued it.

Stdlib only. Malformed lines are skipped and counted, never fatal.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    index: int                 # 0-based position in the trajectory
    name: str
    tool_input: dict[str, Any]
    tool_use_id: str
    turn: int                  # which assistant turn issued it
    timestamp: str = ""
    # filled in when the matching tool_result is found:
    is_error: bool = False
    result_chars: int = 0
    has_result: bool = False


@dataclass
class Turn:
    index: int
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_input_tokens: int = 0
    cache_creation_input_tokens: int = 0
    tool_calls: int = 0


@dataclass
class Trajectory:
    session_id: str = ""
    calls: list[ToolCall] = field(default_factory=list)
    turns: list[Turn] = field(default_factory=list)
    malformed_lines: int = 0
    total_lines: int = 0

    # ---- token roll-ups -------------------------------------------------
    @property
    def input_tokens(self) -> int:
        return sum(t.input_tokens for t in self.turns)

    @property
    def output_tokens(self) -> int:
        return sum(t.output_tokens for t in self.turns)

    @property
    def cache_read_tokens(self) -> int:
        return sum(t.cache_read_input_tokens for t in self.turns)

    @property
    def cache_creation_tokens(self) -> int:
        return sum(t.cache_creation_input_tokens for t in self.turns)

    @property
    def billable_tokens(self) -> int:
        # cache reads are billed at a large discount; the "work" tokens are
        # fresh input + output + cache creation. This is the number that grows
        # when an agent thrashes.
        return self.input_tokens + self.output_tokens + self.cache_creation_tokens

    @property
    def total_tokens(self) -> int:
        return self.billable_tokens + self.cache_read_tokens


def _as_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def parse_file(path: str) -> Trajectory:
    """Read a .jsonl transcript from `path` and return a Trajectory."""
    with open(path, "r", encoding="utf-8") as handle:
        return parse_lines(handle)


def parse_lines(lines) -> Trajectory:
    """Parse an iterable of JSONL strings into a Trajectory.

    Two passes conceptually, one loop: collect tool calls in order and record
    tool_result outcomes in a map, then stitch results onto calls at the end.
    """
    traj = Trajectory()
    results: dict[str, tuple[bool, int]] = {}   # tool_use_id -> (is_error, chars)
    turn_index = -1

    for raw in lines:
        traj.total_lines += 1
        raw = raw.strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            traj.malformed_lines += 1
            continue

        if not isinstance(obj, dict):
            traj.malformed_lines += 1
            continue

        if not traj.session_id and obj.get("sessionId"):
            traj.session_id = str(obj["sessionId"])

        otype = obj.get("type")
        message = obj.get("message") or {}
        content = message.get("content")

        if otype == "assistant" and isinstance(content, list):
            turn_index += 1
            usage = message.get("usage") or {}
            turn = Turn(
                index=turn_index,
                input_tokens=_as_int(usage.get("input_tokens")),
                output_tokens=_as_int(usage.get("output_tokens")),
                cache_read_input_tokens=_as_int(usage.get("cache_read_input_tokens")),
                cache_creation_input_tokens=_as_int(usage.get("cache_creation_input_tokens")),
            )
            for item in content:
                if isinstance(item, dict) and item.get("type") == "tool_use":
                    call = ToolCall(
                        index=len(traj.calls),
                        name=str(item.get("name", "unknown")),
                        tool_input=item.get("input") if isinstance(item.get("input"), dict) else {},
                        tool_use_id=str(item.get("id", "")),
                        turn=turn_index,
                        timestamp=str(obj.get("timestamp", "")),
                    )
                    traj.calls.append(call)
                    turn.tool_calls += 1
            traj.turns.append(turn)

        elif otype == "user" and isinstance(content, list):
            for item in content:
                if isinstance(item, dict) and item.get("type") == "tool_result":
                    tuid = str(item.get("tool_use_id", ""))
                    is_error = bool(item.get("is_error", False))
                    body = item.get("content")
                    chars = len(json.dumps(body)) if body is not None else 0
                    if tuid:
                        results[tuid] = (is_error, chars)

    # stitch results onto calls
    for call in traj.calls:
        if call.tool_use_id in results:
            is_error, chars = results[call.tool_use_id]
            call.is_error = is_error
            call.result_chars = chars
            call.has_result = True

    return traj
