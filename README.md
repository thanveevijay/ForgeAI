# ForgeAI Factory

ForgeAI turns a short agent brief and a folder of PDF, TXT, or CSV sources into an inspectable agent definition, an evidence-backed evaluation set, a scorecard, a bounded optimization log, and a final report.

## Demo & Hosted App

- **Recorded Demo Video (3–8 mins):** https://www.loom.com/share/f3c05e5fb0fb428994dd6cc4a45921cb
- **Hosted Streamlit App:** https://forgeai-thanvee-vijayakumar.streamlit.app/

## Requirements

- Python 3.10 or newer
- A reachable OpenAI-compatible model endpoint (Ollama by default; Groq is supported, e.g. `GROQ_MODEL=openai/gpt-oss-20b`)
- Dependencies from `requirements.txt`

Configure `.env` with `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL`, and `OLLAMA_MODEL`; or set `LLM_PROVIDER=groq`, `GROQ_API_KEY`, and `GROQ_MODEL`. For Streamlit Community Cloud, add those keys under **App Settings → Secrets**. Keep credentials out of commits.

## Run the factory

```powershell
pip install -r requirements.txt
python forge_factory.py --brief "Answer leave and attendance questions for shore staff" --docs demo/hr/documents --out-dir artifacts/hr_run
```

Add `--interactive` to ask up to five clarification questions. The factory writes intake requirements and transcript, document inventory, generated agent definition, evaluation set, initial and final scorecards, per-iteration optimizer logs, and `final_report.md` under the output directory.

Run one question against the generated definition:

```powershell
python -m engine.runner --agent artifacts/hr_run/agent_definition_optimized.json --question "How many annual leave days are provided?"
```

## Web UI

Install the requirements and launch the local Streamlit interface:

```powershell
pip install -r requirements.txt
streamlit run app.py
```

The UI has a **Build an agent** page for uploading a brief and PDF/TXT/CSV documents (with an option to skip the optimizer for faster runs), plus a **Chat with an agent** page for definitions saved under `artifacts/` with dynamic per-agent example prompts, source citations, and refusal highlighting. A factory run starts only when you press **Run ForgeAI**; chat model calls start when you send a question.

## Run tests

```powershell
python -m unittest discover -v
```

Diagnostic scripts named `test_*.py` are guarded so discovery imports them without running model or indexing demos.

Replay an existing evaluation/definition pair with `--eval PATH --agent PATH`. The judge uses deterministic checks against expected facts and source names. Its score describes this eval set only; it is not a guarantee of general performance.

## Demos

Two deliberately different synthetic corpora are included:

- `demo/hr/`: leave and attendance policies
- `demo/spares/`: CSV parts catalog and supplier lead-time note

Run both using the same factory:

```powershell
python forge_factory.py --brief "Answer leave and attendance questions for shore staff; refuse unsupported HR topics." --docs demo/hr/documents --out-dir artifacts/hr_demo_run
python forge_factory.py --brief "Answer ship-spares stock, price, supplier, and lead-time questions; calculate order totals when asked." --docs demo/spares/documents --out-dir artifacts/spares_demo_run
```

The synthetic source provenance is recorded in `prompts/demo_synthesis.txt`. Generated run artifacts should be retained with each run so the definitions and scores can be audited.

## Design and limits

- Intake inspects the corpus and checks requested topics against extracted evidence. Unsupported requirements are recorded and added to the refusal scope.
- Evaluation cases are generated from evidence sentences, not section headings. Exact expected facts and source filenames are retained for deterministic scoring. A committed prompt documents optional model-assisted question paraphrasing.
- Retrieval currently uses lexical term overlap over the loaded source chunks. A production deployment should add a calibrated hybrid/vector retriever and evaluate it on a broader corpus.
- Optimization is capped at three passes. It classifies misses and applies small retrieval or instruction changes, then reruns the same judge. It does not claim improvement unless the measured score increases.
- Tool selection is recorded in the generated definition. Tools are not yet exposed as executable model function calls; tool-using briefs should be treated as a known limitation.

## Repository layout

- `engine/`: intake, document processing, generation, retrieval, judge, optimizer, and report code
- `tools/`: CSV, calculator, weather, and date utility implementations
- `demo/`: two synthetic input corpora and briefs
- `artifacts/`: sample and generated outputs
- `prompts/`: committed generation/provenance prompts
