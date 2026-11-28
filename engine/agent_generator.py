"""Agent Generator – builds a declarative agent definition from requirements.

The generator reads the JSON produced by ``IntakeInterviewer`` (stored in
``artifacts/intake_requirements.json`` by the CLI) and decides which tools
from the ``tools`` package are needed.  It creates a simple ``agent_definition``
JSON that contains:

* ``system_prompt`` – a concise prompt that instructs the LLM what the
  assistant should do.
* ``retrieval`` – parameters for the chunking/retrieval pipeline (taken
  from the default ``TextChunker`` configuration).
* ``tools`` – a list of tool identifiers that the generated agent can call.
* ``output_contract`` – a placeholder schema describing the expected JSON
  shape of the final answer.

The selection logic is intentionally lightweight: it looks for keywords in
the ``must_answer_topics`` and ``must_refuse_topics`` fields.  Real‑world
logic could be far richer, but this suffices for the assignment.
"""

import json
from pathlib import Path
from typing import Dict, List, Set

# Import the concrete tool classes so that the generated definition can refer to them.
# The actual runtime will import the modules by name; we only need the class names here.
from tools.csv_lookup import CsvLookup
from tools.calculator import Calculator
from tools.weather import Weather

# Mapping of keyword → tool name (the identifier that will appear in the definition).
TOOL_KEYWORDS: Dict[str, str] = {
    "calculate": "Calculator",
    "price": "CsvLookup",
    "cost": "CsvLookup",
    "weather": "Weather",
    "temperature": "Weather",
    "date": "DateProvider",
    "today": "DateProvider",
}

# Simple utility to decide which tools are required based on the topics.
def select_tools(topics: List[str]) -> List[str]:
    selected: Set[str] = set()
    for topic in topics:
        lowered = topic.lower()
        for keyword, tool_name in TOOL_KEYWORDS.items():
            if keyword in lowered:
                selected.add(tool_name)
    return sorted(selected)


def build_agent_definition(requirements_path: Path, output_path: Path) -> None:
    """Create ``agent_definition.json`` from a requirements document.

    Parameters
    ----------
    requirements_path: Path
        Path to the JSON file that ``IntakeInterviewer`` wrote (e.g.
        ``artifacts/intake_requirements.json``).
    output_path: Path
        Destination file for the generated definition.
    """
    with requirements_path.open(encoding="utf-8") as f:
        req = json.load(f)

    # ---------------------------------------------------------------------
    # 1️⃣ Build the system prompt – we keep it short and grounded on the
    #    brief and purpose fields that the intake step already extracted.
    # ---------------------------------------------------------------------
    brief = req.get("brief", "")
    purpose = req.get("purpose", "")
    audience = req.get("audience", "")
    tone = req.get("tone", "Professional")
    system_prompt = (
        f"You are an AI assistant whose role is to {purpose}. "
        f"Answer questions for the audience: {audience}. "
        f"Maintain a {tone.lower()} tone. Use only the supplied documents and any "
        f"tools you have been granted. If a request is out of scope, politely refuse."
    )

    # ---------------------------------------------------------------------
    # 2️⃣ Retrieval configuration – re‑use the defaults from ``TextChunker``.
    # ---------------------------------------------------------------------
    retrieval_cfg = {
        "chunk_size": 500,
        "overlap": 80,
        "method": "semantic",
    }

    # ---------------------------------------------------------------------
    # 3️⃣ Select tools based on topics.
    # ---------------------------------------------------------------------
    all_topics = req.get("must_answer_topics", []) + req.get("must_refuse_topics", [])
    tools_needed = select_tools(all_topics)

    # ---------------------------------------------------------------------
    # 4️⃣ Output contract – a minimal schema that downstream code can use.
    # ---------------------------------------------------------------------
    output_contract = {
        "type": "object",
        "properties": {
            "answer": {"type": "string"},
            "sources": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["answer"],
    }

    definition = {
        "system_prompt": system_prompt,
        "retrieval": retrieval_cfg,
        "tools": tools_needed,
        "output_contract": output_contract,
        # Keeping a copy of the original requirements makes debugging easier.
        "requirements_snapshot": req,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as out_f:
        json.dump(definition, out_f, ensure_ascii=False, indent=2)

    print(f"Agent definition written to {output_path}")


if __name__ == "__main__":
    # When run as a script we expect the two arguments: input requirements JSON
    # and output definition JSON.
    import argparse

    parser = argparse.ArgumentParser(description="Generate a ForgeAI agent definition.")
    parser.add_argument(
        "--requirements",
        type=Path,
        required=True,
        help="Path to the JSON file produced by the intake interviewer.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/agent_definition.json"),
        help="Destination for the generated agent definition.",
    )
    args = parser.parse_args()

    build_agent_definition(args.requirements, args.output)
