# Prospective developer evaluation

No responses have been collected. Freeze the primary comparison and query inclusion rules before requesting responses. Recruit developers independently of the people who built the system. Aim for 30 to 50 initial queries as a pilot, with no claim of statistical power.

Prompt each participant to recall a recent lookup in FastAPI, Python or HTTP documentation. Ask for the search text they would actually enter and a short separate description of the need. Do not show target passages, system names or example queries. Exclude private details. Record a pseudonymous participant ID to allow resampling by participant. Keep the intent explanation out of retrieval.

Pool and deduplicate the top ten passages per system for E5-I2, E2-dual, Pair and E6 at k=20 where applicable. Randomize display order and hide system attribution. Have two assessors independently rate each candidate as irrelevant, partially useful or sufficient. Record agreement and adjudicate disagreements. Report queries with no useful answer separately. Freeze judgments before scoring. Use graded nDCG@10 and a participant-clustered paired interval for E6 versus Pair. Report standalone comparisons separately. Do not merge these judgments with the single-target dataset.
