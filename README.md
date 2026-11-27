<div align="center">

<img src="./.github/assets/banner.svg" alt="ForgeAI Animated Pipeline Banner" width="100%"/>

<br/>

<a href="https://github.com/WAYMAKER1802/FORGE-AI">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=21&duration=2600&pause=900&color=38BDF8&center=true&vCenter=true&width=760&lines=Autonomous+Document-Grounded+Agent+Factory;Hybrid+BM25+%2B+Ollama+Embedding+Cosine+Retrieval;Auto-Eval+Generation+%2B+Anti-Leakage+Guarantees;Cross-Model+Judge+%2B+Critic-Optimizer+Loop" alt="Typing SVG" />
</a>

<p>
  <a href="https://github.com/WAYMAKER1802/FORGE-AI/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/WAYMAKER1802/FORGE-AI/ci.yml?style=for-the-badge&logo=githubactions&logoColor=white&label=CI" alt="CI"/></a>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+"/>
  <img src="https://img.shields.io/badge/Ollama-Local_3B-111827?style=for-the-badge&logo=ollama&logoColor=white" alt="Ollama"/>
  <img src="https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white" alt="Pydantic v2"/>
  <img src="https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit"/>
  <img src="https://img.shields.io/badge/Pytest-58_Passed-10B981?style=for-the-badge&logo=pytest&logoColor=white" alt="58 Tests Passing"/>
</p>

<p>
  <a href="https://skillicons.dev">
    <img src="https://skillicons.dev/icons?i=python,github,git,githubactions,vscode,markdown" alt="Tech Stack"/>
  </a>
</p>

<h3>🎬 Live Walkthrough Preview (Streamlit UI + Local Ollama)</h3>

<a href="./demo_recording.mp4">
  <img src="./.github/assets/demo.gif" alt="ForgeAI Live Demo Walkthrough" width="88%"/>
</a>

<p>
  <sub><b>Auto-playing highlight loop</b> · Watch the full <a href="./demo_recording.mp4"><b>4m 56s Streamlit walkthrough (demo_recording.mp4)</b></a> or the <a href="./showcase/out/showcase.mp4"><b>30s 60fps Remotion motion showcase (showcase/out/showcase.mp4)</b></a>. Run <code>cd showcase &amp;&amp; npm install &amp;&amp; npm run dev</code> to scrub scenes interactively.</sub>
</p>

</div>

---

## ⚡ Quick Verification Snapshot

- **Automated Test Suite:** `58 passed in 3.18s` (`pytest -q`, Python `3.13.14` locally + GitHub Actions CI on Python `3.11` & `3.13`).
- **Live Local Ollama (`0.40.18`):** `qwen2.5:3b` (generation), `llama3.2:3b` (judge), `nomic-embed-text` (embeddings).
  - **Groundability Guard (`trap_live`):** Clean halt (exit `2`, `3/3` unsupported topics blocked).
  - **HR Policy Agent (`runs/hr_live/agent_v0.json`):** `7/7` supported topics, tool-free, cited `leave_policy.pdf` (`24 working days`).
  - **Ship-Spares Agent (`runs/procurement_live/agent_v0.json`):** `9/9` supported topics, justified `csv_lookup` + `calculator`, computed `USD 144` citing `catalogue.csv`.
- **Honest Scope:** On local CPU, `hr_live` eval generation stopped at `13/21` cases under the 35-batch cap and `procurement_live` was paused at `11/21` cases before submission; scripted integration runs (`runs/fixture_hr`, `runs/fixture_procurement`) verify the full 24-case `v0 → v1` optimization loop offline. See [`TEST_RESULTS.txt`](./TEST_RESULTS.txt).

---

## 🛠️ Setup (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
ollama pull qwen2.5:3b
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

> Linux/macOS: `python3 -m venv .venv && source .venv/bin/activate`. Model names, budgets, and eval counts live in `config.yaml`.

---

## 🚀 One-Command Demo Runs & Unseen Inputs

```powershell
# Unattended builds on contrasting corpora + ungroundable trap
python -m forgeai.cli build --brief-file demos/hr/fixture_brief.txt --docs demos/hr/documents --auto --run-name hr_demo
python -m forgeai.cli build --brief-file demos/procurement/brief.txt --docs demos/procurement/documents --auto --run-name procurement_demo
python -m forgeai.cli build --brief-file demos/trap/brief.txt --docs demos/hr/documents --auto --run-name trap_demo

# Preflight + end-to-end live verifier
python scripts/verify_live.py --archive-incomplete

# Build on any unseen brief & corpus, then chat via CLI or Streamlit UI
python -m forgeai.cli build --brief "Answer calibration and warranty questions for technicians." --docs ./my_docs --auto --run-name review
python -m forgeai.runner --agent runs/review/agent_final.json --question "What is the calibration interval?"
streamlit run app.py
```

<details>
<summary><b>More CLI flags & regression checks</b></summary>

- Omit `--auto` for interactive clarification (up to 5 questions); pass `--checkpoint` to approve/edit `requirements.json` before grounding.
- Exit code `0` = certified build with `agent_final.json`; `2` = halted (ungroundable) or incomplete.
- Run document-update regression check:
  `python -m forgeai.cli regression --agent runs/review/agent_final.json --evalset runs/review/evalset.json --docs ./updated_docs --out runs/regression_1`

</details>

---

## 🧠 Architecture

```mermaid
flowchart TD
    A[Brief & Documents] --> B[1. Intake: <=5 questions / --auto]
    B --> C[2. Groundability Guard: retrieval + LLM check]
    C -->|Mostly unsupported| H[Halt cleanly & report gaps]
    C --> D[3. Agent Generator: prompt, params, justified tools]
    C --> E[4. Eval Generator: >=20 validated cases, zero leakage]
    D --> F[Generic Runner + Hybrid BM25/Cosine + Tools]
    E --> F
    F --> G[5. Dual Judge: deterministic + cross-model LLM]
    G --> I[6. Critic-Optimizer: max 3 targeted patches + rollback]
    I -->|Strict score improvement| F
    G --> J[7. Honest Report + 8. Runnable agent_final.json]
    I -->|Plateau or budget limit| J
```

---

## 🔬 Design Decisions

| Area | Decision & Why |
|---|---|
| **Hybrid BM25 + Embedding Retrieval** | Exact SKU IDs (`BW-101`) and policy numbers fail dense cosine search alone, while paraphrased queries (`"annual time off"`) miss pure BM25. Normalized `rank_bm25` + `nomic-embed-text` cosine resolves both with zero vector DB overhead, and diverse-doc selection stops multi-row CSVs from crowding out PDFs. |
| **Judge Bias Defenses** | Single-response scoring avoids pairwise position bias; evidence chunks are shuffled with deterministic per-case seeds; answer length is ignored; deterministic numeric/citation/key-fact checks combine conservatively with a separate judge model (`llama3.2:3b` vs agent `qwen2.5:3b`), surfacing all disagreements in `report.md`. |
| **Tool Guardrails & Anti-Leakage** | Tools are authorized independently from positive brief capabilities + literal quotes while blocking negated/unjustified tools (`hr_live` gets `tools=[]`). `evalset.json` is never exposed to retrieval, system prompts, or optimizer patch payloads. |
| **CPU Batching** | `optimizer.py` runs all case inference (`qwen2.5:3b`) before all judge passes (`llama3.2:3b`) to eliminate repeated multi-GB model reloads on CPU laptops. |

---

## 📊 Demo Runs & Artifacts

| Run | Domain | Tools | Outcome | Report / Artifact |
|---|---|---|---|---|
| `runs/trap_live` | HR PDFs + ungroundable brief | None | **Halted (exit 2)** — 3/3 unsupported blocked | [report.md](./runs/trap_live/report.md) |
| `runs/hr_live` | HR policy PDFs (`fixture_brief.txt`) | None | **Live partial** — 7/7 supported, CLI cited `leave_policy.pdf` (`24 working days`) | [report.md](./runs/hr_live/report.md) |
| `runs/procurement_live` | Spares CSV + supplier PDFs | `csv_lookup`, `calculator` | **Live partial** — 9/9 supported, CLI computed `USD 144` citing `catalogue.csv` | [agent_v0.json](./runs/procurement_live/agent_v0.json) |
| `runs/fixture_hr` | HR scripted integration | None | **Scripted fixture (`TEST FIXTURE ONLY`)** — 23/24 → 24/24 | [report.md](./runs/fixture_hr/report.md) |
| `runs/fixture_procurement` | Procurement scripted integration | `csv_lookup`, `calculator` | **Scripted fixture (`TEST FIXTURE ONLY`)** — 23/24 → 24/24 | [report.md](./runs/fixture_procurement/report.md) |

---

## 📁 Repo Layout

- `forgeai/` — Modular pipeline (`intake`, `groundability`, `generator`, `evalgen`, `judge`, `optimizer`, `report`, `runner`, `llm`, `retrieval`, `tools/`, `cli`)
- `prompts/` — All committed prompt templates (`intake`, `coverage`, `generator`, `evalgen`, `eval_validate*`, `judge`, `classify`, `patch_*`, `synth_*`)
- `demos/` & `runs/` — Contrasting HR, Ship-Spares Procurement, Supplier Variant & Trap corpora + generated artifacts
- `tests/` — `58` pytest unit & integration tests (`python -m tests.run_fixture_demos`)
- `app.py` — Streamlit UI (`Build`, `Results`, `Chat`)

---

## ⚠️ Known Limitations

- Full 21–24 case live multi-iteration optimization runs take ~40–60 minutes per domain on CPU-only 3B models (`qwen2.5:3b` / `llama3.2:3b`); full live scorecards for `hr_live` and `procurement_live` require an uninterrupted full run (`python scripts/verify_live.py --archive-incomplete`).
- Literal/fuzzy key-fact matching can penalize valid paraphrases; derived calculation checks verify output numbers against tool payloads without proving operand selection.
- Scanned PDFs require external OCR; heuristic thresholds and injection filters are guardrails rather than a formal security sandbox; `evalset.json` is not an independent held-out benchmark.
