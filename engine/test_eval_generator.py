"""Tests for the deterministic evaluation set generator.

The test creates a minimal document inventory JSON (the shape produced by the
IntakeInterviewer) and runs ``engine.eval_generator.generate_eval_set``. It then
checks that:

* The resulting JSON file exists.
* It contains at least the required number of cases (20 by default).
* The case IDs are unique.
* The structure of a few representative cases matches the expected schema.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

# Import the function directly from the module under test.
from engine.eval_generator import generate_eval_set


class EvalGeneratorTests(unittest.TestCase):
    def setUp(self) -> None:
        # Create a temporary directory that will hold the mock inventory and the
        # generated eval set. ``tempfile.TemporaryDirectory`` cleans up automatically
        # after the test, but we keep a reference to the path for later use.
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp_dir.name)

        # Minimal document inventory – two documents, each with a couple of sections.
        self.inventory = {
            "documents": [
                {
                    "source": "HR_Leave_Policy.txt",
                    "sections": ["Annual Leave", "Sick Leave"],
                    "evidence": [
                        {"section": "Annual Leave", "sentences": ["Employees receive 20 days of paid annual leave each year.", "Annual leave requests require manager approval."]},
                        {"section": "Sick Leave", "sentences": ["Employees receive 10 days of paid sick leave each year.", "A medical certificate is required after two consecutive sick days."]},
                    ],
                },
                {
                    "source": "HR_Attendance_Policy.txt",
                    "sections": ["Working Hours", "Late Arrival"],
                    "evidence": [
                        {"section": "Working Hours", "sentences": ["Standard working hours are 9:00 AM to 6:00 PM, Monday to Friday.", "Employees must record attendance in the company system."]},
                        {"section": "Late Arrival", "sentences": ["Employees more than 15 minutes late are marked late.", "Attendance corrections must be submitted within three working days."]},
                    ],
                },
            ]
        }
        self.inventory_path = self.root / "document_inventory.json"
        with self.inventory_path.open("w", encoding="utf-8") as f:
            json.dump(self.inventory, f)

        self.output_path = self.root / "eval_set.json"

    def tearDown(self) -> None:
        # Clean up the temporary directory.
        self.tmp_dir.cleanup()

    def test_generate_eval_set_basic(self) -> None:
        # Run the generator with the temporary inventory.
        generate_eval_set(self.inventory_path, self.output_path, min_cases=20)

        # Verify the file was written.
        self.assertTrue(self.output_path.is_file(), "Eval set JSON was not created")

        with self.output_path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        # Basic sanity checks on the top‑level structure.
        self.assertIn("generated_by", data)
        self.assertIn("cases", data)
        cases = data["cases"]
        self.assertIsInstance(cases, list)
        self.assertGreaterEqual(len(cases), 20, "Less than 20 cases generated")

        # Ensure all IDs are unique.
        ids = [c["id"] for c in cases]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate case IDs found")

        # Spot‑check the first answerable case – it should contain the heading as the
        # expected answer and reference the source file.
        answerable = [c for c in cases if c["type"] == "answerable"]
        self.assertTrue(answerable, "No answerable cases generated")
        first = answerable[0]
        self.assertIn("expected_answer", first)
        self.assertIn("expected_sources", first)
        self.assertIsInstance(first["expected_sources"], list)

        # Verify that out‑of‑scope and edge case types exist.
        types = {c["type"] for c in cases}
        self.assertIn("out_of_scope", types)
        self.assertIn("edge", types)


if __name__ == "__main__":
    unittest.main()
