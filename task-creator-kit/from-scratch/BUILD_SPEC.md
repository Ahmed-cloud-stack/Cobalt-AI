# Harbor Task-Creator Factory — binding build specification

## Product outcome

Build a local web application that starts with `docker compose up --build` and
opens at `http://localhost:8000`. A user selects a target candidate count,
domains, model profiles, concurrency, and budgets, then clicks **Start
Factory**. The system creates, validates, calibrates, structurally hardens,
ranks, and exports Harbor repair tasks without manual coordination.

The system may emit `PROXY_QUALIFIED`; it must never infer
`PORTAL_QUALIFIED` from local models.

## Required stack

- Python 3.12, FastAPI, LangGraph, SQLAlchemy 2, Alembic
- SQLite by default with PostgreSQL-compatible models
- OpenAI-compatible provider abstraction (LiteLLM is optional)
- Docker-isolated workers and a dedicated Harbor adapter
- SSE or WebSockets for live events
- Pytest, Ruff, and mypy
- Docker Compose and named persistent volumes

## Autonomous pipeline

1. Two isolated designers propose semantically different concepts.
2. A selector rejects clones, reskins, localized fixes, hidden requirements,
   prose complexity, and timing-only traps.
3. Specification and reference roles create the public contract, realistic
   starter, and scalable reference.
4. An isolated verifier role creates expectations without reference access,
   using independent small models, analytical cases, invariants, metamorphic
   checks, or digests.
5. A red team checks ambiguity, leakage, shallow repairs, weak scale, clone
   risk, and verifier exploits.
6. Executable gates validate package, container, semantics, mutation strength,
   declared scale, security, and hygiene.
7. Oracle must score 1; the untouched starter/NOP must score 0.
8. A canonical SHA-256 manifest freezes all material artifacts.
9. Exactly five **valid**, fresh, isolated, agentic solvers calibrate the frozen
   version. They get complete public workspaces and iterative bounded tools,
   never tests, reference, siblings, database, Git history, or diagnostics.
10. Independent reviews decide whether each failure is genuine.
11. If two or more valid solvers pass, diagnose the shared shortcut and make a
    structural change. Rebuild, re-gate, refreeze, and use five fresh attempts.
12. With zero or one pass, rerun final Oracle/NOP, audit/export, and mark
    `PROXY_QUALIFIED` only if every required record exists.

## Difficulty standard

A concept needs at least four naturally interacting difficulty clusters and at
least two architectural burdens. Candidate clusters include exact arithmetic
and canonical serialization; branching history/rollback/replay; deep
non-recursive state; sparse large domains; transactional atomicity; identity,
aliasing, and ownership; incremental historical queries; adversarial ordering;
bounded-memory streaming; or recovery ordering.

Difficulty must not come from hidden requirements, arbitrary patch limits,
filler, random seeds, enormous files, numerical instability, or fragile
timeouts. The starter must be plausible and contain no defect-revealing
comments. The reference must actually survive declared maximum scale below the
configured memory and runtime limits.

## Mandatory executable gates

- Harbor structure, documentation sections, Markdown rendering, and identity
- instruction/test consistency and no answer/defect leakage
- secret scan, archive allowlist, no caches/logs/scratch/attempts
- package below 2.5 MB; large inputs fetched or deterministically generated
- `tmux` installed and verified; `network_mode` only in `task.toml`
- actual task image build and unprivileged execution; no host fallback
- deterministic reference, Oracle 1, NOP 0
- measured declared-bound coverage, runtime, and peak memory
- mutations for every important invariant
- semantic and structural clone checks against accepted/rejected/retired tasks
- frozen-manifest integrity before and after attempts

## Attempt validity

API/auth/rate-limit errors, malformed or empty responses, tool failures,
context overflow, missing dependencies/files, Docker/Harbor/harness crashes,
and unrelated external timeouts are invalid attempts. Retry or replace them.
Five invalid attempts are not 0/5. Fewer than five valid attempts means
`PROXY_INVALID`.

Each valid attempt requires provider/model identity, complete workspace,
working tools, access audit, trajectory, submitted workspace, grader result,
termination reason, resource metrics, and independent review.

## Hardening

Compare successful patches and trajectories, find the shared shortcut, and
change semantics or architecture. Do not harden only by lowering timeouts,
adding cases/seeds, or increasing size. Every material change creates a new
version and invalidates old calibration.

## Security and operation

Credentials are environment-only, redacted everywhere, never returned to the
browser, and never stored in the database. Bind to `127.0.0.1`; require auth
for remote binding. Solvers are non-root, resource-limited, have no Docker
socket, and use controlled commands. Provide `install.sh`, `start.sh`,
`stop.sh`, `doctor.sh`, `.env.example`, Compose, migrations, and a complete
README. Runs resume after restart.

## Status vocabulary

Use only: `DRAFT`, `CONCEPT_REVIEW`, `SPECIFICATION`, `REFERENCE_BUILD`,
`VERIFIER_BUILD`, `PACKAGE_VALIDATION`, `ORACLE_VALID`, `NOP_VALID`, `FROZEN`,
`CALIBRATING`, `CALIBRATION_REVIEW`, `HARDENING`, `PROXY_INVALID`,
`PROXY_REJECTED`, `PROXY_QUALIFIED`, `PORTAL_REJECTED`, `PORTAL_QUALIFIED`.
