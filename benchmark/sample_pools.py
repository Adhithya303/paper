"""Sample 90 identifier-bearing passages for hand-written Q-paraphrase and inspect no-id passages for Q-control."""
from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "corpus"))
from loader import load_all_passages  # noqa: E402

SKIP = re.compile(r"release-notes|fastapi-people|external-links|contributing|management|sponsor|newsletter|_llm-test")
TYPES = ["status_code", "path", "function", "snake_case", "camelCase", "acronym"]


def main():
    ps = load_all_passages(ROOT)
    psplit = json.loads((ROOT / "splits" / "page_splits.json").read_text(encoding="utf-8"))

    df = Counter()
    for p in ps:
        for k in {d["key"] for d in p["identifiers_extracted"]}:
            df[k] += 1

    rng = random.Random(42)
    cands = defaultdict(list)
    for p in ps:
        if SKIP.search(p["source_page"]):
            continue
        sp = psplit[f"{p['corpus']}::{p['source_page']}"]
        for d in p["identifiers_extracted"]:
            if df[d["key"]] <= 3 and len(d["surface"]) >= 4:
                cands[(sp, d["type"])].append((p, d))

    chosen = []
    used_pids, used_keys = set(), set()
    for sp in ("train", "dev", "test"):
        sp_chosen = []
        for t in TYPES:
            pool = cands[(sp, t)][:]
            rng.shuffle(pool)
            got = 0
            for p, d in pool:
                if got >= 5:
                    break
                if p["passage_id"] in used_pids or d["key"] in used_keys:
                    continue
                sp_chosen.append((sp, p, d))
                used_pids.add(p["passage_id"])
                used_keys.add(d["key"])
                got += 1
        for t in TYPES * 5:
            if len(sp_chosen) >= 30:
                break
            pool = cands[(sp, t)][:]
            rng.shuffle(pool)
            for p, d in pool:
                if p["passage_id"] in used_pids or d["key"] in used_keys:
                    continue
                sp_chosen.append((sp, p, d))
                used_pids.add(p["passage_id"])
                used_keys.add(d["key"])
                break
        chosen.extend(sp_chosen)

    scratch = Path(r"C:\Users\adhit\.gemini\antigravity\brain\23dc5d60-800b-4b4f-9231-7d3a188efae6\scratch")
    scratch.mkdir(parents=True, exist_ok=True)
    with (scratch / "paraphrase_pool.jsonl").open("w", encoding="utf-8") as f:
        for i, (sp, p, d) in enumerate(chosen):
            f.write(json.dumps({
                "idx": i,
                "split": sp,
                "passage_id": p["passage_id"],
                "corpus": p["corpus"],
                "source_page": p["source_page"],
                "section_heading": p["section_heading"],
                "id_type": d["type"],
                "surface": d["surface"],
                "key": d["key"],
                "snippet": p["text"][:400],
            }, ensure_ascii=False) + "\n")
    print("Paraphrase pool:", len(chosen), Counter((sp, d["type"]) for sp, p, d in chosen))

    no_id = [p for p in ps if not p["identifiers_extracted"] and not SKIP.search(p["source_page"])]
    print("No-id eligible passages:", len(no_id), Counter(psplit[f"{p['corpus']}::{p['source_page']}"] for p in no_id))
    with (scratch / "control_pool.jsonl").open("w", encoding="utf-8") as f:
        for i, p in enumerate(no_id):
            sp = psplit[f"{p['corpus']}::{p['source_page']}"]
            f.write(json.dumps({
                "idx": i,
                "split": sp,
                "passage_id": p["passage_id"],
                "corpus": p["corpus"],
                "source_page": p["source_page"],
                "section_heading": p["section_heading"],
                "snippet": p["text"][:350],
            }, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
