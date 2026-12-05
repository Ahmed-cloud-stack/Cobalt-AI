# Acceptance contract

Completion requires automated evidence for every item below.

- `docker compose up --build` starts a persistent API, worker, database, and
  functional localhost dashboard.
- Start/Pause/Resume/Stop controls operate the real supervisor.
- A restart resumes an unfinished run.
- Artifact access is allowlisted, audited, and tested for verifier/solver
  isolation.
- Complete public files reach solvers without silent truncation.
- Solvers use an iterative tool loop and submit a complete workspace.
- Provider, rate-limit, malformed-response, Docker, Harbor, and harness errors
  are invalid and replaced; they never count as model failures.
- Fewer than five valid attempts and five invalid attempts cannot qualify.
- Two solver successes force hardening or rejection.
- Zero or one success qualifies only after all gates and genuine reviews.
- A material artifact change invalidates earlier attempts.
- Final Oracle 1 and NOP 0 are rerun on the exported frozen version.
- Markdown, README identity, leakage, secrets, fake scale, non-scalable
  reference, clone, mutation, archive-content, and size gates have fixtures.
- Container failure never falls back to host execution.
- Exports contain only approved package and evidence files and no credentials.
- Portal status cannot be created without an explicit portal result.
- Ruff, mypy, unit, integration, and end-to-end suites pass.

The end-to-end test may use deterministic mock models to prove mechanics, but
the UI and evidence must label it `MOCK_CALIBRATION`; it is never hardness
evidence. A real-model run is a separate optional smoke test.
