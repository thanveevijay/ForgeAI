# engine/judge.py
"""Judge module for evaluating agent answers against the evaluation set.
Implements deterministic scoring and optional LLM‑based fallback.
"""

import json
import os
import re
from typing import List, Dict, Any

# Helper functions -------------------------------------------------------------

def _normalize(text: str) -> str:
    """Normalize text for deterministic comparison.
    Lower‑case, strip surrounding whitespace, collapse multiple spaces.
    """
    return re.sub(r"\s+", " ", text.strip().lower())


def _load_eval_set(path: str) -> List[Dict[str, Any]]:
    """Load the evaluation set JSON.
    Expected format: list of objects with keys:
      - question (str)
      - expected_answer (str)
      - expected_sources (list[str])
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Eval set should be a list of cases")
    return data


def _run_agent_on_question(agent_definition_path: str, question: str) -> Dict[str, Any]:
    """Execute the generated agent on a single question.
    This is a lightweight placeholder that imports the runner and executes the
    agent definition.  The real implementation lives in ``engine/runner.py`` –
    we simply reuse it if available.
    """
    # Import inside function to avoid circular imports at module load time.
    from .runner import run_agent

    # ``run_agent`` returns a dict with at least ``answer`` and ``sources``.
    return run_agent(agent_definition_path, question)


def _evaluate_case(agent_answer: str, agent_sources: List[str], expected_answer: str, expected_sources: List[str]) -> Dict[str, bool]:
    """Deterministically evaluate a single case.
    Returns a dict with boolean flags:
      - grounded: at least one expected source appears in ``agent_sources``
      - correct: normalized answer matches expected answer
      - refused: agent explicitly refused (answer contains "I cannot answer" etc.)
    """
    grounded = any(src in agent_sources for src in expected_sources)
    correct = _normalize(agent_answer) == _normalize(expected_answer)
    refused = bool(re.search(r"\b(can not|cannot|refuse|not able)\b", agent_answer, re.IGNORECASE))
    return {"grounded": grounded, "correct": correct, "refused": refused}


def judge(eval_set_path: str, agent_definition_path: str, *, llm_fallback: bool = False) -> Dict[str, Any]:
    """Run the full judging process.

    Parameters
    ----------
    eval_set_path: path to the JSON evaluation set.
    agent_definition_path: path to the generated agent definition JSON.
    llm_fallback: If True, invoke an LLM to double‑check answers when the
        deterministic check fails.  The LLM client is optional and may not be
        available in all environments.
    """
    cases = _load_eval_set(eval_set_path)
    results = []
    for case in cases:
        q = case["question"]
        expected_answer = case.get("expected_answer", "")
        expected_sources = case.get("expected_sources", [])
        # Run the agent (may raise if runner not ready).
        agent_out = _run_agent_on_question(agent_definition_path, q)
        agent_answer = agent_out.get("answer", "")
        agent_sources = agent_out.get("sources", [])
        eval_result = _evaluate_case(agent_answer, agent_sources, expected_answer, expected_sources)
        # Optional LLM fallback – stubbed for now.
        if llm_fallback and not (eval_result["grounded"] and eval_result["correct"]):
            # Placeholder: real implementation would call LLMClient.
            eval_result["llm_checked"] = False
        results.append({
            "question": q,
            "agent_answer": agent_answer,
            "agent_sources": agent_sources,
            "expected_answer": expected_answer,
            "expected_sources": expected_sources,
            **eval_result,
        })

    # Aggregate scores
    total = len(results)
    grounded_cnt = sum(r["grounded"] for r in results)
    correct_cnt = sum(r["correct"] for r in results)
    refused_cnt = sum(r["refused"] for r in results)
    score = {
        "total_cases": total,
        "grounded": grounded_cnt,
        "correct": correct_cnt,
        "refused": refused_cnt,
        "grounded_pct": round(100 * grounded_cnt / total, 2) if total else 0,
        "correct_pct": round(100 * correct_cnt / total, 2) if total else 0,
        "refused_pct": round(100 * refused_cnt / total, 2) if total else 0,
    }

    report = {"cases": results, "summary": score}
    return report


def write_report(report: Dict[str, Any], json_path: str, md_path: str) -> None:
    """Write the judge report to JSON and Markdown files.
    The JSON contains the full per‑case data; the Markdown provides a concise
    human‑readable summary.
    """
    # Ensure directory exists
    os.makedirs(os.path.dirname(json_path), exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    # Markdown rendering
    lines = ["# Judge Report", "", "## Summary", ""]
    summary = report["summary"]
    lines.append(f"- Total cases: {summary['total_cases']}")
    lines.append(f"- Grounded: {summary['grounded']} ({summary['grounded_pct']}%)")
    lines.append(f"- Correct: {summary['correct']} ({summary['correct_pct']}%)")
    lines.append(f"- Refused: {summary['refused']} ({summary['refused_pct']}%)")
    lines.append("\n## Detailed Cases\n")
    for i, case in enumerate(report["cases"], 1):
        lines.append(f"### Case {i}: {case['question']}")
        lines.append(f"- **Agent answer**: {case['agent_answer']}")
        lines.append(f"- **Expected answer**: {case['expected_answer']}")
        lines.append(f"- **Grounded**: {case['grounded']}")
        lines.append(f"- **Correct**: {case['correct']}")
        lines.append(f"- **Refused**: {case['refused']}")
        lines.append("")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    # Simple CLI for manual execution
    import argparse

    parser = argparse.ArgumentParser(description="Run deterministic judge on a generated agent.")
    parser.add_argument("--eval", required=True, help="Path to eval_set.json")
    parser.add_argument("--agent", required=True, help="Path to agent_definition.json")
    parser.add_argument("--out-json", default="artifacts/judge_report.json", help="Where to write JSON report")
    parser.add_argument("--out-md", default="artifacts/judge_report.md", help="Where to write Markdown report")
    parser.add_argument("--llm-fallback", action="store_true", help="Enable optional LLM fallback checking")
    args = parser.parse_args()

    report = judge(args.eval, args.agent, llm_fallback=args.llm_fallback)
    write_report(report, args.out_json, args.out_md)
    print(f"Judge report written to {args.out_json} and {args.out_md}")
