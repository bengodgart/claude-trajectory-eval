---
type: Tech Stack
title: claude-trajectory-eval stack
description: 'Frameworks, storage and services claude-trajectory-eval runs on.'
runtime: 'Python 3.9 or newer'
framework: 'None. Standard library only.'
dependencies: 'None at runtime.'
build: 'setuptools. Installable, but it also runs straight from a clone.'
entry_point: 'cte, or python -m cte'
network: 'None. No API key, fully offline.'
tests: 'python -m unittest discover -s tests -v, 12 tests'
generated:
  by: claude-opus-5
  at: '2026-07-29T04:24:12+00:00'
status: stable
---

# Stack

* **Runtime**: Python 3.9 or newer.
* **Dependencies**: none. Standard library only.
* **Build backend**: setuptools, declared in `pyproject.toml`. The package is `cte`.
* **Entry point**: the `cte` console script, or `python -m cte` from a clone.
* **Input format**: Claude Code writes one JSON object per line to
  `~/.claude/projects/<project>/<session>.jsonl`. Assistant lines carry tool calls at
  `message.content[].tool_use` and token usage at `message.usage`; user lines carry results
  as `tool_result` with `is_error`.
* **Network**: none. No API key, no accounts, $0.
* **Tests**: `python -m unittest discover -s tests -v`, 12 tests, no dependencies.

## Notes

The tool reconstructs the ordered trajectory, stitches each result onto its call, and runs
deterministic scorers over it. Malformed lines are skipped rather than treated as fatal.

Thresholds are `--loop-min`, `--error-max`, `--correctness-min` and `--token-budget`. Reports
can be written with `--html` or `--md`.
