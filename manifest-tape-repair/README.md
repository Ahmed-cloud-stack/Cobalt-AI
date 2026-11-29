# cobalt/manifest-tape-repair

## Summary

Repair a manifest tape validation and reporting tool. The deployed `/app/tape_repair.py` only writes a placeholder. Implement full manifest validation, entry filtering, and structured report generation per the specification.

## What the agent sees

- `/app/tape_repair.py` - a stub that loads JSON from `sys.argv[1]` and writes "report\n" to `sys.argv[2]`
- `/app/sample.json` - a valid example manifest with schema=5, two entries, and two segments
- Python 3.12 standard library, offline, 4096 MiB memory, 60-second per-input
  limit (the verifier has a 900-second overall timeout)
- CLI: `python3 -I -S /app/tape_repair.py INPUT OUTPUT`

## What the agent must get right

- Parse and validate the manifest structure (schema, entries, segments)
- Validate schema version is integer 3-7; otherwise mark invalid and status=3
- Validate each entry has uri, mediaType, digests with correct types and constraints
- Drop an entry when its URI base (with trailing "/" characters removed)
  followed by "/" is a prefix of any retained segment
- Verify digest algorithm names (2-32 chars) and values (non-negative integer strings)
- Drop invalid entries, logging original indices (up to 39999)
- Compute final manifest errors (invalid-root, bad-schema, no-entries, bad-mediaType, bad-digests, bad-entry-URI, segment-URI-prefix, entry-N)
- Produce report with status, log, errors, entries (total, byError), digests (total, byAlgorithm), checksum
- All integer outputs as canonical decimal strings (zero as "0")

## What makes it hard

- Precise validation rules with many edge cases (empty strings, missing fields, type mismatches, prefix conflicts)
- Error identifiers must be sorted and unique in the final `errors` array
- The `byError` map counts errors per entry in the *repaired* manifest, not the original
- Digest values are strings but must be summed as integers
- Checksum formula combines error name lengths and total digest sum modulo 2^64
- Logging only first 40000 dropped entries requires careful index tracking
- Segment URI prefix check uses the base URI (after rstrip("/")) + "/"

## How the answers are produced

The reference solution in `solution/reference.py` implements the validation
and report construction in `build_report()`. Its CLI reads input, calls that
function, and writes the JSON report.

The verifier in `tests/verify.py` generates held-out test cases, runs the candidate CLI under resource limits, and compares outputs against expected fingerprints.

## Checks run

1. **Patch budget** - at most 150 changed lines in `tape_repair.py` (unified_diff, n=0, excluding headers)
2. **Sample artifact** - output on `/app/sample.json` matches expected fingerprint
3. **Held-out cases** - multiple test manifests covering:
   - Valid manifests with various schemas and entries
   - Invalid schema (out of range, non-integer, missing)
   - Invalid entries (missing fields, bad types, bad lengths, URI conflicts)
   - Digest validation (bad algorithms, non-digit values, empty)
   - Segment URI prefix conflicts
   - Empty entries list
   - Large manifests near limits (16000 entries, large digests)
   - Error identifier sorting and uniqueness
   - Checksum computation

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
