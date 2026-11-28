# ForgeAI Factory

**ForgeAI** is a self‑contained, end‑to‑end pipeline that, given a brief and a collection of source documents, automatically builds a functional AI agent, evaluates it against a deterministic test suite, optimises it, and produces an honest report.

## Table of Contents
- [Features](#features)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Running the Full Pipeline](#running-the-full-pipeline)
- [Adding New Demos](#adding-new-demos)
- [Development & Testing](#development--testing)
- [Packaging & Installation](#packaging--installation)
- [Continuous Integration](#continuous-integration)
- [License](#license)

## Features
- **Automatic agent generation** (tool selection, system prompt creation)
- **Deterministic evaluation** of answers against an evaluation set (Milestone 4)
- **Critic‑Optimizer loop** that proposes and applies fixes (Milestone 5)
- **Honest markdown report** summarising scores, optimizer iterations and detailed case results (Milestone 6)
- **Minimal interactive runner** for manual queries (Milestone 7) – currently a lightweight stub that can be extended.
- **Orchestrator (`forge_factory.py`)** tying all stages together (Milestone 8)
- **Full documentation, packaging and CI** (Milestone 9)
- **Two demo runs** (HR policy & a generic spare‑parts example) (Milestone 10)

## Project Structure
```
ForgeAI/
├─ engine/                 # Core pipeline modules
│   ├─ agent_generator.py
│   ├─ eval_generator.py
│   ├─ judge.py
│   ├─ optimizer.py
│   ├─ reporter.py
│   ├─ runner.py           # Minimal stub used by the judge
│   └─ tests/…
├─ tools/                  # Example tool implementations
├─ artifacts/              # Generated artifacts (eval set, reports, etc.)
│   ├─ eval_set.json
│   ├─ agent_definition.json
│   └─ ...
├─ demo/                   # Demo datasets (Milestone 10)
│   ├─ hr/ …
│   └─ spares/ …
├─ .github/workflows/ci.yml
├─ requirements.txt
├─ pyproject.toml
└─ README.md               # THIS FILE
```

## Quick Start
1. **Activate the virtual environment** (already created in the repo):
   ```powershell
   .\venv\Scripts\Activate.ps1   # PowerShell
   # or
   .\venv\Scripts\activate.bat   # cmd.exe
   ```
2. **Install dependencies** (only needed the first time or after changes):
   ```powershell
   pip install -r requirements.txt
   ```
3. **Run the unit‑test suite** to make sure everything is wired correctly:
   ```powershell
   python -m unittest discover -v
   ```
   All tests should pass.

## Running the Full Pipeline (Milestones 6‑8)
The orchestrator will automatically:
1. Run the deterministic judge on the evaluation set.
2. Apply the optimizer loop.
3. Generate the final markdown report.

```powershell
python forge_factory.py \
    --eval artifacts/eval_set.json \
    --agent artifacts/agent_definition.json \
    --out-dir artifacts/run1
```
The resulting files (judge report, optimizer logs, final report) will be placed under the `artifacts/run1/` directory.

## Adding New Demos (Milestone 10)
Create a new folder under `demo/` – e.g. `demo/mytopic/` – with:
- `brief.txt` – free‑form description of the desired agent.
- One or more source documents (`*.txt`, `*.pdf`, …).
Then generate a new evaluation set (the repo already contains a helper `engine/eval_generator.py`) and run the pipeline pointing at the new assets.

## Development & Testing
- New tests belong in `engine/` or a dedicated `tests/` package.
- Run the full suite with `python -m unittest discover -v`.
- To lint the code you can install `ruff` (`pip install ruff`) and run `ruff check .`.

## Packaging & Installation (Milestone 9)
The project is packaged as a standard Python library. After cloning:
```bash
pip install .
# or for editable development
pip install -e .
```
The `pyproject.toml` defines the entry point `forge_factory:main` so you can also run:
```bash
forge_factory --eval artifacts/eval_set.json --agent artifacts/agent_definition.json
```

## Continuous Integration (Milestone 9)
GitHub Actions automatically:
1. Sets up Python 3.12.
2. Restores a pip cache.
3. Installs the package with `pip install -e .`.
4. Executes the unit‑test suite.
5. Runs a short end‑to‑end pipeline on the included HR demo and asserts that a final report is generated.
The workflow file lives at `.github/workflows/ci.yml`.

## License
This project is released under the Apache 2.0 License – see the `LICENSE` file.
