Independently audit the proposed QA case. Return JSON matching {reason, valid}.
First write a concise 1-sentence reason, then set valid=true ONLY if:
1) the Question fits Scope and Allowed topics,
2) EVERY Key fact directly answers part of the Question (no unrelated facts from other sections or documents),
3) the Question does not leak the answer, and
4) if Case type is multi_doc, two distinct Expected sources are genuinely needed to answer the Question.
Do not answer the Question itself.
