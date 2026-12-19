"""Write the hand-validated 100-query sheet and compute agreement statistics."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VDIR = ROOT / "validation"

# Hand-judged exceptions (all other rows among the 100 inspected in sample_100.jsonl are Y, Y)
# Format: query_id -> (query_matches_passage, relevance_label_correct, notes)
JUDGMENTS = {
    "q0272": ("Y", "N", "Points to RFC 9110 Appendix/Index entry for 305 Use Proxy, not defining Section 15.4.6"),
    "q0290": ("Y", "N", "/hello is a toy example path inside HTTP Upgrade section, not a documented endpoint"),
    "q0304": ("Y", "N", "arg.imag is a local variable attribute inside a singledispatch example, not a documented API"),
    "q0359": ("Y", "N", "/bin/vikings is a joke command string in a shlex.split example"),
    "q0653": ("N", "N", "Dropping slashes from /terms/ produces generic word 'terms', ambiguous"),
    "q0632": ("Y", "N", "Points to RFC 9110 Index listing for 410 Gone, not defining Section 15.5.11"),
    "q0646": ("N", "N", "Dropping slashes from /offers/ produces generic word 'offers', ambiguous"),
    "q0644": ("Y", "N", "Partial form of joke example path /bin/vikings"),
    "q0678": ("N", "N", "Example variable short_array turned into generic 'short array'"),
    "q0774": ("Y", "Y", "Passage covers both 422 and 426; paraphrase describes 422 Unprocessable Content in same passage"),
    "q0854": ("N", "N", "Tail overflow chunk of Section 6.2 (3 lines on minor versions), not main Control Data text"),
    "q0815": ("N", "N", "Mid-section chunk of String Methods (zfill/f-string index), not an overview of string methods"),
}


def main():
    samples = [json.loads(ln) for ln in (VDIR / "sample_100.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(samples) == 100

    rows = []
    by_type = {}
    for s in samples:
        qid = s["query_id"]
        qm, rl, note = JUDGMENTS.get(qid, ("Y", "Y", ""))
        rows.append({
            "sample_idx": s["sample_idx"],
            "query_id": qid,
            "query_type": s["query_type"],
            "method": s["method"],
            "corpus": s["corpus"],
            "query": s["query"],
            "relevant_passage_id": s["relevant_passage_id"],
            "query_matches_passage": qm,
            "relevance_label_correct": rl,
            "notes": note,
        })
        qt = s["query_type"]
        by_type.setdefault(qt, Counter())
        by_type[qt]["n"] += 1
        by_type[qt]["match"] += int(qm == "Y")
        by_type[qt]["rel"] += int(rl == "Y")
        by_type[qt]["both"] += int(qm == "Y" and rl == "Y")

    with (VDIR / "validation_sheet.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    tot_m = sum(c["match"] for c in by_type.values())
    tot_r = sum(c["rel"] for c in by_type.values())
    tot_b = sum(c["both"] for c in by_type.values())
    lines = [
        "# Hand-Validation Summary (100 Frozen Test Queries)",
        "",
        "| Query Type | n | Query Matches Passage | Relevance Label Correct | Strict Agreement (Both Y) |",
        "|---|---|---|---|---|",
    ]
    for qt in ("Q-exact", "Q-partial", "Q-paraphrase", "Q-control"):
        c = by_type[qt]
        n = c["n"]
        lines.append(f"| {qt} | {n} | {c['match']}/{n} ({100*c['match']/n:.1f}%) | {c['rel']}/{n} ({100*c['rel']/n:.1f}%) | {c['both']}/{n} ({100*c['both']/n:.1f}%) |")
    lines.append(f"| **Overall** | **100** | **{tot_m}/100 ({tot_m:.1f}%)** | **{tot_r}/100 ({tot_r:.1f}%)** | **{tot_b}/100 ({tot_b:.1f}%)** |")
    lines.extend(["", "## Flagged / Mislabeled Examples", ""])
    for r in rows:
        if r["query_matches_passage"] == "N" or r["relevance_label_correct"] == "N":
            lines.append(f"- `{r['query_id']}` ({r['query_type']}): \"{r['query']}\" -> `{r['relevant_passage_id']}` [match={r['query_matches_passage']}, rel={r['relevance_label_correct']}] — {r['notes']}")
    (VDIR / "validation_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
