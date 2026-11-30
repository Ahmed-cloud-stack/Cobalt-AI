# Portal-proxy calibration

A local `0/5` counts only when that model/runner can solve known portal-easy sentinels while failing portal-hard anchors.

Store one JSON object per attempt using `templates/proxy-attempt.json`. Groups are `easy`, `hard`, and `candidate`; modes are `ordinary`, `team`, and `red_team`. Mark endpoint, tool, rate-limit, and environment failures as `genuine:false` so they are excluded.

## Procedure

1. Run every adapter on at least three exact portal-easy task versions and three successful hard anchors.
2. Disqualify adapters below the easy-sentinel pass threshold or above the hard-anchor threshold.
3. Run qualified adapters on the candidate with ordinary attempts.
4. Run solver → critic → fixer → critic → fixer teams as stronger attempts.
5. Run static red teams and privately measure bug-family recall.
6. Normalize patch diffs and record fingerprints to measure convergence.
7. Record genuine failure families from verifier evidence.
8. Analyze:

```bash
python3 scripts/proxy-calibrator.py \
  --records results.jsonl \
  --config config/proxy-config.example.json \
  --output proxy-report.json
```

The gate requires qualified proxies, zero configured solve rate, safe best-check distance, low red-team recall, low patch convergence, diverse failure families, and low concentration on a single trap.

Never send hidden tests, answers, references, or prior attempts to solver/critic teams. The team is stronger because it reviews public reasoning, not because it receives verifier leakage.
