"""CLI runner for the ForgeAI Intake Interviewer."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from engine.intake_interviewer import IntakeInterviewer


def read_brief() -> str:
    print("Enter the agent brief. Finish with a blank line:")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if not line.strip():
            if lines:
                break
            continue
        lines.append(line)
    return " ".join(lines).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ForgeAI Intake.")
    parser.add_argument("--brief", default="", help="One-paragraph agent brief.")
    parser.add_argument("--docs", default="data/uploads", help="Folder with PDF/TXT/CSV files.")
    parser.add_argument("--output", default="artifacts/intake_run", help="Artifact output folder.")
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Skip the clarification dialogue and generate requirements from the brief.",
    )
    args = parser.parse_args()

    brief = args.brief.strip() or read_brief()
    if not brief:
        raise SystemExit("A non-empty brief is required.")

    app = IntakeInterviewer()
    result = app.run(
        brief=brief,
        documents_dir=Path(args.docs),
        interactive=not args.non_interactive,
        output_dir=Path(args.output),
    )

    print("\n" + "=" * 68)
    print("FORGEAI – INTAKE REQUIREMENTS")
    print("=" * 68)
    print(json.dumps(result["requirements"], ensure_ascii=False, indent=2))
    print("\nGROUNDABILITY SUMMARY")
    print(json.dumps(result["groundability_summary"], indent=2))
    print("\nAUDIENCE APPLICABILITY")
    print(json.dumps(result["requirements"]["audience_applicability"], indent=2))
    print(f"\nArtifacts saved to: {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
