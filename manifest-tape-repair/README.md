# Manifest tape repair

## Summary

The installed tool is a placeholder: it reads the input JSON and writes a fixed line instead of a report. Replace it with a program that repairs the manifest and writes the report described in `instruction.md`.

## What the agent sees

- `/app/tape_repair.py` - a starter that reads the input file and writes a placeholder to the output path
- `/app/sample.json` - a valid example manifest with schema=5, two entries,
  two segments, a byte limit of 3, an index limit of 4, and a digest limit of
  3. Both entries share index group 0, and the second requires the first.
- The complete `/app` directory, including the program and any supporting
  files placed there, is transferred to the separate verifier.
- Python 3.12 standard library, offline, 4096 MiB memory, 60-second per-input
  limit (the verifier has a 900-second overall timeout)
- Held-out runs execute as unprivileged UID 65534; the program and its
  supporting files must be readable, and the output directory writable
- CLI: `python3 -I -S /app/tape_repair.py INPUT OUTPUT`

## What the agent must get right

- Parse and validate the manifest structure (schema, entries, segments)
- Validate the byte limit and each entry's size before selection
- Validate the independent catalog-index budget and each entry's indexBytes
- Count digest algorithms as a third, per-selection resource
- Validate schema version is integer 3-7; otherwise mark invalid and status=3
- Validate each entry has uri, mediaType, digests with correct types and constraints
- Drop an entry when its URI base (with trailing "/" characters removed)
  followed by "/" is a prefix of any retained segment
- Verify digest algorithm names (2-32 chars) and values (non-negative integer strings)
- Drop invalid entries, logging original indices (up to 39999)
- Choose the largest prefix-free set of valid entry URIs that fits all three
  resource limits and includes every required entry, with deterministic ties
- Account for one shared index-page byte per selected `indexGroup`, including
  when the group appears in separate URI subtrees
- When requested, select only entries whose aggregate digest sum matches a
  specified residue modulo 31
- Compute final manifest errors, including `entry-not-selected` for candidates
  omitted by the maximum-cardinality selection
- Produce report with status, log, errors, entries (total, byError), digests (total, byAlgorithm), checksum
- Report selected payload size as `entries.bytes` and index usage as
  `entries.indexBytes`
- Report digest-algorithm usage as `entries.digestSlots`
- Emit integer totals as canonical decimal strings (zero as `"0"`)

## What makes it hard

- Precise validation rules with many edge cases (empty strings, missing fields, type mismatches, prefix conflicts)
- Error identifiers must be sorted and unique in the final `errors` array
- The `byError` map counts errors per entry in the *repaired* manifest, not the original
- Digest values are strings but must be summed as integers
- Three bounded resource limits, shared index-page costs, and URI-prefix
  conflicts make selection a grouped knapsack over URI subtrees
- A per-entry `rank` with a `rankLimit` budget adds a fourth bounded resource
  and a fifth selection tie-break; a `selectLimit` caps how many entries may
  be selected at all
- An optional modulo-13 `sizeResidue` condition on the selected total `size`
  composes with the modulo-31 `digestResidue` condition
- A per-entry `tag` validated against an `allowedTags` allow-list adds two
  more validation drop reasons that interact with selection validity
- Optional prerequisite links couple candidate validity to selection;
  dependency-bearing inputs use a separate exact index-list tie rule and are
  limited to 24 original entries
- Checksum formula combines error name lengths and total digest sum modulo 2^64
- Logging only first 40000 dropped entries requires careful index tracking
- Segment URI prefix check uses the base URI (after rstrip("/")) + "/"
- Efficiently handles up to 50,000 entries and 50,000 segments without
  repeatedly scanning the full segment list for each entry
- Prefix conflicts between entries require a tree-based maximum selection;
  greedily keeping every individually valid entry is not sufficient

## How the answers are produced

The reference solution in `solution/reference.py` implements the validation
and report construction in `build_report()`. Its CLI reads input, calls that
function, and writes the JSON report.

The verifier in `tests/verify.py` generates held-out test cases, runs the candidate CLI under resource limits, and compares outputs against expected fingerprints.

## Checks run

1. **Sample artifact** - output on `/app/sample.json` matches the expected report
2. **Held-out cases** - test manifests covering:
   - Valid manifests with various schemas and entries
   - Invalid schema (out of range, non-integer, missing)
   - Invalid entries (missing fields, bad types, bad lengths, URI conflicts)
   - Digest validation (bad algorithms, non-digit values, empty)
   - Segment URI prefix conflicts
   - Empty entries list
   - Large manifests near limits (16000 entries, large digests)
   - 50,000 entries and 50,000 segments requiring an indexed prefix check
   - A 1024-byte and 16-unit index selection capacity across up to 6,150
     competing entries
   - A four-slot digest budget with mixed one-to-four-algorithm entries
   - Independent resource validation, duplicate-URI alternatives, and
     cross-budget tie-breaking
   - Dependency closure, invalid prerequisites, cycles, URI conflicts,
     requirement validation, the 24-entry boundary, and dependency tie-breaking
   - Shared index-page costs, group-mask tie-breaking, dependency interactions,
     and 50,000-entry grouped selection
   - Digest-residue constraints combined with group costs, URI conflicts, and
     dependency closure
   - Nested and duplicate URI bases, byte limits, and tie-breaking in the
     maximum-cardinality selection
   - A 5002-digit digest, beyond Python's default integer conversion limit
   - Error identifier sorting and uniqueness
   - Checksum computation
- Harbor controls: Oracle reward 1 and NOP reward 0.
- v1.6.0 calibration: five fresh blind attempts scored 0, 0, 0, 1, 0.
  Timeout-only failures were repeated on a quiet runner and reproduced;
  v1.6.1 documents the verifier's execution user and retains Oracle 1 / NOP 0.
- v1.7.0 added a second bounded selection resource; v1.8.0 adds a digest-slot
  limit as a third selection resource. Harbor controls passed (Oracle 1, NOP
  0); five fresh local blind attempts scored 0/5, with 90/91, 90/91, 89/91,
  82/91, and 83/91 checks passing. Failures included arbitrary-precision
  conversion, resource-selection mistakes, and prefix-index performance.
- Portal calibration later reported GPT-6.1 solving 9/9 attempts on v1.8.0.
  Version 1.9.0 adds prerequisite-closed selection. Harbor controls passed
  (Oracle 1, NOP 0). Five fresh Copilot CLI blind workspaces scored 1/5 full
  passes: 102/102, 100/102, 100/102, 82/102, and 101/102. The four incomplete
  submissions failed on distinct selection, arbitrary-precision, and
  50,000-entry performance cases; only one complete solve met the local gate.
  Portal calibration later reported GPT-6.1 solving 10/10 attempts on v1.9.0.
- Version 2.0.0 adds a shared index-page cost: selected entries with the same
  `indexGroup` share one byte of overhead, even across separate URI subtrees.
  This makes selection depend on group membership as well as URI-prefix
  conflicts and the three resource limits. Local Docker replay produced
  Oracle 1 (111/111 checks) and NOP 0. Five fresh isolated Copilot CLI Auto
  attempts resolved to MAI Code 2 Flash. They passed 103/111, 95/111, 95/111,
  99/111, and 100/111 checks; none passed the full suite. Misses covered
  shared-page selection, trie ties, dependency cases, large-input performance,
  and arbitrary-precision digests. GPT-6.1 is not available in the local CLI, so
  portal calibration for v2.0.0 has not been run.
- Version 2.0.1 preserves the v2.0.0 task contract and results. It adds a
  dedicated verifier image and collects the submitted program and sample
  report as artifacts so the isolated verifier can access them. Harbor ran
  the separate-verifier controls successfully: Oracle 1, NOP 0.
- Version 2.0.2 collects the complete `/app` directory rather than only the
  main script and sample report. This keeps the separate verifier compatible
  with solutions that use readable supporting files under `/app`. Re-run
  Harbor controls passed: Oracle 1, NOP 0.
- Version 2.1.0 adds an optional modulo-31 digest-residue condition to
  selection. It applies across URI subtrees and combines with the shared
  index-page costs and prerequisite links.
- Version 3.0.0 hardens selection with four additional interacting
  dimensions: a per-entry `rank` with a `rankLimit` budget (and `rank` as a
  fifth tie-break), a `selectLimit` cardinality cap, an optional modulo-13
  `sizeResidue` condition, and a per-entry `tag` validated against an
  `allowedTags` allow-list. Each dimension adds new drop reasons
  (`bad-rank`, `bad-tag`) and structural errors (`invalid-sizeResidue`,
  `invalid-rankLimit`, `invalid-selectLimit`, `invalid-allowedTags`). The
  dimensions compose with the existing byte/index/digest budgets, URI
  prefix-free trie, shared index pages, prerequisite links, and the
  modulo-31 digest residue, so a solution that mishandles any one of them
  fails many held-out inputs.
- Version 3.1.0 adds a pooled cross-capacity budget: an optional `poolLimit`
  with a `poolWeight` multiplier (default 1). The pool is a single shared
  budget over `size + effective index usage + poolWeight * digest slots`, so
  it couples the three per-capacity resources that were previously checked
  independently. A set that fits `byteLimit`, `indexLimit`, and `digestLimit`
  on its own can still exceed `poolLimit` and be infeasible, so a solution
  that validates the three knapsacks separately picks a different (wrong)
  selection whenever the pool binds. Adds structural errors
  `invalid-poolLimit` and `invalid-poolWeight`.

## Calibration

Portal calibration for v2.0.0 showed GPT-6.1 solving 6/6 (100%), far above
the at-most-3-of-10 (30%) target, and v3.0.0 also scored 6/6 on the portal,
so the task was hardened again in v3.1.0. Local controls on the v3.1.0
contract: Oracle (reference solution) 187/187, NOP (do-nothing starter)
0/187.

Blind calibration for v3.0.0 (five isolated agents given only
`instruction.md` and the starter placeholder, graded by a verifier that
excludes all answer logic):

| Agent | Checks passed |
| --- | --- |
| 1 | 74 / 173 |
| 2 | 0 / 173 |
| 3 | 153 / 173 |
| 4 | 33 / 173 |
| 5 | 66 / 173 |

Zero of the five blind agents passed every check, and each failed across many
distinct inputs (validation priority, tie-breaks, dependency closure, shared
index pages, arbitrary-precision digests).

An important caveat carried forward: these local blind agents run on a
weaker model than the portal grader, so a low local score does **not**
predict the portal GPT-6.1 pass rate — v3.0.0 scored 0/5 locally yet 6/6 on
the portal. The local gate therefore verifies *correctness* (Oracle/NOP
controls and reference-vs-oracle agreement), while the portal GPT-6.1 rate
can only be measured by running the task on the portal itself.

## Running it

```bash
# Build the environment image
docker build -t manifest-tape-repair /workspaces/Cobalt-AI/manifest-tape-repair/environment

# Run oracle (reference solution)
docker run --rm --network none --cpus 2 --memory 4096m \
  -v /workspaces/Cobalt-AI/manifest-tape-repair/tests:/creator-private/fixture:ro \
  -v /workspaces/Cobalt-AI/manifest-tape-repair/solution:/solution:ro \
  manifest-tape-repair sh -ec '
    umask 022
    chmod 700 /creator-private
    cp -r /creator-private/fixture /tests
    chmod 700 /tests
    /solution/solve.sh
    /tests/test.sh
  '

# Run NOP (starter code)
docker run --rm --network none --cpus 2 --memory 4096m \
  -v /workspaces/Cobalt-AI/manifest-tape-repair/tests:/creator-private/fixture:ro \
  manifest-tape-repair sh -ec '
    umask 022
    chmod 700 /creator-private
    cp -r /creator-private/fixture /tests
    chmod 700 /tests
    /tests/test.sh
  '
```
