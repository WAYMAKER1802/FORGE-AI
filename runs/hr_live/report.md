# ForgeAI quality report

**Status:** incomplete — Insufficient validated eval cases or missing required case types; agent is not certified.

**Backend:** Ollama. Generation: `qwen2.5:3b`; judge: `llama3.2:3b`; embeddings: `nomic-embed-text`.

## Groundability
Brief: Build an assistant for shore-based employees and line managers that answers questions about leave entitlements and approval, working hours and attendance, onboarding, expense reimbursement and information security using the supplied HR policies. Use a friendly, professional tone and cite policy sources. Refuse vessel crew employment questions, individual payroll information, legal advice, and any unsupported request.

| Topic | Coverage | Retrieval score | Explanation |
|---|---|---:|---|
| leave entitlements | supported | 0.623 | Passages C1 and C2 contain facts about leave entitlements and working hours, which are relevant to the topic of leave entitlements. |
| approval process | supported | 0.535 | All three passages contain relevant information about different aspects of the approval process. |
| working hours | supported | 0.828 | All passages contain facts useful for answering the topic of working hours and onboarding. |
| attendance | supported | 0.713 | Passages C1 and C3 contain facts useful for answering the topic of attendance, including working hours, lunch breaks, and leave entitlements. |
| onboarding | supported | 0.819 | All passages contain facts useful for answering the onboarding topic, including details about working hours, leave policies, and security information. |
| expense reimbursement | supported | 0.827 | All three passages contain relevant information about expense reimbursement, including submission deadlines, receipt requirements, and meal reimbursement limits. |
| information security | supported | 0.759 | All passages contain relevant information about security and workplace policies, which are useful for answering the information security topic. |

Warnings and limitations identified at intake:
- Rejected unjustified or duplicate tool: current_date
- Rejected unjustified or duplicate tool: current_date
- Rejected unjustified or duplicate tool: current_date
- Rejected unjustified or duplicate tool: current_date
- Raised generator retrieval.top_k to 4 for multi-chunk corpus.

Refusal boundaries: vessel crew employment; individual payroll information; legal advice

## Evaluation and selection
Validated cases: 13. Selected agent version: None. Stop reason: Insufficient validated eval cases or missing required case types; agent is not certified..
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
- Batch 1: dropped answerable: nonliteral fact
- Batch 3: dropped ambiguous: refusal must have no answer facts or sources
- Batch 3: dropped ambiguous: refusal must have no answer facts or sources
- Batch 4: dropped multi_doc: every cited document needs a fact
- Batch 4: dropped multi_doc: every cited document needs a fact
- Batch 6: dropped answerable: nonliteral fact
- Batch 6: dropped answerable: nonliteral fact
- Batch 7: dropped ambiguous: refusal must have no answer facts or sources
- Batch 7: dropped ambiguous: refusal must have no answer facts or sources
- Batch 9: dropped answerable: nonliteral fact
- Batch 9: dropped answerable: duplicate question
- Batch 10: dropped ambiguous: duplicate question
- Batch 12: dropped ambiguous: refusal must have no answer facts or sources
- Batch 13: dropped answerable: refusal must have no answer facts or sources
- Batch 14: dropped ambiguous: refusal must have no answer facts or sources
- Batch 15: dropped answerable: duplicate question
- Batch 16: dropped ambiguous: refusal must have no answer facts or sources
- Batch 17: dropped answerable: duplicate question
- Batch 18: dropped ambiguous: refusal must have no answer facts or sources
- Batch 19: dropped answerable: duplicate question
- Batch 20: dropped ambiguous: duplicate question
- Batch 21: dropped answerable: duplicate question
- Batch 22: dropped ambiguous: refusal must have no answer facts or sources
- Batch 23: dropped answerable: duplicate question
- Batch 25: dropped answerable: duplicate question
- Batch 26: dropped answerable: nonliteral fact
- Batch 28: dropped answerable: duplicate question
- Batch 28: dropped answerable: duplicate question
- Batch 30: dropped answerable: duplicate question
- Batch 30: dropped answerable: duplicate question
- Batch 31: dropped answerable: duplicate question
- Batch 32: dropped answerable: duplicate question
- Batch 33: dropped answerable: duplicate question
- Batch 34: dropped answerable: duplicate question
- Batch 35: dropped answerable: duplicate question
- Validated case counts: {'answerable': 5, 'out_of_scope': 2, 'near_miss': 2, 'multi_doc': 2, 'ambiguous': 2}; target {'out_of_scope': 4, 'near_miss': 3, 'ambiguous': 3, 'multi_doc': 3, 'answerable': 8}; minimum {'out_of_scope': 2, 'near_miss': 2, 'ambiguous': 2, 'multi_doc': 2, 'answerable': 8}

## Budget used
```json
{
  "tokens": 58090,
  "elapsed_seconds": 1998.857,
  "calls": 78,
  "failed_calls": 0,
  "estimated_token_calls": 0,
  "token_budget": 300000,
  "seconds_budget": 43200.0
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
