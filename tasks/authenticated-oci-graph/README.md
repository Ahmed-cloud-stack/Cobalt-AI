# Authenticated OCI image graph

## Summary

Repair a reconciler for a branching OCI image history whose snapshots are authenticated by canonical Merkle treaps.

## What the agent sees

A Python CLI, a public graph sample, and exact filesystem, inode-label and hashing semantics.

## What the agent must get right

Produce the sample and repair the CLI within 520 changed lines. Preserve snapshot isolation, filesystem semantics and inode classes while returning exact authenticated roots and aggregates.

## What makes it hard

Wide snapshots have tens of thousands of children and as many descendants. Recopying a parent, sorting a directory or rebuilding its hash for each version is quadratic. Correct implementations couple persistent path-copy filesystem nodes with a canonical name-priority treap. Opaque and overlapping copy operations still have layer-local semantics.

## How the answers are produced

The reference uses immutable filesystem nodes and persistent Cartesian treaps. One path edit rebuilds only its ancestor paths and treap search paths. A separate mutable snapshot model checks small graphs; large fixtures use an independent persistent recurrence specialized to their shapes.

## Checks run

The verifier covers the public sample, patch budget, branch isolation, inode labels, hardlink copies, opacity, overlap, wide sibling histories, deep chains and repeated requests. The wide fixture has 24,000 base children and 24,000 sibling versions; the chain fixture has 35,000 versions.

For v2.0.0, the reference passed 7/7 checks and the no-op baseline passed 1/7 for an overall reward of zero. Five fresh blind repairs passed 6/7, 6/7, 5/7, 5/7 and 7/7. Exactly one passed the full verifier. The four incomplete solutions timed out on the valid wide-sibling history; two also failed a snapshot mutation case.

## Running it

```sh
harbor run -p tasks/authenticated-oci-graph -e docker -a oracle
harbor run -p tasks/authenticated-oci-graph -e docker -a nop
```
