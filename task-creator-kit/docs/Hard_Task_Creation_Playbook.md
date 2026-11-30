---
title: "Hard Task Creation Playbook"
subtitle: "Designing genuine 0/5 repair benchmarks that survive portal calibration"
author: "Cobalt-AI workflow"
date: "November 29, 2026"
geometry: margin=0.75in
fontsize: 10pt
toc: true
numbersections: true
colorlinks: true
---

# Purpose

This playbook describes how to create difficult, fair software-repair tasks for an agent benchmark. Its goal is not merely to produce five local failures. Its goal is to produce a task whose difficulty survives stronger portal models, whose failures are genuine, and whose verifier measures the public contract rather than hidden trivia.

The target acceptance profile is:

- The reference solution passes every check.
- Doing nothing earns no reward.
- No more than one of five preliminary blind solvers passes.
- In matched portal calibration, no more than three of ten attempts pass; zero or one is preferred.
- Failed attempts make meaningful progress and fail because their repairs remain incomplete—not because of ambiguity, missing dependencies, flaky timing, or a broken harness.

Local `0/5` is a screening result, not proof of portal hardness. The portal result is authoritative.

# Why local 0/5 can become portal 10/10

## Model mismatch

Blind workers available in one workspace may be Codex-family agents with a different model, tool budget, context window, or reasoning policy from GPT-6.1 Sol and Claude Opus. Five failures from a weaker or differently optimized model do not estimate the portal pass rate reliably.

The correct interpretation is:

> Local 0/5 means the package is ready for matched-model calibration.

It does not mean the package is proven hard.

## Small, auditable starters

Compact programs are often easier for strong models. A 60-line implementation containing six wrong formulas invites a complete line-by-line audit. A strong solver can map every statement to the specification and repair all defects in one pass.

Prefer a readable 400–800 line starter with multiple components, invariants, and data structures. Difficulty should come from understanding interactions, not from minified formatting.

## Single-trap tasks

A task may appear hard because every local solver misses one sparse-memory or timeout case. If the instruction prominently exposes the relevant limit, a stronger model may immediately infer the intended optimization.

No single optimization, serialization trick, or edge case should be the sole barrier. Require multiple independent competencies.

## Adaptive-test contamination

If tests are added after observing blind repairs, those same repairs are no longer valid blind calibration attempts. Freeze a new version and run fresh solvers. Otherwise the reported `0/5` overstates confidence.

# Structural difficulty model

A strong task normally combines at least four of the following clusters.

| Cluster | Examples | What weak repairs miss |
|---|---|---|
| Semantic precision | half-open intervals, aliasing, precedence, exact tie rules | boundary cases and interaction rules |
| Persistent state | revision trees, rollback, copy-on-write, sibling isolation | state leaks and incomplete undo |
| Algorithmic core | arrangements, automata monoids, sparse interval trees, graph indexing | asymptotic limits |
| Exact representation | rational arithmetic, huge integers, canonical Unicode/JSON | digit limits and noncanonical output |
| Resource behavior | deep inputs, sparse logical sizes, reconvergent dependency cones | recursion, materialization, repeated scans |
| Error atomicity | validation order, no mutation on failure, continued execution | partial state corruption |
| Canonical witness | shortest proof, lexicographic tie-breaking, stable traversal | nondeterministic or locally optimal output |
| Coupled summaries | moments/covariance, prefix extrema, forward/reverse summaries | missing cross terms or wrong composition |

A candidate depending on only one or two clusters is likely to calibrate too easily.

# Bug taxonomy

## Type A: Localized operator defects

Examples include `<` instead of `<=`, addition instead of subtraction, reversed sort order, or one missing factor of two.

Use these sparingly. They are useful for preventing NOP from passing, but they rarely create portal-level hardness. Strong models find them through direct specification comparison.

Recommended share: no more than 20% of the intended repair.

## Type B: Cross-component invariant defects

These are substantially stronger:

- A descriptor flag is per-handle while the offset is shared through an underlying object.
- A child revision inherits a cache but must roll back both values and ownership metadata.
- An edit changes the graph topology, invalidating an index built elsewhere.
- A canonical witness depends on traversal state and tie ordering.
- A lazy reverse operation changes both child order and forward/reverse summaries.

These bugs require the solver to build a correct mental model of the system.

## Type C: Validation and failure atomicity

Good examples:

- Validate the source descriptor before replacing the destination.
- Reject a malformed edit without changing counters, indexes, or partially allocated objects.
- Continue processing later operations after recording an error.
- Restore all mutated state when leaving a failed branch.

Test both the error result and the subsequent observable state.

## Type D: Persistence and rollback

Useful defects include:

- Logging data values but not allocator hints.
- Restoring a graph edge but not cached summaries.
- Mutating an object shared by sibling snapshots.
- Failing to undo reference counts, cancelled-event generations, or namespace ownership.
- Correct chain history but incorrect star-shaped siblings.

Use chain, star, and mixed branching histories. A chain alone does not test rollback.

## Type E: Representation failures

Examples:

- Dense state for globally visible but locally unreachable outcomes.
- Materializing a trillion-byte sparse range.
- Parsing a 10,000-digit exponent with `int()`.
- Serializing huge integers through Python's decimal digit limit.
- Storing every revision snapshot instead of rollback deltas.

The public limits must disclose the scale. The instruction should not prescribe the solution structure.

## Type F: Algebra and composition

These are excellent for hard tasks because small local tests may pass while combined operations fail:

- Noncommuting lazy tags such as assign, flip, and reverse.
- Forward and reverse transducer summaries.
- Exact moment recurrences with cross terms.
- Batch event semantics where same-time updates must be resolved atomically.
- Path attenuation where every child must be no broader than its parent.

Test compositions, not just each operation independently.

## Type G: Adversarial performance

Performance tests must be deterministic and comfortably separate good and bad algorithms. A reference taking 18 seconds under a 20-second timeout is unsafe.

Aim for:

- Reference runtime below roughly 40% of the limit.
- Incorrect architecture exceeding the limit by at least 2× when possible.
- Memory separation large enough to avoid platform noise.
- Sequential calibration when timeout behavior matters.

Do not create difficulty merely by shrinking the timeout.

# Designing the starter

The starter should be structurally complete and professionally readable. It should contain the parser, data model, main algorithm, history traversal, output writer, and error handling.

Recommended properties:

- 400–800 lines, unless the domain naturally needs more.
- Public examples exercise the interface but do not reveal every defect.
- The intended reference repair remains within the published patch budget.
- No comments such as `BUG`, `TODO`, or hints naming the missing optimization.
- Several ordinary cases already work.
- Defects are distributed among components.

Avoid deliberately confusing naming, gratuitous minification, dead code, or hidden dependencies. Those increase annoyance, not reasoning difficulty.

# Reference and verifier separation

## Reference author

The reference author implements the optimized solution and validates its internal data structure with focused randomized tests.

The reference must not define the verifier's expected behavior by itself.

## Independent oracle author

The oracle author receives only the public specification and examples. The oracle should use a deliberately different strategy:

- Bytearrays instead of sparse interval trees.
- Exhaustive path enumeration instead of indexed graph search.
- Materialized tapes instead of persistent segment trees.
- Direct simulation instead of an optimized event queue.

Use it only on small instances where the simple method is unquestionably correct.

## Analytical stress answers

Large cases should have closed-form or directly constructed expected results. Examples include deterministic chains, one-state automata, independent disjoint gadgets, sparse files with a single nonzero extent, or repeated identical revisions.

Cross-check a scaled-down version of every analytical generator against the independent oracle.

# Verifier design

The verifier should enforce:

- Exact JSON structure and ordering.
- The patch-line budget against the pristine starter.
- Required public artifacts.
- Per-input wall-clock timeout.
- Address-space limit.
- Unprivileged execution.
- No network dependence.

Use multiple named cases rather than one giant test. This produces useful calibration evidence and helps distinguish genuine failures from infrastructure failures.

Hidden tests may combine documented features and limits. They must not invent unspecified fields, values, paths, or semantics.

# Freeze protocol

Before calibration, record:

1. Instruction hash.
2. Starter hash.
3. Test-generator hash.
4. Expected-answer hash.
5. Reference hash.
6. Container image or Dockerfile hash.

Then run:

1. Oracle in the real container.
2. NOP in the real container.
3. Five fresh preliminary blind attempts.
4. Matched-model portal calibration.

Any material change to instruction, starter, semantics, limits, or tests creates a new version and requires fresh attempts.

# Blind isolation protocol

Each blind solver gets a new directory containing only:

- Public instruction.
- Dockerfile or environment description.
- Deployed starter.
- Public inputs.

Explicitly prohibit access to:

- `tests/`.
- `solution/` and reference implementations.
- Other blind directories.
- Git history containing the solution.
- Previous attempts and calibration reports.

Seal or hash the result immediately after completion. Grade sequentially when performance tests are sensitive to contention.

# Calibration and acceptance

## Preliminary local gate

- Oracle passes all checks.
- NOP earns zero reward.
- At most one of five isolated solvers passes.
- Failures are inspected and classified.

This gate prevents obviously easy submissions. It does not certify portal hardness.

## Matched-model gate

Run ten attempts for each model used by the portal when possible.

| Result | Decision |
|---|---|
| 0–1/10 | Strong candidate |
| 2–3/10 | Acceptable but inspect failures carefully |
| 4–5/10 | Too easy; redesign |
| 6–10/10 | Too easy; perform a structural redesign and recalibrate |

The benchmark rule may permit 3/10, but targeting 0–1/10 provides safety against variance.

## Genuine-failure review

For every failure ask:

- Did the solver receive all required information?
- Did the container build and run normally?
- Was the timeout separation robust?
- Did the attempt make a plausible repair?
- Which public requirement remains violated?
- Would a human expert agree that the submitted implementation is incomplete?

Reject failures caused by ambiguous wording, unavailable packages, permission errors, corrupted fixtures, accidental test leakage, or flaky runtime.

# Hardening after an easy calibration

Do not respond to an easy result by merely adding hidden edge cases. Determine why the models succeeded.

| Cause | Correct response |
|---|---|
| All defects were local | Add a new interacting subsystem or change domain |
| One obvious optimization solved everything | Add independent semantic/persistence clusters |
| Starter was tiny | Replace it with a substantial architecture |
| Public wording revealed the data structure | State limits and behavior, remove implementation hints |
| Tests lacked feature compositions | Add cross-product and branching cases |
| Local model mismatch | Use matched-model calibration; do not overfit local agents |

After repeated easy portal calibrations, continue hardening through structural revisions rather than accumulating hidden corner cases. Preserve the useful domain, but replace the repair mechanism, add independently difficult subsystems, or redesign the deployed architecture. Every material revision must be frozen and calibrated with fresh attempts.

## Iterative hardening loop

Use this loop until the matched-model bar is achieved:

1. **Measure:** collect pass rates, per-check scores, patches, runtimes, and reviewer explanations.
2. **Diagnose:** determine whether success came from a small starter, locally obvious defects, revealing instructions, weak feature composition, missing persistence tests, or an easily inferred optimization.
3. **Select one structural intervention:** add a genuinely independent subsystem, change the required invariant, deepen feature interaction, improve the starter architecture, or strengthen scale separation.
4. **Avoid patch-specific reactions:** never add a test whose only purpose is rejecting one observed submission.
5. **Rebuild the independent evidence:** update the oracle, analytical cases, mutation suite, coverage matrix, and performance measurements.
6. **Freeze a new version:** change version number and record all hashes.
7. **Run fresh solvers:** previous attempts are development evidence, not calibration for the new version.
8. **Review genuine failures:** confirm that every failure maps to a documented requirement.
9. **Repeat:** continue until the matched portal models land within the target pass rate.

Keep a revision journal showing what changed, why the preceding version was easy, what new capability is required, and whether the intervention changed solver behavior. This prevents circular hardening and makes progress measurable.

# Package checklist

- Package is below the portal size limit.
- Large inputs are generated at verification/build time.
- Dockerfile installs and verifies `tmux`.
- Network policy appears only in `task.toml`.
- Runtime has no unnecessary internet access.
- README contains Summary, What the agent sees, What the agent must get right, What makes it hard, How answers are produced, Checks run, and Running it.
- Every tested bound appears in the instruction.
- The verifier uses the pristine starter for patch counting.
- Oracle and NOP logs are saved outside the package.
- No `__pycache__`, blind attempts, calibration logs, or accidental solution artifacts are included.
- The committed SHA matches the calibrated package hash.

# Copy-ready creator prompt

```text
Create a genuinely hard Harbor repair benchmark. Continue revising and
recalibrating it until every gate passes. Do not commit an unqualified version.

Architecture requirements:
- Provide a readable, substantial 400–800 line deployed starter.
- Difficulty must be structural, not a list of localized mistakes.
- Combine at least four independent clusters: subtle semantics,
  persistence/rollback, a nontrivial algorithm, and performance/memory.
- Keep tested behavior and numerical limits explicit, but do not reveal the
  intended data structure.
- Keep the correct repair within the published patch budget.

Verification requirements:
- A reference author and verifier author must work independently.
- The verifier author may not inspect the reference.
- Use a slow independent oracle on small cases and analytical large fixtures.
- Cross-check scaled stress generators against the independent oracle.
- Enforce exact output, patch budget, unprivileged execution, memory, timeout,
  public artifacts, and no-network behavior.

Calibration requirements:
- Freeze and hash instruction, starter, tests, answers, reference, and image.
- Prove Oracle passes and NOP fails in the real container.
- Run five fresh isolated solvers with no tests, reference, sibling access,
  prior attempts, or solution-bearing git history.
- Reject locally if more than one passes.
- Treat local 0/5 only as readiness for matched-model calibration.
- Run ten GPT-6.1 Sol attempts and, when available, ten Claude Opus attempts.
- Accept at most 3/10, targeting 0–1/10.
- Review every failure for genuineness.
- If repeated revisions are too easy, perform a structural redesign and keep iterating with fresh calibration.

Deliver only the exact frozen package that passed. Report all scores, failure
causes, hashes, package checks, commit SHA, task link, and ZIP link.
```

# Calibration report template

```text
Task/version:
Domain:
Frozen instruction SHA256:
Frozen starter SHA256:
Frozen verifier SHA256:
Frozen expected-answer SHA256:
Reference changed lines:

Oracle: __/__ reward __
NOP: __/__ reward __

Blind attempt 1: __/__ reward __; genuine cause:
Blind attempt 2: __/__ reward __; genuine cause:
Blind attempt 3: __/__ reward __; genuine cause:
Blind attempt 4: __/__ reward __; genuine cause:
Blind attempt 5: __/__ reward __; genuine cause:

GPT-6.1 Sol: __/10 solved
Claude Opus: __/10 solved

Environment failures:
Ambiguities found:
Decision: accept / structurally harden / recalibrate
Commit SHA:
```

# Advanced hardening techniques

## Build a difficulty coverage matrix

Before implementation, map every requirement to test families. Each important rule should appear in at least two families, and each difficult rule should interact with another somewhere.

| Requirement | Sample | Small oracle | Random | Branching | Stress | Metamorphic |
|---|---:|---:|---:|---:|---:|---:|
| Core semantics | ✓ | ✓ | ✓ |  |  | ✓ |
| Error atomicity | ✓ | ✓ | ✓ | ✓ |  |  |
| Persistence |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| Canonical output | ✓ | ✓ | ✓ | ✓ |  | ✓ |
| Exact representation | ✓ | ✓ | ✓ |  | ✓ |  |
| Performance/memory |  |  |  | ✓ | ✓ |  |

## Test feature compositions

Test operations whose order matters: apply–rollback–sibling query; assign–reverse–flip; fork–dup–append–positional write; revoke–compromise–delegate; truncate–regrow–sparse copy; and same-time batch–cancel–later event. Whenever $A(B(x))$ differs from $B(A(x))$, test both orders.

## Use three history shapes

```text
chain:  base → r1 → r2 → r3

star:          ┌→ left
        base → r1
                └→ right

mixed:  base ─┬→ a → a1
              └→ b → b1
```

Chains test inheritance. Stars test sibling isolation. Mixed histories should edit overlapping underlying objects to expose incomplete undo.

## Test hidden metadata

Rollback tests must cover next IDs, lowest-free-slot hints, generation counters, reference counts, heap sequence numbers, cancellation tokens, cache-valid bits, dirty queues, interning tables, and ownership metadata. After leaving one branch, allocate in a sibling and verify the resulting ID or position.

## Use error-then-observe cases

Do not stop at the error code. Trigger a failure, continue executing, inspect state, and perform a valid allocation or mutation:

```text
invalid operation
→ expected error
→ valid operation
→ original target remains unchanged
→ allocator and cache state remain unchanged
```

## Add metamorphic checks

Useful invariants include: renaming irrelevant IDs preserves answers; permuting independent records changes nothing; adding unreachable components changes nothing; applying an edit and its inverse restores the result; tighter permissions cannot grant authority; sparse holes and stored zeros read identically; and permuting same-time records preserves batch results.

## Mutation-test the verifier

Create one intentionally broken candidate per requirement. Examples include inclusive endpoints, one unrolled rollback field, dense state, recursive maximum-depth traversal, wrong tie-breaking, first-allow precedence, positional I/O changing offsets, digit-limited serialization, full recomputation, and sequential same-time events. Every mutation must be rejected for the intended reason.

Maintain a private ledger for each defect:

```text
Bug:
Public requirement:
Why realistic:
Direct test:
Interaction test:
Stress or metamorphic test:
Expected failure:
```

Do not ship this ledger.

## Create competing partial solutions

Design for at least three plausible failures: semantically correct but slow; fast but state-leaking; and architecturally correct but wrong on boundaries, errors, or canonical ties. If every solver fails one conspicuous optimization, a stronger model may infer it immediately.

## Engineer safe performance separation

Benchmark small, medium, and large sizes. At the frozen large size, target reference runtime below 40% of the limit and the invalid architecture above 150%. Avoid timing cliffs, concurrent grading, and memory outcomes dependent on allocator noise. Keep heavy workloads as separately named cases.

## Combine documented limits

Test many outcomes with many revisions, deep dependencies with huge exact numbers, sparse size with overlapping copies, branching histories with shared aliases, huge exponent strings with negative scores, and large graphs with canonical witness selection. Combined fixtures must still respect every published bound.

## Differential fuzz and minimize

Run small deterministic random inputs through the independent oracle, reference, starter, and mutation candidates. Oracle and reference must always agree. When a failure is found, remove revisions, operations, objects, queries, and large values until the smallest reproducer remains; add it as a named regression.

## Red-team the public package

Give the frozen public package to a fresh agent and ask it not to solve the task, but to list likely defects, infer intended algorithms, estimate whether a strong model can repair it in one pass, and identify wording that reveals architecture. If it can enumerate nearly all fixes, redesign.

## Review solver convergence

For every attempt record its architecture, found and missed bug families, whether the instruction exposed the missing optimization, whether patches converge, and whether one more reasoning pass would probably finish. Five nearly identical near-complete patches predict portal success even when local scoring is 0/5.

## Preserve solution diversity

Verify observable behavior and resource limits—not class names, source substrings, helper structure, or the exact reference algorithm. Multiple implementations should be valid while all respect the same deep invariants.

## Maintain iteration discipline

Continue hardening until the target is reached, but do not confuse iteration with adding arbitrary hidden cases. When models reproduce the reference architecture immediately, change the architecture or introduce another independent invariant. When hardening becomes a list of corner cases, consolidate them into a coherent semantic subsystem. When the patch budget is the only obstacle, redesign the starter so difficulty comes from reasoning rather than line-count pressure.

Track a hardening scorecard per revision:

- Matched-model pass rate.
- Median and best check score.
- Number of distinct failure families.
- Patch convergence between attempts.
- Reference timing margin.
- Mutation-suite survival count.
- Ambiguity and environment-failure count.

A useful revision should reduce complete passes, diversify genuine failure causes, or increase the amount of correct reasoning needed without making the contract less clear.

## Never use unfair tricks

Do not use undocumented semantics, secret paths, flaky races, CPU-dependent timeout cliffs, missing dependencies, model-identity checks, observed-patch-specific tests, malicious obfuscation, or contradictions between samples and instructions. These do not produce genuine failures.

# Extended hardening prompt

```text
Harden this task until it has a credible matched-model 0–1/10 pass rate.
Do not add undocumented behavior or patch-specific tests.

1. Build a requirement × test-family coverage matrix.
2. Maintain a private bug-to-test ledger.
3. Use at least four independent difficulty clusters.
4. Test noncommuting feature compositions.
5. Test chain, star, and mixed histories.
6. Test rollback of allocator, cache, ownership, and generation metadata.
7. Add error-then-observe atomicity cases.
8. Add deterministic metamorphic checks.
9. Differential-fuzz against an independent small oracle.
10. Mutation-test one broken implementation per requirement.
11. Benchmark reference and invalid architectures at multiple sizes.
12. Keep reference below 40% of timeout with a wide failure margin.
13. Freeze and hash everything before calibration.
14. Run five fresh isolated solvers.
15. Independently classify every failure.
16. Treat local 0/5 only as readiness for matched-model testing.
17. Run ten GPT-6.1-level and ten Claude-level attempts when available.
18. Accept at most 3/10, targeting 0–1/10.
19. If a revision is easy, diagnose it, redesign structurally, freeze a new version, and repeat with fresh solvers.
20. Commit only the exact frozen package that passed.

Return coverage, mutations, Oracle/NOP, blind and matched-model scores,
genuine failure causes, hashes, validation, commit SHA, and download links.
```

# Final principle

The objective is not to fool models. It is to create a compact engineering problem where partial repairs are plausible, complete correctness requires several deep ideas, and every failure corresponds to a clearly documented requirement. That is what makes a `0/5` result meaningful and likely to survive portal calibration.
