# PRD — claude-trajectory-eval (cte)

**One-liner (from brief 01):** A free open-source harness that replays a Claude tool-use / Claude Code subagent transcript and scores the agent's trajectory — tool-selection correctness, wasted-loop detection, and token waste — for anyone building Claude agents who can't currently measure whether the agent actually worked well, only whether it finished.

**Usefulness (from brief 01):** "Agents can look busy, reason intelligently, call the right-looking tools, and still fail" — evaluating the trajectory (not just the final output) is a live 2026 problem with no easy Claude-specific starter. The data is already on disk in `~/.claude/projects/*.jsonl`, so a builder points the tool at a real transcript and gets an answer in minutes with zero API spend.

## v1 scope (capped)

1. Parse a Claude tool-use transcript (`.jsonl`) into a trajectory: ordered tool calls + args + per-turn token counts, matched to their tool results (including errors).
2. Three deterministic scorers, no API needed:
   - **tool-selection correctness** — against an optional small reference spec (expected tool set and/or ordered sequence). Absent a reference, this scorer is reported as `n/a`, never faked.
   - **wasted-loop detection** — repeated identical / near-identical tool calls.
   - **token-waste** — total tokens and tokens-per-tool-call, with an optional budget gate.
3. One output: a scores table + a per-step timeline, written to a committed report (text always; `--md` and `--html` optional), with pass/fail thresholds visible.
4. A README that opens with a demo GIF/screenshot and a "run in 30 seconds" block.

## Non-goals (NOT v1 — expansion paths, parked)

- Hosted dashboard, accounts, live-monitoring service, storing anyone's transcripts.
- Multi-provider support (Claude only — that is the point).
- A "pro" tier or any billing.
- Red-team / adversarial-trajectory mode (v2).
- More than the single optional, off-by-default LLM-judge scorer (LLM judge itself is v2; v1 is fully deterministic).

## Demo path (stranger sees value in under 2 minutes)

Clone → `python -m cte score <a .jsonl transcript>` → see a scores table (loop score, token stats, tool counts, errors) + a timeline, printed in seconds, at $0. With a real `~/.claude/projects/*.jsonl`, they score their own agent immediately. `python -m cte score fixtures/... --html report.html` writes a shareable report.

## Done when

- The CLI scores a real local transcript and emits the report in under 2 minutes on a fresh clone.
- The wasted-loop and token-waste numbers match a hand-checked spot example (paste the check).
- README opens with a visual + a result number; no em-dashes in user-facing copy.
- Public repo, MIT-licensed, runs at $0 with no network calls; smoke tests pass.
