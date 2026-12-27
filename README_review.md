# Replication instructions

Run from the extracted directory in Python 3.11. The quickest check requires NumPy only.

    python check_standalone.py
    python analysis_audit.py

The first script verifies the five E5-I2 minus E6 contrasts from retained top-100 rankings and the designated source passages. The second recomputes the matched page bootstrap. The full standalone analysis, including page intervals, is in standalone.py. The supplied E6 scores are from the matched rerun. The files under audit/results/week5 include standalone.json, standalone_ranks.json, rankings.json and the matched csv outputs. Historical internal names such as handwritten and independent refer to AI-generated auxiliary sets. C8 is a two-sided test despite the historical output label. The E5 comparisons are exploratory and outside the eight-test Holm family.

For retrieval, use the pinned requirements with the PyTorch CPU wheel index. The loader fetches and checks RFCs 9110, 9111 and 9457. The model libraries require access to BAAI/bge-small-en-v1.5 and sentence-transformers/all-MiniLM-L6-v2. Passage vectors are supplied for the recorded ordering. To rebuild them, run in a separate copy without the two .npy files. Repeated runs overwrite outputs in the extracted copy. PowerShell commands follow.

    $env:PYTHONHASHSEED=42
    $env:OMP_NUM_THREADS=4
    python audit/extraction/eval_extractor.py
    foreach ($name in 'run_baselines','tune_dev','run_test_once','run_week4','run_c9_control','step3_neg_fix') { python "audit/experiments/$name.py"; if ($LASTEXITCODE) { throw $name } }
    python standalone.py
    python check_standalone.py
    python analysis_audit.py

The duplicate query file at benchmark/queries.jsonl supports the standalone statistical checks. Keep it identical to audit/benchmark/queries.jsonl. The original outputs are retained in this distribution for comparison. CPU timings will vary. Figure generation requires matplotlib and the figures.py script. The protocol in developer_study.md is a proposed follow-up only.
