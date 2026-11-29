"""Independent expected-answer generator for manifest-tape-repair.

This module is intentionally separate from solution/reference.py.  It is used
only by tests/generate.py to produce fingerprints; the verifier never imports
it and never imports the reference.
"""
import re
import sys

MASK = (1 << 64) - 1
DECIMAL = re.compile(r"\A(?:0|[1-9][0-9]*)\Z")

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)
sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))


def _int(value):
    return type(value) is int


def _decimal(value):
    return type(value) is str and DECIMAL.match(value) is not None


class Checker:
    def __init__(self, document):
        self.document = document
        self.errors = []
        self.log = []
        self.dropped = {}

    def note(self, name):
        self.errors.append(name)

    def check_root(self):
        if type(self.document) is not dict:
            return None
        self.check_schema()
        budget = self.document.get("byteLimit")
        if _int(budget) and 0 <= budget <= 1024:
            self.byte_limit = budget
        else:
            self.byte_limit = 0
            self.note("invalid-byteLimit")
        index_limit = self.document.get("indexLimit")
        if _int(index_limit) and 0 <= index_limit <= 16:
            self.index_limit = index_limit
        else:
            self.index_limit = 0
            self.note("invalid-indexLimit")
        digest_limit = self.document.get("digestLimit")
        if _int(digest_limit) and 0 <= digest_limit <= 4:
            self.digest_limit = digest_limit
        else:
            self.digest_limit = 0
            self.note("invalid-digestLimit")
        entries = self.check_entries_container()
        segments = self.check_segments_container()
        kept = self.filter_entries(entries, segments)
        if not kept:
            self.note("no-entries")
        return kept

    def check_schema(self):
        schema = self.document.get("schema")
        if _int(schema) and 3 <= schema <= 7:
            self.status = 0
            self.log.append(f"schema={schema}")
        else:
            self.status = 3
            self.log.append("schema=invalid")
            self.note("bad-schema" if _int(schema) else "invalid-schema")

    def check_entries_container(self):
        entries = self.document.get("entries")
        if type(entries) is list:
            return entries
        self.note("invalid-entries")
        return []

    def check_segments_container(self):
        segments = self.document.get("segments")
        if type(segments) is not list:
            self.note("invalid-segments")
            return []
        clean = []
        bad = False
        for item in segments:
            if type(item) is str:
                clean.append(item)
            else:
                bad = True
        if bad:
            self.note("bad-segment")
        return clean

    @staticmethod
    def entry_problem(entry, segment_prefixes, entry_count):
        if type(entry) is not dict:
            return "bad-entry"
        uri = entry.get("uri")
        if type(uri) is not str or not 2 <= len(uri) <= 2048:
            return "bad-entry-URI"
        base = uri.rstrip("/")
        if not base:
            return "bad-entry-URI"
        media = entry.get("mediaType")
        if type(media) is not str or not 1 <= len(media) <= 256:
            return "bad-mediaType"
        digests = entry.get("digests")
        if type(digests) is not dict or not digests:
            return "bad-digests"
        for name, value in digests.items():
            if type(name) is not str or not 2 <= len(name) <= 32:
                return "bad-digests"
            if not _decimal(value):
                return "bad-digests"
        size = entry.get("size")
        if not _int(size) or not 1 <= size <= 1024:
            return "bad-size"
        index_bytes = entry.get("indexBytes")
        if not _int(index_bytes) or not 1 <= index_bytes <= 16:
            return "bad-indexBytes"
        requires = entry.get("requires", [])
        if (
            type(requires) is not list
            or (requires and entry_count > 24)
            or any(
                not _int(index) or not 0 <= index < entry_count
                for index in requires
            )
            or len(set(requires)) != len(requires)
        ):
            return "bad-requires"
        if "indexGroup" in entry:
            index_group = entry["indexGroup"]
            if not _int(index_group) or not 0 <= index_group <= 7:
                return "bad-indexGroup"
        marker = base + "/"
        if marker in segment_prefixes:
            return "segment-URI-prefix"
        return None

    def filter_entries(self, entries, segments):
        segment_prefixes = set()
        for segment in segments:
            for index, character in enumerate(segment):
                if character == "/":
                    segment_prefixes.add(segment[:index + 1])
        candidates = []
        dropped = {}
        for index, entry in enumerate(entries):
            problem = self.entry_problem(entry, segment_prefixes, len(entries))
            if problem is None:
                candidates.append(
                    (
                        index,
                        entry["uri"].rstrip("/"),
                        entry["size"],
                        entry["indexBytes"],
                        len(entry["digests"]),
                        tuple(entry.get("requires", [])),
                        entry.get("indexGroup"),
                    )
                )
            else:
                dropped[index] = problem
                self.note(problem)
                self.dropped[problem] = self.dropped.get(problem, 0) + 1

        has_groups = any(candidate[6] is not None for candidate in candidates)
        if any(candidate[5] for candidate in candidates):
            candidate_count = len(candidates)
            best_indices = ()
            best_resources = (0, 0, 0)
            best_score = (0, 0, 0, 0)
            for mask in range(1, 1 << candidate_count):
                chosen = [
                    candidate
                    for position, candidate in enumerate(candidates)
                    if mask & (1 << position)
                ]
                chosen_indices = {candidate[0] for candidate in chosen}
                if any(
                    not set(candidate[5]).issubset(chosen_indices)
                    for candidate in chosen
                ):
                    continue
                if any(
                    left[1] == right[1]
                    or left[1].startswith(right[1] + "/")
                    or right[1].startswith(left[1] + "/")
                    for position, left in enumerate(chosen)
                    for right in chosen[position + 1:]
                ):
                    continue
                resources = (
                    sum(candidate[2] for candidate in chosen),
                    sum(candidate[3] for candidate in chosen)
                    + len({
                        candidate[6]
                        for candidate in chosen
                        if candidate[6] is not None
                    }),
                    sum(candidate[4] for candidate in chosen),
                )
                if (
                    resources[0] > self.byte_limit
                    or resources[1] > self.index_limit
                    or resources[2] > self.digest_limit
                ):
                    continue
                score = (
                    len(chosen),
                    -resources[0],
                    -resources[1],
                    -resources[2],
                )
                indices = tuple(sorted(chosen_indices))
                if score > best_score or (
                    score == best_score
                    and indices < best_indices
                ):
                    best_indices = indices
                    best_resources = resources
                    best_score = score
            kept_indices = set(best_indices)
            used = best_resources
        else:
            root = {}
            for index, base, size, index_bytes, digest_slots, _, group in candidates:
                node = root
                for component in base.split("/"):
                    node = node.setdefault(component, {})
                choices = node.setdefault(None, {})
                if has_groups:
                    key = (
                        size,
                        index_bytes,
                        digest_slots,
                        1 << group if group is not None else 0,
                    )
                else:
                    key = (size, index_bytes, digest_slots)
                current = choices.get(key)
                if current is None or index < current:
                    choices[key] = index

            def choose(node, grouped=False):
                empty_state = (0, 0, 0, 0) if grouped else (0, 0, 0)
                table = {empty_state: (0, None)}
                for component in sorted(key for key in node if key is not None):
                    child_table = choose(node[component], grouped)
                    combined = {}
                    table_states = sorted(table)
                    child_states = sorted(child_table)
                    for state in table_states:
                        if grouped:
                            (
                                used_size,
                                used_index_bytes,
                                used_digest_slots,
                                used_groups,
                            ) = state
                        else:
                            used_size, used_index_bytes, used_digest_slots = state
                            used_groups = 0
                        count, plan = table[state]
                        for child_state in child_states:
                            if grouped:
                                (
                                    child_size,
                                    child_index_bytes,
                                    child_digest_slots,
                                    child_groups,
                                ) = child_state
                            else:
                                child_size, child_index_bytes, child_digest_slots = child_state
                                child_groups = 0
                            total_size = used_size + child_size
                            total_index_bytes = used_index_bytes + child_index_bytes
                            total_digest_slots = used_digest_slots + child_digest_slots
                            groups = used_groups | child_groups
                            if (
                                total_size > self.byte_limit
                                or total_index_bytes + groups.bit_count() > self.index_limit
                                or total_digest_slots > self.digest_limit
                            ):
                                continue
                            child_count, child_plan = child_table[child_state]
                            combined_count = count + child_count
                            resource = (total_size, total_index_bytes, total_digest_slots)
                            if grouped:
                                resource += (groups,)
                            previous = combined.get(resource)
                            if previous is None or combined_count > previous[0]:
                                combined[resource] = (
                                    combined_count,
                                    ("merge", plan, child_plan),
                                )
                    table = combined

                for resource, index in node.get(None, {}).items():
                    if grouped:
                        size, index_bytes, digest_slots, groups = resource
                    else:
                        size, index_bytes, digest_slots = resource
                        groups = 0
                    if (
                        size <= self.byte_limit
                        and index_bytes + groups.bit_count() <= self.index_limit
                        and digest_slots <= self.digest_limit
                    ):
                        previous = table.get(resource)
                        if previous is None or previous[0] <= 1:
                            table[resource] = (
                                1,
                                ("entry", index),
                            )
                return table

            table = choose(root, has_groups)
            used = min(
                table,
                key=lambda resource: (
                    -table[resource][0],
                    resource[0],
                    resource[1] + (resource[3].bit_count() if has_groups else 0),
                    resource[2],
                    resource[3] if has_groups else 0,
                    resource[1],
                ),
            )
            kept_indices = set()
            plans = [table[used][1]]
            while plans:
                plan = plans.pop()
                if plan is None:
                    continue
                if plan[0] == "entry":
                    kept_indices.add(plan[1])
                else:
                    plans.extend(plan[1:])
        for index, _, _, _, _, _, _ in candidates:
            if index not in kept_indices:
                dropped[index] = "entry-not-selected"
                self.note("entry-not-selected")
                self.dropped["entry-not-selected"] = (
                    self.dropped.get("entry-not-selected", 0) + 1
                )
        for index in sorted(dropped):
            if index < 40000:
                self.log.append(f"entry-{index}")
        self.selected_bytes = used[0]
        self.selected_index_bytes = (
            used[1] + (used[3].bit_count() if has_groups and not any(
                candidate[5] for candidate in candidates
            ) else 0)
        )
        self.selected_digest_slots = used[2]
        return [entries[index] for index in sorted(kept_indices)]


def _canonical(number):
    return "0" if number == 0 else str(number)


def report(document):
    checker = Checker(document)
    kept = checker.check_root()
    if kept is None:
        return {
            "status": 3,
            "log": ["schema=invalid"],
            "errors": ["invalid-root"],
            "entries": {
                "total": "0",
                "bytes": "0",
                "indexBytes": "0",
                "digestSlots": "0",
                "byError": {},
            },
            "digests": {"total": "0", "byAlgorithm": {}},
            "checksum": _canonical(len("invalid-root") * 1009),
        }
    errors = sorted(set(checker.errors))
    total = 0
    algorithms = {}
    for entry in kept:
        for name, value in entry["digests"].items():
            number = int(value)
            total += number
            algorithms[name] = algorithms.get(name, 0) + number
    return {
        "status": checker.status,
        "log": checker.log,
        "errors": errors,
        "entries": {
            "total": _canonical(len(kept)),
            "bytes": _canonical(checker.selected_bytes),
            "indexBytes": _canonical(checker.selected_index_bytes),
            "digestSlots": _canonical(checker.selected_digest_slots),
            "byError": {k: _canonical(v) for k, v in checker.dropped.items()},
        },
        "digests": {
            "total": _canonical(total),
            "byAlgorithm": {k: _canonical(v) for k, v in algorithms.items()},
        },
        "checksum": _canonical(
            sum(len(item) for item in errors) * 1009 + total % (1 << 64)
        ),
    }
