"""Render an evidence-forward final run report."""

import json
from pathlib import Path
from typing import Any


def generate_report(judge_report_path: str, optimizer_log_json: str, out_md_path: str, *, agent_path: str = "", initial_report_path: str | None = None) -> None:
    final = json.loads(Path(judge_report_path).read_text(encoding="utf-8"))
    initial = json.loads(Path(initial_report_path).read_text(encoding="utf-8")) if initial_report_path and Path(initial_report_path).exists() else final
    log_data = json.loads(Path(optimizer_log_json).read_text(encoding="utf-8"))
    log = log_data.get("log", []) if isinstance(log_data, dict) else log_data
    best_stage = log_data.get("best_stage", "initial") if isinstance(log_data, dict) else "initial"
    s = final.get("summary", {})
    lines = [
        "# ForgeAI Run Report", "",
        f"- Agent definition: `{agent_path or 'not recorded'}`",
        f"- Final cases passed: {s.get('passed', 0)}/{s.get('total_cases', 0)} ({s.get('passed_pct', 0)}%)",
        f"- Grounded: {s.get('grounded', 0)}/{s.get('total_cases', 0)} ({s.get('grounded_pct', 0)}%)",
        f"- Facts correct: {s.get('correct', 0)}/{s.get('total_cases', 0)} ({s.get('correct_pct', 0)}%)",
        f"- Correct refusal behavior: {s.get('refusal_correct', 0)}/{s.get('total_cases', 0)} ({s.get('refusal_correct_pct', 0)}%)",
        f"- Selected checkpoint: {best_stage}",
        "", "## Score by iteration", "", "| Stage | Passed | Grounded | Facts correct | Refusal correct |", "|---|---:|---:|---:|---:|",
        f"| Initial | {initial.get('summary', {}).get('passed', 0)} | {initial.get('summary', {}).get('grounded', 0)} | {initial.get('summary', {}).get('correct', 0)} | {initial.get('summary', {}).get('refusal_correct', 0)} |",
    ]
    for item in log:
        score = item.get("score_after", {})
        lines.append(f"| Iteration {item.get('iteration')} | {score.get('passed', 0)} | {score.get('grounded', 0)} | {score.get('correct', 0)} | {score.get('refusal_correct', 0)} |")
    lines.extend(["", "## Remaining failures", ""])
    failures = [case for case in final.get("cases", []) if case.get("failure_category")]
    if failures:
        for case in failures:
            lines.extend([f"### {case.get('id', 'case')} — {case.get('failure_category')}", f"- Question: {case.get('question')}", f"- Expected facts: {'; '.join(case.get('expected_facts', [])) or case.get('expected_answer', '')}", f"- Answer: {case.get('agent_answer', '')}", f"- Expected sources: {', '.join(case.get('expected_sources', [])) or 'none'}", f"- Returned sources: {', '.join(str(x) for x in case.get('agent_sources', [])) or 'none'}", ""])
    else:
        lines.append("No cases failed under the deterministic checks. This does not establish general correctness beyond this evaluation set.")
    lines.extend(["", "## Optimizer changes", ""])
    if log:
        for item in log:
            lines.append(f"### Iteration {item.get('iteration')} (improved: {item.get('improved')})")
            for change in item.get("changes", []):
                lines.append(f"- {change.get('category')}: {change.get('what')} — {change.get('why')}")
            lines.append("")
    else:
        lines.append("No optimization changes were needed or applied.")
    path = Path(out_md_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
