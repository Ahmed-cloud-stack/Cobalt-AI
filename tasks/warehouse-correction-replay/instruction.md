# Reconcile backdated warehouse corrections

A warehouse retained the correction ledger used to produce daily inventory exports. Repair the replay utility so finance can reconcile any published snapshot, including snapshots produced before a backdated correction arrived.

Run `python3 -I -S /app/replay.py INPUT OUTPUT`. Use Python 3.12 and the standard library. Keep the implementation in `/app/replay.py`. Generate `/app/output/sample.json` by running the CLI on `/app/sample.json`. The verifier passes its own input and output paths to the CLI. The input files are valid. Each invocation has 20 seconds and a 128 MiB address-space limit.

## Ledger and requests

The input is a JSON object with arrays `corrections` and `requests`.

- A correction is `[commit, sku, start, end, amount]`. It applies on integer days `start <= day < end` for that SKU only. `amount` is an integer, which can be zero or negative, or null, which makes the SKU absent. A correction with equal start and end has no effect.
- A request is `[cutoff, first_sku, stop_sku, first_day, stop_day]`. Include corrections whose commit is at most cutoff. For each SKU and day, the correction with the largest commit wins. If commits tie, the correction later in the input array wins. If no correction covers that day, the SKU is absent. Neither correction nor request arrays are sorted.
- Select SKUs in `[first_sku, stop_sku)` and days in `[first_day, stop_day)`. A SKU with no corrections is always absent. SKU and day intervals can be empty. Start is at most end for every interval.

All integers in the input are in `[-10^12, 10^12]`. There can be up to 120,000 corrections and 120,000 requests. Return exact integers, including when a total exceeds 64 bits. The input is small enough to load into memory. Work may depend on recorded coordinates and row counts. Intervals can cover trillions of days or SKUs.

## Output

Write one JSON array in request order. For each request return an array with these three integers in order.

1. **Amount-days.** Sum the state amount for each selected SKU and day. An absent state contributes zero.
2. **Present-days.** Count selected SKU-day pairs with an integer amount, including zero.
3. **Changes.** For each selected SKU, count days satisfying `first_day < day < stop_day` for which the state differs from the previous day. Compare amounts by value; successive corrections that give the same amount do not create a change. Absent and zero are different states. A change can have a gap on either side. Changes exactly at either request boundary are excluded.

For example, one SKU with amount 4 on days 1 through 3 inclusive and amount 0 on days 5 and 6 is absent on day 4. For that SKU on `[1, 7)` the answer is `[12, 5, 2]`.

The repair may change at most **343 lines**. Count added and removed lines in `difflib.unified_diff(old.splitlines(), new.splitlines(), n=0)`, excluding the two file headers. Replacing a line counts as one removal and one addition.

## Export branches

Some extracts include a `versions` array. Each entry is `[version, parent]`. Version IDs are distinct integers in the same range as the other inputs. There is one root with a null parent. Every other parent is an existing version. The entries form a rooted tree and may arrive in any order.

When this array is present, the first field of a correction identifies the version that applies it. The first field of a request identifies the exact snapshot to reconcile. All referenced versions exist. Finish every correction at a version in its input order before answering requests at that version. A version starts from its parent's finished snapshot. The root starts empty. A child inherits all changes along its own root path. Other branches have no effect on that snapshot. Version IDs carry no ordering information. The original numeric cutoff rules still apply to documents without `versions`.

A branched input may contain up to 40,000 versions, 40,000 corrections and 40,000 requests. Before each nonempty correction in its own branch history, count the visible state changes at days in the correction's closed range `[start, end]`, including transitions to and from absence. The sum of these counts over every correction in a branched input is at most 240,000. The time and memory limits are the same as for a linear ledger.

A branched correction can also be `[version, sku, start, end, delta, "add"]`. On each day in its effective interval, add the signed integer delta to an existing amount. An absent state stays absent. A resulting zero is present. Apply adjustments at their exact position in the version's input order and before any later versions inherit the snapshot. An accumulated amount may exceed the bounds on individual input integers. The same discontinuity budget includes these adjustments.

## Copy corrections

A branched correction can also be `[version, target_sku, start, end, source_sku, source_start, "copy"]`. For each integer offset `0 <= k < end - start`, replace the target state at `start + k` with the source state at `source_start + k`. Absence copies as absence. The entire source is read from the snapshot immediately before this correction, including earlier rows at its version. Overlapping copies within one SKU read that same pre-correction state. A source SKU need not have appeared in the ledger. A copy does not change the source except where the target itself overlaps it.

The source interval end is within the same day bounds as the other day inputs. In an input with any copy correction, the version, correction and request maxima are 20,000 each. For its 90,000-discontinuity workload bound, count target changes as in the branch rule, plus source changes in the closed source interval immediately before each copy. The sum for the entire ledger, including ordinary assignments and adjustments, must be at most 90,000.

## Archived source versions

A branched correction may instead be `[version, target_sku, start, end, source_sku, source_start, source_version, "copy-at"]`. It applies the same pointwise replacement as `copy`, but reads the exact finished snapshot of the named source version. The source can be an ancestor or on another branch. This read gives the target no other state from the source branch. Earlier writes at the target version do not change the archived source. A regular `copy` still reads the target version's current working state.

A version depends on its parent and on any source version named in one of its archived copies. These dependencies are acyclic. All named versions exist. The order of the input arrays does not specify a dependency order, except for the existing row order within a version. An input with an archived copy has at most 12,000 versions, 12,000 corrections and 12,000 requests. Its shared discontinuity budget is 60,000, counting source boundaries in the archived snapshot for an archived copy and in the current snapshot for a regular copy.

## Drift from the original export

In a branched input, a request can append `"drift"` as a sixth field. Return the usual three numbers followed by the count of selected SKU-day pairs whose state differs by value from the finished root snapshot. Treat an absent state as different from a present zero. The root itself has zero drift. Empty ranges return four zeros for these requests. Ordinary requests still return three fields, even when they occur in the same file.

An input with any drift request has the same 12,000-row limits and 60,000-discontinuity budget as an archived-copy input. For every correction outside the root, also add the number of changes in its closed target range for that SKU in the finished root snapshot to the shared budget.
