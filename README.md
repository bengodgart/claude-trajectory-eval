# claude-trajectory-eval

**Score a Claude agent's *trajectory*, not just its final answer.** Point it at a Claude Code / Claude tool-use transcript and it tells you where the agent wasted loops, burned tokens, hit tool errors, or strayed from the tools it should have used.

Agents can look busy, reason well, call the right-looking tools, and still fail. Most people only know whether a run *finished*, not whether it was any good. The data to answer that is already sitting in `~/.claude/projects/*.jsonl` on your disk. This reads it. No API key, no network, no accounts, $0.

```
$ python -m cte score ~/.claude/projects/myproj/session.jsonl

VERDICT: PASS
  loop score            95.3  (>= 80.0 to pass)
Loops
  total tool calls    169
  duplicate calls     7
  worst offenders:
    4x  Read::{"file_path": ".../e2e/shots/04-inbox.png"}   <- same screenshot read four times
Tokens
  billable (input + output + cache-creation) 7,944,450
  tokens per call     47008.6
Errors
  error rate          7.7%
```

That real 169-tool-call session scored in **139 ms** and surfaced a file that was read four times. That is the kind of wasted loop you never notice by eye.

## Quickstart (3 commands)

```bash
git clone https://github.com/bengodgart/claude-trajectory-eval
cd claude-trajectory-eval
python -m cte score fixtures/sample_trajectory.jsonl
```

The fixture is a deliberately messy run, so expect `VERDICT: FAIL` with the reasons listed. That is the tool working.

Then point it at one of your own transcripts under `~/.claude/projects/`. Python 3.9+ (standard library only, nothing to install).

## What it measures

| Score | What it catches | Needs a reference? |
|---|---|---|
| **Loop score** | repeated / back-to-back identical tool calls (thrash) | no |
| **Token waste** | total billable tokens and tokens-per-call, with an optional budget gate | no |
| **Tool errors** | tool results that came back as errors | no |
| **Tool correctness** | tools used / ordered vs a reference spec you write for a task | optional |

The three no-reference scores mean you can score any transcript with zero setup. Tool correctness is reported as `n/a` when you do not supply a reference. It is never faked.

## Use it as a CI gate

`cte score` exits `0` on PASS and `1` on FAIL, so it drops straight into CI to stop a regression in how your agent behaves:

```bash
python -m cte score run.jsonl --token-budget 500000 --loop-min 85 --error-max 0.05
```

Thresholds: `--loop-min`, `--error-max`, `--correctness-min`, `--token-budget`. Add `--html report.html` or `--md report.md` for a shareable report.

## Reference spec (optional)

A small JSON file describing what a good run should look like for one task:

```json
{
  "expected_tools": ["Read", "Edit", "Bash"],
  "expected_sequence": ["Read", "Edit", "Bash"],
  "forbidden_tools": ["WebSearch"]
}
```

`cte score run.jsonl --reference spec.json` then reports tool precision/recall/F1, an ordering ratio, and flags any forbidden-tool use.

## Why I built it

I have built dozens of agents with Claude Code and realized I could not measure a single one's trajectory, only whether it finished. The one thing every AI-engineering role rewards ("deployed, evaluated, and improved a system people use") was the one thing my own toolkit could not show. The transcripts were on disk the whole time; nobody had built the reader. So I did.

## How it works

Claude Code writes one JSON object per line to `~/.claude/projects/<project>/<session>.jsonl`. Assistant lines carry the tool calls (`message.content[].tool_use`) and token usage (`message.usage`); user lines carry the results (`tool_result`, with `is_error`). `cte` reconstructs the ordered trajectory, stitches each result onto its call, and runs deterministic scorers over it. Malformed lines are skipped, never fatal.

## Tests

```bash
python -m unittest discover -s tests -v   # 12 tests, no dependencies
```

## License

MIT. See [LICENSE](LICENSE).
