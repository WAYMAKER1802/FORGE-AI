Task: Determine whether ANY of the passages directly answer the Question below.
Return a JSON object with keys:
- reason: 1 short sentence citing what was found or what is missing.
- verdict: "answered" if the passages directly contain the specific answer requested by the Question (meaning a refusal test is invalid); "unanswerable" if the passages do not answer the Question, are unrelated, or omit a required identifier or detail.
