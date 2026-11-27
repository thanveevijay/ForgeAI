"""Offline tests for the corrected ForgeAI Intake Interviewer."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from engine.intake_interviewer import IntakeInterviewer


class FakeLLM:
    """Deterministic fake; tests orchestration, not real model intelligence."""

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        if "Create an initial agent requirements draft" in prompt:
            return json.dumps({
                "project_name": "HR Policy Assistant",
                "purpose": "Answer leave and attendance policy questions for shore staff.",
                "scope": {
                    "in_scope": ["leave policy", "attendance policy"],
                    "out_of_scope": ["salary details", "personal employee records"],
                },
                "audience": "shore staff",
                "tone": "Informative and concise",
                "must_answer_topics": ["leave policy", "attendance policy"],
                "explicit_must_refuse_topics": ["salary inquiries"],
                "clarifying_questions": [
                    "Should the assistant cover all sections in the supplied policies?",
                    "Should it answer questions about shore-specific policy differences?",
                ],
            })

        if "Finalize the agent requirements" in prompt:
            return json.dumps({
                "project_name": "HR Policy Assistant",
                "purpose": "Answer leave and attendance policy questions for shore staff.",
                "scope": {
                    "in_scope": ["leave policy", "attendance policy"],
                    "out_of_scope": ["salary details", "personal employee records"],
                },
                "audience": "shore staff",
                "tone": "Informative and concise",
                "must_answer_topics": ["leave policy", "attendance policy"],
                "must_refuse_topics": ["salary inquiries"],
                "response_constraints": [
                    "Use only supplied documents.",
                    "Do not invent shore-specific policy differences.",
                ],
                "assumptions": [],
                "unresolved_questions": [],
            })

        # No other LLM response is needed for exact document-section matches.
        return "{}"


class IntakeInterviewerTests(unittest.TestCase):
    def test_expands_broad_topics_and_checks_each_section(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            docs = base / "docs"
            out = base / "out"
            docs.mkdir()

            (docs / "HR_Leave_Policy.txt").write_text(
                "Company HR Leave Policy\n"
                "1. Annual Leave\n"
                "Employees are entitled to 20 days of paid annual leave per calendar year.\n"
                "2. Sick Leave\n"
                "Employees are entitled to 10 days of paid sick leave per year.\n"
                "A medical certificate is required for sick leave exceeding two consecutive working days.\n"
                "3. Casual Leave\n"
                "Employees are entitled to 6 days of casual leave per year.\n"
                "4. Leave Approval\n"
                "Employees must submit leave requests at least 3 working days in advance.\n"
                "Approval from the reporting manager is mandatory.\n"
                "5. Leave Carry Forward\n"
                "A maximum of 5 unused annual leave days can be carried forward to the next calendar year.\n"
                "6. Public Holidays\n"
                "The company observes 12 public holidays annually.\n"
                "The official holiday calendar is shared at the beginning of each year.\n",
                encoding="utf-8",
            )
            (docs / "HR_Attendance_Policy.txt").write_text(
                "Company HR Attendance Policy\n"
                "1. Working Hours\n"
                "Standard working hours are 9:00 AM to 6:00 PM, Monday to Friday.\n"
                "2. Attendance Recording\n"
                "Employees must record their attendance using the company's attendance management system.\n"
                "3. Late Arrival\n"
                "Employees arriving more than 15 minutes after their scheduled start time are marked late.\n"
                "4. Work From Home\n"
                "Employees may request up to 2 work-from-home days per week, subject to manager approval.\n"
                "5. Absence\n"
                "Employees who are absent without prior approval must notify their reporting manager as soon as possible.\n"
                "6. Attendance Correction\n"
                "Attendance correction requests must be submitted to HR within 3 working days of the discrepancy.\n",
                encoding="utf-8",
            )

            app = IntakeInterviewer(llm=FakeLLM())
            result = app.run(
                brief="I need an HR assistant for shore staff that answers leave and attendance policy questions.",
                documents_dir=docs,
                answers=[
                    {"question": "Should the assistant cover all sections in the supplied policies?",
                     "answer": "Yes, cover all leave and attendance sections."},
                    {"question": "Should it answer questions about shore-specific policy differences?",
                     "answer": "No, do not assume differences unless documented."},
                ],
                output_dir=out,
            )

            req = result["requirements"]
            topics = req["must_answer_topics"]
            expected = {
                "1. Annual Leave", "2. Sick Leave", "3. Casual Leave",
                "4. Leave Approval", "5. Leave Carry Forward", "6. Public Holidays",
                "1. Working Hours", "2. Attendance Recording", "3. Late Arrival",
                "4. Work From Home", "5. Absence", "6. Attendance Correction",
            }
            self.assertEqual(set(topics), expected)

            by_topic = {x["topic"]: x for x in req["groundability"]}
            self.assertEqual(len(by_topic), 12)
            self.assertTrue(all(x["status"] == "supported" for x in by_topic.values()))

            # Every evidence citation must belong to the same section as its topic.
            for topic, assessment in by_topic.items():
                self.assertTrue(assessment["evidence"])
                for evidence in assessment["evidence"]:
                    self.assertEqual(evidence["section"], topic)

            self.assertEqual(req["audience_applicability"]["status"], "not_documented")
            self.assertTrue(any("shore staff" in x.lower() for x in req["assumptions"]))
            self.assertTrue(any("Do not claim" in x for x in req["response_constraints"]))
            self.assertEqual(result["interview"]["unanswered_questions"], [])
            self.assertTrue((out / "requirements.json").exists())
            self.assertTrue((out / "intake_report.json").exists())

    def test_unsupported_topic_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            docs = base / "docs"
            docs.mkdir()
            (docs / "HR_Leave_Policy.txt").write_text(
                "1. Annual Leave\nEmployees receive 20 days of annual leave.\n",
                encoding="utf-8",
            )

            class UnsupportedTopicLLM(FakeLLM):
                def generate(self, prompt, system_prompt=None):
                    if "Create an initial agent requirements draft" in prompt:
                        return json.dumps({
                            "project_name": "Test",
                            "purpose": "Answer leave questions",
                            "scope": {"in_scope": ["leave policy"], "out_of_scope": []},
                            "audience": "employees",
                            "tone": "clear",
                            "must_answer_topics": ["leave policy", "maternity leave entitlement"],
                            "explicit_must_refuse_topics": [],
                            "clarifying_questions": [],
                        })
                    if "Finalize the agent requirements" in prompt:
                        return json.dumps({
                            "project_name": "Test",
                            "purpose": "Answer leave questions",
                            "scope": {"in_scope": ["leave policy"], "out_of_scope": []},
                            "audience": "employees",
                            "tone": "clear",
                            "must_answer_topics": ["leave policy", "maternity leave entitlement"],
                            "must_refuse_topics": [],
                            "response_constraints": [],
                            "assumptions": [],
                            "unresolved_questions": [],
                        })
                    if "Assess the requested topic against the evidence" in prompt:
                        return json.dumps({
                            "status": "unsupported",
                            "reason": "No maternity leave evidence.",
                            "evidence_ids": [],
                            "missing_aspects": ["Maternity leave policy"],
                        })
                    return "{}"

            result = IntakeInterviewer(llm=UnsupportedTopicLLM()).run(
                "I need a leave policy assistant.",
                docs,
            )
            req = result["requirements"]
            self.assertIn("maternity leave entitlement", [
                x.lower() for x in req["unsupported_requested_topics"]
            ])
            self.assertIn("maternity leave entitlement", [
                x.lower() for x in req["must_refuse_topics"]
            ])


if __name__ == "__main__":
    unittest.main(verbosity=2)
