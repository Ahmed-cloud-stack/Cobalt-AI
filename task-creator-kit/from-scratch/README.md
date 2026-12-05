# From-scratch factory bootstrap pack

This directory is the durable handoff for building a new Harbor Task-Creator
Factory. Copy the whole directory into the root of a new repository. Do not
copy individual prompt fragments: the files are intended to be used together.

## Give Cursor these files

- `CURSOR_START.md` — the only initial chat prompt.
- `BUILD_SPEC.md` — product requirements and non-negotiable behavior.
- `ARCHITECTURE.md` — component and trust-boundary design.
- `ROLE_CONTRACTS.md` — agent roles, inputs, outputs, and isolation.
- `STATE_MACHINE.yaml` — authoritative workflow states and gates.
- `ARTIFACT_POLICY.yaml` — artifact capabilities for every role.
- `EVIDENCE_SCHEMA.json` — minimum evidence record for calibration attempts.
- `ACCEPTANCE.md` — tests that define completion.
- `PROGRESS.template.md` — copy to `PROGRESS.md`; Cursor updates it.
- `.env.example` — placeholder configuration only.
- `.gitignore` — secret and generated-artifact exclusions.

Also provide the existing creator-kit materials as reference evidence:

- `../docs/Hard_Task_Creation_Playbook.md`
- `../docs/PORTAL_PROXY_CALIBRATION.md`
- `../TASK_PILOT_AUTONOMOUS_REDESIGN.md`
- `../HANDOFF.md`

Do not provide API keys, accepted task solutions, hidden portal tests, or a Git
history containing solutions. Rotate any credential that has previously been
pasted into chat, committed, uploaded, or logged.

## Start

Create an empty repository, copy this directory into it, then tell Cursor:

> Read `CURSOR_START.md` and execute it. Treat `BUILD_SPEC.md`, the YAML
> policies, the evidence schema, and `ACCEPTANCE.md` as binding. Do not stop at
> documentation or scaffolding.

Local calibration is proxy evidence. Only portal results can establish portal
qualification.
