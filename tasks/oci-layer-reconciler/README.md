# OCI layer reconciler

## Summary

Repair an offline tool that deterministically merges normalized OCI filesystem layers into a canonical manifest.

## What the agent sees

A Python CLI, a public layered sample, and complete semantics for files, directories, links, whiteouts and opaque directories.

## What the agent must get right

Produce the sample and repair the CLI within 260 changed lines. Preserve hardlink inode identity, clone overlapping subtree snapshots with fresh internal inode classes, apply layer-local opacity, and emit recursive canonical directory hashes within 64 MiB and 20 seconds.

## What makes it hard

Opaque markers distinguish earlier-layer descendants from entries created moments earlier. A subtree copy may overwrite its own source, yet must use a complete pre-operation snapshot and remap inode equivalence classes. Directory hashes depend on finalized global hardlink groups and child hashes, forcing a second dependency order. Wide and deeply nested layers make repeated prefix scans quadratic.

## How the answers are produced

The reference keeps a lexical node map, per-inode file records, child indexes and layer birth stamps. Subtree removals update both the namespace and inode reference sets. The verifier uses a separate direct model for focused cases and generated closed-form stress manifests.

## Checks run

The verifier covers the sample, patch budget, replacements, opacity ordering, dangling sibling hardlinks, overlapping subtree copies, recursive hashes, Unicode ordering, deep ancestor conversion, randomized small layers, and workloads of up to 120,000 entries.

For v1.0.3, the reference passed 25/25 checks and the no-op baseline passed 2/25 for an overall reward of zero. Five fresh blind repairs all generated the public sample but passed 22/25, 23/25, 23/25, 23/25 and 23/25. None passed the full verifier; the remaining failures were valid maximum-scale workloads under the documented 64 MiB worker limit.

## Running it

```sh
harbor run -p tasks/oci-layer-reconciler -e docker -a oracle
harbor run -p tasks/oci-layer-reconciler -e docker -a nop
```
