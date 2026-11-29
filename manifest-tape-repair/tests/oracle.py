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
    def entry_problem(entry, segments):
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
        marker = base + "/"
        for segment in segments:
            if segment[: len(marker)] == marker:
                return "segment-URI-prefix"
        return None

    def filter_entries(self, entries, segments):
        kept = []
        for index, entry in enumerate(entries):
            problem = self.entry_problem(entry, segments)
            if problem is None:
                kept.append(entry)
                continue
            self.note(problem)
            self.dropped[problem] = self.dropped.get(problem, 0) + 1
            if index < 40000:
                self.log.append(f"entry-{index}")
        return kept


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
            "entries": {"total": "0", "byError": {}},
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
