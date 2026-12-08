# Offline hardness score

`scripts/hardness-score.py` is a deterministic, standard-library-only structural
gate. It accepts a Harbor task directory or ZIP, never executes task code, and
never calls a model or API.

```bash
python3 scripts/hardness-score.py path/to/task
python3 scripts/hardness-score.py task.zip --json --output report.json
```

Exit status is `0` only for `FRONTIER_CANDIDATE` or
`FUTURE_FRONTIER_CANDIDATE`; `1` means reject/harden; `2` means invalid input.

The score measures transferable signals: interacting difficulty clusters,
starter/reference architectural distance, verifier breadth, real scale
evidence, partial-repair resistance, novelty proxies, leakage, hygiene, and
package quality. Hard caps prevent a small localized repair from receiving a
high score through elaborate prose.

Thresholds:

- `0–54`: `REJECT`
- `55–79`: `HARDEN`
- `80–89`: `FRONTIER_CANDIDATE`
- `90–100`: `FUTURE_FRONTIER_CANDIDATE`

Use the JSON report as a factory gate and store it with the frozen task
version. This is an offline transfer-hardness predictor; combine it with the
separate Oracle/NOP and calibrated-solver gates before upload.
