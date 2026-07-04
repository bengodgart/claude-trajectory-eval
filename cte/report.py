"""Render an Evaluation to plain text, Markdown, or a self-contained HTML report."""

from __future__ import annotations

import html

from .evaluate import Evaluation


def _verdict_word(passed: bool) -> str:
    return "PASS" if passed else "FAIL"


def _na(value) -> str:
    return "n/a" if value is None else str(value)


def render_text(ev: Evaluation) -> str:
    lines: list[str] = []
    lines.append("Claude trajectory eval")
    lines.append(f"session: {ev.session_id}")
    lines.append("")
    lines.append(f"VERDICT: {_verdict_word(ev.passed)}")
    if ev.reasons:
        for r in ev.reasons:
            lines.append(f"  - {r}")
    lines.append("")

    lines.append("Scores")
    lines.append(f"  loop score          {ev.loops.score:>6}  (>= {ev.thresholds.loop_min} to pass)")
    if ev.correctness is not None:
        lines.append(f"  tool correctness    {ev.correctness.score:>6}  (>= {ev.thresholds.correctness_min} to pass)")
    else:
        lines.append("  tool correctness       n/a  (no reference spec given)")
    if ev.tokens.score is not None:
        lines.append(f"  token score         {ev.tokens.score:>6}  (budget {ev.tokens.budget})")
    else:
        lines.append("  token score            n/a  (no --token-budget given)")
    lines.append("")

    lines.append("Loops")
    lines.append(f"  total tool calls    {ev.loops.total_calls}")
    lines.append(f"  duplicate calls     {ev.loops.duplicate_calls}")
    lines.append(f"  back-to-back repeats {ev.loops.consecutive_repeats}")
    if ev.loops.offenders:
        lines.append("  worst offenders:")
        for sig, count in ev.loops.offenders:
            short = sig if len(sig) <= 90 else sig[:87] + "..."
            lines.append(f"    {count}x  {short}")
    lines.append("")

    t = ev.tokens
    lines.append("Tokens")
    lines.append(f"  input               {t.input_tokens}")
    lines.append(f"  output              {t.output_tokens}")
    lines.append(f"  cache creation      {t.cache_creation_tokens}")
    lines.append(f"  cache read          {t.cache_read_tokens}")
    lines.append(f"  billable (in+out+cache-create) {t.billable_tokens}")
    lines.append(f"  tokens per call     {t.tokens_per_call}")
    lines.append("")

    e = ev.errors
    lines.append("Errors")
    lines.append(f"  calls with a result {e.calls_with_result}")
    lines.append(f"  error results       {e.error_calls}")
    lines.append(f"  error rate          {e.error_rate:.1%}  (<= {ev.thresholds.error_max:.0%} to pass)")
    lines.append("")

    lines.append("Tool usage")
    for name, count in ev.tool_counts:
        lines.append(f"  {count:>4}  {name}")
    if ev.correctness is not None:
        c = ev.correctness
        lines.append("")
        lines.append("Reference match")
        lines.append(f"  precision {_na(c.precision)}  recall {_na(c.recall)}  f1 {_na(c.f1)}")
        lines.append(f"  sequence ratio {_na(c.sequence_ratio)}")
        if c.forbidden_used:
            lines.append(f"  forbidden tools used: {', '.join(c.forbidden_used)}")
    return "\n".join(lines)


def render_markdown(ev: Evaluation) -> str:
    md: list[str] = []
    md.append(f"# Claude trajectory eval report")
    md.append("")
    md.append(f"**Session:** `{ev.session_id}`  ")
    md.append(f"**Verdict:** {'PASS' if ev.passed else 'FAIL'}")
    md.append("")
    if ev.reasons:
        md.append("Failing checks:")
        for r in ev.reasons:
            md.append(f"- {r}")
        md.append("")
    md.append("## Scores")
    md.append("")
    md.append("| Score | Value | Pass rule |")
    md.append("|---|---|---|")
    md.append(f"| Loop score | {ev.loops.score} | >= {ev.thresholds.loop_min} |")
    corr = "n/a (no reference)" if ev.correctness is None else str(ev.correctness.score)
    md.append(f"| Tool correctness | {corr} | >= {ev.thresholds.correctness_min} |")
    tok = "n/a (no budget)" if ev.tokens.score is None else str(ev.tokens.score)
    md.append(f"| Token score | {tok} | budget {ev.tokens.budget} |")
    md.append(f"| Error rate | {ev.errors.error_rate:.1%} | <= {ev.thresholds.error_max:.0%} |")
    md.append("")
    md.append("## Loops")
    md.append("")
    md.append(f"- Total tool calls: **{ev.loops.total_calls}**")
    md.append(f"- Duplicate calls: **{ev.loops.duplicate_calls}**")
    md.append(f"- Back-to-back repeats: **{ev.loops.consecutive_repeats}**")
    if ev.loops.offenders:
        md.append("")
        md.append("Worst offenders:")
        for sig, count in ev.loops.offenders:
            short = sig if len(sig) <= 100 else sig[:97] + "..."
            md.append(f"- `{count}x` {short}")
    md.append("")
    md.append("## Tokens")
    md.append("")
    t = ev.tokens
    md.append(f"- Billable (input + output + cache-creation): **{t.billable_tokens}**")
    md.append(f"- Input {t.input_tokens} / Output {t.output_tokens} / Cache-create {t.cache_creation_tokens} / Cache-read {t.cache_read_tokens}")
    md.append(f"- Tokens per call: **{t.tokens_per_call}**")
    md.append("")
    md.append("## Tool usage")
    md.append("")
    for name, count in ev.tool_counts:
        md.append(f"- {name}: {count}")
    return "\n".join(md)


def render_html(ev: Evaluation) -> str:
    """Self-contained dark HTML report, no external assets."""
    ok = ev.passed
    badge_color = "#22c55e" if ok else "#ef4444"
    reasons_html = ""
    if ev.reasons:
        items = "".join(f"<li>{html.escape(r)}</li>" for r in ev.reasons)
        reasons_html = f'<ul class="reasons">{items}</ul>'

    offenders_html = ""
    if ev.loops.offenders:
        rows = "".join(
            f"<tr><td class='num'>{count}x</td><td><code>{html.escape(sig if len(sig)<=120 else sig[:117]+'...')}</code></td></tr>"
            for sig, count in ev.loops.offenders
        )
        offenders_html = f"<h3>Worst offenders</h3><table>{rows}</table>"

    tools_rows = "".join(
        f"<tr><td class='num'>{count}</td><td>{html.escape(name)}</td></tr>"
        for name, count in ev.tool_counts
    )

    corr_row = ""
    if ev.correctness is not None:
        c = ev.correctness
        corr_row = (
            f"<tr><td>Tool correctness</td><td class='num'>{c.score}</td>"
            f"<td>&ge; {ev.thresholds.correctness_min}</td></tr>"
        )
    else:
        corr_row = "<tr><td>Tool correctness</td><td class='num'>n/a</td><td>no reference</td></tr>"

    tok_cell = "n/a" if ev.tokens.score is None else str(ev.tokens.score)
    t = ev.tokens

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Claude trajectory eval report</title>
<style>
  body{{margin:0;background:#0f172a;color:#e2e8f0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;line-height:1.6;}}
  .wrap{{max-width:820px;margin:0 auto;padding:32px 20px 64px;}}
  h1{{font-size:1.6rem;margin:0 0 4px;}}
  h2{{font-size:1.15rem;border-bottom:1px solid #334155;padding-bottom:.3em;margin:1.8em 0 .5em;color:#fff;}}
  h3{{font-size:1rem;color:#cbd5e1;margin:1.2em 0 .4em;}}
  .sub{{color:#94a3b8;font-size:.9rem;}}
  .badge{{display:inline-block;font-weight:700;color:#0f172a;background:{badge_color};padding:4px 14px;border-radius:20px;font-size:.95rem;}}
  table{{width:100%;border-collapse:collapse;margin:8px 0;font-size:.9rem;}}
  td,th{{padding:7px 10px;border-bottom:1px solid #334155;text-align:left;}}
  td.num{{text-align:right;font-variant-numeric:tabular-nums;color:#94a3b8;white-space:nowrap;}}
  code{{background:#243349;padding:1px 6px;border-radius:5px;font-size:.82em;color:#cbd5e1;word-break:break-all;}}
  ul.reasons{{background:rgba(239,68,68,.1);border:1px solid #ef4444;border-radius:8px;padding:10px 10px 10px 28px;}}
  .accent{{color:#38bdf8;}}
</style></head><body><div class="wrap">
<h1>Claude trajectory eval</h1>
<p class="sub">session <code>{html.escape(ev.session_id)}</code></p>
<p><span class="badge">{'PASS' if ok else 'FAIL'}</span></p>
{reasons_html}
<h2>Scores</h2>
<table>
<tr><th>Score</th><th class="num">Value</th><th>Pass rule</th></tr>
<tr><td>Loop score</td><td class="num">{ev.loops.score}</td><td>&ge; {ev.thresholds.loop_min}</td></tr>
{corr_row}
<tr><td>Token score</td><td class="num">{tok_cell}</td><td>budget {ev.tokens.budget}</td></tr>
<tr><td>Error rate</td><td class="num">{ev.errors.error_rate:.1%}</td><td>&le; {ev.thresholds.error_max:.0%}</td></tr>
</table>
<h2>Loops</h2>
<table>
<tr><td>Total tool calls</td><td class="num">{ev.loops.total_calls}</td></tr>
<tr><td>Duplicate calls</td><td class="num">{ev.loops.duplicate_calls}</td></tr>
<tr><td>Back-to-back repeats</td><td class="num">{ev.loops.consecutive_repeats}</td></tr>
</table>
{offenders_html}
<h2>Tokens</h2>
<table>
<tr><td>Billable (input + output + cache-creation)</td><td class="num">{t.billable_tokens}</td></tr>
<tr><td>Input</td><td class="num">{t.input_tokens}</td></tr>
<tr><td>Output</td><td class="num">{t.output_tokens}</td></tr>
<tr><td>Cache creation</td><td class="num">{t.cache_creation_tokens}</td></tr>
<tr><td>Cache read</td><td class="num">{t.cache_read_tokens}</td></tr>
<tr><td>Tokens per call</td><td class="num">{t.tokens_per_call}</td></tr>
</table>
<h2>Tool usage</h2>
<table>{tools_rows}</table>
<p class="sub" style="margin-top:32px">Generated by <span class="accent">claude-trajectory-eval</span>, deterministic and offline.</p>
</div></body></html>"""
