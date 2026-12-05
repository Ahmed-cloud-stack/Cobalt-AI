# Architecture and trust boundaries

```text
Browser -> FastAPI -> durable supervisor -> job queue
                         |-- creation role containers
                         |-- verifier container (reference denied)
                         |-- red-team/reviewer roles
                         |-- five solver containers (hidden artifacts denied)
                         `-- Harbor grader adapter -> evidence store
```

The supervisor is the only qualification authority. Agents propose artifacts;
they never change status directly. Qualification is a pure decision over
persisted gate and attempt evidence.

Use these modules: `api`, `orchestration`, `agents`, `providers`, `workspaces`,
`isolation`, `harbor`, `grading`, `gates`, `hardening`, `evidence`, `packaging`,
`security`, `persistence`, and `ui`.

Protected artifacts live outside worker workspaces. Build solver directories
from an allowlist rather than copying a task and deleting hidden paths. Mount
protected inputs read-only when a role is allowed to read them. Record allowed
and denied artifact access.

Use an append-only event log plus derived database views. State changes and
artifact versions are immutable. Resume by replaying persisted state, not by
asking a model what happened.

Docker execution is fail-closed. If Docker or Harbor is unavailable, the gate
is infrastructure-failed. Host execution is permitted only for unit tests that
are explicitly labeled as such.

Provider adapters normalize messages, tool calls, usage, finish reasons,
retries, and failures. They never decide whether an attempt is valid. The
attempt validator and reviewer make that decision from recorded evidence.
