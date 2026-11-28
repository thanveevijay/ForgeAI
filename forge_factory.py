"""ForgeAI end-to-end factory: intake, build, generate evals, judge, improve, report."""

import argparse
import json
import shutil
import sys
from pathlib import Path

from engine.agent_generator import build_agent_definition
from engine.eval_generator import generate_eval_set
from engine.intake_interviewer import IntakeInterviewer
from engine import judge, optimizer, reporter


def main() -> None:
    parser = argparse.ArgumentParser(description="Build and evaluate a document-grounded agent.")
    parser.add_argument("--brief", help="One-paragraph agent brief. If omitted, use --eval and --agent.")
    parser.add_argument("--docs", help="Folder containing PDF, TXT, and CSV sources.")
    parser.add_argument("--eval", help="Existing evaluation set (advanced/replay mode).")
    parser.add_argument("--agent", help="Existing agent definition (advanced/replay mode).")
    parser.add_argument("--out-dir", default="artifacts/run", help="Run artifact directory.")
    parser.add_argument("--interactive", action="store_true", help="Ask up to five clarification questions.")
    parser.add_argument("--skip-opt", action="store_true", help="Skip the bounded optimization loop.")
    parser.add_argument("--max-iterations", type=int, default=3)
    args = parser.parse_args()

    out = Path(args.out_dir).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.brief:
        if not args.docs:
            parser.error("--docs is required with --brief")
        docs = Path(args.docs).expanduser().resolve()
        intake_dir = out / "intake"
        intake = IntakeInterviewer().run(args.brief, docs, interactive=args.interactive, output_dir=intake_dir)
        inventory_path = intake_dir / "document_inventory.json"
        requirements_path = intake_dir / "requirements.json"
        documents = sorted(p.resolve() for p in docs.rglob("*") if p.is_file() and p.suffix.lower() in {".pdf", ".txt", ".csv"})
        agent_path = out / "agent_definition.json"
        eval_path = out / "eval_set.json"
        build_agent_definition(requirements_path, agent_path, documents)
        generate_eval_set(inventory_path, eval_path, requirements_path=requirements_path)
    else:
        if not args.eval or not args.agent:
            parser.error("Use --brief and --docs for a full run, or provide both --eval and --agent")
        eval_path = Path(args.eval).expanduser().resolve()
        agent_path = Path(args.agent).expanduser().resolve()

    initial_json = out / "judge_report_initial.json"
    initial_md = out / "scorecard_initial.md"
    initial_report = judge.judge(str(eval_path), str(agent_path))
    judge.write_report(initial_report, str(initial_json), str(initial_md))
    if args.skip_opt:
        final_agent = agent_path
        final_json = initial_json
        log = {"log": []}
        (out / "optimizer_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
        (out / "optimizer_log.md").write_text("# Optimizer Iteration Log\n\nOptimization skipped by request.\n", encoding="utf-8")
    else:
        result = optimizer.optimize(str(initial_json), str(agent_path), eval_set_path=str(eval_path), out_dir=str(out), max_iterations=args.max_iterations)
        final_agent = Path(result["final_agent_def_path"])
        final_json = Path(result["final_report_path"])
        if not final_json.exists():
            # No failures meant no optimization pass; the initial score is final.
            shutil.copyfile(initial_json, final_json)
            judge.write_report(initial_report, str(final_json), str(out / "scorecard_final.md"))
    reporter.generate_report(str(final_json), str(out / "optimizer_log.json"), str(out / "final_report.md"), agent_path=str(final_agent), initial_report_path=str(initial_json))
    print(f"Run complete. Artifacts: {out}")
    print(f"Final report: {out / 'final_report.md'}")


if __name__ == "__main__":
    main()
