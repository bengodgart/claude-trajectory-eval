---
type: Playbook
title: Run claude-trajectory-eval locally
description: 'How to score a Claude transcript trajectory on a dev machine, and gate CI on it.'
generated:
  by: claude-opus-5
  at: '2026-07-29T04:24:12+00:00'
status: stable
---

# Steps

Python 3.9 or newer. Standard library only, so there is nothing to install.

1. `git clone https://github.com/bengodgart/claude-trajectory-eval`
2. `cd claude-trajectory-eval`
3. `python -m cte score fixtures/sample_trajectory.jsonl`

Then point it at one of your own transcripts under `~/.claude/projects/`.

## Use it as a CI gate

`cte score` exits 0 on PASS and 1 on FAIL:

```
python -m cte score run.jsonl --token-budget 500000 --loop-min 85 --error-max 0.05
```

## Optional reference spec

A small JSON file describing what a good run looks like for one task:

```json
{
  "expected_tools": ["Read", "Edit", "Bash"],
  "expected_sequence": ["Read", "Edit", "Bash"],
  "forbidden_tools": ["WebSearch"]
}
```

Pass it with `--reference spec.json` to get tool precision, recall and F1, an ordering ratio,
and a flag on any forbidden-tool use.

## Tests

```
python -m unittest discover -s tests -v   # 12 tests, no dependencies
```

## Common failures

* **The bundled fixture FAILs on purpose.** It is a deliberately messy run. A `VERDICT: FAIL`
  there means the tool works.
* **Tool correctness reads `n/a` without a reference spec.** That is deliberate. It is never
  faked with a default.
