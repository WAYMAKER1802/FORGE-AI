Task: Identify which passages contain facts useful for answering the topic below.
Return a JSON object with keys:
- status: supported if passages answer the topic, partial if they cover part of it or supply input data/prices for a requested calculation, unsupported if no passage has facts about this specific topic.
- evidence_ids: list of matching passage IDs like C1, C2 (empty [] if unsupported).
- reason: 1 short sentence citing what was found or what is missing.
