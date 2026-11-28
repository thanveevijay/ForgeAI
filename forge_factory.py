# forge_factory.py
"""Orchestrator for the ForgeAI factory (Milestones 6‑8).
Executes the full pipeline:
1. (Prerequisite) Agent generation & eval‑set already exist.
2. Run the deterministic judge.
3. Run the optimizer loop.
4. Generate the final markdown report.
Optionally you can skip steps via CLI flags.
"""

import argparse
import os
import sys
from pathlib import Path

# Import local modules (ensure the parent dir is on PYTHONPATH when this script runs).
from engine import judge, optimizer, reporter


def _ensure_path(p: str) -> str:
    """Create parent directories if needed and return absolute path."""
    path = Path(p).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


def main():
    parser = argparse.ArgumentParser(description="Run the full ForgeAI pipeline (milestones 6‑8).")
    parser.add_argument("--eval", required=True, help="Path to eval_set.json (produced by earlier milestones)")
    parser.add_argument("--agent", required=True, help="Path to agent_definition.json (produced by earlier milestones)")
    parser.add_argument("--out-dir", default="artifacts", help="Directory to write all generated artifacts")
    parser.add_argument("--skip-judge", action="store_true", help="Skip the judge step (use existing report)")
    parser.add_argument("--skip-opt", action="store_true", help="Skip optimizer (use original agent)")
    parser.add_argument("--skip-report", action="store_true", help="Skip final report generation")
    args = parser.parse_args()

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1️⃣ Judge
    judge_json = out_dir / "judge_report.json"
    judge_md = out_dir / "judge_report.md"
    if not args.skip_judge:
        print("Running deterministic judge...")
        report = judge.judge(str(args.eval), str(args.agent))
        judge.write_report(report, str(judge_json), str(judge_md))
        print(f"Judge report written to {judge_json} and {judge_md}")
    else:
        print("Skipping judge – assuming existing report at", judge_json)
        if not judge_json.is_file():
            sys.exit("Error: judge report not found; cannot skip.")
        report = None  # not needed later

    # 2️⃣ Optimizer
    optimizer_log_json = out_dir / "optimizer_log.json"
    optimizer_log_md = out_dir / "optimizer_log.md"
    optimized_agent_path = out_dir / "agent_definition_optimized.json"
    if not args.skip_opt:
        print("Running optimizer loop...")
        opt_result = optimizer.optimize(str(judge_json), str(args.agent))
        # Move the produced files into the requested out_dir for consistency.
        Path(opt_result["final_agent_def_path"]).rename(optimized_agent_path)
        Path(opt_result["log_path_json"]).rename(optimizer_log_json)
        Path(opt_result["log_path_md"]).rename(optimizer_log_md)
        print(f"Optimized agent saved to {optimized_agent_path}")
        print(f"Optimizer log saved to {optimizer_log_json}")
    else:
        print("Skipping optimizer – using original agent definition.")
        optimized_agent_path = Path(args.agent)
        if not optimizer_log_json.is_file():
            # Create an empty log placeholder so reporter can load it.
            optimizer_log_json.write_text(json.dumps({"log": []}, indent=2))
        optimizer_log_md.touch()

    # 3️⃣ Reporter
    final_report_md = out_dir / "final_report.md"
    if not args.skip_report:
        print("Generating final markdown report...")
        reporter.generate_report(str(judge_json), str(optimizer_log_json), str(final_report_md))
        print(f"Final report written to {final_report_md}")
    else:
        print("Skipping final report generation.")

    print("\nPipeline finished.")

if __name__ == "__main__":
    main()
