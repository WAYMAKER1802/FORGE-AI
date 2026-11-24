# Iteration log
Baseline v0 plus at most three targeted optimization attempts. Equal or lower scores trigger rollback; another failure category may be tried.

## Round 0 / agent_v0
Before: not measured; after: 95.8%; accepted: True; cases: 24/24
- Baseline

## Round 1 / agent_v1
Before: 95.8%; after: 100.0%; accepted: True; cases: 24/24
- wrong_refusal: distinguish evidenced in-scope questions from near-miss or unsupported requests.
- Target wrong_refusal: E012
```diff
--- v0
+++ v1
@@ -22,8 +22,8 @@
       "requirement_quote": "calculate order totals"
     }
   ],
-  "refusal_policy": "Refuse unsupported or out-of-scope requests without inventing facts.",
-  "version": 0,
+  "refusal_policy": "Refuse unsupported or out-of-scope requests without inventing facts.\nFor an in-scope request with direct supporting evidence, answer the supported portion instead of refusing solely because other details are missing.",
+  "version": 1,
   "docs_path": "documents",
   "scope": "Ship-spares catalogue and supplier terms",
   "audience": "purchasing officers",
```
