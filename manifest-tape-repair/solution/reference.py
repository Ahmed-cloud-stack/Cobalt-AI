"""Reference repair for the manifest tape tool.

Reads a JSON manifest from argv[1] and writes the repaired report to argv[2].
The behaviour follows the public instruction exactly.
"""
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
    prefix = base + "/"
    for segment in segments:
        if segment.startswith(prefix):
            return "segment-URI-prefix"
    return None


def empty_report(errors, checksum):
    """Build the report used when the root is not an object."""
    return {
        "status": 3,
        "log": ["schema=invalid"],
        "errors": errors,
        "entries": {"total": "0", "byError": {}},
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

    kept = []
    by_error = {}
    for index, entry in enumerate(entries):
        reason = drop_reason(entry, segments)
        if reason is None:
            kept.append(entry)
            continue
        errors.add(reason)
        by_error[reason] = by_error.get(reason, 0) + 1
        if index < 40000:
            log.append("entry-" + str(index))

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
