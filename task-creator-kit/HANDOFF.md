# Workspace handoff

## Proven successful patterns

Study these repository tasks as exemplars, not cloning sources:

- `tasks/exact-coating-map`: exact geometry, branching revisions, canonical topology, huge rationals, nested performance.
- `tasks/shutter-recorder-likelihood`: coupled scientific semantics and exact likelihood evaluation.
- `tasks/compressed-recorder-search`: compressed state, search semantics, and adversarial performance.

Successful tasks combine multiple independent invariants. Easy tasks usually expose a short program containing localized defects or rely on one obvious optimization.

## Non-negotiable gates

- Reference: every check and reward 1.
- NOP: reward 0.
- Verifier author does not inspect reference.
- Freeze before calibration; material changes require fresh attempts.
- Five isolated preliminary solvers; at most one passes.
- Matched portal models: at most 3/10, target 0–1/10.
- Every failure must map to a documented requirement.
- Reference runtime should remain comfortably below the timeout.

## Isolation

Blind directories contain only instruction and deployed environment. Never include tests, solution, git history containing the solution, other attempts, or calibration notes.

## Hardening loop

Measure → diagnose → choose a structural intervention → rebuild independent evidence → mutation-test → freeze a new version → run fresh solvers → review failures → repeat.

Do not react to one patch with a patch-specific hidden test. Add coherent semantics, stronger interaction, or a genuinely different architectural requirement.

## Portal mismatch

Local Codex workers do not certify Claude Opus or GPT-6.1 Sol difficulty. Preserve safety margin and treat portal calibration as authoritative.
