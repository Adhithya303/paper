"""Draw a stratified random sample of 100 frozen test queries for hand-validation (Step 7)."""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "corpus"))
from loader import load_all_passages  # noqa: E402

SEED = 42
QUOTAS = {"Q-exact": 35, "Q-partial": 35, "Q-paraphrase": 15, "Q-control": 15}


def main():
    rng = random.Random(SEED)
    ps = {p["passage_id"]: p for p in load_all_passages(ROOT)}
    qs = [json.loads(ln) for ln in (ROOT / "benchmark" / "queries.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    test_qs = [q for q in qs if q["split"] == "test"]

    by_type = defaultdict(list)
    for q in test_qs:
        by_type[q["query_type"]].append(q)

    sample = []
    for qt, k in QUOTAS.items():
        pool = by_type[qt][:]
        rng.shuffle(pool)
        sample.extend(pool[:k])
    assert len(sample) == 100, f"Expected 100, got {len(sample)}"

    out_dir = ROOT / "validation"
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "sample_100.jsonl").open("w", encoding="utf-8") as f:
        for i, q in enumerate(sample, 1):
            p = ps[q["relevant_passage_id"]]
            f.write(json.dumps({
                "sample_idx": i,
                "query_id": q["query_id"],
                "query_type": q["query_type"],
                "method": q["method"],
                "corpus": q["corpus"],
                "source_page": q["source_page"],
                "section_heading": p["section_heading"],
                "id_type": q["id_type"],
                "identifier_surface": q["identifier_surface"],
                "query": q["query"],
                "relevant_passage_id": q["relevant_passage_id"],
                "passage_snippet": p["text"][:500],
            }, ensure_ascii=False) + "\n")
    print("Sampled 100 test queries:", dict(Counter(q["query_type"] for q in sample)))


if __name__ == "__main__":
    main()
