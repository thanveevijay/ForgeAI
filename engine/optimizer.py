"""Bounded critic/optimizer loop with typed failures and before/after scorecards."""

import json
import copy
from pathlib import Path
from typing import Any

from engine.judge import judge, write_report


def _score(report: dict[str, Any]) -> dict[str, Any]:
    return dict(report.get("summary", {}))


def _classifications(report: dict[str, Any]) -> dict[str, list[str]]:
    failures: dict[str, list[str]] = {}
    for case in report.get("cases", []):
        category = case.get("failure_category")
        if category:
            failures.setdefault(category, []).append(case.get("id", case.get("question", "unknown")))
    return failures


def _apply_targeted_fix(agent: dict[str, Any], failures: dict[str, list[str]]) -> list[dict[str, str]]:
    changes = []
    retrieval = agent.setdefault("retrieval", {})
    if failures.get("retrieval_miss"):
        old = int(retrieval.get("top_k", 4))
        retrieval["top_k"] = min(old + 2, 10)
        retrieval["min_relevance"] = max(0.0, float(retrieval.get("min_relevance", 0.08)) * 0.5)
        changes.append({"category": "retrieval_miss", "what": f"top_k {old} -> {retrieval['top_k']}; lowered relevance threshold", "why": "Increase evidence recall for missed sources."})
    prompt = str(agent.get("system_prompt", ""))
    additions = []
    if failures.get("hallucination"):
        additions.append("Before answering, verify that every factual claim is directly supported by a retrieved sentence; omit unsupported details.")
    if failures.get("wrong_refusal"):
        additions.append("Refuse only when the request is out of scope or the retrieved evidence is insufficient; answer supported in-scope questions.")
    if failures.get("prompt_defect"):
        additions.append("Answer in your own concise words while preserving all expected factual details and citing the supporting source.")
    for addition in additions:
        if addition not in prompt:
            prompt += "\n" + addition
    if additions:
        agent["system_prompt"] = prompt
        categories = [c for c in ("hallucination", "wrong_refusal", "prompt_defect") if failures.get(c)]
        for category in categories:
            changes.append({"category": category, "what": additions.pop(0), "why": f"Target failure cases classified as {category}."})
    return changes


def optimize(
    judge_report_path: str,
    agent_def_path: str,
    *,
    eval_set_path: str | None = None,
    out_dir: str | None = None,
    max_iterations: int = 3,
) -> dict[str, str]:
    max_iterations = min(max(0, int(max_iterations)), 3)
    base_report = json.loads(Path(judge_report_path).read_text(encoding="utf-8"))
    if not eval_set_path:
        raise ValueError("eval_set_path is required to rerun and score each optimization pass")
    folder = Path(out_dir or Path(judge_report_path).parent)
    folder.mkdir(parents=True, exist_ok=True)
    agent = json.loads(Path(agent_def_path).read_text(encoding="utf-8"))
    current_report = base_report
    best_report = base_report
    best_agent = copy.deepcopy(agent)
    best_pass = 0
    log = []
    optimized_path = folder / "agent_definition_optimized.json"
    for iteration in range(1, max_iterations + 1):
        failures = _classifications(current_report)
        if not failures:
            break
        changes = _apply_targeted_fix(agent, failures)
        if not changes:
            break
        optimized_path.write_text(json.dumps(agent, ensure_ascii=False, indent=2), encoding="utf-8")
        before = _score(current_report)
        current_report = judge(eval_set_path, str(optimized_path))
        after = _score(current_report)
        log.append({
            "iteration": iteration,
            "failures_by_category": failures,
            "changes": changes,
            "score_before": before,
            "score_after": after,
            "improved": after.get("passed", 0) > before.get("passed", 0),
        })
        write_report(
            current_report,
            str(folder / f"judge_report_iteration_{iteration:02d}.json"),
            str(folder / f"scorecard_iteration_{iteration:02d}.md"),
        )
        write_report(current_report, str(folder / "judge_report_final.json"), str(folder / "scorecard_final.md"))
        if after.get("passed", 0) > _score(best_report).get("passed", 0):
            best_report = current_report
            best_agent = copy.deepcopy(agent)
            best_pass = iteration
    # Keep the best measured definition, even if a later edit regressed.
    optimized_path.write_text(json.dumps(best_agent, ensure_ascii=False, indent=2), encoding="utf-8")
    final_report_path = folder / "judge_report_final.json"
    final_scorecard_path = folder / "scorecard_final.md"
    write_report(best_report, str(final_report_path), str(final_scorecard_path))
    log_json, log_md = folder / "optimizer_log.json", folder / "optimizer_log.md"
    log_json.write_text(json.dumps({"best_iteration": best_pass, "best_stage": "initial" if best_pass == 0 else f"iteration_{best_pass}", "log": log}, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Optimizer Iteration Log", ""]
    for entry in log:
        lines.extend([f"## Iteration {entry['iteration']}", f"- Failure categories: {', '.join(entry['failures_by_category'])}", f"- Passed: {entry['score_before'].get('passed', 0)} -> {entry['score_after'].get('passed', 0)}", f"- Improved: {entry['improved']}"])
        lines.extend(f"- {change['category']}: {change['what']} ({change['why']})" for change in entry["changes"])
        lines.append("")
    log_md.write_text("\n".join(lines), encoding="utf-8")
    return {
        "final_agent_def_path": str(optimized_path),
        "log_path_json": str(log_json),
        "log_path_md": str(log_md),
        "final_report_path": str(final_report_path),
        "best_iteration": str(best_pass),
    }
