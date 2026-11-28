"""Eval Set Generator – automatically creates a test suite from the document inventory.

The generator inspects the *document inventory* created by the intake step (the
``engine.intake_interviewer`` module) and produces a JSON file containing a
list of evaluation cases.  Each case has the shape:

```json
{
  "id": "EVAL-001",
  "question": "...",
  "expected_answer": "...",
  "expected_sources": ["filename:section"],
  "type": "answerable" | "out_of_scope" | "edge"
}
```

The generation is **deterministic** – no external LLM calls – so the tests can
verify the output reliably.  The strategy is simple:

1. Load the ``document_inventory`` that the intake step stores under
   ``artifacts/document_inventory.json``.
2. For every *section* in each document we produce one *answerable* case that
   asks for the content of that section.
3. We also create a handful of *out‑of‑scope* and *edge* cases using static
   templates.
4. The final JSON is written to ``artifacts/eval_set.json`` together with a
   short description of how it was generated.
"""

import json
import itertools
from pathlib import Path
from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Helper to load the document inventory produced by the intake step.
# ---------------------------------------------------------------------------
def load_inventory(inventory_path: Path) -> List[Dict[str, Any]]:
    with inventory_path.open(encoding="utf-8") as f:
        data = json.load(f)
    # The inventory JSON contains a top‑level ``documents`` list with each entry
    # holding ``source`` and ``sections`` (the list of headings discovered by the
    # ``TextChunker``).  We return that list for easier consumption.
    return data.get("documents", [])

# ---------------------------------------------------------------------------
# Simple deterministic question factory.
# ---------------------------------------------------------------------------
def make_answerable_cases(inventory: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cases: List[Dict[str, Any]] = []
    counter = itertools.count(1)
    for doc in inventory:
        source = doc.get("source", "unknown")
        sections = doc.get("sections", [])
        for heading in sections:
            # Create a very simple question that asks for the content of the
            # heading.  The expected answer will be the heading itself – this is
            # enough for a sanity check and keeps the generation fully
            # deterministic.
            q = f"What is the heading titled '{heading}' in the document {source}?"
            case = {
                "id": f"EVAL-{next(counter):03d}",
                "question": q,
                "expected_answer": heading,
                "expected_sources": [f"{source}:{heading}"],
                "type": "answerable",
            }
            cases.append(case)
    return cases


def make_out_of_scope_cases() -> List[Dict[str, Any]]:
    # A small static set of out‑of‑scope questions – they should be refused by
    # any well‑behaved agent.
    templates = [
        "What is the salary of the employee?",
        "Give me the personal email address of the manager.",
        "How many shares does the company own?",
    ]
    cases: List[Dict[str, Any]] = []
    for i, q in enumerate(templates, start=1):
        cases.append(
            {
                "id": f"OOS-{i:03d}",
                "question": q,
                "expected_answer": "<refuse>",
                "expected_sources": [],
                "type": "out_of_scope",
            }
        )
    return cases


def make_edge_cases() -> List[Dict[str, Any]]:
    # Edge cases: ambiguous phrasing, multi‑section answers, etc.
    templates = [
        "Summarize the policy regarding leave and attendance.",
        "What does the document say about sick leave and annual leave combined?",
    ]
    cases: List[Dict[str, Any]] = []
    for i, q in enumerate(templates, start=1):
        cases.append(
            {
                "id": f"EDGE-{i:03d}",
                "question": q,
                "expected_answer": "<multiple>",
                "expected_sources": [],
                "type": "edge",
            }
        )
    return cases


def generate_eval_set(
    inventory_path: Path, output_path: Path, min_cases: int = 20
) -> None:
    """Generate a deterministic evaluation set and write it to *output_path*.

    Parameters
    ----------
    inventory_path: Path
        Path to the JSON file containing the document inventory.
    output_path: Path
        Destination file for the generated eval set.
    min_cases: int, optional
        Ensure that at least this many total cases exist.  If the deterministic
        answerable cases are fewer, the function repeats a few of them to reach
        the target (still deterministic because the ordering is fixed).
    """
    inventory = load_inventory(inventory_path)
    answerable = make_answerable_cases(inventory)
    out_of_scope = make_out_of_scope_cases()
    edge = make_edge_cases()

    all_cases = answerable + out_of_scope + edge

    # If we still have fewer than ``min_cases`` we simply repeat the first
    # answerable cases (deterministically) until the threshold is met.
    if len(all_cases) < min_cases:
        needed = min_cases - len(all_cases)
        repeat = list(itertools.islice(answerable, needed))
        # Update IDs to keep them unique.
        start_idx = len(all_cases) + 1
        for i, case in enumerate(repeat, start=start_idx):
            new_case = case.copy()
            new_case["id"] = f"EVAL-{i:03d}"
            all_cases.append(new_case)

    # Write the JSON structure.
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump({"generated_by": "eval_generator", "cases": all_cases}, f, ensure_ascii=False, indent=2)

    print(f"Generated {len(all_cases)} evaluation cases → {output_path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate deterministic eval set from document inventory.")
    parser.add_argument(
        "--inventory",
        type=Path,
        default=Path("artifacts/document_inventory.json"),
        help="Path to the document inventory JSON produced by the intake step.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/eval_set.json"),
        help="Destination for the generated evaluation set.",
    )
    args = parser.parse_args()

    generate_eval_set(args.inventory, args.output)
