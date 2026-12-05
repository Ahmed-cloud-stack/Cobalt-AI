# Task Pilot: autonomous factory redesign

## Executive verdict

The current project is a useful prototype, but `QUALIFIED` does not mean what the portal means by a hard, fair task. It currently proves only that a procedural package passed a small local verifier and that at most one of five weak, one-shot repair completions returned code that passed it.

The successful workflow used for `exact-coating-map` and similar tasks had five properties that Task Pilot does not yet reproduce:

1. A fresh, meaningful concept was selected before implementation.
2. Public specification, reference, starter, and verifier were reviewed as separate artifacts.
3. Oracle, NOP, scale, mutation, package, and ambiguity gates were blocking.
4. Blind solvers were real coding agents in isolated public workspaces, not single completions.
5. Every failure was reviewed as genuine versus infrastructure, ambiguity, truncation, or harness failure before it counted toward `0/5`.

No system can guarantee portal `0/5`, because the portal uses different models and infrastructure. The correct objective is to maximize transfer: valid agentic proxy attempts, structural failure diversity, declared-limit tests, and conservative qualification.

## Immediate security actions

The supplied archive contains `.env` with live-looking API keys. It also contains compiled caches and scratch output. Treat every included key as compromised and rotate it.

Required changes:

- Never include `.env` in archives, Git, support bundles, or downloads.
- Add `.env`, `*.db`, `__pycache__/`, `*.pyc`, `scratch/`, `tasks/`, `exports/`, `.venv/`, and logs to `.gitignore` and archive exclusions.
- Do not render key values back into the dashboard. Show only five booleans: configured/not configured.
- Do not accept or persist keys through an unauthenticated HTML form.
- Bind the dashboard to `127.0.0.1` by default. The installer currently announces localhost but starts Uvicorn on `0.0.0.0`.
- Separate generator credentials from solver credentials. A task author must never calibrate with the same conversational state or artifacts used to build the solution.
- Redact provider response bodies and request headers from logs and database errors.

## What is wrong in the current implementation

### Task creation is not multi-agent

`engine.py` selects one of two procedural Python families when `QUALIFY_ONLY_PLAYBOOK=1`. The five API keys are used only for blind repair completions. They do not design or independently review tasks.

Consequences:

- Outputs repeat the same two concepts.
- New seeds change IDs and cases, not the underlying task.
- Hardening repeatedly mutates one template instead of reconsidering the concept.
- The learning database reinforces families that already generated misleading local `0/5` results.

### Blind calibration is not representative

`llm_repair()` sends one prompt containing the instruction and starter, asks for a complete file, and accepts one response. This is not comparable to a portal coding agent.

Problems:

- No filesystem exploration.
- No terminal or test execution.
- No iterative debugging.
- No sample file or complete public workspace.
- Starter content is truncated around 28,000 characters and the middle may be removed.
- Output is limited to 8,000 tokens.
- All attempts use the same model and nearly identical sampling.
- A provider error, timeout, short response, malformed file, or truncation is recorded as a failed solve.
- The factory qualifies when `passes <= 1` without requiring five valid attempts.

This is the main cause of false local `0/5` results.

### There is no genuine-failure review

Failed attempts are automatically treated as evidence of difficulty. They must instead be classified as:

- genuine semantic failure;
- genuine performance failure;
- genuine memory failure;
- genuine patch-budget failure;
- ambiguous instruction;
- invalid package/harness;
- provider/API failure;
- solver output truncation;
- solver never attempted the task;
- grader infrastructure failure.

Only the first four should count as model failures. Any other classification invalidates and replaces that attempt.

### Verification does not use the real task environment

`run_verify()` runs a generic `python:3.12-slim-bookworm` image and mounts a synthetic `/app`. It does not build `environment/Dockerfile` or execute the package through the same paths and limits Harbor uses.

Required behavior:

- Build the exact task Dockerfile.
- Fail qualification if Docker is unavailable; never silently fall back to the host.
- Run as an unprivileged user.
- Use `--network none`, explicit CPU and memory limits, PID limits, read-only mounts where possible, and per-case timeouts.
- Run `solution/solve.sh` for Oracle in a fresh container.
- Run tests against the untouched starter for NOP in another fresh container.
- Record image digest, commands, exit codes, wall time, peak RSS, stdout/stderr digest, and package hash.

### Static gates check appearance, not truth

Examples:

- `meaningful_starter` requires 250 nonblank lines. This incentivizes artificial filler.
- Instruction hygiene does not detect common leading indentation, so an entire Markdown document can render as code.
- README headings are checked, but task identity consistency is not.
- Declared input limits are not compared with test scale or reference complexity.
- A reference can use an obviously non-scalable dense algorithm and still pass tiny cases.
- Required files are checked, but shell executability, shebangs, path correctness, and actual container behavior are not.

### Clone detection is too weak and too late

The fingerprint is based mainly on normalized instruction text and extracted verifier tokens. It is exact-hash oriented rather than similarity oriented.

Add three layers:

1. Exact artifact hashes.
2. Normalized structural fingerprint: operation vocabulary, state machine, output schema, defect clusters, reference algorithm class, starter call graph, and verifier families.
3. Similarity search against all generated, retired, qualified, and burned concepts—not only qualified ones.

Reject same-family variants when normalized instruction similarity or AST similarity exceeds the configured threshold. Random seeds and randomized cases must not create a new concept identity.

### Hardening is mostly parameter escalation

Current hardening tightens budgets and adds cases. Genuine hardening must change task structure when solvers converge.

Bad hardening:

- merely lowering the patch budget;
- adding tests targeted at one observed patch;
- increasing random cases without a new invariant;
- adding filler classes;
- making time limits unrealistically tight;
- hiding requirements.

Good hardening:

- add an independently necessary subsystem;
- introduce a second representation whose consistency must be preserved;
- add rollback/history behavior that interacts with canonical output;
- add a valid large case that defeats dense or quadratic shortcuts;
- require an error to leave multiple observable states unchanged;
- add metamorphic cases derived from the public contract;
- remove revealing comments or samples while preserving clarity.

## Replacement architecture

Use five creation roles plus five independent calibration attempts. They are different phases.

### Creation roles

1. **Concept architect**
   - Produces three fresh concepts from different domains.
   - Declares realistic user story, editable surface, four independent difficulty clusters, expected algorithmic complexity, and clone comparison.
   - Cannot see solution templates.

2. **Specification and reference engineer**
   - Writes the public contract and optimized reference from the selected concept.
   - Must supply a complexity argument and maximum-scale benchmark.
   - Cannot author hidden tests.

3. **Starter/repository engineer**
   - Creates a realistic defective deployed program from the public contract and architecture description.
   - Defects must be interacting but comments must not reveal them.
   - Cannot see hidden verifier cases.

4. **Independent verifier engineer**
   - Sees the public contract and starter, but never the reference source.
   - Creates small independent oracles, analytical large cases, metamorphic cases, mutation families, resource tests, and package controls.

5. **Adversarial reviewer/integrator**
   - Reviews ambiguity, easy shortcuts, leaks, reference/test correlation, declared-limit coverage, and package correctness.
   - May reject and send a structured revision request.
   - Does not silently weaken requirements to make Oracle pass.

Roles 2, 3, and 4 can run concurrently after the contract schema is frozen, but reference and verifier workspaces must remain sealed from each other. Integration happens only through controller-approved artifacts.

### State machine

Use explicit states and never equate `completed` with `qualified`:

```text
CONCEPTS_GENERATED
CONCEPT_SELECTED
PUBLIC_CONTRACT_FROZEN
REFERENCE_BUILT
STARTER_BUILT
VERIFIER_BUILT
INTEGRATED
STATIC_REVIEW_PASSED
CONTAINER_BUILD_PASSED
ORACLE_PASSED
NOP_PASSED
MUTATION_PASSED
SCALE_PASSED
AMBIGUITY_PASSED
VERSION_FROZEN
CALIBRATING
CALIBRATION_VALID
FAILURE_REVIEWED
QUALIFIED | TOO_EASY | INVALID | RETIRED
```

Every transition must have machine-readable evidence. A failed or missing prerequisite makes later states unreachable.

## Required blocking gates

### 1. Package and hygiene

- Required files and executable scripts.
- Package below 2.5 MB.
- No `.env`, secrets, caches, databases, logs, calibration patches, or scratch files.
- `tmux` installed and verified in Dockerfile.
- Network mode set only in `task.toml`.
- No managed sidecar or Compose network overrides.
- Task name, directory, README title, `task.toml` name, report, and archive name agree.

### 2. Instruction quality

- Markdown renders normally; reject common leading indentation.
- No factory/playbook commentary.
- No hidden-test inventory or solver hints.
- Exact edit scope and CLI.
- Valid input assumptions and limits.
- Complete operation semantics and error/no-op semantics.
- Canonical output rules.
- Resource constraints.
- Patch-budget measurement explained without requiring agent access to hidden files.
- At least one exact input/output example validated against the reference.
- Every hidden assertion traceable to a public sentence.

Run both a deterministic linter and an independent ambiguity reviewer. The reviewer must return cited contract sentences for every test family.

### 3. Reference correctness and complexity

- Reference passes all tests in the real container.
- Differential comparison against an independent small oracle.
- Analytical expected outputs for large cases rather than reference-derived answers.
- Complexity budget checked at declared maxima.
- Peak memory below the task limit with margin.
- Reject dense or quadratic shortcuts when public limits require sparse/logarithmic behavior.
- Reference implementation must not be imported by tests.

### 4. NOP and meaningful defect

- Untouched starter fails multiple independent test families.
- Failure is not only formatting, patch budget, or one localized line.
- At least two semantic clusters and one scale/representation/history cluster fail.
- Sample remains useful but does not expose the full repair.

### 5. Mutation adequacy

Maintain named mutations, for example:

- omit cache invalidation;
- use shallow instead of deep isolation;
- mutate during rejected operation;
- increment version on a no-op;
- serialize with noncanonical separators;
- mishandle boundary equality;
- use a dense or quadratic shortcut;
- fix rollback but not commit;
- fix point queries but not canonical dump.

Every required mutation must fail. Mutation survival blocks qualification and identifies a missing test family.

### 6. Scale and performance

Tests must include cases close to the public limits. For each task record:

- maximum input size tested;
- reference wall time and peak RSS;
- expected asymptotic behavior;
- timeout margin;
- one construction designed to defeat the most obvious slow shortcut.

Timing tests run sequentially on an idle worker. Do not run blind agents concurrently with performance grading.

### 7. Clone and burned-family control

Maintain a concept registry containing:

- normalized public contract embedding/hash;
- operation vocabulary;
- state/invariant graph;
- defect-cluster vector;
- starter AST features;
- verifier family vector;
- accepted, retired, burned, and portal-result labels.

Reject renamed or reseeded variants. A burned concept can inspire a new task only if the domain, state model, operations, failure interactions, and algorithmic bottleneck materially differ.

## Real blind calibration

Each blind attempt must run in a fresh isolated container containing only what a portal agent sees:

- `instruction.md`;
- `environment/`;
- public samples and tools normally available to the agent.

It must not contain:

- `tests/`;
- `solution/`;
- expected-answer files;
- freeze manifests revealing private filenames;
- sibling attempts;
- Git history;
- controller database.

The solver must be an agent loop with filesystem and terminal tools. It should be allowed to inspect, edit, run public samples, and iterate until its normal budget expires. Never truncate the starter. Record a transcript, commands, final patch, token usage, wall time, model ID, provider request ID, and termination reason.

### Valid-attempt rule

A calibration round is valid only when five attempts are valid. Replace attempts affected by:

- API/provider error;
- rate limit;
- malformed transport response;
- output truncation caused by the runner;
- missing workspace files;
- container failure;
- grader infrastructure failure;
- solver never receiving the task.

These must not count as model failures.

### Model diversity

Five keys improve quota and concurrency, not epistemic diversity. Prefer at least two solver profiles or models where available. If only one model is available:

- use five independent fresh contexts;
- vary deterministic seeds where supported;
- keep identical task visibility and budgets;
- report the result as a proxy-model score, never as frontier proof.

## Genuine-failure review

After grading, a reviewer receives the public contract, final patch, test-family results, transcript summary, and resource data—but not arbitrary hidden solution details.

For each failed attempt it emits:

```json
{
  "attempt": 1,
  "valid": true,
  "genuine": true,
  "family": "semantic|performance|memory|patch_budget|infrastructure|ambiguity",
  "evidence": ["test family and observed behavior"],
  "instruction_citation": ["public requirement"],
  "confidence": 0.0
}
```

Qualification requires:

- exactly five valid attempts;
- zero or one full solve;
- every counted failure classified as genuine;
- failures distributed across at least two independent families, unless one hard analytical invariant convincingly explains all;
- no ambiguity or infrastructure flags;
- frozen hashes unchanged since calibration began.

## Hardening loop

When two or more valid solvers pass:

1. Cluster successful patches by strategy.
2. Identify which public invariant made the repair straightforward.
3. Identify mutations and difficulty clusters already covered.
4. Choose a structural intervention, not a patch-specific test.
5. Update public contract if semantics changed.
6. Rebuild reference, starter, verifier, and samples as required.
7. Run every gate from the beginning.
8. Freeze a new version.
9. Use five fresh solver contexts. Never reuse attempts from the prior version.

Limit revisions per concept. If repeated hardening only changes cases, budgets, or seeds, retire the concept and generate a new one.

## Database redesign

Replace the single mutable task row with immutable versions and evidence tables:

```text
concepts(id, domain, normalized_fingerprint, similarity_vector, status, parent_id)
task_versions(id, concept_id, version, package_hash, public_hash, private_hash, state, created_at)
artifacts(version_id, role, path, sha256, visibility)
gate_runs(id, version_id, gate, status, metrics_json, logs_digest, started_at, finished_at)
calibration_rounds(id, version_id, model_profile, frozen_hash, status)
attempts(id, round_id, slot, model, provider_request_id, valid, solved, termination, transcript_path)
failure_reviews(attempt_id, genuine, family, evidence_json, confidence)
mutations(id, concept_id, name, cluster, required)
mutation_runs(version_id, mutation_id, killed, evidence)
portal_results(version_id, model, attempts, solves, reviewed_genuine, notes)
```

Enable SQLite WAL, foreign keys, transactional state transitions, and unique constraints on package hashes and concept fingerprints.

## UI changes

Do not show one green `QUALIFIED` badge based only on proxy score. Show separate columns:

- package;
- Oracle;
- NOP;
- mutation;
- scale;
- ambiguity;
- clone check;
- valid blind attempts;
- genuine failures;
- proxy score;
- portal result;
- final status.

Statuses should include:

- generated;
- structurally valid;
- executable controls passed;
- ready for calibration;
- calibration invalid;
- proxy-qualified;
- portal-qualified;
- too easy;
- ambiguous;
- infrastructure failure;
- retired.

The download action should include only the exact frozen package, never every directory under `tasks/` without revalidation.

## Factory test suite

The factory currently has no real automated test suite. Add tests for:

- a failed gate can never reach `QUALIFIED`;
- one through five provider failures cannot lower the solve count;
- fewer than five valid attempts cannot qualify;
- modifying an artifact after freeze invalidates calibration;
- identical concepts with different IDs/seeds are rejected;
- leading-indented Markdown is rejected;
- README/task/directory identity mismatch is rejected;
- declared maximum limits are represented in scale tests;
- non-scalable reference is rejected by benchmark;
- verifier cannot import/read reference artifacts;
- blind workspace contains no private artifacts;
- mutation survivors block qualification;
- host fallback is impossible in production mode;
- `.env`, secrets, caches, DBs, and transcripts never enter task archives;
- concurrent workers cannot claim the same concept or task version;
- stopping/restarting resumes safely without duplicating attempts.

Include regression fixtures from every false qualification observed so far.

## Recommended implementation order

### P0: stop false qualifications

1. Rotate and remove archived keys.
2. Replace one-shot blind completion with a valid-attempt model; until the agent runner exists, rename results `UNVALIDATED_PROXY` and disable `QUALIFIED`.
3. Require five valid attempts and treat infrastructure failures as replacements.
4. Require Docker and build the exact environment.
5. Add genuine-failure review.
6. Add instruction dedent/render gate and identity consistency.
7. Add declared-limit scale gate.
8. Revalidate and re-fingerprint every package at download time.

### P1: reproduce the successful workflow

1. Implement the five creation roles with sealed workspaces.
2. Add independent verifier construction.
3. Add mutation manifests and analytical large cases.
4. Add immutable versions and hash enforcement.
5. Add similarity-based clone/burn registry.
6. Add structural hardening with full re-gating and fresh calibration.

### P2: improve autonomous throughput

1. Run independent concept candidates concurrently.
2. Run reference, starter, and verifier roles concurrently after contract freeze.
3. Keep performance grading sequential.
4. Schedule API keys by quota/cooldown without exposing them to jobs.
5. Use failure-family statistics to select concepts, not merely increase harden integers.
6. Feed confirmed portal results back into model-specific calibration weights.

## Definition of done

A package may be called **proxy-qualified** only when all of the following are true:

- fresh concept passes similarity/burn checks;
- public instruction passes deterministic and independent ambiguity review;
- exact task container builds;
- reference passes correctness, scale, performance, memory, and package tests;
- untouched starter fails meaningfully;
- every required mutation is killed;
- package is frozen and hashes remain unchanged;
- five isolated agentic attempts are valid;
- at most one solves;
- every counted failure is reviewed as genuine;
- exact frozen archive is revalidated before download.

Call it **portal-qualified** only after the portal reports an acceptable solve rate and genuine-failure review. Never promise or label `0/5 frontier` from a different local model alone.
