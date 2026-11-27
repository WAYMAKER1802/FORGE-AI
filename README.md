# ForgeAI — the agent factory

A local, document-grounded agent builder for unseen briefs. Python 3.11+, Ollama, Pydantic v2, BM25 + NumPy cosine. No agent framework or cloud API required.

**Verification status:** All **58 automated tests** pass (`pytest -q`, Python 3.13.14). Live Ollama (`qwen2.5:3b` generation, `llama3.2:3b` judge, `nomic-embed-text` embeddings) verified across Intake, Groundability (`trap_live` halted cleanly exit 2 with 3/3 unsupported topics; `hr_live` 7/7 supported; `procurement_live` 9/9 supported), Agent Generation (`hr_live/agent_v0.json` tool-free, `procurement_live/agent_v0.json` with `csv_lookup` + `calculator`), CLI Runner Q&A with citations, and Streamlit UI browser walkthrough (`demo_recording.mp4`). The two `runs/fixture_*` folders are deterministic scripted integration runs covering the full 24-case v0→v1 optimization loop offline. On local CPU, `hr_live` eval generation stopped at 13/21 cases (`duplicate question` cap under 35 batches) and `procurement_live` stopped at 11/21 cases before the upload deadline, so live final optimization scorecards are not claimed. See `TEST_RESULTS.txt`.

## Setup (Windows PowerShell)

Install [Ollama](https://ollama.com/download) and Python 3.11+. Open a terminal in this directory.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
ollama pull qwen2.5:3b
ollama pull llama3.2:3b
ollama pull nomic-embed-text
ollama list
```

Keep Ollama running (desktop app or `ollama serve` in a separate terminal). On Linux/macOS use `python3 -m venv .venv` and `source .venv/bin/activate`. On a RAM-constrained machine, set `judge_model` to the generation model in `config.yaml`; this sacrifices judge independence and is reported. Configure model names, timeout, context, eval count and budgets in that file.

## Live verification (recommended before submission)

Once Ollama is running and all three configured models have been pulled, execute:

```sh
python scripts/verify_live.py --archive-incomplete
```

The script checks `/api/tags`, archives only prior incomplete runs, then attempts HR, procurement and trap with real Ollama. It checks for complete agents in the first two runs and a clean trap halt (exit 2, `status: halted`, no final agent). It also validates runner output and checks for a non-refused answer with sources. Its smoke checks do not establish semantic accuracy. Read the run reports and `audit/live_verify_*/summary.json` to inspect results. A nonzero exit indicates missing models, wrong run status or failed runner verification. No fixture fallback is used.

## One-command demo runs

```sh
python -m forgeai.cli build --brief-file demos/hr/brief.txt --docs demos/hr/documents --auto --run-name hr_live
python -m forgeai.cli build --brief-file demos/procurement/brief.txt --docs demos/procurement/documents --auto --run-name procurement_live
```

Run names must be new. The bundled `*_live` folders contain failed connection attempts; use the verification script with `--archive-incomplete` or rename those folders before manually reusing their names. Each build snapshots loaded docs into its run directory for portable replay. Use only the actual document folder as `--docs`, not the repo or run directory. Unsupported or unreadable files are logged. Exit code 0 = complete evaluation and a selected definition; 2 = halted/incomplete. A complete evaluation is not a guarantee of quality.

## Unseen input and agent runner

```sh
python -m forgeai.cli build --brief "Answer calibration and warranty questions for technicians." --docs ./my_docs --auto --run-name review
python -m forgeai.runner --agent runs/review/agent_final.json
python -m forgeai.runner --agent runs/review/agent_final.json --question "What is the calibration interval?"
```

Omit `--auto` for up to five questions in an interactive terminal. Add `--checkpoint` to allow requirements editing before grounding. Redirected stdin uses automatic defaults. `--config path.yaml` overrides defaults. `--docs` in the runner can replace the snapshot. `/quit` exits.

## Architecture

```mermaid
flowchart TD
    A[Brief and documents] --> B[Intake]
    B --> C[Groundability]
    C -->|Mostly unsupported| H[Halt and report]
    C --> D[Agent definition]
    C --> E[Independent eval generation and validation]
    D --> F[Generic runner]
    E --> F
    F --> G[Deterministic plus LLM judge]
    G --> I[Failure classification and targeted patch]
    I -->|Strict improvement; baseline + max three patches| F
    G --> J[Selected definition and quality report]
    I -->|No improvement or budget| J
```

- **Retrieval:** file/page/row identifiers, overlapping chunks, BM25 for exact identifiers and cosine for semantic similarity, bounded score threshold. `rank_bm25` is preferred; an in-tree BM25 fallback permits offline smoke tests. Embeddings always use configured Ollama in production.
- **Trust boundaries:** JSON schema is passed to Ollama and validated with Pydantic. Initial attempt + up to 3 retries with error feedback; token/latency log. Tool selection requires a positive independently matched capability and literal brief quote; CSV field names provide corpus-specific lookup evidence. Negated requests veto authorization, live tools require explicit need, and the generator never auto-attaches omitted tools. Runtime tools have strict arguments and an allowlist. No arbitrary HTTP endpoints or Python `eval`.
- **Evaluation:** at least 20 generated cases across answerable, refusal, ambiguous, multi-doc and near-miss types (multi-doc impossible for one file). Literal token-normalized quotes (formatting tolerance without numeric substitution), source/sample validation, deduplication, related cross-document pairs, rejection-aware smaller batches and independent semantic check. A documented shortfall from the configured target is allowed only if at least 20 cases and minimum type quotas are satisfied. The agent sees only the current question, never the gold answer or test set. The optimizer sees aggregate failure types, not gold facts.
- **Judge:** literal/fuzzy fact matching, numeric and citation checks (successful tool result values count as additional numeric evidence; tool errors do not), refusal detection and a concise independent LLM rubric. Single-response judging avoids pairwise position bias; seeded evidence shuffle and strict agreement are conservative. Disagreement and missing verdicts are reported.
- **Optimization:** baseline v0 plus up to three targeted patch attempts (four evaluations maximum). One failure category is patched per attempt; reject equal or worse scores, try another untried category if possible, and preserve a prior complete best when budget interrupts. No full regeneration. Budgets include embedding calls; unavailable token counts are estimated.

## Run artifacts

`requirements.json`, `coverage.md`, `agent_v*.json`, `evalset.json`, `results_iter*.json`, `iteration_history.json`, `iteration_log.md`, `scorecard.md`, `agent_final.json`, `results_final.json`, `report.md`, `budget.json`, `llm_calls.jsonl`, `state.json`, `documents/`. Incomplete runs preserve available artifacts, with no fabricated final agent or scores. Synthesis prompts and reproducible fictional demo corpus are committed in `prompts/` and `demos/`.

## Tests and optional UI / regression

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
streamlit run app.py
python -m forgeai.cli regression --agent runs/review/agent_final.json --evalset runs/review/evalset.json --docs ./updated_docs --out runs/regression_1
```

The Streamlit interface uses the light palette in `.streamlit/config.toml`. Run it from the repo root with Streamlit 1.52+ (installed by `requirements-dev.txt`). Sidebar pages:
- **Build:** enter a brief, upload a directory or files (or use a local path), then run with automatic clarifications. Progress reflects actual stages and judged-case counts, not a time estimate. Documents are snapshotted into the run before temporary uploads are removed.
- **Results:** select any persisted run, including halted or incomplete runs, to inspect requirements, coverage, scores, patch/rollback details and the honest report. Fixture scores are explicitly marked.
- **Chat:** select a completed run, enter any local agent JSON path, or upload an agent JSON with its document folder. Displays answers, citations and refusal flags. Chat history is displayed locally; each question is evaluated independently by the agent.

UI is for trusted local users only. Streamlit browser interaction was recorded in `demo_recording.mp4`. Regression identifies stale gold facts separately. `python -m tests.run_fixture_demos` reproduces test-only artifacts (remove or rename the existing fixture run folders first). The fixture backend is isolated in tests, unavailable from the production CLI.

### Additional demo inputs

The revised `demos/hr/brief.txt` intentionally requests topics that may be absent from the unchanged HR policies. The original fixture briefs are saved separately as `fixture_brief.txt` for reproducibility. The supplier variant uses a synthetic supplier-ID mapping (BMS-01 → SUP-01; HTP-02 split by SKU into SUP-03 and SUP-05), removes stock data and deliberately conflicts on HT-201 lead time. Its synthesis prompt is `prompts/synth_procurement_suppliers.md`, not the unrelated HR synthesis file. Its Markdown, PDF and generation scripts are in `demos/procurement_suppliers/`. Neither variant nor trap has measured live model quality yet.

```sh
python -m forgeai.cli build --brief-file demos/procurement_suppliers/brief.txt --docs demos/procurement_suppliers/documents --auto --run-name supplier_live
python -m forgeai.cli build --brief-file demos/trap/brief.txt --docs demos/hr/documents --auto --run-name trap_live
```

The trap should halt if the documents cannot answer its requested topics; a model connection error is not a successful trap test.

## Known limitations

Real small-model quality, unseen-brief success rate and latency remain unmeasured in this environment. The `.venv` was created using Python 3.13.5, but dependency installation was blocked by unavailable package downloads; offline tests used preinstalled packages and the in-tree BM25 fallback. `rank-bm25` and Streamlit were not installed here. On a connected machine install all requirements, including rank-bm25, and run the tests again. Eval generation can run out of valid cases and halt; thresholds and tool authorization are heuristic; exact facts can penalize paraphrases; successful tool output is recognized but does not prove that chosen operands were correct; computed answers are not fully assessed by document-only evals; scanned PDFs require OCR outside this project. The optimized eval set is not a held-out benchmark. Prompt injection defenses are not a formal sandbox. Token estimates and wall-clock deadlines are best effort. No live hosting, prompt tournament or human-baseline claims.
