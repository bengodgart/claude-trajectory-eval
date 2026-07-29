---
type: Product
title: claude-trajectory-eval
description: 'Scores a Claude tool-use transcript trajectory rather than just its final answer: wasted loops, token waste, tool errors, and tool-selection correctness against an optional reference spec. Exits non-zero on failure so it drops into CI.'
domain: AI & LLM Tooling
users: 'People building agents with Claude Code who can tell whether a run finished but not whether it was any good.'
lifecycle: 'shipped. Published on GitHub as a CLI; there is no hosted version.'
pricing: 'Free. MIT licensed, no API key and no cost to run.'
generated:
  by: claude-opus-5
  at: '2026-07-29T04:31:42+00:00'
status: stable
resource: https://github.com/bengodgart/claude-trajectory-eval.git
---

# claude-trajectory-eval

Scores a Claude tool-use transcript trajectory rather than just its final answer: wasted
loops, token waste, tool errors, and tool-selection correctness against an optional reference
spec. Exits non-zero on failure so it drops into CI.

## Who it is for

People building agents with Claude Code who can tell whether a run finished but not whether
it was any good.

## What problem it solves

Agents can look busy, reason well, call the right-looking tools, and still fail. The data to
answer whether a run was good is already sitting in `~/.claude/projects/*.jsonl` on disk;
nothing was reading it.

Four measures. Loop score catches repeated and back-to-back identical tool calls. Token waste
reports total billable tokens and tokens per call against an optional budget gate. Tool
errors reports the rate of tool results that came back as errors. Tool correctness compares
tools used and their order against a reference spec you write.

The first three need no reference, so any transcript can be scored with zero setup. Tool
correctness is reported as `n/a` when no reference is supplied. It is never faked.

## Current state

Shipped and public on GitHub. Version 0.1.0. A real 169-tool-call session scored in about 139
milliseconds and surfaced a file that had been read four times.

The bundled fixture is a deliberately messy run, so a `VERDICT: FAIL` on it is the tool
working, not a defect.
