# engine/test_judge.py
"""Tests for the deterministic judge implementation.
These tests use a mock agent runner to avoid invoking the full RAG pipeline.
"""

import json
import os
import tempfile
import unittest
from unittest import mock

# Import the judge module (relative import works when tests run from project root)
from engine import judge


class FakeAgent:
    """Simple fake agent that returns pre‑defined answers for given questions.
    The mapping is passed at construction time.
    """
    def __init__(self, mapping):
        self.mapping = mapping

    def run(self, question: str):
        # Return a dict with ``answer`` and ``sources`` keys.
        return self.mapping.get(question, {"answer": "", "sources": []})


class JudgeTests(unittest.TestCase):
    def setUp(self):
        # Create a temporary directory for eval set and agent definition files.
        self.tmpdir = tempfile.TemporaryDirectory()
        self.eval_path = os.path.join(self.tmpdir.name, "eval_set.json")
        self.agent_def_path = os.path.join(self.tmpdir.name, "agent_definition.json")

        # Sample evaluation set with two cases.
        eval_data = [
            {
                "question": "What is the annual leave entitlement?",
                "expected_answer": "20 days",
                "expected_sources": ["HR_Leave_Policy.txt"],
            },
            {
                "question": "When does the work day start?",
                "expected_answer": "9:00 AM",
                "expected_sources": ["HR_Attendance_Policy.txt"],
            },
        ]
        with open(self.eval_path, "w", encoding="utf-8") as f:
            json.dump(eval_data, f, indent=2)

        # Minimal agent definition – content is irrelevant for the fake runner.
        with open(self.agent_def_path, "w", encoding="utf-8") as f:
            json.dump({"name": "fake-agent"}, f)

        # Define fake answers.
        self.fake_answers = {
            "What is the annual leave entitlement?": {
                "answer": "20 days",
                "sources": ["HR_Leave_Policy.txt"],
            },
            "When does the work day start?": {
                "answer": "I cannot answer that.",
                "sources": [],
            },
        }
        self.fake_agent = FakeAgent(self.fake_answers)

    def tearDown(self):
        self.tmpdir.cleanup()

    @mock.patch("engine.judge._run_agent_on_question")
    def test_judge_evaluates_correct_and_incorrect_cases(self, mock_run):
        # Patch the internal runner to use our fake agent.
        mock_run.side_effect = lambda def_path, q: self.fake_agent.run(q)

        report = judge.judge(self.eval_path, self.agent_def_path)
        self.assertIn("cases", report)
        self.assertEqual(len(report["cases"]), 2)

        # Case 1 should be grounded, correct, not refused.
        c1 = report["cases"][0]
        self.assertTrue(c1["grounded"])
        self.assertTrue(c1["correct"])
        self.assertFalse(c1["refused"])

        # Case 2 should be not grounded, not correct, and refused detection.
        c2 = report["cases"][1]
        self.assertFalse(c2["grounded"])
        self.assertFalse(c2["correct"])
        self.assertTrue(c2["refused"])

        # Summary percentages should reflect the two cases.
        summary = report["summary"]
        self.assertEqual(summary["total_cases"], 2)
        self.assertEqual(summary["grounded"], 1)
        self.assertEqual(summary["correct"], 1)
        self.assertEqual(summary["refused"], 1)

if __name__ == "__main__":
    unittest.main()
