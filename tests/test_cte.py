"""Smoke + unit tests for claude-trajectory-eval. Stdlib unittest, no deps.

Run: python -m unittest discover -s tests -v
"""

import os
import sys
import unittest

# make the package importable when run from the repo root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cte.parser import parse_file
from cte.scorers import score_loops, score_tokens, score_errors
from cte.reference import load_reference, score_correctness
from cte.evaluate import evaluate, Thresholds

FIX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures")
SAMPLE = os.path.join(FIX, "sample_trajectory.jsonl")
REF = os.path.join(FIX, "sample_reference.json")


class TestParser(unittest.TestCase):
    def test_parses_all_tool_calls(self):
        traj = parse_file(SAMPLE)
        # 5 tool calls: Read, Read, Grep, Edit, Bash
        self.assertEqual(len(traj.calls), 5)
        self.assertEqual([c.name for c in traj.calls], ["Read", "Read", "Grep", "Edit", "Bash"])

    def test_session_id(self):
        self.assertEqual(parse_file(SAMPLE).session_id, "demo-session-001")

    def test_matches_error_result(self):
        traj = parse_file(SAMPLE)
        grep = next(c for c in traj.calls if c.name == "Grep")
        self.assertTrue(grep.is_error)
        read = traj.calls[0]
        self.assertTrue(read.has_result)
        self.assertFalse(read.is_error)

    def test_token_rollup(self):
        traj = parse_file(SAMPLE)
        # input = 100+120+130+140+150 = 640 ; output = 20+15+25+30+40 = 130
        self.assertEqual(traj.input_tokens, 640)
        self.assertEqual(traj.output_tokens, 130)
        # cache creation only on first turn = 500
        self.assertEqual(traj.cache_creation_tokens, 500)
        # billable = 640 + 130 + 500 = 1270
        self.assertEqual(traj.billable_tokens, 1270)


class TestScorers(unittest.TestCase):
    def test_loops_catch_duplicate_and_consecutive(self):
        traj = parse_file(SAMPLE)
        loops = score_loops(traj)
        self.assertEqual(loops.total_calls, 5)
        self.assertEqual(loops.duplicate_calls, 1)      # the second identical Read
        self.assertEqual(loops.consecutive_repeats, 1)  # it was back-to-back
        # penalty 2 / 5 -> score 60.0
        self.assertAlmostEqual(loops.score, 60.0, places=1)
        self.assertTrue(loops.offenders)                # Read shows up as an offender

    def test_error_rate(self):
        errors = score_errors(parse_file(SAMPLE))
        self.assertEqual(errors.error_calls, 1)
        self.assertEqual(errors.calls_with_result, 5)
        self.assertAlmostEqual(errors.error_rate, 0.2, places=3)

    def test_token_budget_gate(self):
        traj = parse_file(SAMPLE)
        under = score_tokens(traj, budget=2000)
        self.assertTrue(under.within_budget)
        over = score_tokens(traj, budget=1000)
        self.assertFalse(over.within_budget)
        # no budget -> no score
        self.assertIsNone(score_tokens(traj).score)


class TestReference(unittest.TestCase):
    def test_correctness_full_match(self):
        traj = parse_file(SAMPLE)
        ref = load_reference(REF)
        c = score_correctness(traj, ref)
        self.assertEqual(c.f1, 1.0)
        self.assertEqual(c.sequence_ratio, 1.0)
        self.assertEqual(c.forbidden_used, [])
        self.assertEqual(c.score, 100.0)

    def test_forbidden_penalty(self):
        traj = parse_file(SAMPLE)
        c = score_correctness(traj, {"expected_tools": ["Read"], "forbidden_tools": ["Bash"]})
        self.assertIn("Bash", c.forbidden_used)


class TestEvaluate(unittest.TestCase):
    def test_overall_fails_on_loops_and_errors(self):
        ev = evaluate(SAMPLE)
        # default thresholds: loop_min 80 (score 60 fails), error_max 0.10 (0.2 fails)
        self.assertFalse(ev.passed)
        self.assertTrue(any("loop score" in r for r in ev.reasons))
        self.assertTrue(any("error rate" in r for r in ev.reasons))

    def test_overall_passes_with_relaxed_thresholds(self):
        ev = evaluate(SAMPLE, thresholds=Thresholds(loop_min=50.0, error_max=0.5))
        self.assertTrue(ev.passed, msg=f"unexpected reasons: {ev.reasons}")

    def test_reference_adds_correctness(self):
        ev = evaluate(SAMPLE, reference_path=REF, thresholds=Thresholds(loop_min=50.0, error_max=0.5))
        self.assertIsNotNone(ev.correctness)
        self.assertEqual(ev.correctness.score, 100.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
