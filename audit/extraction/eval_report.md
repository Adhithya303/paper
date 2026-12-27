# Identifier Extractor v2 — Evaluation Report

- **Test cases:** 60 hand-written passages (`extraction/test_cases.jsonl`)
- **Matching criterion:** exact `(type, normalized_key)` match
- **Normalization checks:** PASS (`read_root` == `read_root()` -> `read_root`, `HTTP 409` == `409 Conflict` -> `http_409`, `/users/{id}/` == `/users/{id}`, `ORMs` == `ORM` -> `orm`)

## Overall

| Metric | Value |
|---|---|
| TP | 58 |
| FP | 3 |
| FN | 1 |
| **Precision** | **0.9508** |
| **Recall** | **0.9831** |
| **F1** | **0.9667** |

## Per-Type Breakdown

| Type | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| status_code | 9 | 2 | 0 | 0.8182 | 1.0000 | 0.9000 |
| path | 10 | 1 | 0 | 0.9091 | 1.0000 | 0.9524 |
| function | 10 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |
| snake_case | 10 | 0 | 1 | 1.0000 | 0.9091 | 0.9524 |
| camelCase | 8 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |
| acronym | 11 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

## Failures (3 cases with FP or FN)

- **#4 (status_prose):** `Return status_code=201 when a new user was created.`
  - Missed (FN): [('snake_case', 'status_code')]
  - Extra (FP): [('status_code', 'http_201')]
- **#10 (status_prose):** `The 418 I'm a Teapot code is a joke from 1998.`
  - Extra (FP): [('status_code', 'http_418')]
- **#24 (function):** `Decorate the function with @app.get("/items/") to register it.`
  - Extra (FP): [('path', '/items')]
