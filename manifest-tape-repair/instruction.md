# Repair the manifest tape tool

Repair the deployed `/app/tape_repair.py` tool for a manifest tape format. The
current version only writes a placeholder. Implement the full repair logic to
validate manifests, filter invalid entries, and produce a structured report.

Run it with `python3 -I -S /app/tape_repair.py INPUT OUTPUT`. Use Python 3.12
and its standard library. The program may read `INPUT` and write `OUTPUT`. It
runs offline with a 4096 MiB address-space limit and a 60-second wall-clock
limit per input document.
Inputs may contain up to 50,000 entries and 50,000 string segments. The
`byteLimit` is at most 1024 and each entry size is at most 1024. The
`indexLimit` is at most 16 and each entry's `indexBytes` is at most 16. The
`digestLimit` is at most 4; each selected entry consumes one slot per digest
algorithm in its `digests` object. The
program must finish within the stated time limit at those sizes; avoid
comparing every entry with every segment. The maximum-count performance cases
use URI and segment strings no longer than 64 characters. The 50,000-entry
performance cases exercise only the three core capacities (`byteLimit`,
`indexLimit`, `digestLimit`) together with the URI prefix-free trie and shared
`indexGroup` pages; they do not combine that maximum entry count with the
optional `digestResidue`, `sizeResidue`, `rankLimit`, or `selectLimit`
constraints. Those optional constraints are still fully in scope for
correctness on inputs of any size, but the stated time limit is guaranteed
only for the maximum-count cases described above; a solution is free to use a
different algorithm when the optional constraints are present.

During held-out verification, the program runs as unprivileged UID 65534.
Ensure the program and any files it reads are readable by that account and
their parent directories are traversable. The input file is read-only; the
output file's parent directory is writable. The separate verifier receives
the complete `/app` directory, so keep any supporting files there.

## Input

`INPUT` is one JSON value. It is normally an object with the keys `schema`,
`entries`, `segments`, `byteLimit`, `indexLimit`, and `digestLimit`; other keys
are ignored.

- `schema`: a JSON integer in `[3, 7]`. JSON booleans and floats are not
  integers.
- `entries`: an array of entry objects. Each entry object may have:
  - `uri`: a string of 2 to 2048 characters. Remove every trailing `/`; the
    remaining base must be non-empty.
  - `mediaType`: a string of 1 to 256 characters.
  - `digests`: a non-empty object. Each key is an algorithm name: a string of
    2 to 32 characters. Each value is a canonical unsigned decimal string:
    `0`, or a non-zero ASCII digit sequence with no leading zero and no sign.
- `segments`: an array. String elements participate in prefix checks.
  Non-string elements are discarded and reported.
- `byteLimit`: a JSON integer from 0 to 1024. Booleans and floats are not
  integers.
- `indexLimit`: a JSON integer from 0 to 16. Booleans and floats are not
  integers.
- `digestLimit`: a JSON integer from 0 to 4. Booleans and floats are not
  integers.
- `digestResidue`: optional JSON integer from 0 to 30. Booleans and floats
  are not integers.
- `sizeResidue`: optional JSON integer from 0 to 12. Booleans and floats are
  not integers.
- `rankLimit`: optional JSON integer from 0 to 32. Booleans and floats are not
  integers.
- `selectLimit`: optional JSON integer from 0 to 12. Booleans and floats are
  not integers.
- `poolLimit`: optional JSON integer from 0 to 4096. Booleans and floats are
  not integers.
- `poolWeight`: optional JSON integer from 1 to 16. Booleans and floats are
  not integers. Defaults to 1 when absent.
- `allowedTags`: optional JSON array of distinct tag strings. Each element must
  be a string of 1 to 16 characters drawn from `[a-z0-9-]`, and the elements
  must be unique. A non-array value, a non-string element, an element outside
  `[1, 16]` characters or containing a character outside `[a-z0-9-]`, or a
  duplicate element makes the field invalid.
- Each entry also has `size`, a JSON integer from 1 to 1024, and `indexBytes`,
  a JSON integer from 1 to 16. Booleans and floats are not integers.
- An entry may have `requires`, an array of distinct original entry indices.
  Every element must be a JSON integer in `[0, len(entries))`; booleans and
  floats are not integers. Non-empty `requires` arrays are permitted only
  when the input `entries` array has at most 24 elements.
- An entry may have `indexGroup`, a JSON integer from 0 to 7. Booleans and
  floats are not integers. Entries without this field belong to no group.
- An entry may have `rank`, a JSON integer in `[1, 8]`. Booleans and floats are
  not integers. An entry without `rank` has rank 0.
- An entry may have `tag`, a string of 1 to 16 characters drawn from
  `[a-z0-9-]`. An entry without `tag` has no tag.

## Repair rules

1. If the root is not a JSON object, the report has `status` 3, `log`
   `["schema=invalid"]`, `errors` `["invalid-root"]`, zero entry and digest
   totals, zero `entries.bytes`, `entries.indexBytes`, and
   `entries.digestSlots`, an empty `byError` map, and the checksum
   computed by the formula below. No other error identifiers are added in
   this case.
2. Otherwise repair the object as follows.
   - `schema`: keep an integer in `[3, 7]` and set `status` 0. Otherwise set
     `status` 3. Add `bad-schema` if the value is an integer outside the range;
     add `invalid-schema` if it is missing or is not an integer.
   - `entries`: if it is not an array, replace it with an empty array and add
     `invalid-entries`.
   - `segments`: if it is not an array, replace it with an empty array and add
     `invalid-segments`. If it is an array, discard every non-string element
     and add `bad-segment` if at least one was discarded.
   - Validate the original entries in order. Drop an entry with exactly one
     reason, the first matching reason in this order:
     1. `bad-entry`: the entry is not an object.
     2. `bad-entry-URI`: `uri` is missing, is not a string, has a length
        outside `[2, 2048]`, or has an empty base after removing trailing `/`.
     3. `bad-mediaType`: `mediaType` is missing, is not a string, or has a
        length outside `[1, 256]`.
     4. `bad-tag`: `tag` is present but is not a string of 1 to 16 characters
        drawn from `[a-z0-9-]`, or `allowedTags` is present and valid and the
        tag is not one of its elements. When `allowedTags` is present but
        invalid, every entry that has a `tag` is dropped with this reason.
     5. `bad-digests`: `digests` is missing, is not an object, is empty, or
        contains a key or value that is not valid as defined above.
     6. `bad-size`: `size` is missing or is not an integer in `[1, 1024]`.
     7. `bad-indexBytes`: `indexBytes` is missing or is not an integer in
        `[1, 16]`.
     8. `bad-rank`: `rank` is present but is not a JSON integer in `[1, 8]`.
     9. `bad-requires`: `requires` is present but is not a list of distinct,
        in-range JSON integer indices, or it is non-empty when the input has
        more than 24 entries. A missing `requires` field means an empty list.
     10. `bad-indexGroup`: `indexGroup` is present but is not a JSON integer in
        `[0, 7]`.
     11. `segment-URI-prefix`: the URI base followed by `/` is a prefix of at
        least one retained string segment.
     Keep entries that pass these checks unchanged as candidates.
     - From the candidates, choose a maximum-size set whose total `size` does
       not exceed `byteLimit`, whose effective index usage does not exceed
       `indexLimit`, whose total number of digest algorithms does not exceed
       `digestLimit`, whose count does not exceed `selectLimit` when
       `selectLimit` is present and valid, whose total `rank` does not exceed
       `rankLimit` when `rankLimit` is present and valid, and in which no two
       URI bases are equal or have one base followed by `/` as a prefix of the
       other. Each base may contribute at most one entry. An entry consumes
       `len(entry["digests"])` digest slots. The rank of an entry without
       `rank` is 0.
       When `poolLimit` is present and valid, the selection must also satisfy
       the pooled budget: the sum of `pool_usage = size + effective index
       usage + poolWeight * digest slots` over the selected entries, taken as
       a single combined total, must not exceed `poolLimit`. The pool is one
       shared budget that couples the three per-capacity resources (total
       `size`, effective index usage, and `poolWeight` times total digest
       slots); it is not three separate limits, so a set that fits each of
       `byteLimit`, `indexLimit`, and `digestLimit` on its own may still
       exceed `poolLimit` and be infeasible. `poolWeight` defaults to 1 when
       absent.
       Effective index usage is the sum of selected entries' `indexBytes` plus
       one page byte for each distinct `indexGroup` among selected entries.
       If `digestResidue` is present and valid, the sum of all digest values
       in the selected entries, modulo 31, must equal `digestResidue`. If the
       field is present but invalid, no candidates may be selected.
       If `sizeResidue` is present and valid, the sum of the selected entries'
       `size`, modulo 13, must equal `sizeResidue`. If `sizeResidue` is present
       but invalid, no candidates may be selected.
       If `byteLimit`, `indexLimit`, `digestLimit`, `rankLimit`, or
       `selectLimit` is present but invalid, the effective value used for
       selection is zero (and the corresponding `invalid-` error is added).
       If `allowedTags` is present but invalid, no candidate that has a `tag`
       survives validation, as described by `bad-tag` above.
       The selection must also be dependency-closed: if a selected entry
       requires an original index, that entry must also be selected. If the
       referenced entry did not survive validation, the requiring candidate
       cannot be selected. Cycles are allowed and can only be selected as a
       complete dependency closure.
     - Compare selections by entry count first, then by smaller total `size`,
       then by smaller effective index usage, then by fewer total digest
       slots.
       For remaining ties, split bases on `/` into trie components; empty
       components are significant. At each trie node, consider child
       subtrees in lexicographic component order. Build each exact-resource
       table by combining existing states in ascending tuple order in the
       outer loop and child states in ascending tuple order in the inner
       loop, retaining the first state on an exact tie. A state is the tuple
       `(used-size, used-indexBytes, used-digestSlots, group-mask,
       digest-residue, rank, size-residue)`, compared in ascending component
       order (so `rank` and `size-residue` participate in the sort after
       `digest-residue`). The `rank` and `size-residue` components are held at
       zero when `rankLimit`/`sizeResidue` are absent. When `digestResidue` is
       present, states carry the sum of selected
       digest values modulo 31. When `sizeResidue` is present, states also
       carry the sum of selected `size` modulo 13. When `rankLimit` is present,
       states carry the sum of selected `rank`. When a candidate has an
       `indexGroup`, states
       also carry the group bitmask; union masks when combining states and
       charge one page byte per set bit.
       Selection metrics are compared in this order: entry count (larger is
       better), then smaller total `size`, then smaller effective index usage,
       then fewer total digest slots, then smaller total `rank` (only when
       `rankLimit` is present).
       For an exact tie on the selection metrics, prefer the smaller group
       bitmask before applying
       trie order. Then compare selecting one candidate at the current node
       with the child-subtree choices; if count, all resource totals, group
       mask, and residue are equal, prefer the current node. At an exact-base
       duplicate, consider every candidate; an exact tie on all resource
       totals, group mask, and residue prefers the smallest original index.
       These rules define the unique selection. Drop every other candidate with
       reason `entry-not-selected`.
       If any candidate has a non-empty `requires` list, after the selection
       metrics tie, prefer the selection whose sorted original
       index list is lexicographically smallest; group mask does not break
       ties in this case. Otherwise use the trie tie rules above.
       The capacities are bounded at 1024, 16, and 4. Dependency-bearing
       inputs are capped at 24 entries; dependency-free inputs may have up to
       50,000 entries and require the bounded trie dynamic program.
     - If `byteLimit` is missing or invalid, add `invalid-byteLimit` and use
       zero for selection.
     - If `indexLimit` is missing or invalid, add `invalid-indexLimit` and use
       zero for selection.
     - If `digestLimit` is missing or invalid, add `invalid-digestLimit` and
       use zero for selection.
     - If `digestResidue` is present but invalid, add `invalid-digestResidue`.
     - If `sizeResidue` is present but invalid, add `invalid-sizeResidue`.
     - If `rankLimit` is present but invalid, add `invalid-rankLimit` and use
       zero for selection.
     - If `selectLimit` is present but invalid, add `invalid-selectLimit` and
       use zero for selection.
     - If `poolLimit` is present but invalid, add `invalid-poolLimit` and use
       zero for selection.
     - If `poolWeight` is present but invalid, add `invalid-poolWeight` and
       use zero for the weight (so only `size + effective index usage` counts
       against the pool).
     - If `allowedTags` is present but invalid, add `invalid-allowedTags`.
     Add `no-entries` whenever the repaired entry array is empty.
3. `errors` is the sorted, duplicate-free array of every error identifier
   collected above, including the per-entry drop reasons.
4. `log` starts with `schema=N` for a valid schema or `schema=invalid`
   otherwise. Then, for each dropped entry whose original zero-based index is
   below 40000, append `entry-N` in original order. No other log lines are
   written.

## Output

Write one JSON object with exactly these keys:

- `status`: the JSON integer `0` or `3`.
- `log`: an array of strings as described above.
- `errors`: the sorted array of unique error identifier strings.
- `entries`: an object with:
  - `total`: the number of kept entries, as a canonical unsigned decimal
    string.
  - `bytes`: the sum of `size` for kept entries, as a canonical unsigned
    decimal string.
  - `indexBytes`: the sum of per-entry `indexBytes` plus one page byte for
    each distinct selected `indexGroup`, as a canonical unsigned decimal
    string.
  - `digestSlots`: the total number of digest algorithms across kept entries,
    as a canonical unsigned decimal string.
  - `byError`: an object mapping each drop reason that occurred to the number
    of dropped entries with that reason, as canonical unsigned decimal
    strings. Omit reasons with a zero count. Structural errors are not
    included here.
- `digests`: an object with:
  - `total`: the sum of every digest value in the kept entries, as a canonical
    unsigned decimal string.
  - `byAlgorithm`: an object mapping each algorithm present in the kept
    entries to the sum of its values, as canonical unsigned decimal strings.
    Include an algorithm even when its sum is `"0"`.
- `checksum`: a canonical unsigned decimal string equal to
  `sum(len(e) for e in errors) * 1009 + (digest_total % 2**64)`.

Every integer-valued output other than `status` is a JSON string in canonical
unsigned decimal form: `0`, or a non-zero ASCII digit sequence with no leading
zero and no sign. `status` is a JSON number. Digest values may be arbitrarily
large; `len` counts Unicode characters. Write exactly the keys listed above,
with no extra keys.

## Deliverables

- Leave the repaired program at `/app/tape_repair.py`.
- Run it on `/app/sample.json` and write the report to
  `/app/output/sample.json`. The verifier checks that artifact as well as
  fresh held-out inputs.
