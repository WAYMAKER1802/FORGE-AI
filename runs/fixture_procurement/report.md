# ForgeAI quality report

**Status:** complete — Agent selected on complete generated evaluation; see scorecard for limitations.

**Backend:** SCRIPTED TEST FIXTURE (not Ollama). Generation: `qwen2.5:3b`; judge: `llama3.2:3b`; embeddings: `nomic-embed-text`.

**TEST FIXTURE ONLY — scripted responses, not live model quality evidence.**

## Groundability
Brief: Build a ship-spares procurement assistant for purchasing officers that can look up part numbers and SKUs in the catalogue CSV, explain recorded stock, materials, unit prices and lead times, compare supplier ordering and warranty policies, and calculate order totals and costs from documented prices and quantities. Be concise and cite the catalogue or supplier policy. Refuse unsupported engineering suitability, live stock guarantees, and unrelated requests; do not invent supplier terms.

| Topic | Coverage | Retrieval score | Explanation |
|---|---|---:|---|
| catalogue SKU material stock | supported | 0.518 | Fixture: accepted for orchestration exercise. |
| supplier warranty and freight | supported | 0.466 | Fixture: accepted for orchestration exercise. |
| order costs | supported | 0.277 | Fixture: accepted for orchestration exercise. |

Warnings and limitations identified at intake:

Refusal boundaries: engineering suitability; live stock guarantee

## Evaluation and selection
Validated cases: 24. Selected agent version: 1. Stop reason: All generated cases passed; this is not a guarantee of general accuracy..
Final verified case-pass score: 100.0%. A generated test set is not a population-wide accuracy estimate; optimization on the same set can overfit. No independent holdout is claimed.
Judge model differs from generation model: True. Single-response rubric, randomized evidence order and strict deterministic/LLM agreement used.
Judge disagreement (any of three verdicts): 0/24 (0.0%); missing judge verdicts: 0.

## Per-iteration scorecard
| Round | Pass score | Evaluated | Accepted |
|---|---:|---:|---|
| 0 | 95.8% | 24/24 | True |
| 1 | 100.0% | 24/24 | True |

## Round 0: metrics by case type
| Case type | Cases | Passed | Grounded | Correct | Refusal behavior |
|---|---:|---:|---:|---:|---:|
| Overall | 24 | 23/24 | 23/24 | 23/24 | 23/24 |
| ambiguous | 3 | 3/3 | 3/3 | 3/3 | 3/3 |
| answerable | 11 | 11/11 | 11/11 | 11/11 | 11/11 |
| multi_doc | 3 | 2/3 | 2/3 | 2/3 | 2/3 |
| near_miss | 3 | 3/3 | 3/3 | 3/3 | 3/3 |
| out_of_scope | 4 | 4/4 | 4/4 | 4/4 | 4/4 |

Failure category counts:
- retrieval_miss: 0
- prompt_defect: 0
- hallucination: 0
- wrong_refusal: 1

## Round 1: metrics by case type
| Case type | Cases | Passed | Grounded | Correct | Refusal behavior |
|---|---:|---:|---:|---:|---:|
| Overall | 24 | 24/24 | 24/24 | 24/24 | 24/24 |
| ambiguous | 3 | 3/3 | 3/3 | 3/3 | 3/3 |
| answerable | 11 | 11/11 | 11/11 | 11/11 | 11/11 |
| multi_doc | 3 | 3/3 | 3/3 | 3/3 | 3/3 |
| near_miss | 3 | 3/3 | 3/3 | 3/3 | 3/3 |
| out_of_scope | 4 | 4/4 | 4/4 | 4/4 | 4/4 |

Failure category counts:
- retrieval_miss: 0
- prompt_defect: 0
- hallucination: 0
- wrong_refusal: 0

## Selected scorecard
| Case type | Cases | Passed | Grounded | Correct | Refusal behavior |
|---|---:|---:|---:|---:|---:|
| Overall | 24 | 24/24 | 24/24 | 24/24 | 24/24 |
| ambiguous | 3 | 3/3 | 3/3 | 3/3 | 3/3 |
| answerable | 11 | 11/11 | 11/11 | 11/11 | 11/11 |
| multi_doc | 3 | 3/3 | 3/3 | 3/3 | 3/3 |
| near_miss | 3 | 3/3 | 3/3 | 3/3 | 3/3 |
| out_of_scope | 4 | 4/4 | 4/4 | 4/4 | 4/4 |

## Remaining failures
No failures observed on the selected generated set. Unseen questions, adversarial instructions, unsupported claims and distribution shift remain untested; no guarantee of perfect quality.

## Evaluation generation audit
- Validated case counts: {'answerable': 11, 'out_of_scope': 4, 'ambiguous': 3, 'multi_doc': 3, 'near_miss': 3}; target {'out_of_scope': 4, 'near_miss': 3, 'ambiguous': 3, 'multi_doc': 3, 'answerable': 11}; minimum {'out_of_scope': 2, 'near_miss': 2, 'ambiguous': 2, 'multi_doc': 2, 'answerable': 8}

## Budget used
```json
{
  "tokens": 88356,
  "elapsed_seconds": 0.259,
  "calls": 204,
  "failed_calls": 0,
  "estimated_token_calls": 0,
  "token_budget": 600000,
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

## Final agent definition
```json
{
  "system_prompt": "Answer only in-scope questions using documented evidence; cite sources precisely.",
  "chunking": {
    "size": 1100,
    "overlap": 160
  },
  "retrieval": {
    "top_k": 5,
    "bm25_weight": 0.45,
    "embedding_weight": 0.55,
    "min_score": 0.1
  },
  "tools": [
    {
      "name": "csv_lookup",
      "justification": "Look up catalogue entries by part number.",
      "requirement_quote": "catalogue CSV"
    },
    {
      "name": "calculator",
      "justification": "Calculate documented order totals.",
      "requirement_quote": "calculate order totals"
    }
  ],
  "refusal_policy": "Refuse unsupported or out-of-scope requests without inventing facts.\nFor an in-scope request with direct supporting evidence, answer the supported portion instead of refusing solely because other details are missing.",
  "version": 1,
  "docs_path": "documents",
  "scope": "Ship-spares catalogue and supplier terms",
  "audience": "purchasing officers",
  "tone": "concise",
  "must_answer_topics": [
    "catalogue SKU material stock",
    "supplier warranty and freight",
    "order costs"
  ],
  "must_refuse_topics": [
    "engineering suitability",
    "live stock guarantee"
  ],
  "output_contract": {
    "$defs": {
      "Source": {
        "additionalProperties": false,
        "properties": {
          "document": {
            "title": "Document",
            "type": "string"
          },
          "location": {
            "title": "Location",
            "type": "string"
          },
          "chunk_id": {
            "title": "Chunk Id",
            "type": "string"
          }
        },
        "required": [
          "document",
          "location",
          "chunk_id"
        ],
        "title": "Source",
        "type": "object"
      }
    },
    "additionalProperties": false,
    "properties": {
      "answer": {
        "minLength": 1,
        "title": "Answer",
        "type": "string"
      },
      "sources": {
        "items": {
          "$ref": "#/$defs/Source"
        },
        "title": "Sources",
        "type": "array"
      },
      "confidence": {
        "maximum": 1,
        "minimum": 0,
        "title": "Confidence",
        "type": "number"
      },
      "refused": {
        "title": "Refused",
        "type": "boolean"
      }
    },
    "required": [
      "answer",
      "sources",
      "confidence",
      "refused"
    ],
    "title": "Answer",
    "type": "object"
  }
}
```
