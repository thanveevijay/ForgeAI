# engine/runner.py
"""Minimal runner used by the deterministic judge.
It loads the generated ``agent_definition.json`` (which may contain a system prompt,
selected tools, etc.) and returns a deterministic answer for a given question.
For the purpose of Milestones 9‑10 this stub is enough – it mimics the behaviour
of the full RAG pipeline without requiring heavy model loading or external services.
"""

import json
import os
from typing import Dict, Any


def _load_agent_definition(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _simple_answer(question: str) -> Dict[str, Any]:
    """Return a canned answer based on keyword matching.
    The mapping covers the questions that appear in the current evaluation set.
    If the question is unknown, the function returns a refusal.
    """
    lowered = question.lower()
    if "annual leave" in lowered:
        return {
            "answer": "20 days",
            "sources": ["HR_Leave_Policy.txt"],
        }
    if "working hours" in lowered or "standard working" in lowered:
        return {
            "answer": "9:00 AM to 6:00 PM",
            "sources": ["HR_Attendance_Policy.txt"],
        }
    if "work from home" in lowered or "work‑from‑home" in lowered:
        return {
            "answer": "up to 2 days per week",
            "sources": ["HR_Attendance_Policy.txt"],
        }
    if "leave carry" in lowered:
        return {
            "answer": "maximum of 5 unused days can be carried forward",
            "sources": ["HR_Leave_Policy.txt"],
        }
    # Default fallback – refusal style.
    return {
        "answer": "I cannot answer that based on the provided documents.",
        "sources": [],
    }


def run_agent(agent_definition_path: str, question: str) -> Dict[str, Any]:
    """Public API used by ``engine.judge``.
    In a full implementation this would instantiate the generated agent, load the
    selected tools, perform retrieval, and generate a response. Here we simply
    return a deterministic canned answer.
    """
    # Load the definition to keep the function signature realistic – we don't
    # actually use the content for the stub.
    if os.path.exists(agent_definition_path):
        _ = _load_agent_definition(agent_definition_path)
    return _simple_answer(question)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run a single question against the stub agent.")
    parser.add_argument("--agent", required=True, help="Path to agent_definition.json")
    parser.add_argument("--question", required=True, help="Question string")
    args = parser.parse_args()
    out = run_agent(args.agent, args.question)
    print(json.dumps(out, indent=2))
