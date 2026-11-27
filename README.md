<div align="center">

<!-- 1. Cinematic Animated Hero Banner (theme-adaptive dark & light + static SVG fallback) -->
<a href="https://github.com/WAYMAKER1802/FORGE-AI">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="./assets/branding/hero-light.gif" />
    <source media="(prefers-color-scheme: dark)" srcset="./assets/branding/hero-dark.gif" />
    <img src="./assets/branding/hero-static.svg" alt="FORGE-AI — Autonomous Agent Engineering Framework" width="100%" />
  </picture>
</a>

<!-- 2. Tagline & Verified Technology Badges -->
<h3>From Raw Requirements to Evaluated AI Agents · Build. Evaluate. Optimize. Forge.</h3>

<p>
  <a href="https://github.com/WAYMAKER1802/FORGE-AI/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/WAYMAKER1802/FORGE-AI/ci.yml?style=for-the-badge&logo=githubactions&logoColor=white&label=CI&color=10B981" alt="GitHub Actions CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3B82F6?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/Ollama-Local_AI-0B1120?style=for-the-badge&logo=ollama&logoColor=22D3EE" alt="Ollama Local AI" />
  <img src="https://img.shields.io/badge/Streamlit-1.52%2B-8B5CF6?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit" />
  <img src="https://img.shields.io/badge/Pytest-58_Passed-10B981?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest 58 Passed" />
  <img src="https://img.shields.io/badge/Architecture-Hybrid_RAG-22D3EE?style=for-the-badge" alt="Hybrid RAG" />
  <img src="https://img.shields.io/badge/Mode-Local--First-050910?style=for-the-badge" alt="Local-First AI" />
  <img src="https://img.shields.io/badge/Factory-Autonomous_Agents-3B82F6?style=for-the-badge" alt="Autonomous Agent Generation" />
</p>

<!-- 3. Quick Navigation -->
<p>
  <a href="#what-is-forge-ai">Overview</a> ·
  <a href="#real-product-demonstration">Live Demos</a> ·
  <a href="#key-capabilities">Capabilities</a> ·
  <a href="#animated-system-architecture">Architecture</a> ·
  <a href="#intelligent-optimization-loop">Optimization</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#supported-local-ai-models">Local Models</a> ·
  <a href="#verified-evaluation-results">Results</a> ·
  <a href="#known-limitations">Limitations</a>
</p>

</div>

<p align="center">
  <img src="./assets/animations/neural-divider.gif" alt="" width="100%" />
</p>

## What is FORGE-AI?

**FORGE-AI** is an autonomous, local-first AI agent engineering framework written in Python 3.11+. Given only a **natural-language brief** and a **document folder** (`PDF`, `TXT/MD`, `CSV`, `DOCX`), it executes an end-to-end engineering pipeline without cloud APIs or heavy orchestration frameworks:

1. Clarifies requirements (`<=5` targeted questions or `--auto`) and enforces a **Groundability Guard** that blocks unanswerable briefs early instead of shipping hallucinating agents.
2. Synthesizes a declarative **Pydantic v2 agent definition** (`agent_v0.json`) with retrieved parameters, refusal boundaries, and independently quote-verified read-only tools.
3. Generates an isolated **>=20-case literal evaluation suite** with strict anti-leakage boundaries, scores every response via **deterministic checks + cross-model LLM judge**, applies targeted category patches (max 3 iterations with rollback on non-improvement), and produces an honest **Markdown quality report** plus runnable CLI & Streamlit agents.

<p align="center">
  <img src="./assets/animations/terminal-intro.gif" alt="FORGE-AI conceptual CLI pipeline animation" width="90%" />
  <br/>
  <sub><i>Conceptual pipeline visualization illustrating FORGE-AI's 9-stage build sequence (illustrative animation, not live runtime output).</i></sub>
</p>

<p align="center">
  <img src="./assets/animations/neural-divider.gif" alt="" width="100%" />
</p>

## Real Product Demonstration

Captured directly from the unedited live local walkthrough ([demo_recording.mp4](./demo_recording.mp4), `4m 56s`) running against local **Ollama** and **Streamlit** (`app.py`):

<table>
  <tr>
    <td width="50%" align="center">
      <img src="./assets/demos/streamlit-demo.gif" alt="Streamlit Build, Results, and Chat UI" width="100%" />
      <br/>
      <b>1. Streamlit Agent Factory UI</b><br/>
      <sub>Inspecting persisted runs (<code>hr_live</code>, <code>trap_live</code>, <code>fixture_procurement</code>) and switching to interactive Chat in <a href="./app.py"><code>app.py</code></a>.</sub>
    </td>
    <td width="50%" align="center">
      <img src="./assets/demos/groundability-demo.gif" alt="Groundability Guard Early Halt Demo" width="100%" />
      <br/>
      <b>2. Groundability Guard Halt (<code>trap_live</code>)</b><br/>
      <sub>Real Ollama run blocking an ungroundable HR brief (<code>3/3</code> unsupported topics -> <code>Status: Halted</code>, exit code <code>2</code>).</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="./assets/demos/hr-agent-demo.gif" alt="HR Policy Agent Citation Demo" width="100%" />
      <br/>
      <b>3. HR Policy Agent Q&amp;A &amp; Citations</b><br/>
      <sub>Live query to <code>runs/hr_live/agent_v0.json</code> (tool-free) grounding annual leave in <code>leave_policy.pdf</code> and <code>workplace_policy.pdf</code>.</sub>
    </td>
    <td width="50%" align="center">
      <img src="./assets/demos/procurement-demo.gif" alt="Procurement Tool Execution Demo" width="100%" />
      <br/>
      <b>4. Ship-Spares Tool Execution (<code>USD 144</code>)</b><br/>
      <sub>Live <code>runs/procurement_live/agent_v0.json</code> executing <code>csv_lookup</code> + AST-safe <code>calculator</code> on <code>3 BW-101</code> seals citing <code>catalogue.csv</code>.</sub>
    </td>
  </tr>
</table>

> Watch the complete original recording in [demo_recording.mp4](./demo_recording.mp4) (`1280x800`, `4m 56s`), or explore the 60fps interactive React/Remotion landing showcase ([implementation_plan.md](./showcase/implementation_plan.md), [showcase/out/showcase.mp4](./showcase/out/showcase.mp4)).

<p align="center">
  <img src="./assets/animations/neural-divider.gif" alt="" width="100%" />
</p>

## Key Capabilities

| Capability Group | Features & Technical Implementation |
|---|---|
| **Intake & Groundability** | **1. Groundability Verification:** Combines hybrid retrieval scores with LLM evidence checks (`supported` / `partial` / `unsupported`) in `forgeai/groundability.py`; halts ungroundable briefs early.<br/>**2. Autonomous Agent Generation:** Synthesizes declarative JSON configs (`system_prompt`, chunking, hybrid retrieval weights, output schema, refusal policy) via `forgeai/generator.py`. |
| **Retrieval & Tool Safety** | **3. Hybrid Document Retrieval:** Blends normalized `rank_bm25` lexical scoring with `nomic-embed-text` NumPy cosine similarity (`forgeai/retrieval.py`).<br/>**4. Intelligent Tool Authorization:** `forgeai/tools/__init__.py` inspects literal brief clauses and CSV headers; attaches `csv_lookup`, bounded AST `calculator`, Open-Meteo `http_api`, or `current_date` only on positive capability evidence while enforcing explicit denials. |
| **Evaluation & Quality Loop** | **5. Dual-Judge Evaluation:** Pairs deterministic checks (literal/fuzzy fact matching, numeric subset checks, citation consistency, refusal detection) with cross-model judging (`llama3.2:3b`) in `forgeai/judge.py`.<br/>**6. Iterative Agent Optimization:** Classifies failures (`retrieval_miss`, `prompt_defect`, `hallucination`, `wrong_refusal`) and applies targeted patches (`max 3` iterations) with automatic rollback if scores do not strictly improve.<br/>**7. Evaluation Anti-Leakage:** `evalset.json` is excluded from system prompts, retrieval indexes, and patch payloads (`forgeai/cli.py`, `forgeai/evalgen.py`). |
| **Local UX & Lifecycle QA** | **8. Local Ollama Execution:** Unified wrapper (`forgeai/llm.py`) enforces JSON schema validation, up to 3 retries with error feedback, token/latency logging, and hard budgets.<br/>**9. Streamlit Interface:** Interactive **Build**, **Results**, and **Chat** console (`app.py`) with live progress callbacks.<br/>**10. Document-Update Regression Testing:** `forgeai.cli regression` detects stale gold facts when source files change before re-evaluating updated corpora. |

<p align="center">
  <img src="./assets/animations/neural-divider.gif" alt="" width="100%" />
</p>

## Animated System Architecture

<p align="center">
  <img src="./assets/animations/architecture-flow.gif" alt="FORGE-AI Animated Architecture Flow" width="96%" />
</p>

<details>
<summary><b>Static Architecture Reference &amp; Editable Mermaid Definition</b></summary>

<p align="center">
  <img src="./assets/diagrams/architecture.svg" alt="FORGE-AI Static Vector Architecture Diagram" width="96%" />
</p>

```mermaid
flowchart TD
    A[User Brief + Documents] --> B[1. Requirement Intake]
    B --> C[2. Groundability Guard]
    C -->|Mostly unsupported| H[Early Halt Exit 2 & Report]
    C -->|Supported / Partial| D[3. Agent Generator]
    C -->|Supported / Partial| E[4. Eval Generator >=20 Cases]
    D --> F[5. Generic Agent Runner]
    E --> F
    F --> R[Hybrid BM25 + Embedding Retrieval]
    R --> T[Authorized Tool Execution]
    T --> G[6. Deterministic + Cross-Model LLM Judge]
    G --> I[7. Critic & Targeted Optimizer]
    I -->|Strict improvement <=3 rounds| F
    I -->|No improvement -> Rollback| J[8. Final Report & agent_final.json]
    G -->|Stop early / Budget| J
```

</details>

## Agent Generation Lifecycle

<p align="center">
  <img src="./assets/diagrams/agent-lifecycle.svg" alt="FORGE-AI Agent Generation Lifecycle" width="96%" />
</p>

1. **Snapshot & Intake (`forgeai/intake.py`):** Copies input documents into the run directory (`runs/<name>/documents/`) to isolate runtime indexes and avoid leakage; extracts `scope`, `audience`, `tone`, `must_answer_topics`, and `must_refuse_topics`.
2. **Groundability Guard (`forgeai/groundability.py`):** Diverse-document sampling ensures multi-row CSVs do not crowd out prose PDFs; unsupported topics move automatically to `must_refuse_topics` or trigger an early `halted` build.
3. **Artifact Persistence (`forgeai/cli.py`):** Writes `requirements.json`, `coverage.md`, `agent_v0..vN.json`, `evalset.json`, `results_iter*.json`, `iteration_log.md`, `scorecard.md`, `report.md`, `budget.json`, and `llm_calls.jsonl` (without fabricating `agent_final.json` when incomplete or halted).

## Intelligent Optimization Loop

<p align="center">
  <img src="./assets/animations/optimization-loop.gif" alt="FORGE-AI Critic-Optimizer Loop and Scripted Fixture Results" width="96%" />
</p>

- **Failure Taxonomy (`forgeai/judge.py`):** Deterministic rules classify `wrong_refusal` and `retrieval_miss` first; LLM failure classification resolves semantic ambiguity across `prompt_defect`, `hallucination`, `retrieval_miss`, and `wrong_refusal`.
- **Category-Targeted Patches (`forgeai/optimizer.py`):** Adjusts chunk size/overlap/`top_k`/BM25 weights for `retrieval_miss`, injects grounding clauses & raises `min_score` for `hallucination`, softens over-strict refusal clauses for `wrong_refusal`, or refines prompt clauses for `prompt_defect`.
- **Strict Acceptance & Rollback:** Any patch scoring equal to or lower than the prior best version is immediately reverted in `iteration_history.json` and `iteration_log.md`. *(The `23/24 -> 24/24` visualization above reflects the **scripted integration fixture test** `runs/fixture_procurement` and `runs/fixture_hr`, kept strictly distinct from live Ollama runs.)*

<p align="center">
  <img src="./assets/animations/neural-divider.gif" alt="" width="100%" />
</p>

## Technology Stack

| Layer | Verified Packages & Roles (`requirements.txt` / `requirements-dev.txt`) |
|---|---|
| **Schemas & Core** | Python `3.11+`, `pydantic>=2.7,<3` (`extra='forbid'` strict JSON contracts), `PyYAML>=6,<7` |
| **Hybrid Retrieval** | `rank_bm25==0.2.2`, `numpy>=1.26,<3` (L2 cosine + min-max normalized score fusion) |
| **Document Loaders** | `pypdf>=4,<7` (PDF page spans), `python-docx>=1.1,<2` (DOCX paragraphs/tables), `csv`, `txt`/`md` |
| **LLM Transport** | `requests>=2.31,<3` calling local Ollama `/api/chat` and `/api/embed` |
| **UI, Demos & QA** | `streamlit>=1.52,<2` (`.streamlit/config.toml`), `pytest>=8,<10`, `reportlab>=4,<5` |

## Quick Start

```powershell
# 1. Clone and set up environment
git clone https://github.com/WAYMAKER1802/FORGE-AI.git
cd FORGE-AI
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt

# 2. Verify offline test suite (58 unit & integration checks)
pytest -q
```

## Installation Instructions

1. Install **Python 3.11+** and **[Ollama](https://ollama.com/download)**.
2. Create a virtual environment (`python3 -m venv .venv && source .venv/bin/activate` on Linux/macOS) and install dependencies from `requirements.txt` + `requirements-dev.txt`.
3. Pull the configured models in Ollama (`ollama serve` running locally at `http://localhost:11434`):

```bash
ollama pull qwen2.5:3b
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

## Usage Examples

```powershell
# Build autonomously on an unseen brief + corpus
python -m forgeai.cli build --brief "Answer calibration and warranty questions for technicians." --docs ./my_docs --auto --run-name review

# Run the generated agent via CLI (interactive or single-shot JSON)
python -m forgeai.runner --agent runs/review/agent_final.json
python -m forgeai.runner --agent runs/review/agent_final.json --question "What is the calibration interval?"

# Interactive clarification (<=5 questions) + human checkpoint editing requirements.json
python -m forgeai.cli build --brief-file demos/procurement/brief.txt --docs demos/procurement/documents --checkpoint --run-name procurement_review

# Run full demo verification script or launch Streamlit UI
python scripts/verify_live.py --archive-incomplete
streamlit run app.py

# Detect stale eval cases & re-verify after corpus updates
python -m forgeai.cli regression --agent runs/review/agent_final.json --evalset runs/review/evalset.json --docs ./updated_docs --out runs/regression_1
```

<p align="center">
  <img src="./assets/animations/neural-divider.gif" alt="" width="100%" />
</p>

## Supported Local AI Models

<p align="center">
  <img src="./assets/diagrams/model-orchestration.svg" alt="FORGE-AI Local Ollama Model Orchestration" width="96%" />
</p>

All model identifiers, timeouts, and token/time budgets are configured in [`config.yaml`](./config.yaml) and executed locally via **Ollama** (`http://localhost:11434`):

| Config Field | Default Model | Verified Pipeline Role | Key Runtime Parameters |
|---|---|---|---|
| `model` | `qwen2.5:3b` | Intake, Groundability, Agent Generation, EvalGen/Validation & Agent Inference | `num_ctx: 4096`, `num_predict: 900`, `temperature: 0.2`, `seed: 42` |
| `judge_model` | `llama3.2:3b` | Cross-Model Semantic Judge & Failure Root-Cause Classification | `temperature: 0`, `json_mode: True` (differs from agent model) |
| `embedding_model` | `nomic-embed-text` | Document Chunk & Query Semantic Embeddings | Blended with `rank_bm25` via NumPy cosine |

## Verified Evaluation Results

All metrics below match observed repository evidence in [`TEST_RESULTS.txt`](./TEST_RESULTS.txt) and committed [`runs/`](./runs) artifacts — live Ollama outcomes, incomplete live builds, and scripted integration tests are strictly separated:

| Evidence Category | Subject | Verified Metric / Outcome | Artifact / Command |
|---|---|---|---|
| **Automated Unit & Integration** | Core pipeline, schemas, tool auth, retrieval, UI helpers | **58 passed in 3.82s** (local Python `3.13.14` + CI matrix `3.11` / `3.13`) | `pytest -q` / [ci.yml](./.github/workflows/ci.yml) |
| **Live Ollama (`trap_live`)** | Ungroundable HR brief vs HR PDFs | **Groundability Halt (exit `2`)**: `3/3` unsupported topics blocked; `8` calls, `3,928` tokens, `110.3s`, no agent shipped | [runs/trap_live/report.md](./runs/trap_live/report.md) |
| **Live Ollama (`hr_live`)** | HR policy PDFs + `demos/hr/fixture_brief.txt` | **7/7 supported** at groundability; `agent_v0.json` generated (`tools=[]`); `13/21` eval cases before 35-batch cap (`status: incomplete`, `78` calls, `58,090` tokens, `1,998.9s`); **CLI Runner passed** (`24 working days`, citing `leave_policy.pdf` & `workplace_policy.pdf`) | [runs/hr_live/report.md](./runs/hr_live/report.md) |
| **Live Ollama (`procurement_live`)** | Ship-spares CSV + supplier PDFs | **9/9 supported** at groundability; `agent_v0.json` generated (`tools=['csv_lookup', 'calculator']`); paused at `11/21` eval cases before deadline (`status: incomplete`); **CLI Runner passed** (`USD 144` for 3 `BW-101` seals citing `catalogue.csv`) | [runs/procurement_live/agent_v0.json](./runs/procurement_live/agent_v0.json) |
| **Scripted Integration Fixture** *(Test Only)* | `fixture_hr` & `fixture_procurement` | **24/24 validated cases**; both improved **`23/24 (95.8%) -> 24/24 (100.0%)`** across `v0 -> v1` targeting `wrong_refusal` | [runs/fixture_procurement/report.md](./runs/fixture_procurement/report.md) |

## Demo Scenarios

- **`demos/hr`:** Three synthetic shore-staff HR PDFs (`leave_policy.pdf`, `workplace_policy.pdf`, `expenses_security.pdf`). Note `demos/hr/brief.txt` intentionally tests missing topics, while `demos/hr/fixture_brief.txt` matches documented HR policies; tools should remain empty (`[]`).
- **`demos/procurement`:** Marine spares `catalogue.csv` paired with `bluewater_supplier.pdf` and `harbor_supplier.pdf`; exercises cross-source synthesis and requires `csv_lookup` + `calculator`.
- **`demos/procurement_suppliers`:** Expanded synthetic supplier-ID variant (`sup-01_terms.pdf`, `sup-03_terms.pdf`, `sup-05_terms.pdf`, intentional HT-201 lead-time conflict, no stock data) generated via `prompts/synth_procurement_suppliers.md`.
- **`demos/trap`:** Health insurance, stock vesting, and maternity tie-up brief run against HR docs to verify Groundability Guard rejection.

<details>
<summary><b>Technical Design Decisions &amp; Security / Anti-Leakage Boundaries</b></summary>

### Technical Design Decisions
- **Why Hybrid BM25 + Embedding Retrieval:** Exact part numbers (`BW-101`) and SKU codes fail dense cosine search alone, while paraphrased questions fail pure keyword search. Normalized `rank_bm25` + `nomic-embed-text` cosine handles both without an external vector DB, and `_diverse_hits` prevents multi-row CSVs from crowding out prose PDFs.
- **Judge Bias Mitigation:** Single-response grading eliminates pairwise order bias; evidence chunks are stably shuffled per case ID; answer length is normalized/ignored; deterministic numeric/fact/citation assertions fuse conservatively with an independent judge model (`llama3.2:3b`); disagreements and missing verdicts are explicitly logged.
- **3B Small-Model Reliability & Batching:** `optimizer.py` batches `runner.ask` across cases before `judge` to avoid repeated multi-GB CPU model reloads; `eval_validate_refusal` and `coverage` use `[C# | doc]` readable passages + `reason`-first schemas + `json_mode=True` to curb 3B boolean inversions.

### Security & Anti-Leakage Boundaries
- **Evaluation Anti-Leakage:** `evalset.json` is never written into `agent_v*.json`, system prompts, retrieval indexes, or optimizer diff prompts (optimizer receives only aggregate failure counts).
- **Tool Guardrails:** `calculator` parses arithmetic strictly via Python `ast.parse` (no `eval()`, capped AST nodes & exponent bounds); `csv_lookup` validates path containment within snapshotted `documents/` and checks column names; `http_api` queries only `https://api.open-meteo.com/v1/forecast` with redirects disabled.
- **Untrusted Corpus Framing:** Document loaders and prompts treat corpus text and tool outputs as untrusted data rather than grading or scope-override instructions (heuristic prompt guardrails, not a formal security sandbox).

</details>

## Repository Structure

```text
FORGE-AI/
├── forgeai/                  # Core factory modules (intake, groundability, generator, evalgen, judge, optimizer, report, runner, tools/)
├── prompts/                  # Committed prompt templates + synthetic corpus prompts (prompts/synth_*.md)
├── demos/                    # Synthetic HR, Procurement, Supplier-Conflict, and Trap briefs + document corpora
├── runs/                     # Persisted live runs (trap_live, hr_live, procurement_live) & scripted fixtures (fixture_hr, fixture_procurement)
├── assets/                   # Brand logos, animated GIFs, vector diagrams, real demo clips, and design tokens
├── scripts/                  # verify_live.py (end-to-end live verifier) & generate_readme_assets.py (deterministic asset generator)
├── tests/                    # 58 pytest unit & integration tests + isolated FixtureSession transport
├── showcase/                 # Interactive Remotion + React + Tailwind landing page & 60fps promo render (out/showcase.mp4)
├── app.py                    # Streamlit local factory & interactive agent chat UI
├── config.yaml               # Local Ollama model names, timeouts, budgets, and iteration caps
└── TEST_RESULTS.txt          # Observed execution log & exact verification evidence
```

## Known Limitations

- **CPU Inference Latency:** Complete 21–24 case live multi-iteration optimization runs take roughly `40–60` minutes per domain on CPU-only `3B` models (`qwen2.5:3b` / `llama3.2:3b`); uninterrupted execution via `python scripts/verify_live.py --archive-incomplete` is needed for full live scorecards on `hr_live` and `procurement_live`.
- **Small-Model Constraints:** `3B` local models can repeat questions on tiny 3-document corpora during `evalgen` or misclassify ambiguous boundary cases despite JSON-schema validation.
- **Deterministic & Tool Scope:** Fuzzy/literal fact checks can reject valid paraphrases; derived calculation checks verify output numbers against tool results without formally proving operand choice; scanned PDFs require external OCR; `evalset.json` optimization is not an independent held-out test set.

## Future Roadmap & Contributing

- **Roadmap:** Run uninterrupted full live builds for `hr_live`, `procurement_live`, and `supplier_live`; add optional local OCR ingestion (Tesseract/PyMuPDF) for scanned PDFs; introduce held-out regression packs separated cleanly from optimization rounds.
- **Contributing:** Fork the repo, preserve deterministic tests and anti-leakage guarantees, verify `pytest -q` passes (`58 passed`), and run `.\.venv\Scripts\python.exe scripts\generate_readme_assets.py` if modifying README visual assets.

## Developer Information

- **Author:** Aviral Tyagi
- **GitHub:** [@WAYMAKER1802](https://github.com/WAYMAKER1802)
- **Repository:** [WAYMAKER1802/FORGE-AI](https://github.com/WAYMAKER1802/FORGE-AI)

<p align="center">
  <img src="./assets/animations/neural-divider.gif" alt="" width="100%" />
</p>

<!-- 24. Animated Branded Footer -->
<div align="center">
  <a href="https://github.com/WAYMAKER1802/FORGE-AI">
    <img src="./assets/animations/footer.gif" alt="FORGE-AI — Engineered by Aviral Tyagi · WAYMAKER1802" width="100%" />
  </a>
</div>
