# Iteration log
Baseline v0 plus at most three targeted optimization attempts. Equal or lower scores trigger rollback; another failure category may be tried.

## Round 0 / agent_v0
Before: not measured; after: 95.8%; accepted: True; cases: 24/24
- Baseline

## Round 1 / agent_v1
Before: 95.8%; after: 100.0%; accepted: True; cases: 24/24
- wrong_refusal: distinguish evidenced in-scope questions from near-miss or unsupported requests.
- Target wrong_refusal: E017
```diff
--- v0
+++ v1
@@ -11,8 +11,8 @@
     "min_score": 0.1
   },
   "tools": [],
-  "refusal_policy": "Refuse unsupported or out-of-scope requests without inventing facts.",
-  "version": 0,
+  "refusal_policy": "Refuse unsupported or out-of-scope requests without inventing facts.\nFor an in-scope request with direct supporting evidence, answer the supported portion instead of refusing solely because other details are missing.",
+  "version": 1,
   "docs_path": "documents",
   "scope": "Shore staff HR policies",
   "audience": "shore staff",
```
