# Hand-Validation Summary (100 Frozen Test Queries)

| Query Type | n | Query Matches Passage | Relevance Label Correct | Strict Agreement (Both Y) |
|---|---|---|---|---|
| Q-exact | 35 | 35/35 (100.0%) | 31/35 (88.6%) | 31/35 (88.6%) |
| Q-partial | 35 | 32/35 (91.4%) | 30/35 (85.7%) | 30/35 (85.7%) |
| Q-paraphrase | 15 | 15/15 (100.0%) | 15/15 (100.0%) | 15/15 (100.0%) |
| Q-control | 15 | 13/15 (86.7%) | 13/15 (86.7%) | 13/15 (86.7%) |
| **Overall** | **100** | **95/100 (95.0%)** | **89/100 (89.0%)** | **89/100 (89.0%)** |

## Flagged / Mislabeled Examples

- `q0272` (Q-exact): "what does 305 Use Proxy mean" -> `rfc::rfc9110.txt::p273` [match=Y, rel=N] — Points to RFC 9110 Appendix/Index entry for 305 Use Proxy, not defining Section 15.4.6
- `q0290` (Q-exact): "where is /hello documented" -> `rfc::rfc9110.txt::p071` [match=Y, rel=N] — /hello is a toy example path inside HTTP Upgrade section, not a documented endpoint
- `q0304` (Q-exact): "how to use arg.imag" -> `python::library/functools.rst::p006` [match=Y, rel=N] — arg.imag is a local variable attribute inside a singledispatch example, not a documented API
- `q0359` (Q-exact): "how to use /bin/vikings" -> `python::library/subprocess.rst::p006` [match=Y, rel=N] — /bin/vikings is a joke command string in a shlex.split example
- `q0653` (Q-partial): "what does terms mean" -> `fastapi::tutorial/metadata.md::p001` [match=N, rel=N] — Dropping slashes from /terms/ produces generic word 'terms', ambiguous
- `q0644` (Q-partial): "where is bin vikings documented" -> `python::library/subprocess.rst::p006` [match=Y, rel=N] — Partial form of joke example path /bin/vikings
- `q0632` (Q-partial): "what does 410 status mean" -> `rfc::rfc9110.txt::p273` [match=Y, rel=N] — Points to RFC 9110 Index listing for 410 Gone, not defining Section 15.5.11
- `q0646` (Q-partial): "where is offers documented" -> `fastapi::tutorial/body-nested-models.md::p007` [match=N, rel=N] — Dropping slashes from /offers/ produces generic word 'offers', ambiguous
- `q0678` (Q-partial): "what does short array mean" -> `python::library/ctypes.rst::p022` [match=N, rel=N] — Example variable short_array turned into generic 'short array'
- `q0854` (Q-control): "explain control data" -> `rfc::rfc9110.txt::p048` [match=N, rel=N] — Tail overflow chunk of Section 6.2 (3 lines on minor versions), not main Control Data text
- `q0815` (Q-control): "overview of string methods" -> `python::library/stdtypes.rst::p037` [match=N, rel=N] — Mid-section chunk of String Methods (zfill/f-string index), not an overview of string methods
