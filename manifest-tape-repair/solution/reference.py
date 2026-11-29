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
TAG = re.compile(r"[a-z0-9-]{1,16}\Z")


def is_json_integer(value):
    """True for JSON integers; JSON booleans are not integers here."""
    return isinstance(value, int) and not isinstance(value, bool)


def canonical(value):
    """Canonical unsigned decimal string for a non-negative integer."""
    return "0" if value == 0 else str(value)


def valid_decimal(value):
    """True for a canonical unsigned decimal string using ASCII digits."""
    return isinstance(value, str) and CANONICAL.fullmatch(value) is not None


def drop_reason(entry, segments, entry_count, allowed_tags):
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
    if "tag" in entry:
        tag = entry["tag"]
        if not isinstance(tag, str) or TAG.fullmatch(tag) is None:
            return "bad-tag"
        if allowed_tags is not None and tag not in allowed_tags:
            return "bad-tag"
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
    if "rank" in entry:
        rank = entry["rank"]
        if not is_json_integer(rank) or not 1 <= rank <= 8:
            return "bad-rank"
    raw_requires = entry.get("requires", [])
    if not isinstance(raw_requires, list):
        return "bad-requires"
    if raw_requires and entry_count > 24:
        return "bad-requires"
    if any(
        not is_json_integer(required)
        or not 0 <= required < entry_count
        for required in raw_requires
    ) or len(set(raw_requires)) != len(raw_requires):
        return "bad-requires"
    if "indexGroup" in entry:
        index_group = entry["indexGroup"]
        if not is_json_integer(index_group) or not 0 <= index_group <= 7:
            return "bad-indexGroup"
    prefix = base + "/"
    position = bisect.bisect_left(segments, prefix)
    if position < len(segments) and segments[position].startswith(prefix):
        return "segment-URI-prefix"
    return None


def pooled_usage(size, index_bytes, digest_slots, pool_weight):
    """Effective pooled usage charged against poolLimit."""
    return size + index_bytes + pool_weight * digest_slots


def select_with_dependencies(
    candidates, byte_limit, index_limit, digest_limit, digest_residue,
    size_residue, rank_limit, select_limit, pool_limit, pool_weight,
):
    count = len(candidates)
    if not count:
        return set(), 0, 0, 0

    positions = {candidate[0]: position for position, candidate in enumerate(candidates)}
    requirements = [0] * count
    conflict_masks = [0] * count
    missing_bit = 1 << count
    for position, candidate in enumerate(candidates):
        for required in candidate[5]:
            required_position = positions.get(required)
            requirements[position] |= (
                1 << required_position
                if required_position is not None
                else missing_bit
            )
        base = candidate[1]
        for other_position in range(position):
            other_base = candidates[other_position][1]
            if (
                base == other_base
                or base.startswith(other_base + "/")
                or other_base.startswith(base + "/")
            ):
                conflict_masks[position] |= 1 << other_position
                conflict_masks[other_position] |= 1 << position

    state_count = 1 << count
    size_sums = array("I", [0]) * state_count
    index_sums = array("I", [0]) * state_count
    digest_sums = array("I", [0]) * state_count
    rank_sums = array("I", [0]) * state_count
    group_masks = bytearray(state_count)
    residue_sums = bytearray(state_count) if digest_residue is not None else None
    size_residue_sums = (
        bytearray(state_count) if size_residue is not None else None
    )
    missing = array("I", [0]) * state_count
    lexicographic_rank = array("I", [0]) * state_count
    prefix_free = bytearray(state_count)
    prefix_free[0] = 1

    for mask in range(1, state_count):
        bit = mask & -mask
        position = bit.bit_length() - 1
        previous = mask ^ bit
        candidate = candidates[position]
        size_sums[mask] = size_sums[previous] + candidate[2]
        index_sums[mask] = index_sums[previous] + candidate[3]
        digest_sums[mask] = digest_sums[previous] + candidate[4]
        rank_sums[mask] = rank_sums[previous] + candidate[8]
        group_masks[mask] = group_masks[previous] | (
            1 << candidate[6] if candidate[6] is not None else 0
        )
        if residue_sums is not None:
            residue_sums[mask] = (
                residue_sums[previous] + candidate[7]
            ) % 31
        if size_residue_sums is not None:
            size_residue_sums[mask] = (
                size_residue_sums[previous] + candidate[2]
            ) % 13
        missing[mask] = (missing[previous] | requirements[position]) & ~mask
        lexicographic_rank[mask] = (
            lexicographic_rank[previous] | (1 << (count - position - 1))
        )
        prefix_free[mask] = (
            prefix_free[previous]
            and not (conflict_masks[position] & previous)
        )

    best_mask = 0
    best_score = (0, 0, 0, 0, 0)
    for mask in range(1, state_count):
        size = size_sums[mask]
        index_bytes = index_sums[mask] + group_masks[mask].bit_count()
        digest_slots = digest_sums[mask]
        selected_count = mask.bit_count()
        if (
            not prefix_free[mask]
            or missing[mask]
            or (
                residue_sums is not None
                and residue_sums[mask] != digest_residue
            )
            or (
                size_residue_sums is not None
                and size_residue_sums[mask] != size_residue
            )
            or size > byte_limit
            or index_bytes > index_limit
            or digest_slots > digest_limit
            or (
                rank_limit is not None
                and rank_sums[mask] > rank_limit
            )
            or (
                select_limit is not None
                and selected_count > select_limit
            )
            or (
                pool_limit is not None
                and pooled_usage(size, index_bytes, digest_slots, pool_weight)
                > pool_limit
            )
        ):
            continue
        score = (
            selected_count,
            -size,
            -index_bytes,
            -digest_slots,
            -rank_sums[mask],
        )
        if (
            score > best_score
            or (
                score == best_score
                and lexicographic_rank[mask]
                > lexicographic_rank[best_mask]
            )
        ):
            best_mask = mask
            best_score = score

    selected = {
        candidate[0]
        for position, candidate in enumerate(candidates)
        if best_mask & (1 << position)
    }
    return (
        selected,
        size_sums[best_mask],
        index_sums[best_mask] + group_masks[best_mask].bit_count(),
        digest_sums[best_mask],
    )


def select_grouped_candidates(
    candidates, byte_limit, index_limit, digest_limit, digest_residue,
    size_residue, rank_limit, select_limit, pool_limit, pool_weight,
):
    track_rank = rank_limit is not None
    track_size_residue = size_residue is not None
    children = [{}]
    node_candidates = [[]]
    for (
        index, base, size, index_bytes, digest_slots, _, group, residue, rank
    ) in candidates:
        node = 0
        for component in base.split("/"):
            child = children[node].get(component)
            if child is None:
                child = len(children)
                children[node][component] = child
                children.append({})
                node_candidates.append([])
            node = child
        group_mask = 1 << group if group is not None else 0
        node_candidates[node].append(
            (
                size, index_bytes, digest_slots, index, group_mask, residue,
                rank if track_rank else 0,
                size % 13 if track_size_residue else 0,
            )
        )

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

        table = {(0, 0, 0, 0, 0, 0, 0): (0, 0)}
        for component in sorted(children[node]):
            child_table = tables[children[node][component]]
            combined = {}
            for state in sorted(table):
                (
                    used_size,
                    used_index_bytes,
                    used_digest_slots,
                    used_groups,
                    used_residue,
                    used_rank,
                    used_size_residue,
                ) = state
                count, plan = table[state]
                for child_state in sorted(child_table):
                    (
                        child_size,
                        child_index_bytes,
                        child_digest_slots,
                        child_groups,
                        child_residue,
                        child_rank,
                        child_size_residue,
                    ) = child_state
                    total_size = used_size + child_size
                    total_index_bytes = used_index_bytes + child_index_bytes
                    total_digest_slots = used_digest_slots + child_digest_slots
                    groups = used_groups | child_groups
                    residue = (used_residue + child_residue) % 31
                    total_rank = used_rank + child_rank
                    total_size_residue = (
                        used_size_residue + child_size_residue
                    ) % 13
                    combined_count = count + child_table[child_state][0]
                    if (
                        total_size > byte_limit
                        or total_index_bytes + groups.bit_count() > index_limit
                        or total_digest_slots > digest_limit
                        or (
                            rank_limit is not None
                            and total_rank > rank_limit
                        )
                        or (
                            select_limit is not None
                            and combined_count > select_limit
                        )
                        or (
                            pool_limit is not None
                            and pooled_usage(
                                total_size,
                                total_index_bytes + groups.bit_count(),
                                total_digest_slots,
                                pool_weight,
                            )
                            > pool_limit
                        )
                    ):
                        continue
                    child_count, child_plan = child_table[child_state]
                    key = (
                        total_size,
                        total_index_bytes,
                        total_digest_slots,
                        groups,
                        residue,
                        total_rank,
                        total_size_residue,
                    )
                    previous = combined.get(key)
                    if previous is None or combined_count > previous[0]:
                        plan_kind.append(2)
                        plan_left.append(plan)
                        plan_right.append(child_plan)
                        combined[key] = (combined_count, len(plan_kind) - 1)
            table = combined

        options = {}
        for (
            size, index_bytes, digest_slots, index, groups, residue, rank,
            size_component,
        ) in node_candidates[node]:
            key = (
                size, index_bytes, digest_slots, groups, residue, rank,
                size_component,
            )
            if (
                size <= byte_limit
                and index_bytes + groups.bit_count() <= index_limit
                and digest_slots <= digest_limit
                and (rank_limit is None or rank <= rank_limit)
                and (select_limit is None or select_limit >= 1)
                and (
                    pool_limit is None
                    or pooled_usage(
                        size, index_bytes + groups.bit_count(),
                        digest_slots, pool_weight,
                    ) <= pool_limit
                )
            ):
                previous = options.get(key)
                if previous is None or index < previous:
                    options[key] = index
        for key, index in options.items():
            previous = table.get(key)
            if previous is None or previous[0] <= 1:
                plan_kind.append(1)
                plan_left.append(index)
                plan_right.append(0)
                table[key] = (1, len(plan_kind) - 1)
        tables[node] = table

    feasible = [
        state
        for state in tables[0]
        if (digest_residue is None or state[4] == digest_residue)
        and (size_residue is None or state[6] == size_residue)
    ]
    if not feasible:
        return set(), 0, 0, 0
    used = min(
        feasible,
        key=lambda state: (
            -tables[0][state][0],
            state[0],
            state[1] + state[3].bit_count(),
            state[2],
            state[5],
            state[3],
            state[1],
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
    return selected, used[0], used[1] + used[3].bit_count(), used[2]


def select_candidates(
    candidates, byte_limit, index_limit, digest_limit, digest_residue,
    size_residue, rank_limit, select_limit, pool_limit, pool_weight,
):
    if digest_residue == -1 or size_residue == -1:
        return set(), 0, 0, 0
    if any(candidate[5] for candidate in candidates):
        return select_with_dependencies(
            candidates, byte_limit, index_limit, digest_limit, digest_residue,
            size_residue, rank_limit, select_limit, pool_limit, pool_weight,
        )
    if (
        digest_residue is not None
        or size_residue is not None
        or rank_limit is not None
        or select_limit is not None
        or pool_limit is not None
        or any(candidate[6] is not None for candidate in candidates)
    ):
        return select_grouped_candidates(
            candidates, byte_limit, index_limit, digest_limit, digest_residue,
            size_residue, rank_limit, select_limit, pool_limit, pool_weight,
        )

    children = [{}]
    node_candidates = [[]]
    for index, base, size, index_bytes, digest_slots, _, _, _, _ in candidates:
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

    digest_residue = None
    if "digestResidue" in document:
        raw_residue = document["digestResidue"]
        if is_json_integer(raw_residue) and 0 <= raw_residue <= 30:
            digest_residue = raw_residue
        else:
            digest_residue = -1
            errors.add("invalid-digestResidue")

    size_residue = None
    if "sizeResidue" in document:
        raw_size_residue = document["sizeResidue"]
        if is_json_integer(raw_size_residue) and 0 <= raw_size_residue <= 12:
            size_residue = raw_size_residue
        else:
            size_residue = -1
            errors.add("invalid-sizeResidue")

    rank_limit = None
    if "rankLimit" in document:
        raw_rank_limit = document["rankLimit"]
        if is_json_integer(raw_rank_limit) and 0 <= raw_rank_limit <= 32:
            rank_limit = raw_rank_limit
        else:
            rank_limit = 0
            errors.add("invalid-rankLimit")

    select_limit = None
    if "selectLimit" in document:
        raw_select_limit = document["selectLimit"]
        if is_json_integer(raw_select_limit) and 0 <= raw_select_limit <= 12:
            select_limit = raw_select_limit
        else:
            select_limit = 0
            errors.add("invalid-selectLimit")

    pool_weight = 1
    if "poolWeight" in document:
        raw_pool_weight = document["poolWeight"]
        if is_json_integer(raw_pool_weight) and 1 <= raw_pool_weight <= 16:
            pool_weight = raw_pool_weight
        else:
            pool_weight = 0
            errors.add("invalid-poolWeight")

    pool_limit = None
    if "poolLimit" in document:
        raw_pool_limit = document["poolLimit"]
        if is_json_integer(raw_pool_limit) and 0 <= raw_pool_limit <= 4096:
            pool_limit = raw_pool_limit
        else:
            pool_limit = 0
            errors.add("invalid-poolLimit")

    allowed_tags = None
    if "allowedTags" in document:
        raw_allowed = document["allowedTags"]
        if (
            isinstance(raw_allowed, list)
            and all(
                isinstance(item, str) and TAG.fullmatch(item) is not None
                for item in raw_allowed
            )
            and len(set(raw_allowed)) == len(raw_allowed)
        ):
            allowed_tags = set(raw_allowed)
        else:
            allowed_tags = set()
            errors.add("invalid-allowedTags")

    candidates = []
    dropped = {}
    for index, entry in enumerate(entries):
        reason = drop_reason(entry, segments, len(entries), allowed_tags)
        if reason is None:
            candidates.append((
                index,
                entry["uri"].rstrip("/"),
                entry["size"],
                entry["indexBytes"],
                len(entry["digests"]),
                tuple(entry.get("requires", [])),
                entry.get("indexGroup"),
                (
                    sum(int(value) for value in entry["digests"].values()) % 31
                    if digest_residue is not None and digest_residue >= 0
                    else 0
                ),
                entry.get("rank", 0),
            ))
        else:
            dropped[index] = reason

    (
        selected,
        selected_bytes,
        selected_index_bytes,
        selected_digest_slots,
    ) = select_candidates(
        candidates, byte_limit, index_limit, digest_limit, digest_residue,
        size_residue, rank_limit, select_limit, pool_limit, pool_weight,
    )
    for index, _, _, _, _, _, _, _, _ in candidates:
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
