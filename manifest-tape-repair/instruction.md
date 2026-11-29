# Repair the manifest tape tool

Repair the deployed `/app/tape_repair.py` tool for a manifest tape format. The
current version only writes a placeholder. Implement the full repair logic to
validate manifests, filter invalid entries, and produce a structured report.

Run it with `python3 -I -S /app/tape_repair.py INPUT OUTPUT`. Use Python 3.12
and its standard library. The program may read `INPUT` and write `OUTPUT`. It
runs offline with a 4096 MiB address-space limit and a 60-second wall-clock
limit per input document.

## Input

`INPUT` is one JSON value. It is normally an object with the keys `schema`,
`entries`, and `segments`; other keys are ignored.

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

## Repair rules

1. If the root is not a JSON object, the report has `status` 3, `log`
   `["schema=invalid"]`, `errors` `["invalid-root"]`, zero entry and digest
   totals, an empty `byError` map, and the checksum computed by the formula
   below. No other error identifiers are added in this case.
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
     4. `bad-digests`: `digests` is missing, is not an object, is empty, or
        contains a key or value that is not valid as defined above.
     5. `segment-URI-prefix`: the URI base followed by `/` is a prefix of at
        least one retained string segment.
   - Keep valid entries unchanged. Add `no-entries` whenever the repaired
     entry array is empty.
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
