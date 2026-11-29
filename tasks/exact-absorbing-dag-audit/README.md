# Exact absorbing-DAG audit

## Summary

Repair a deployed exact workflow auditor that computes absorption probabilities, coupled cost/step moments, conditional variances, and covariance across branching graph revisions.

## What the agent sees

Harbor supplies the public instruction. The Python 3.12 image includes tmux, a substantial DAG engine, and base/history samples. The runtime has no network access.

## What the agent must get right

Repair `/app/dag_audit.py` within 100 changed lines and create `/app/output/sample.json` and `/app/output/sample_history.json`. Handle parallel and zero-weight arcs, null absorption, coupled raw moments, atomic multi-arc edits, exact serialization, branching rollback, and the stated 20-second/256-MiB limits.

## What makes it hard

Moment recurrences have interacting cross terms and include null absorption internally. Atomic edits can have overlapping ancestor cones, and every cache entry must roll back between siblings. Deep rational chains exceed Python's decimal-digit conversion limit. A valid dense repair still times out when all 16 outcomes are globally visible but each state reaches only one, so the internal representation must exploit sparsity.

## How the answers are produced

The reference stores only reachable outcome summaries and evaluates exact probability, cost moments, step moments, and their joint moment in reverse topological order. It unions edited tails' reverse dependency cones, recomputes once in dependency order, and rolls graph fields and cached summaries back during history DFS. A chunked formatter serializes unbounded integers. Independent small fixtures use a separate raw-moment oracle; large answers are analytical.

## Checks run

The frozen suite has 48 generated/analytical inputs, two public artifact checks, and one patch-budget check. It covers null and zero-probability outcomes, negative costs, every moment cross term, atomic overlapping edits, omitted-cost inheritance, sibling rollback, 40 randomized histories, a 10,000-deep huge-rational chain, reconvergent diamonds, 20,000 sparse states, a 400,000-cone sparse revision workload, and 6,000 branching revisions. Oracle passed 51/51; NOP passed 4/51. Five isolated repairs scored 50, 50, 50, 50, and 48 of 51; none earned reward.

## Running it

```sh
harbor run -p tasks/exact-absorbing-dag-audit -e docker -a oracle
harbor run -p tasks/exact-absorbing-dag-audit -e docker -a nop
```
