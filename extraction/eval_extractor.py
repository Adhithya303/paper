"""Evaluate identifier extractor v2 on the 60 hand-written test passages."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from extractor import TYPES, extract, normalize


def main():
    root = Path(__file__).parent
    cases = [json.loads(line) for line in (root / "test_cases.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(cases) == 60, f"Expected 60 cases, got {len(cases)}"

    # Explicit normalization unit tests
    assert normalize("function", "read_root()") == normalize("snake_case", "read_root") == "read_root"
    assert normalize("function", "app.get('/items')") == normalize("function", "app.get") == "app.get"
    assert normalize("status_code", "HTTP 409") == normalize("status_code", "409 Conflict") == "http_409"
    assert normalize("status_code", "401 status") == normalize("status_code", "status code 401") == "http_401"
    assert normalize("path", "/users/{id}/") == normalize("path", "/users/{id}") == "/users/{id}"
    assert normalize("acronym", "ORMs") == normalize("acronym", "ORM") == "orm"

    tp = fp = fn = 0
    per_type = {t: Counter() for t in TYPES}
    failures = []

    for c in cases:
        gold = {(t, normalize(t, s)) for t, s in c["gold"]}
        pred_items = extract(c["text"])
        pred = {(d["type"], d["key"]) for d in pred_items}

        matched = gold & pred
        missed = gold - pred
        extra = pred - gold

        tp += len(matched)
        fn += len(missed)
        fp += len(extra)

        for t, _ in matched:
            per_type[t]["tp"] += 1
        for t, _ in missed:
            per_type[t]["fn"] += 1
        for t, _ in extra:
            per_type[t]["fp"] += 1

        if missed or extra:
            failures.append({
                "id": c["id"],
                "cat": c["cat"],
                "text": c["text"],
                "missed": sorted(missed),
                "extra": sorted(extra),
            })

    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0

    lines = [
        "# Identifier Extractor v2 — Evaluation Report",
        "",
        f"- **Test cases:** {len(cases)} hand-written passages (`extraction/test_cases.jsonl`)",
        f"- **Matching criterion:** exact `(type, normalized_key)` match",
        f"- **Normalization checks:** PASS (`read_root` == `read_root()` -> `read_root`, `HTTP 409` == `409 Conflict` -> `http_409`, `/users/{{id}}/` == `/users/{{id}}`, `ORMs` == `ORM` -> `orm`)",
        "",
        "## Overall",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| TP | {tp} |",
        f"| FP | {fp} |",
        f"| FN | {fn} |",
        f"| **Precision** | **{prec:.4f}** |",
        f"| **Recall** | **{rec:.4f}** |",
        f"| **F1** | **{f1:.4f}** |",
        "",
        "## Per-Type Breakdown",
        "",
        "| Type | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---|---|---|---|---|---|",
    ]

    for t in TYPES:
        ct = per_type[t]
        p = ct["tp"] / (ct["tp"] + ct["fp"]) if (ct["tp"] + ct["fp"]) else 0.0
        r = ct["tp"] / (ct["tp"] + ct["fn"]) if (ct["tp"] + ct["fn"]) else 0.0
        f = 2 * p * r / (p + r) if (p + r) else 0.0
        lines.append(f"| {t} | {ct['tp']} | {ct['fp']} | {ct['fn']} | {p:.4f} | {r:.4f} | {f:.4f} |")

    lines.extend(["", f"## Failures ({len(failures)} cases with FP or FN)", ""])
    if not failures:
        lines.append("None.")
    else:
        for fl in failures:
            lines.append(f"- **#{fl['id']} ({fl['cat']}):** `{fl['text']}`")
            if fl["missed"]:
                lines.append(f"  - Missed (FN): {fl['missed']}")
            if fl["extra"]:
                lines.append(f"  - Extra (FP): {fl['extra']}")

    report = "\n".join(lines) + "\n"
    (root / "eval_report.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
