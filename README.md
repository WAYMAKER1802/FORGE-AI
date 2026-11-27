# ForgeAI — Autonomous Agent Factory

[![CI](https://github.com/WAYMAKER1802/FORGE-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/WAYMAKER1802/FORGE-AI/actions/workflows/ci.yml)

A local, document-grounded agent builder for unseen briefs and heterogeneous document folders. Built with Python 3.11+, local Ollama models (`qwen2.5:3b` generation, `llama3.2:3b` judge, `nomic-embed-text` embeddings), Pydantic v2 strict schemas, and hybrid BM25 + NumPy cosine retrieval — with zero heavy agent frameworks or cloud APIs.

> **Walkthrough video:** [demo_recording.mp4](./demo_recording.mp4) (`4m 56s` live Streamlit UI + Ollama CLI/Chat demo across HR, trap halt, and procurement tool calls).
>
> **Verification status:** **58 automated tests** pass (`pytest -q`, Python 3.13.14). Live Ollama (`0.40.18`) verified end-to-end on Intake, Groundability (`trap_live` halted cleanly exit `2` with `3/3` unsupported topics; `hr_live` `7/7` supported; `procurement_live` `9/9` supported), Agent Generation (`hr_live/agent_v0.json` tool-free; `procurement_live/agent_v0.json` with justified `csv_lookup` + `calculator`), live CLI Runner citations & calculations (`USD 144` for 3 `BW-101` seals), and Streamlit UI walkthrough. On local CPU, `hr_live` eval generation stopped at `13/21` cases under the 35-batch cap and `procurement_live` was paused at `11/21` before submission, while deterministic scripted runs (`runs/fixture_hr`, `runs/fixture_procurement`) exercise the full 24-case `v0 → v1` optimization loop offline. See [`TEST_RESULTS.txt`](./TEST_RESULTS.txt).

## Setup (Windows PowerShell)

Install [Ollama](https://ollama.com/download) and Python 3.11+.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
ollama pull qwen2.5:3b
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

On Linux/macOS use `python3 -m venv .venv` and `source .venv/bin/activate`. Model names, timeouts, budgets, and eval counts are configurable in `config.yaml`.

## One-Command Demo Runs & Unseen Inputs

```powershell
# Unattended builds on the two contrasting demos + ungroundable trap
python -m forgeai.cli build --brief-file demos/hr/fixture_brief.txt --docs demos/hr/documents --auto --run-name hr_demo
python -m forgeai.cli build --brief-file demos/procurement/brief.txt --docs demos/procurement/documents --auto --run-name procurement_demo
python -m forgeai.cli build --brief-file demos/trap/brief.txt --docs demos/hr/documents --auto --run-name trap_demo

# Full preflight + live verification script
python scripts/verify_live.py --archive-incomplete

# Build on any unseen brief & folder, then run interactively
python -m forgeai.cli build --brief "Answer calibration and warranty questions for technicians." --docs ./my_docs --auto --run-name review
python -m forgeai.runner --agent runs/review/agent_final.json
python -m forgeai.runner --agent runs/review/agent_final.json --question "What is the calibration interval?"

# Streamlit UI (Build / Results / Chat) and Regression Check
streamlit run app.py
python -m forgeai.cli regression --agent runs/review/agent_final.json --evalset runs/review/evalset.json --docs ./updated_docs --out runs/regression_1
```

Omit `--auto` for interactive clarification (max 5 questions); add `--checkpoint` to approve/edit `requirements.json` before grounding. Exit code `0` = certified build; `2` = halted (ungroundable) or incomplete.

## Architecture

```mermaid
flowchart TD
    A[Brief and documents] --> B[1. Intake: <=5 questions / --auto]
    B --> C[2. Groundability Guard: retrieval + LLM check]
    C -->|Mostly unsupported| H[Halt cleanly and report gaps]
    C --> D[3. Agent Generator: prompt, params, justified tools]
    C --> E[4. Eval Generator: >=20 validated cases, zero leakage]
    D --> F[Runner + Hybrid BM25/Cosine + Tools]
    E --> F
    F --> G[5. Dual Judge: deterministic + cross-model LLM]
    G --> I[6. Critic-Optimizer: max 3 targeted patches + rollback]
    I -->|Strict improvement| F
    G --> J[7. Honest Report + 8. Runnable agent_final.json]
    I -->|Plateau or budget limit| J
```

## Design Decisions

- **Why hybrid BM25 + embedding retrieval:** Exact part numbers (`BW-101`), error codes, and SKU IDs fail dense semantic similarity alone, while paraphrased policy questions (`"annual time off"`) miss pure keyword matching. Combining normalized `rank_bm25` lexical scores with Ollama `nomic-embed-text` NumPy cosine scores resolves both modes without external vector database infrastructure. Diverse document selection prevents multi-row CSVs from crowding out short PDF policy files.
- **How judge biases are handled:** Evaluation avoids pairwise position bias by judging single responses against an explicit rubric (`reason` before boolean verdicts, deterministic refusal parity combined with cross-model grounding/correctness). Evidence chunks are stably shuffled with a per-case seed, answer length is ignored, deterministic numeric/citation/key-fact checks run alongside the separate judge model (`llama3.2:3b` vs agent `qwen2.5:3b`), and every disagreement is surfaced in `report.md`.
- **Tool trust boundaries & anti-leakage:** `generator.py` independently authorizes tools against positive capabilities and literal quotes in the brief while rejecting negated/unjustified tools (e.g., HR never receives `http_api` or `calculator`). The generated test set (`evalset.json`) is strictly isolated from agent prompts, retrieval, and patch inputs.
- **CPU latency optimization:** `optimizer.py` batches all agent inference (`runner.ask`) across cases before batching all judge evaluations (`judge`), avoiding repeated multi-gigabyte 3B model reloads inside Ollama on CPU-only laptops.

## Demo & Artifacts Overview

| Run | Domain | Tools Selected | Status / Outcome | Artifact |
|---|---|---|---|---|
| `runs/trap_live` | HR docs + stock/medical trap brief | None | **Halted (exit 2)** — 3/3 unsupported caught | [report.md](./runs/trap_live/report.md) |
| `runs/hr_live` | HR policy PDFs (`fixture_brief.txt`) | None | **Live partial** — 7/7 supported, CLI runner cited `leave_policy.pdf` (`24 working days`) | [report.md](./runs/hr_live/report.md) |
| `runs/procurement_live` | Spares CSV + supplier PDFs | `csv_lookup`, `calculator` | **Live partial** — 9/9 supported, CLI runner computed `USD 144` citing `catalogue.csv` | [agent_v0.json](./runs/procurement_live/agent_v0.json) |
| `runs/fixture_hr` | HR scripted integration | None | **Scripted fixture (`TEST FIXTURE ONLY`)** — 23/24 → 24/24 | [report.md](./runs/fixture_hr/report.md) |
| `runs/fixture_procurement` | Procurement scripted integration | `csv_lookup`, `calculator` | **Scripted fixture (`TEST FIXTURE ONLY`)** — 23/24 → 24/24 | [report.md](./runs/fixture_procurement/report.md) |

## Repo Layout

`forgeai/` (pipeline stages, hybrid retrieval, schemas, LLM wrapper, generic runner, tool registry `tools/`), `prompts/` (all committed system, eval-gen, judge, patch, and corpus synthesis prompts), `demos/` (`hr/`, `procurement/`, `procurement_suppliers/`, `trap/`), `runs/` (committed demo & live run artifacts), `tests/` (`58` pytest unit & integration tests), `scripts/` (`verify_live.py`), `app.py` (Streamlit UI).

## Known Limitations

- Full 21–24 case live multi-iteration optimization runs take ~40–60 minutes per domain on CPU-only 3B models (`qwen2.5:3b` / `llama3.2:3b`); `hr_live` and `procurement_live` live scorecards require an uninterrupted full run (see `scripts/verify_live.py`).
- Literal/fuzzy key-fact matching is conservative and can penalize valid paraphrases or unprinted unit conversions; derived calculations are checked against tool output numbers without proving chosen operand correctness.
- Scanned PDFs require external OCR; prompt injection defenses and heuristic thresholds are guardrails rather than a formal security sandbox; `evalset.json` optimization is not an independent held-out benchmark.
