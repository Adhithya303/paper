"""Prepare 40 mixed FastAPI + Python passages (NO queries) for Step 2 author-written set."""
from __future__ import annotations

import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "corpus"))
from loader import load_all_passages  # noqa: E402

SKIP = re.compile(r"release-notes|fastapi-people|external-links|contributing|management|sponsor|newsletter|_llm-test")


def main():
    ps = load_all_passages(ROOT)
    used = set()
    for fn in ("benchmark/queries.jsonl", "benchmark/handwritten_partial_test.jsonl", "benchmark/independent_partial.jsonl"):
        for ln in (ROOT / fn).read_text(encoding="utf-8").splitlines():
            if ln.strip():
                used.add(json.loads(ln)["relevant_passage_id"])

    rng = random.Random(555)
    fa = [p for p in ps if p["corpus"] == "fastapi" and p["passage_id"] not in used
          and not SKIP.search(p["source_page"]) and len(p["identifiers_extracted"]) >= 2]
    py = [p for p in ps if p["corpus"] == "python" and p["passage_id"] not in used
          and not SKIP.search(p["source_page"]) and len(p["identifiers_extracted"]) >= 2]
    rng.shuffle(fa)
    rng.shuffle(py)
    chosen = fa[:20] + py[:20]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with (ROOT / "benchmark" / "step2_passages_for_author.jsonl").open("w", encoding="utf-8") as f:
        for i, p in enumerate(chosen, 1):
            f.write(json.dumps({
                "idx": i,
                "passage_id": p["passage_id"],
                "corpus": p["corpus"],
                "source_page": p["source_page"],
                "section_heading": p["section_heading"],
                "given_timestamp_utc": ts,
                "text": p["text"][:700],
            }, ensure_ascii=False) + "\n")

    md = [
        "# Step 2 — 40 Passages for Author (Adhithya) — NO QUERIES PROVIDED",
        "",
        f"**Passages given (UTC):** `{ts}`  ",
        "**Instructions:** Do NOT look at Week 3 or Week 4 queries before writing yours. "
        "For each passage below, write one short partial-identifier query (< 8 words) in the style a developer would type, "
        "containing a partial form of an identifier from the passage. Save as `benchmark/human_partial.jsonl` with fields: "
        "`query_id`, `relevant_passage_id`, `query`, `author` (`\"Adhithya\"`), `given_timestamp_utc`, `written_timestamp_utc`.",
        "",
    ]
    for i, p in enumerate(chosen, 1):
        pid = p["passage_id"]
        corp = p["corpus"]
        hdg = p["section_heading"]
        md.append(f"## {i:02d}. `{pid}` ({corp})")
        md.append(f"**Heading:** {hdg}")
        md.append("```text")
        md.append(p["text"][:700])
        md.append("```")
        md.append("")
    (ROOT / "benchmark" / "step2_passages_for_author.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote 40 passages (20 FastAPI, 20 Python) at {ts}")


if __name__ == "__main__":
    main()
