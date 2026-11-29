"""Reference repair for the manifest tape tool.

Reads a JSON manifest from argv[1] and writes the repaired report to argv[2].
The behaviour follows the public instruction exactly.
"""
import bisect
from array import array
import json
import re
import sys

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

CAP = 1 << 64
CANONICAL = re.compile(r"(?:0|[1-9][0-9]*)\Z")


def is_json_integer(value):
    """True for JSON integers; JSON booleans are not integers here."""
    return isinstance(value, int) and not isinstance(value, bool)


def canonical(value):
    """Canonical unsigned decimal string for a non-negative integer."""
    return "0" if value == 0 else str(value)


def valid_decimal(value):
    """True for a canonical unsigned decimal string using ASCII digits."""
    return isinstance(value, str) and CANONICAL.fullmatch(value) is not None


def drop_reason(entry, segments):
    """Return the first drop reason for an entry, or None when it is valid."""
    if not isinstance(entry, dict):
        return "bad-entry"
    uri = entry.get("uri")
    if not isinstance(uri, str) or not 2 <= len(uri) <= 2048:
        return "bad-entry-URI"
    base = uri.rstrip("/")
    if not base:
        return "bad-entry-URI"
    media_type = entry.get("mediaType")
    if not isinstance(media_type, str) or not 1 <= len(media_type) <= 256:
        return "bad-mediaType"
    digests = entry.get("digests")
    if not isinstance(digests, dict) or not digests:
        return "bad-digests"
    for algorithm, value in digests.items():
        if not isinstance(algorithm, str) or not 2 <= len(algorithm) <= 32:
            return "bad-digests"
        if not valid_decimal(value):
            return "bad-digests"
    size = entry.get("size")
    if not is_json_integer(size) or not 1 <= size <= 1024:
        return "bad-size"
    index_bytes = entry.get("indexBytes")
    if not is_json_integer(index_bytes) or not 1 <= index_bytes <= 16:
        return "bad-indexBytes"
    prefix = base + "/"
    position = bisect.bisect_left(segments, prefix)
    if position < len(segments) and segments[position].startswith(prefix):
        return "segment-URI-prefix"
    return None


def select_candidates(candidates, byte_limit, index_limit, digest_limit):
    children = [{}]
    node_candidates = [[]]
    for index, base, size, index_bytes, digest_slots in candidates:
        node = 0
        for component in base.split("/"):
            child = children[node].get(component)
            if child is None:
                child = len(children)
                children[node][component] = child
                children.append({})
                node_candidates.append([])
            node = child
        node_candidates[node].append((size, index_bytes, digest_slots, index))

    plan_kind = bytearray([0])
    plan_left = array("I", [0])
    plan_right = array("I", [0])
    tables = [None] * len(children)
    stack = [(0, False)]
    while stack:
        node, visited = stack.pop()
        if not visited:
            stack.append((node, True))
            stack.extend((child, False) for child in children[node].values())
            continue

        table = {(0, 0, 0): (0, 0)}
        for component in sorted(children[node]):
            child_table = tables[children[node][component]]
            combined = {}
            table_states = sorted(table)
            child_states = sorted(child_table)
            for used_size, used_index_bytes, used_digest_slots in table_states:
                count, plan = table[
                    (used_size, used_index_bytes, used_digest_slots)
                ]
                for child_size, child_index_bytes, child_digest_slots in child_states:
                    total_size = used_size + child_size
                    total_index_bytes = used_index_bytes + child_index_bytes
                    total_digest_slots = used_digest_slots + child_digest_slots
                    if (
                        total_size > byte_limit
                        or total_index_bytes > index_limit
                        or total_digest_slots > digest_limit
                    ):
                        continue
                    child_count, child_plan = child_table[
                        (child_size, child_index_bytes, child_digest_slots)
                    ]
                    combined_count = count + child_count
                    key = (
                        total_size,
                        total_index_bytes,
                        total_digest_slots,
                    )
                    previous = combined.get(key)
                    if previous is None or combined_count > previous[0]:
                        plan_kind.append(2)
                        plan_left.append(plan)
                        plan_right.append(child_plan)
                        combined[key] = (combined_count, len(plan_kind) - 1)
            table = combined

        options = {}
        for size, index_bytes, digest_slots, index in node_candidates[node]:
            key = (size, index_bytes, digest_slots)
            if (
                size <= byte_limit
                and index_bytes <= index_limit
                and digest_slots <= digest_limit
            ):
                previous = options.get(key)
                if previous is None or index < previous:
                    options[key] = index
        for (size, index_bytes, digest_slots), index in options.items():
            previous = table.get((size, index_bytes, digest_slots))
            if previous is None or previous[0] <= 1:
                plan_kind.append(1)
                plan_left.append(index)
                plan_right.append(0)
                table[(size, index_bytes, digest_slots)] = (
                    1,
                    len(plan_kind) - 1,
                )
        tables[node] = table

    used = min(
        tables[0],
        key=lambda resource: (
            -tables[0][resource][0],
            resource[0],
            resource[1],
            resource[2],
        ),
    )
    selected = set()
    plan_stack = [tables[0][used][1]]
    while plan_stack:
        plan_id = plan_stack.pop()
        if plan_id == 0:
            continue
        if plan_kind[plan_id] == 1:
            selected.add(plan_left[plan_id])
        else:
            plan_stack.extend((plan_left[plan_id], plan_right[plan_id]))
    return selected, used[0], used[1], used[2]


def empty_report(errors, checksum):
    """Build the report used when the root is not an object."""
    return {
        "status": 3,
        "log": ["schema=invalid"],
        "errors": errors,
        "entries": {
            "total": "0",
            "bytes": "0",
            "indexBytes": "0",
            "digestSlots": "0",
            "byError": {},
        },
        "digests": {"total": "0", "byAlgorithm": {}},
        "checksum": canonical(checksum),
    }


def build_report(document):
    """Repair a parsed document and return its report."""
    if not isinstance(document, dict):
        return empty_report(["invalid-root"], len("invalid-root") * 1009)

    errors = set()
    log = []

    schema = document.get("schema")
    if is_json_integer(schema) and 3 <= schema <= 7:
        status = 0
        log.append("schema=" + str(schema))
    else:
        status = 3
        log.append("schema=invalid")
        if is_json_integer(schema):
            errors.add("bad-schema")
        else:
            errors.add("invalid-schema")

    raw_entries = document.get("entries")
    if isinstance(raw_entries, list):
        entries = raw_entries
    else:
        entries = []
        errors.add("invalid-entries")

    raw_segments = document.get("segments")
    segments = []
    if isinstance(raw_segments, list):
        discarded = False
        for segment in raw_segments:
            if isinstance(segment, str):
                segments.append(segment)
            else:
                discarded = True
        if discarded:
            errors.add("bad-segment")
    else:
        errors.add("invalid-segments")

    segments.sort()

    raw_byte_limit = document.get("byteLimit")
    if is_json_integer(raw_byte_limit) and 0 <= raw_byte_limit <= 1024:
        byte_limit = raw_byte_limit
    else:
        byte_limit = 0
        errors.add("invalid-byteLimit")

    raw_index_limit = document.get("indexLimit")
    if is_json_integer(raw_index_limit) and 0 <= raw_index_limit <= 16:
        index_limit = raw_index_limit
    else:
        index_limit = 0
        errors.add("invalid-indexLimit")

    raw_digest_limit = document.get("digestLimit")
    if is_json_integer(raw_digest_limit) and 0 <= raw_digest_limit <= 4:
        digest_limit = raw_digest_limit
    else:
        digest_limit = 0
        errors.add("invalid-digestLimit")

    candidates = []
    dropped = {}
    for index, entry in enumerate(entries):
        reason = drop_reason(entry, segments)
        if reason is None:
            candidates.append((
                index,
                entry["uri"].rstrip("/"),
                entry["size"],
                entry["indexBytes"],
                len(entry["digests"]),
            ))
        else:
            dropped[index] = reason

    (
        selected,
        selected_bytes,
        selected_index_bytes,
        selected_digest_slots,
    ) = select_candidates(
        candidates, byte_limit, index_limit, digest_limit
    )
    for index, _, _, _, _ in candidates:
        if index not in selected:
            dropped[index] = "entry-not-selected"

    for index, reason in sorted(dropped.items()):
        errors.add(reason)
        if index < 40000:
            log.append("entry-" + str(index))

    kept = [entry for index, entry in enumerate(entries) if index in selected]
    by_error = {}
    for reason in dropped.values():
        by_error[reason] = by_error.get(reason, 0) + 1

    if not kept:
        errors.add("no-entries")

    digest_total = 0
    by_algorithm = {}
    for entry in kept:
        for algorithm, value in entry["digests"].items():
            number = int(value)
            digest_total += number
            by_algorithm[algorithm] = by_algorithm.get(algorithm, 0) + number

    ordered_errors = sorted(errors)
    report = {
        "status": status,
        "log": log,
        "errors": ordered_errors,
        "entries": {
            "total": canonical(len(kept)),
            "bytes": canonical(selected_bytes),
            "indexBytes": canonical(selected_index_bytes),
            "digestSlots": canonical(selected_digest_slots),
            "byError": {key: canonical(value) for key, value in by_error.items()},
        },
        "digests": {
            "total": canonical(digest_total),
            "byAlgorithm": {
                key: canonical(value) for key, value in by_algorithm.items()
            },
        },
        "checksum": canonical(
            sum(len(error) for error in ordered_errors) * 1009
            + digest_total % CAP
        ),
    }
    return report


def main():
    with open(sys.argv[1], encoding="utf-8") as stream:
        document = json.load(stream)
    report = build_report(document)
    with open(sys.argv[2], "w", encoding="utf-8") as stream:
        json.dump(report, stream, sort_keys=True, separators=(",", ":"))
        stream.write("\n")
    raise SystemExit(0)


if __name__ == "__main__":
    main()
