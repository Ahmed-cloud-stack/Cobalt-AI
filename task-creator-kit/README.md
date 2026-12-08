# Hard Task Creator Kit

Reusable workflow for designing, verifying, calibrating, and publishing Harbor repair tasks.

Start with [the playbook](docs/Hard_Task_Creation_Playbook.pdf), then read [HANDOFF.md](HANDOFF.md).

To build a new one-click factory application from an empty repository, copy the
entire [`from-scratch/`](from-scratch/) directory into that repository and give
Cursor the prompt in `from-scratch/CURSOR_START.md`.

## Workflow

1. Copy `templates/task` to a scratch package.
2. Give `prompts/reference-author.md` and `prompts/verifier-author.md` to isolated agents.
3. Run `scripts/check-package.sh PACKAGE`.
4. Run Oracle and NOP in the actual container.
5. Run `scripts/freeze.sh PACKAGE FREEZE_DIR`.
6. Prepare isolated attempts with `scripts/prepare-blind.sh PACKAGE DEST COUNT`.
7. Give every attempt `prompts/blind-solver.md`.
8. Grade sequentially and complete `templates/calibration-report.md`.
9. Treat local 0/5 as readiness for matched portal calibration, not proof of hardness.
10. Structurally harden, version, freeze, and repeat until the target rate is reached.

For non-portal models, first qualify each model/runner against known portal-easy sentinels and hard anchors. See [portal-proxy calibration](docs/PORTAL_PROXY_CALIBRATION.md) and run `scripts/proxy-calibrator.py`. Unqualified models cannot provide hardness evidence.

For an immediate model-free structural decision, run
`python3 scripts/hardness-score.py TASK_OR_ZIP`; see
[`docs/OFFLINE_HARDNESS_SCORE.md`](docs/OFFLINE_HARDNESS_SCORE.md).

The kit deliberately contains no task solution.
