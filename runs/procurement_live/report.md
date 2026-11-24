# ForgeAI quality report

**Status:** incomplete — intake: all 4 attempts failed

**Backend:** Ollama. Generation: `qwen2.5:3b`; judge: `llama3.2:3b`; embeddings: `nomic-embed-text`.

## Groundability
Requirements were not produced.

## Evaluation and selection
Validated cases: 0. Selected agent version: None. Stop reason: intake: all 4 attempts failed.
Final verified case-pass score: not measured. A generated test set is not a population-wide accuracy estimate; optimization on the same set can overfit. No independent holdout is claimed.
Judge model differs from generation model: True. Single-response rubric, randomized evidence order and strict deterministic/LLM agreement used.
Judge disagreement (any of three verdicts): 0/0 (not measured); missing judge verdicts: 0.

## Per-iteration scorecard
| Round | Pass score | Evaluated | Accepted |
|---|---:|---:|---|

## Selected scorecard
_No evaluated cases._

## Remaining failures
No complete evaluation is available. Do not interpret this as zero failures.

## Evaluation generation audit
No audit messages.

## Budget used
```json
{
  "tokens": 14111,
  "elapsed_seconds": 0.084,
  "calls": 4,
  "failed_calls": 4,
  "estimated_token_calls": 4,
  "token_budget": 300000,
  "seconds_budget": 7200.0
}
```

## Known limitations
- Small local models can misread scope, output malformed JSON, miss paraphrases, or approve weak tests. Schema validity is not semantic correctness.
- Literal facts and fuzzy matching can penalize valid paraphrases; numeric checks are intentionally conservative and may reject legitimate rounding or conversions; successful tool result numbers are recognized.
- Refusals and citations are syntactically guarded, not formally proven. LLM prompt injection defenses and heuristic tool authorization are not a security sandbox.
- Retrieval thresholds are heuristic, not calibrated probabilities. Scanned PDFs require external OCR; large corpora are bounded by configured limits.
- Tools are read-only, with a fixed weather endpoint; tool results are passed to both judges, but successful execution does not prove that the chosen operands or tool invocation were correct. Document-only evals do not fully exercise derived calculations.
- The optimization set is reused for patch selection, but never inserted into agent retrieval or system prompt. An external held-out regression set is recommended.
- Ollama token counts may be estimated for missing metrics/failed calls; network and model scheduling can overshoot a wall-clock deadline. Confidence is not calibrated.
