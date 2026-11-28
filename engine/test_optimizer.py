"""Regression check for retaining the highest-scoring optimizer checkpoint."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine.optimizer import optimize


def report(passed: int, cases: list[dict]) -> dict:
    cases = [{"question": "sample", "grounded": True, "correct": True, "refusal_correct": True, **case} for case in cases]
    return {"summary": {"total_cases": 2, "passed": passed, "passed_pct": passed * 50, "grounded": passed, "correct": passed, "refusal_correct": 2}, "cases": cases}


class OptimizerTests(unittest.TestCase):
    def test_restores_best_agent_and_scorecard_after_regression(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report_path = root / "initial.json"
            eval_path = root / "eval.json"
            agent_path = root / "agent.json"
            initial = report(0, [{"id": "x", "failure_category": "retrieval_miss"}])
            report_path.write_text(json.dumps(initial), encoding="utf-8")
            eval_path.write_text("[]", encoding="utf-8")
            agent_path.write_text(json.dumps({"retrieval": {"top_k": 2}, "system_prompt": "answer"}), encoding="utf-8")
            best = report(2, [{"id": "x", "failure_category": "prompt_defect"}])
            worse = report(1, [{"id": "x", "failure_category": "retrieval_miss"}])
            with patch("engine.optimizer.judge", side_effect=[best, worse]):
                result = optimize(str(report_path), str(agent_path), eval_set_path=str(eval_path), out_dir=str(root), max_iterations=2)
            saved_agent = json.loads(Path(result["final_agent_def_path"]).read_text(encoding="utf-8"))
            saved_report = json.loads(Path(result["final_report_path"]).read_text(encoding="utf-8"))
            log = json.loads(Path(result["log_path_json"]).read_text(encoding="utf-8"))
            self.assertEqual(saved_agent["retrieval"]["top_k"], 4)
            self.assertEqual(saved_report["summary"]["passed"], 2)
            self.assertEqual(log["best_iteration"], 1)


if __name__ == "__main__":
    unittest.main()
