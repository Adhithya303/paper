"""Create frozen_config.json with canonical SHA-256 hash and UTC timestamp before running test."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PAYLOAD = {
    "description": "Week 3 frozen configurations selected strictly on dev (52 dev configs tried in results/week3/dev_configs.csv).",
    "test_ids_sha256": "e95abb51e876daec05db68f1cfe4b0ff60526189cbae8dbec071887b83d39899",
    "stopword_condition": "with_template_stopwords",
    "top_k": 100,
    "dense_model": "BAAI/bge-small-en-v1.5",
    "primary_candidate": "E6_E2-dual_I2_k20",
    "primary_selection_reason": "Highest balanced 3-way fusion on dev (IDQ nDCG@10=0.7882, Q-paraphrase=0.6054, Q-control=0.7083, ctrl_reg=-4.0pp); E7_E1_w0.4_0.3_0.3 has slightly higher raw dev IDQ (0.8025) but lower Q-control nDCG@10 (0.5465) due to z-score outlier amplification. Both are frozen and evaluated once on test.",
    "identifier_channel": {
        "I1": {"mode": "I1"},
        "I2": {"mode": "I2", "alias_weight": 0.5, "max_single_df": 50},
        "I_raw": {"mode": "I_raw"},
    },
    "configurations": {
        "E1": {"type": "lexical", "tokenizer": "default"},
        "E2-dual": {"type": "lexical", "tokenizer": "identifier_dual"},
        "E3": {"type": "dense", "model": "BAAI/bge-small-en-v1.5"},
        "E4": {"type": "rrf", "inputs": ["E1", "E3"], "k": 60},
        "E5_I1": {"type": "identifier", "mode": "I1"},
        "E5_I2": {"type": "identifier", "mode": "I2", "alias_weight": 0.5},
        "E6_E1_I2_k60": {"type": "rrf", "inputs": ["E1", "E3", "E5_I2"], "k": 60},
        "E6_E2-dual_I2_k60": {"type": "rrf", "inputs": ["E2-dual", "E3", "E5_I2"], "k": 60},
        "E6_E2-dual_I2_k20": {"type": "rrf", "inputs": ["E2-dual", "E3", "E5_I2"], "k": 20},
        "E7_E1_w0.4_0.3_0.3": {"type": "zscore", "inputs": ["E1", "E3", "E5_I2"], "weights": [0.4, 0.3, 0.3]},
        "E7_E2-dual_w0.5_0.3_0.2": {"type": "zscore", "inputs": ["E2-dual", "E3", "E5_I2"], "weights": [0.5, 0.3, 0.2]},
        "E8_E1_Iraw_k60": {"type": "rrf", "inputs": ["E1", "E3", "I_raw"], "k": 60},
        "E8_E2-dual_Iraw_k60": {"type": "rrf", "inputs": ["E2-dual", "E3", "I_raw"], "k": 60},
        "E9_E2-dual_I2_k60": {"type": "rrf", "inputs": ["E2-dual", "E5_I2"], "k": 60},
    },
}

canonical = json.dumps(PAYLOAD, sort_keys=True, separators=(",", ":")).encode("utf-8")
config_hash = hashlib.sha256(canonical).hexdigest()

out = {
    "frozen_timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "config_sha256": config_hash,
    "config": PAYLOAD,
}
(ROOT / "frozen_config.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
print("Wrote frozen_config.json | config_sha256 =", config_hash, "| timestamp =", out["frozen_timestamp_utc"])
