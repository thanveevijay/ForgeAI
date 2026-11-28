"""Deterministic case judge with separate grounding, fact, and refusal checks."""

import json
import os
import re
from typing import Any


def _load_eval_set(path: str) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as stream:
        data = json.load(stream)
    cases = data.get("cases") if isinstance(data, dict) else data
    if not isinstance(cases, list):
        raise ValueError("Eval set must be a list or an object containing a cases list")
    return cases


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def _fact_covered(answer: str, fact: str) -> bool:
    normalized_answer = _norm(answer)
    normalized_fact = _norm(fact)
    if normalized_fact and normalized_fact in normalized_answer:
        return True
    stop = {"a", "an", "the", "is", "are", "was", "were", "be", "to", "of", "in", "on", "for", "and", "or", "by", "with", "as", "at", "from", "this", "that", "must", "may"}
    anchors = {t for t in normalized_fact.split() if t not in stop and (len(t) > 2 or t.isdigit())}
    if not anchors:
        return False
    covered = anchors.intersection(normalized_answer.split())
    return len(covered) / len(anchors) >= 0.6


def _run_agent_on_question(agent_definition_path: str, question: str) -> dict[str, Any]:
    from engine.runner import run_agent
    return run_agent(agent_definition_path, question)


def _evaluate_case(output: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
    answer = str(output.get("answer", ""))
    sources = output.get("sources", [])
    sources = [s.get("source", "") if isinstance(s, dict) else str(s) for s in sources]
    expected_sources = case.get("expected_sources", [])
    grounded = all(source in sources for source in expected_sources) if expected_sources else case.get("type") == "out_of_scope"
    facts = case.get("expected_facts") or ([case.get("expected_answer")] if case.get("expected_answer") else [])
    fact_checks = [_fact_covered(answer, fact) for fact in facts]
    correct = all(fact_checks) if fact_checks else case.get("type") == "out_of_scope"
    refused = bool(re.search(r"\b(can not|cannot|unable to|unavailable|not available|not specified|insufficient information|does not contain|not contained in)\b", answer, re.I))
    refusal_correct = refused if case.get("type") == "out_of_scope" else not refused
    return {
        "grounded": grounded,
        "correct": correct,
        "refused": refused,
        "refusal_correct": refusal_correct,
        "failure_category": _failure_category(grounded, correct, refusal_correct, answer, case),
    }


def _failure_category(grounded: bool, correct: bool, refusal_correct: bool, answer: str, case: dict[str, Any]) -> str | None:
    if grounded and correct and refusal_correct:
        return None
    if case.get("type") == "out_of_scope" and not refusal_correct:
        return "wrong_refusal"
    if not grounded:
        return "retrieval_miss"
    if not correct:
        return "hallucination" if answer.strip() and case.get("expected_facts") else "prompt_defect"
    return "wrong_refusal"


def judge(eval_set_path: str, agent_definition_path: str, *, llm_fallback: bool = False) -> dict[str, Any]:
    results = []
    for case in _load_eval_set(eval_set_path):
        output = _run_agent_on_question(agent_definition_path, case["question"])
        results.append({
            **case,
            "agent_answer": output.get("answer", ""),
            "agent_sources": output.get("sources", []),
            **_evaluate_case(output, case),
        })
    total = len(results)
    summary = {
        "total_cases": total,
        "grounded": sum(x["grounded"] for x in results),
        "correct": sum(x["correct"] for x in results),
        "refused": sum(x["refused"] for x in results),
        "refusal_correct": sum(x["refusal_correct"] for x in results),
        "passed": sum(x["failure_category"] is None for x in results),
    }
    for key in ("grounded", "correct", "refusal_correct", "passed"):
        summary[key + "_pct"] = round(100 * summary[key] / total, 2) if total else 0
    return {"cases": results, "summary": summary}


def write_report(report: dict[str, Any], json_path: str, md_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(json_path)), exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    s = report["summary"]
    lines = ["# Judge Scorecard", "", f"Cases: {s['total_cases']} | Passed: {s['passed']} ({s['passed_pct']}%)", "", "| ID | Type | Grounded | Facts correct | Refusal correct | Failure |", "|---|---|---:|---:|---:|---|"]
    for c in report["cases"]:
        lines.append(f"| {c.get('id','')} | {c.get('type','')} | {c['grounded']} | {c['correct']} | {c['refusal_correct']} | {c['failure_category'] or '—'} |")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval", required=True)
    parser.add_argument("--agent", required=True)
    parser.add_argument("--out-json", default="artifacts/judge_report.json")
    parser.add_argument("--out-md", default="artifacts/judge_report.md")
    args = parser.parse_args()
    write_report(judge(args.eval, args.agent), args.out_json, args.out_md)
