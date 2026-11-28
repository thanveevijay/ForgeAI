"""Create a portable, declarative agent definition from intake requirements."""

import json
import os
from pathlib import Path
from typing import Any


def select_tools(topics: list[str]) -> list[str]:
    text = " ".join(topics).lower()
    selected = set()
    if any(word in text for word in ("calculate", "sum", "total", "convert", "percentage", "line total", "quantity")):
        selected.add("Calculator")
    if any(word in text for word in ("catalog", "sku", "inventory", "lookup", "part number", "stock", "supplier", "unit price", "lead time", "price")):
        selected.add("CsvLookup")
    if any(word in text for word in ("weather", "temperature", "forecast")):
        selected.add("Weather")
    if any(word in text for word in ("today", "current date", "date now")):
        selected.add("DateProvider")
    return sorted(selected)


def build_agent_definition(
    requirements_path: Path,
    output_path: Path,
    documents: list[str | Path] | None = None,
) -> dict[str, Any]:
    req = json.loads(Path(requirements_path).read_text(encoding="utf-8"))
    purpose = req.get("purpose", "answer questions from supplied documents")
    audience = req.get("audience", "the requester")
    tone = req.get("tone", "professional, clear, and concise")
    constraints = req.get("response_constraints", [])
    unsupported = req.get("must_refuse_topics", [])
    prompt = "\n".join([
        f"You are an assistant that {purpose}.",
        f"Audience: {audience}. Tone: {tone}.",
        "Use only retrieved evidence and attached tools. Do not invent facts.",
        "If evidence is missing or insufficient, say so clearly and briefly.",
        "When refusing for missing evidence or out-of-scope requests, say: 'I cannot answer that from the supplied documents.'",
        "Do not answer unsupported or out-of-scope requests.",
        *[f"Constraint: {x}" for x in constraints],
        *[f"Refuse requests about: {x}." for x in unsupported],
    ])
    path = Path(output_path).expanduser().resolve()
    source_paths = []
    for source in documents or []:
        source_path = Path(source).expanduser().resolve()
        try:
            source_paths.append(os.path.relpath(source_path, start=path.parent))
        except ValueError:  # Different Windows drives cannot be expressed relatively.
            source_paths.append(str(source_path))

    definition = {
        "name": req.get("project_name", "ForgeAI Agent"),
        "system_prompt": prompt,
        "retrieval": {"chunk_size": 500, "overlap": 80, "top_k": 4, "min_relevance": 0.08},
        "tools": select_tools(req.get("must_answer_topics", []) + req.get("scope", {}).get("in_scope", []) + [purpose]),
        "documents": source_paths,
        "output_contract": {
            "type": "object",
            "properties": {"answer": {"type": "string"}, "sources": {"type": "array", "items": {"type": "string"}}},
            "required": ["answer", "sources"],
        },
        "requirements_snapshot": req,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(definition, ensure_ascii=False, indent=2), encoding="utf-8")
    return definition


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate a ForgeAI agent definition.")
    parser.add_argument("--requirements", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/agent_definition.json"))
    parser.add_argument("--document", type=Path, action="append", default=[])
    args = parser.parse_args()
    build_agent_definition(args.requirements, args.output, args.document)
