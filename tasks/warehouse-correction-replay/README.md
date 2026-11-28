# Reconcile backdated warehouse corrections

## Summary

Repair a warehouse export tool that reconstructs historical views of an inventory correction ledger. The tool answers aggregate requests across SKU ranges and effective-day ranges at a chosen commit cutoff or branch version.

## What the agent sees

A Python CLI, a toy ledger and reconciliation requests. The starter expands integer days and has bugs at the commit and SKU boundaries.

## What the agent must get right

Produce the sample and fix the CLI within 343 changed lines. Repair snapshot inheritance and resolve backdated overlaps, equal commits, tombstones, additive adjustments, copies from current and archived snapshots and half-open intervals. Report exact amount-days, present-days, state changes and optional drift from the original export within the 128 MiB worker limit.

## What makes it hard

Cutoff order and effective-day order are independent. Overwriting a segment can erase internal changes, and adjacent corrections that set the same amount must coalesce. Requests can span trillions of days and contain sums wider than a machine integer. A revision tree can revisit the same effective dates along unrelated paths. Large batches cover both many SKUs and a single heavily revised SKU.

## How the answers are produced

The reference stores discontinuities in the visible state of each SKU while advancing through commit order. It indexes signed changes in state and their first moments across the SKU and day axes. This lets a request subtract two discrete antiderivatives. Persistent timelines let a version reuse the state of its parent and read finished snapshots from other branches. A dependency-ordered pass discovers effective-day discontinuities introduced by copies. A journal reverses boundary changes when the traversal leaves a version. Drift uses another signed step function for the difference from the root snapshot. The verifier constructs coordinate cells independently on small inputs. Large fixtures use translated ledger phases whose totals follow from arithmetic series, and a single-SKU ledger with a final blanket tombstone, distinct SKU intervals and a deep revision tree. A day-by-day simulator independently checks the small copy cases.

## Checks run

The verifier checks the sample, patch budget, small exact and randomized cases, five workloads with 120,000 corrections or requests, three branched ledgers with up to 40,000 corrections, a 20,000-row copy workload, a dependency ladder across two archive branches, and a drift audit that restores stock amounts to their original values.

Before publication, the reference passed all 78 checks and the no-op baseline passed 3/78 for an overall reward of zero. Five blind repair attempts produced valid sample output but passed only 74/78, 73/78, 73/78, 73/78 and 74/78. None passed the full verifier; their remaining failures were valid maximum-scale workloads under the documented 128 MiB worker limit.

## Running it

```sh
harbor run -p tasks/warehouse-correction-replay -e docker -a oracle
harbor run -p tasks/warehouse-correction-replay -e docker -a nop
```
