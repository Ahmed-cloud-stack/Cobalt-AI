# Cursor start prompt

You are the principal engineer for this repository. Build the runnable system
defined by `BUILD_SPEC.md` from scratch.

Before editing, read completely:

1. `BUILD_SPEC.md`
2. `ARCHITECTURE.md`
3. `ROLE_CONTRACTS.md`
4. `STATE_MACHINE.yaml`
5. `ARTIFACT_POLICY.yaml`
6. `EVIDENCE_SCHEMA.json`
7. `ACCEPTANCE.md`

Copy `PROGRESS.template.md` to `PROGRESS.md`. Record each requirement, its
implementation files, tests, command output, and current status. This file is
the resume point after context resets.

Implement in vertical slices. The first slice must start with one command,
persist a run, execute deterministic mock workers through the real supervisor,
enforce artifact permissions, classify attempts correctly, and expose status
through the API and dashboard. Then replace mock boundaries with Docker,
Harbor, and OpenAI-compatible adapters without changing qualification logic.

Rules:

- Do not stop at a plan, design, prompts, schemas, or mock UI.
- Never treat an LLM claim as evidence.
- Never count provider or infrastructure failure as solver failure.
- Never silently fall back from Docker/Harbor to host execution.
- Never label local results as portal-qualified.
- Never store, display, log, or commit credentials.
- Do not weaken tests to make progress appear complete.
- Ask only before paid usage, destructive actions, or irreversible external
  changes. Otherwise make a safe decision and continue.

Run tests after every slice. Continue until `ACCEPTANCE.md` passes. Finish with
the exact startup/test commands, evidence from an end-to-end run, limitations,
and a list of any acceptance item that remains incomplete.
