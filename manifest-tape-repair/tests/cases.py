"""Fixed input suite for manifest-tape-repair.

This module contains data only.  Expected answers live in
expected_sha256.json and samples_expected.json, produced by generate.py.
"""


def entry(uri="https://a/b", media="x", digests=None):
    return {
        "uri": uri,
        "mediaType": media,
        "digests": {"sha256": "1"} if digests is None else digests,
    }


def public_sample():
    return {
        "schema": 5,
        "entries": [
            {
                "uri": "https://example.com/asset1",
                "mediaType": "application/json",
                "digests": {"sha256": "1234567890", "md5": "987654321"},
            },
            {
                "uri": "https://example.com/asset2",
                "mediaType": "text/plain",
                "digests": {"sha256": "5555555555"},
            },
        ],
        "segments": [
            "https://example.com/other/path",
            "https://different.com/asset1/file",
        ],
    }


def held_out():
    cases = []

    cases.append(("valid-minimal", {
        "schema": 3,
        "entries": [entry()],
        "segments": [],
    }))

    cases.append(("valid-multiple", {
        "schema": 5,
        "entries": [
            entry("https://example.com/asset1", "application/json",
                  {"sha256": "100", "md5": "50"}),
            entry("https://example.com/asset2", "text/plain", {"sha256": "200"}),
            entry("https://other.com/file", "image/png", {"crc32": "300"}),
        ],
        "segments": ["https://example.com/other", "https://different.com/path"],
    }))

    cases.append(("valid-boundaries", {
        "schema": 7,
        "entries": [
            entry("a/", "x" * 256, {"ab": "0", "z" * 32: str(2**64 + 5)}),
            entry("b" * 2048, "m", {"md5": "18446744073709551616"}),
            entry("https://example.com/c///", "text/plain", {"sha256": "0"}),
        ],
        "segments": ["x"],
    }))

    cases.append(("schema-low", {"schema": 2, "entries": [entry()], "segments": []}))
    cases.append(("schema-high", {"schema": 8, "entries": [entry()], "segments": []}))
    cases.append(("schema-string", {"schema": "5", "entries": [entry()], "segments": []}))
    cases.append(("schema-missing", {"entries": [entry()], "segments": []}))
    cases.append(("schema-bool", {"schema": True, "entries": [entry()], "segments": []}))
    cases.append(("schema-float", {"schema": 5.0, "entries": [entry()], "segments": []}))
    cases.append(("schema-null", {"schema": None, "entries": [entry()], "segments": []}))

    cases.append(("root-list", ["not", "an", "object"]))
    cases.append(("root-string", "manifest"))
    cases.append(("root-null", None))

    cases.append(("entries-not-list", {
        "schema": 4, "entries": "not a list", "segments": [],
    }))
    cases.append(("segments-not-list", {
        "schema": 4, "entries": [entry()], "segments": "not a list",
    }))
    cases.append(("empty-entries", {"schema": 4, "entries": [], "segments": []}))

    cases.append(("entry-not-dict", {
        "schema": 4, "entries": ["not a dict"], "segments": [],
    }))
    cases.append(("entry-missing-uri", {
        "schema": 4,
        "entries": [{"mediaType": "x", "digests": {"sha256": "1"}}],
        "segments": [],
    }))
    cases.append(("entry-uri-too-short", {
        "schema": 4, "entries": [entry(uri="a")], "segments": [],
    }))
    cases.append(("entry-uri-too-long", {
        "schema": 4, "entries": [entry(uri="a" * 2049)], "segments": [],
    }))
    cases.append(("entry-uri-empty-base", {
        "schema": 4, "entries": [entry(uri="//")], "segments": [],
    }))
    cases.append(("entry-uri-trailing-slashes", {
        "schema": 4, "entries": [entry(uri="https://a/b///")], "segments": [],
    }))

    cases.append(("entry-media-missing", {
        "schema": 4,
        "entries": [{"uri": "https://a/b", "digests": {"sha256": "1"}}],
        "segments": [],
    }))
    cases.append(("entry-media-empty", {
        "schema": 4, "entries": [entry(media="")], "segments": [],
    }))
    cases.append(("entry-media-long", {
        "schema": 4, "entries": [entry(media="x" * 257)], "segments": [],
    }))
    cases.append(("entry-media-nonstring", {
        "schema": 4, "entries": [entry(media=5)], "segments": [],
    }))

    cases.append(("entry-digests-missing", {
        "schema": 4,
        "entries": [{"uri": "https://a/b", "mediaType": "x"}],
        "segments": [],
    }))
    cases.append(("entry-digests-empty", {
        "schema": 4, "entries": [entry(digests={})], "segments": [],
    }))
    cases.append(("entry-digests-not-object", {
        "schema": 4, "entries": [entry(digests=[])], "segments": [],
    }))
    cases.append(("entry-digests-algo-short", {
        "schema": 4, "entries": [entry(digests={"a": "1"})], "segments": [],
    }))
    cases.append(("entry-digests-algo-long", {
        "schema": 4, "entries": [entry(digests={"a" * 33: "1"})], "segments": [],
    }))
    cases.append(("entry-digests-nondigit", {
        "schema": 4, "entries": [entry(digests={"sha256": "12a"})], "segments": [],
    }))
    cases.append(("entry-digests-leading-zero", {
        "schema": 4, "entries": [entry(digests={"sha256": "00123"})], "segments": [],
    }))
    cases.append(("entry-digests-unicode-digit", {
        "schema": 4, "entries": [entry(digests={"sha256": "\u0661\u0662"})], "segments": [],
    }))
    cases.append(("entry-digests-negative", {
        "schema": 4, "entries": [entry(digests={"sha256": "-1"})], "segments": [],
    }))
    cases.append(("entry-digests-plus", {
        "schema": 4, "entries": [entry(digests={"sha256": "+1"})], "segments": [],
    }))
    cases.append(("entry-digests-space", {
        "schema": 4, "entries": [entry(digests={"sha256": " 1"})], "segments": [],
    }))
    cases.append(("entry-digests-integer", {
        "schema": 4, "entries": [entry(digests={"sha256": 1})], "segments": [],
    }))
    cases.append(("entry-digests-zero", {
        "schema": 4, "entries": [entry(digests={"sha256": "0"})], "segments": [],
    }))

    cases.append(("segment-prefix-conflict", {
        "schema": 4,
        "entries": [entry(uri="https://example.com/asset")],
        "segments": ["https://example.com/asset/file"],
    }))
    cases.append(("segment-equal-base", {
        "schema": 4,
        "entries": [entry(uri="https://example.com/asset")],
        "segments": ["https://example.com/asset"],
    }))
    cases.append(("segment-sibling", {
        "schema": 4,
        "entries": [entry(uri="https://example.com/asset")],
        "segments": ["https://example.com/asset-extra/file"],
    }))
    cases.append(("segment-trailing-slash", {
        "schema": 4,
        "entries": [entry(uri="https://example.com/asset///")],
        "segments": ["https://example.com/asset/file"],
    }))
    cases.append(("segment-nonstring", {
        "schema": 4,
        "entries": [entry()],
        "segments": [5, "https://a/b/file"],
    }))

    cases.append(("mixed-valid-invalid", {
        "schema": 5,
        "entries": [
            entry("https://good.com/1", "x", {"sha256": "10"}),
            entry("https://bad.com/", "x", {"sha256": "20"}),
            entry("https://good.com/2", "x", {"sha256": "30"}),
            {"mediaType": "x", "digests": {"sha256": "40"}},
            entry("https://conflict.com/root", "x", {"sha256": "50"}),
            "not an entry",
        ],
        "segments": ["https://conflict.com/root/leaf"],
    }))

    cases.append(("priority-uri-over-media", {
        "schema": 4,
        "entries": [{"uri": "a", "mediaType": "", "digests": {}}],
        "segments": [],
    }))
    cases.append(("priority-media-over-digests", {
        "schema": 4,
        "entries": [{"uri": "https://a/b", "mediaType": "", "digests": {}}],
        "segments": [],
    }))
    cases.append(("priority-digests-over-prefix", {
        "schema": 4,
        "entries": [entry("https://a/b", "x", {"sha256": "bad"})],
        "segments": ["https://a/b/c"],
    }))

    cases.append(("large-digests", {
        "schema": 7,
        "entries": [
            entry(digests={
                "sha256": str(2**63 - 1),
                "md5": str(2**64),
                "crc32": str(2**64 + 12345),
            })
        ],
        "segments": [],
    }))

    cases.append(("arbitrary-precision-digest", {
        "schema": 7,
        "entries": [entry(digests={"sha256": "1" + "0" * 5000 + "7"})],
        "segments": [],
    }))

    cases.append(("unicode-valid", {
        "schema": 6,
        "entries": [
            entry("https://example.com/\u00e9\u00e9", "\u6587\u4ef6",
                  {"\u7b97\u6cd5": "9"}),
        ],
        "segments": ["https://example.com/\u00e9\u00e9/file"],
    }))

    cases.append(("invalid-schema-keeps-entries", {
        "schema": 9,
        "entries": [entry(digests={"sha256": "7"})],
        "segments": [],
    }))

    # More than 40000 entries: the log must stop at index 39999.
    many = [entry(uri="a") for _ in range(40002)]
    cases.append(("log-cap-40002", {
        "schema": 4, "entries": many, "segments": [],
    }))

    # Large valid workload with a mixture of conflicts.
    large = []
    for index in range(16000):
        uri = f"https://example.com/item{index}"
        if index % 1000 == 0:
            uri = "https://blocked.example/root"
        large.append(entry(uri, "application/octet-stream", {"sha256": str(index)}))
    segments = [f"https://other.example/seg{index}" for index in range(200)]
    segments.append("https://blocked.example/root/file")
    cases.append(("stress-16000", {
        "schema": 6, "entries": large, "segments": segments,
    }))

    return cases
