"""Fixed input suite for manifest-tape-repair.

This module contains data only.  Expected answers live in
expected_sha256.json and samples_expected.json, produced by generate.py.
"""


def entry(
    uri="https://a/b", media="x", digests=None, size=1, index_bytes=1,
    requires=None, index_group=None, rank=None, tag=None,
):
    item = {
        "uri": uri,
        "mediaType": media,
        "digests": {"sha256": "1"} if digests is None else digests,
        "size": size,
        "indexBytes": index_bytes,
    }
    if requires is not None:
        item["requires"] = requires
    if index_group is not None:
        item["indexGroup"] = index_group
    if rank is not None:
        item["rank"] = rank
    if tag is not None:
        item["tag"] = tag
    return item


def public_sample():
    return {
        "schema": 5,
        "byteLimit": 3,
        "indexLimit": 4,
        "digestLimit": 3,
        "entries": [
            {
                "uri": "https://example.com/asset1",
                "mediaType": "application/json",
                "digests": {"sha256": "1234567890", "md5": "987654321"},
                "size": 1,
                "indexBytes": 1,
                "indexGroup": 0,
            },
            {
                "uri": "https://example.com/asset2",
                "mediaType": "text/plain",
                "digests": {"sha256": "5555555555"},
                "size": 2,
                "indexBytes": 2,
                "indexGroup": 0,
                "requires": [0],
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
    cases.append(("entry-size-missing", {
        "schema": 4,
        "entries": [{"uri": "https://a/b", "mediaType": "x", "digests": {"sha256": "1"}}],
        "segments": [],
    }))
    cases.append(("entry-size-invalid", {
        "schema": 4,
        "entries": [entry(size=True)],
        "segments": [],
    }))
    cases.append(("entry-size-too-large", {
        "schema": 4,
        "entries": [entry(size=1025)],
        "segments": [],
    }))
    cases.append(("entry-indexBytes-missing", {
        "schema": 4,
        "entries": [{
            "uri": "https://a/b", "mediaType": "x", "digests": {"sha256": "1"},
            "size": 1,
        }],
        "segments": [],
    }))
    cases.append(("entry-indexBytes-invalid", {
        "schema": 4, "entries": [entry(index_bytes=True)], "segments": [],
    }))
    cases.append(("entry-indexBytes-too-large", {
        "schema": 4, "entries": [entry(index_bytes=17)], "segments": [],
    }))
    cases.append(("budget-invalid", {
        "schema": 4,
        "byteLimit": True,
        "entries": [entry()],
        "segments": [],
    }))
    cases.append(("budget-out-of-range", {
        "schema": 4,
        "byteLimit": 1025,
        "entries": [entry()],
        "segments": [],
    }))
    cases.append(("budget-missing", {
        "schema": 4,
        "entries": [entry()],
        "segments": [],
    }))
    cases.append(("budget-zero", {
        "schema": 4,
        "byteLimit": 0,
        "entries": [entry()],
        "segments": [],
    }))
    cases.append(("index-budget-invalid", {
        "schema": 4, "indexLimit": True, "entries": [entry()], "segments": [],
    }))
    cases.append(("index-budget-out-of-range", {
        "schema": 4, "indexLimit": 17, "entries": [entry()], "segments": [],
    }))
    cases.append(("index-budget-missing", {
        "schema": 4, "entries": [entry()], "segments": [],
    }))
    cases.append(("index-budget-zero", {
        "schema": 4, "indexLimit": 0, "entries": [entry()], "segments": [],
    }))
    cases.append(("two-resource-choice", {
        "schema": 4,
        "byteLimit": 5,
        "indexLimit": 3,
        "entries": [
            entry("https://a/large-index", size=1, index_bytes=3),
            entry("https://a/medium", size=2, index_bytes=2),
            entry("https://a/small", size=3, index_bytes=1),
        ],
        "segments": [],
    }))
    cases.append(("duplicate-base-resource-alternatives", {
        "schema": 4,
        "byteLimit": 5,
        "indexLimit": 2,
        "entries": [
            entry("https://a/reused", digests={"sha256": "11"},
                  size=1, index_bytes=2),
            entry("https://a/reused///", digests={"sha256": "22"},
                  size=4, index_bytes=1),
            entry("https://a/other", digests={"sha256": "33"},
                  size=1, index_bytes=1),
        ],
        "segments": [],
    }))
    cases.append(("tie-smaller-indexBytes", {
        "schema": 4,
        "byteLimit": 4,
        "indexLimit": 4,
        "entries": [
            entry("https://a/group", size=2, index_bytes=3),
            entry("https://a/group///", size=2, index_bytes=1),
            entry("https://b/group", size=2, index_bytes=1),
            entry("https://b/group///", size=2, index_bytes=1),
        ],
        "segments": [],
    }))
    cases.append(("digest-limit-invalid", {
        "schema": 4, "digestLimit": True, "entries": [entry()], "segments": [],
    }))
    cases.append(("digest-limit-out-of-range", {
        "schema": 4, "digestLimit": 5, "entries": [entry()], "segments": [],
    }))
    cases.append(("digest-limit-missing", {
        "schema": 4, "entries": [entry()], "segments": [],
    }))
    cases.append(("digest-limit-zero", {
        "schema": 4, "digestLimit": 0, "entries": [entry()], "segments": [],
    }))
    cases.append(("digest-slot-selection", {
        "schema": 4,
        "byteLimit": 4,
        "indexLimit": 4,
        "digestLimit": 3,
        "entries": [
            entry("https://a/multi", digests={"sha256": "1", "md5": "2"}),
            entry("https://a/one", digests={"sha256": "3"}),
            entry("https://a/two", digests={"sha256": "4"}),
            entry("https://a/three", digests={"sha256": "5"}),
        ],
        "segments": [],
    }))
    cases.append(("tie-fewer-digest-slots", {
        "schema": 4,
        "byteLimit": 4,
        "indexLimit": 4,
        "digestLimit": 4,
        "entries": [
            entry("https://a/group", digests={"sha256": "1", "md5": "2"},
                  size=2, index_bytes=1),
            entry("https://a/group///", digests={"sha256": "3"},
                  size=2, index_bytes=1),
            entry("https://b/group", digests={"sha256": "4"},
                  size=2, index_bytes=1),
            entry("https://b/group///", digests={"sha256": "5"},
                  size=2, index_bytes=1),
        ],
        "segments": [],
    }))
    cases.append(("index-group-page-overhead", {
        "schema": 4,
        "byteLimit": 4,
        "indexLimit": 4,
        "digestLimit": 4,
        "entries": [
            entry("https://groups.example/a0", index_group=0),
            entry("https://groups.example/a1", index_group=0),
            entry("https://groups.example/a2", index_group=0),
            entry("https://groups.example/b0", index_group=1),
            entry("https://groups.example/b1", index_group=1),
            entry("https://groups.example/b2", index_group=1),
            entry("https://groups.example/plain0"),
            entry("https://groups.example/plain1"),
        ],
        "segments": [],
    }))
    cases.append(("index-group-mask-tie", {
        "schema": 4,
        "byteLimit": 4,
        "indexLimit": 5,
        "digestLimit": 4,
        "entries": [
            entry(
                f"https://tie-group{group}.example/item{item}",
                digests={"sha256": str(group * 4 + item + 1)},
                index_group=group,
            )
            for group in (0, 7)
            for item in range(4)
        ],
        "segments": [],
    }))
    cases.append(("index-group-invalid-bool", {
        "schema": 4, "entries": [entry(index_group=True)], "segments": [],
    }))
    cases.append(("index-group-invalid-float", {
        "schema": 4, "entries": [entry(index_group=1.0)], "segments": [],
    }))
    cases.append(("index-group-out-of-range", {
        "schema": 4, "entries": [entry(index_group=8)], "segments": [],
    }))
    cases.append(("index-group-null", {
        "schema": 4,
        "entries": [{
            "uri": "https://groups.example/null",
            "mediaType": "x",
            "digests": {"sha256": "1"},
            "size": 1,
            "indexBytes": 1,
            "indexGroup": None,
        }],
        "segments": [],
    }))
    cases.append(("digest-residue-selects-pair", {
        "schema": 4,
        "byteLimit": 2,
        "indexLimit": 2,
        "digestLimit": 2,
        "digestResidue": 3,
        "entries": [
            entry("https://residue.example/one", digests={"sha256": "1"}),
            entry("https://residue.example/two", digests={"sha256": "2"}),
            entry("https://residue.example/four", digests={"sha256": "4"}),
        ],
        "segments": [],
    }))
    cases.append(("digest-residue-with-dependency-and-group", {
        "schema": 4,
        "byteLimit": 2,
        "indexLimit": 3,
        "digestLimit": 2,
        "digestResidue": 10,
        "entries": [
            entry("https://residue-deps.example/first",
                  digests={"sha256": "4"}, requires=[2], index_group=0),
            entry("https://residue-deps.example/alternative",
                  digests={"sha256": "20"}, index_group=1),
            entry("https://residue-deps.example/required",
                  digests={"sha256": "6"}, index_group=0),
        ],
        "segments": [],
    }))
    cases.append(("digest-residue-arbitrary-precision", {
        "schema": 4,
        "byteLimit": 4,
        "indexLimit": 4,
        "digestLimit": 4,
        "digestResidue": 9,
        "entries": [entry(digests={"sha256": "1" + "0" * 5000 + "7"})],
        "segments": [],
    }))
    cases.append(("digest-residue-invalid-bool", {
        "schema": 4, "digestResidue": True,
        "byteLimit": 4, "indexLimit": 4, "digestLimit": 4,
        "entries": [entry()], "segments": [],
    }))
    cases.append(("digest-residue-invalid-float", {
        "schema": 4, "digestResidue": 3.0,
        "byteLimit": 4, "indexLimit": 4, "digestLimit": 4,
        "entries": [entry()], "segments": [],
    }))
    cases.append(("digest-residue-out-of-range", {
        "schema": 4, "digestResidue": 31,
        "byteLimit": 4, "indexLimit": 4, "digestLimit": 4,
        "entries": [entry()], "segments": [],
    }))
    cases.append(("digest-residue-null", {
        "schema": 4, "digestResidue": None,
        "byteLimit": 4, "indexLimit": 4, "digestLimit": 4,
        "entries": [entry()], "segments": [],
    }))
    cases.append(("dependency-shared-index-group", {
        "schema": 4,
        "byteLimit": 2,
        "indexLimit": 3,
        "digestLimit": 2,
        "entries": [
            entry("https://deps.example/grouped-first", requires=[2],
                  index_group=0),
            entry("https://deps.example/other-group", index_group=1),
            entry("https://deps.example/grouped-required", index_group=0),
        ],
        "segments": [],
    }))
    cases.append(("dependency-closure-resource-choice", {
        "schema": 4,
        "byteLimit": 2,
        "indexLimit": 2,
        "digestLimit": 2,
        "entries": [
            entry("https://deps.example/first", size=1, requires=[2]),
            entry("https://deps.example/independent", size=1),
            entry("https://deps.example/required", size=1),
        ],
        "segments": [],
    }))
    cases.append(("dependency-prefix-conflict", {
        "schema": 4,
        "entries": [
            entry("https://tree.example/root", requires=[1]),
            entry("https://tree.example/root/leaf"),
            entry("https://other.example/one"),
            entry("https://other.example/two"),
        ],
        "segments": [],
    }))
    cases.append(("dependency-invalid-target", {
        "schema": 4,
        "entries": [
            entry("https://deps.example/needs-bad-entry", requires=[1]),
            entry("https://deps.example/bad-entry", size=1025),
            entry("https://deps.example/independent"),
        ],
        "segments": [],
    }))
    cases.append(("dependency-cycle", {
        "schema": 4,
        "entries": [
            entry("https://cycle.example/first", requires=[1]),
            entry("https://cycle.example/second", requires=[0]),
            entry("https://cycle.example/independent"),
        ],
        "segments": [],
    }))
    cases.append(("dependency-lexicographic-tie", {
        "schema": 4,
        "byteLimit": 2,
        "entries": [
            entry("https://tie.example/first", requires=[2]),
            entry("https://tie.example/second"),
            entry("https://tie.example/third"),
            entry("https://tie.example/fourth"),
        ],
        "segments": [],
    }))
    cases.append(("requires-not-list", {
        "schema": 4,
        "entries": [entry(requires="1")],
        "segments": [],
    }))
    cases.append(("requires-duplicate", {
        "schema": 4,
        "entries": [entry(requires=[0, 0])],
        "segments": [],
    }))
    cases.append(("requires-invalid-indices", {
        "schema": 4,
        "entries": [entry(requires=[True])],
        "segments": [],
    }))
    cases.append(("requires-out-of-range", {
        "schema": 4,
        "entries": [entry(requires=[1])],
        "segments": [],
    }))
    bounded_dependencies = [
        entry("https://bounded.example/first", requires=[2]),
        entry(uri="x"),
        entry("https://bounded.example/third"),
    ]
    bounded_dependencies.extend(
        entry(uri="x")
        for index in range(3, 24)
    )
    cases.append(("dependency-input-boundary", {
        "schema": 4,
        "byteLimit": 2,
        "entries": bounded_dependencies,
        "segments": [],
    }))
    oversized_dependencies = [
        entry("https://oversized.example/first", requires=[1])
    ]
    oversized_dependencies.extend(
        entry(f"https://oversized.example/{index}")
        for index in range(1, 25)
    )
    cases.append(("dependency-input-too-large", {
        "schema": 4,
        "entries": oversized_dependencies,
        "segments": [],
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

    cases.append(("prefix-select-descendants", {
        "schema": 4,
        "entries": [
            entry("https://tree.example/root"),
            entry("https://tree.example/root/a"),
            entry("https://tree.example/root/b"),
            entry("https://other.example/standalone"),
        ],
        "segments": [],
    }))
    cases.append(("prefix-select-tie-parent", {
        "schema": 4,
        "entries": [
            entry("https://tree.example/root"),
            entry("https://tree.example/root/leaf"),
        ],
        "segments": [],
    }))
    cases.append(("prefix-tie-smaller-descendant", {
        "schema": 4,
        "byteLimit": 2,
        "entries": [
            entry("https://tree.example/root", digests={"sha256": "11"}, size=2),
            entry("https://tree.example/root/leaf", digests={"sha256": "22"}, size=1),
        ],
        "segments": [],
    }))
    cases.append(("prefix-tie-equal-size-parent", {
        "schema": 4,
        "byteLimit": 2,
        "entries": [
            entry("https://tree.example/root", digests={"sha256": "11"}, size=2),
            entry("https://tree.example/root/leaf", digests={"sha256": "22"}, size=2),
        ],
        "segments": [],
    }))
    cases.append(("prefix-duplicate-base", {
        "schema": 4,
        "entries": [
            entry("https://tree.example/root///", digests={"sha256": "11"}),
            entry("https://tree.example/root", digests={"sha256": "22"}),
        ],
        "segments": [],
    }))
    cases.append(("prefix-duplicate-size", {
        "schema": 4,
        "byteLimit": 1,
        "entries": [
            entry("https://tree.example/root", digests={"sha256": "11"}, size=4),
            entry("https://tree.example/root///", digests={"sha256": "22"}, size=1),
        ],
        "segments": [],
    }))
    cases.append(("prefix-nested-optimum", {
        "schema": 4,
        "entries": [
            entry("https://tree.example/root"),
            entry("https://tree.example/root/a"),
            entry("https://tree.example/root/a/one"),
            entry("https://tree.example/root/a/two"),
            entry("https://tree.example/root/b"),
        ],
        "segments": [],
    }))
    cases.append(("prefix-budget-choice", {
        "schema": 4,
        "byteLimit": 4,
        "entries": [
            entry("https://tree.example/root", digests={"sha256": "1"}, size=4),
            entry("https://tree.example/root/a", digests={"sha256": "2"}, size=2),
            entry("https://tree.example/root/b", digests={"sha256": "3"}, size=2),
        ],
        "segments": [],
    }))
    cases.append(("budget-min-bytes", {
        "schema": 4,
        "byteLimit": 5,
        "entries": [
            entry("https://a/one", digests={"sha256": "1"}, size=4),
            entry("https://a/two", digests={"sha256": "2"}, size=3),
            entry("https://a/three", digests={"sha256": "30"}, size=2),
            entry("https://a/four", digests={"sha256": "40"}, size=2),
        ],
        "segments": [],
    }))
    cases.append(("budget-sibling-stable-tie", {
        "schema": 4,
        "byteLimit": 1,
        "entries": [
            entry("https://a/z", digests={"sha256": "80"}),
            entry("https://a/a", digests={"sha256": "10"}),
        ],
        "segments": [],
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

    count = 50000
    indexed_entries = [
        entry(f"https://items.example/id{index:05d}", digests={"sha256": "1"})
        for index in range(count)
    ]
    indexed_segments = [
        f"https://segments.example/id{index:05d}/leaf"
        for index in range(count)
    ]
    cases.append(("prefix-index-stress", {
        "schema": 7,
        "entries": indexed_entries,
        "segments": indexed_segments,
    }))

    group_count = 16000
    prefix_entries = []
    for index in range(group_count):
        base = f"https://forest.example/group{index:05d}"
        prefix_entries.extend((
            entry(base, digests={"sha256": "1"}),
            entry(base + "/a", digests={"sha256": "2"}),
            entry(base + "/b", digests={"sha256": "3"}),
        ))
    cases.append(("prefix-selection-stress", {
        "schema": 7,
        "byteLimit": 1024,
        "entries": prefix_entries,
        "segments": [],
    }))

    dense_groups = 6
    dense_entries = []
    for group in range(dense_groups):
        base = f"https://dense.example/group{group:03d}"
        dense_entries.append(entry(
            base, digests={"sha256": "1"}, size=1024, index_bytes=16
        ))
        for size in range(1, 1025):
            slot_count = 1 + (size - 1) % 4
            algorithms = ["sha256", "md5", "crc32", "blake2"]
            dense_entries.append(entry(
                f"{base}/v{size:04d}",
                digests={algorithm: "1" for algorithm in algorithms[:slot_count]},
                size=size,
                index_bytes=1 + (1024 - size) % 16,
            ))
    cases.append(("budget-dp-stress", {
        "schema": 7,
        "byteLimit": 1024,
        "indexLimit": 16,
        "digestLimit": 4,
        "entries": dense_entries,
        "segments": [],
    }))

    grouped_entries = []
    branch_groups = ({0, 1}, {1, 2}, {2, 3}, {3, 0})
    for branch, groups in enumerate(branch_groups):
        for group in sorted(groups):
            for _ in range(64):
                grouped_entries.append(entry(
                    f"https://group-stress.example/branch{branch}/item",
                    index_group=group,
                ))
    cases.append(("shared-index-group-cross-trie-stress", {
        "schema": 7,
        "byteLimit": 1024,
        "indexLimit": 6,
        "digestLimit": 4,
        "entries": grouped_entries,
        "segments": [],
    }))

    grouped_max_entries = []
    for branch, groups in enumerate(branch_groups):
        for group in sorted(groups):
            for _ in range(6250):
                grouped_max_entries.append(entry(
                    f"https://group-max.example/branch{branch}/item",
                    index_group=group,
                ))
    cases.append(("shared-index-group-max-entry-stress", {
        "schema": 7,
        "byteLimit": 1024,
        "indexLimit": 6,
        "digestLimit": 4,
        "entries": grouped_max_entries,
        "segments": [],
    }))

    residue_group_entries = []
    group_values = {0: 1, 1: 5, 2: 2, 3: 5}
    for branch, groups in enumerate(branch_groups):
        for group in sorted(groups):
            for _ in range(6250):
                residue_group_entries.append(entry(
                    f"https://residue-max.example/branch{branch}/item",
                    digests={"sha256": str(group_values[group])},
                    index_group=group,
                ))
    cases.append(("digest-residue-grouped-max-entry-stress", {
        "schema": 7,
        "byteLimit": 1024,
        "indexLimit": 6,
        "digestLimit": 4,
        "digestResidue": 20,
        "entries": residue_group_entries,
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
        large.append(entry(uri, "application/octet-stream", {"sha256": "1"}))
    segments = [f"https://other.example/seg{index}" for index in range(200)]
    segments.append("https://blocked.example/root/file")
    cases.append(("stress-16000", {
        "schema": 6, "entries": large, "segments": segments,
    }))

    # --- rank / rankLimit dimension ---
    cases.append(("rank-basic-select", {
        "schema": 5, "rankLimit": 5,
        "entries": [
            entry("https://a/one", rank=2),
            entry("https://a/two", rank=3),
        ],
        "segments": [],
    }))
    cases.append(("rank-limit-exceeded-drops", {
        "schema": 5, "rankLimit": 3,
        "entries": [
            entry("https://a/one", rank=2),
            entry("https://a/two", rank=2),
        ],
        "segments": [],
    }))
    cases.append(("rank-default-zero-when-missing", {
        "schema": 5, "rankLimit": 0,
        "entries": [
            entry("https://a/one"),
            entry("https://a/two"),
        ],
        "segments": [],
    }))
    cases.append(("rank-invalid-zero", {
        "schema": 5,
        "entries": [entry("https://a/one", rank=0)],
        "segments": [],
    }))
    cases.append(("rank-invalid-nine", {
        "schema": 5,
        "entries": [entry("https://a/one", rank=9)],
        "segments": [],
    }))
    cases.append(("rank-invalid-bool", {
        "schema": 5,
        "entries": [entry("https://a/one", rank=True)],
        "segments": [],
    }))
    cases.append(("rank-invalid-string", {
        "schema": 5,
        "entries": [entry("https://a/one", rank="3")],
        "segments": [],
    }))
    cases.append(("rank-limit-invalid-negative", {
        "schema": 5, "rankLimit": -1,
        "entries": [entry("https://a/one", rank=1)],
        "segments": [],
    }))
    cases.append(("rank-limit-invalid-bool", {
        "schema": 5, "rankLimit": True,
        "entries": [entry("https://a/one", rank=1)],
        "segments": [],
    }))
    cases.append(("rank-limit-invalid-string", {
        "schema": 5, "rankLimit": "4",
        "entries": [entry("https://a/one", rank=1)],
        "segments": [],
    }))
    cases.append(("rank-limit-zero-forces-drop", {
        "schema": 5, "rankLimit": 0,
        "entries": [entry("https://a/one", rank=1)],
        "segments": [],
    }))
    cases.append(("rank-tiebreak-prefers-lower-rank", {
        "schema": 5, "rankLimit": 8,
        "entries": [
            entry("https://a/x", size=2, rank=4),
            entry("https://a/y", size=2, rank=1),
        ],
        "segments": [],
    }))
    cases.append(("rank-limit-interacts-byte-budget", {
        "schema": 5, "byteLimit": 10, "rankLimit": 4,
        "entries": [
            entry("https://a/big", size=6, rank=1),
            entry("https://a/small1", size=3, rank=2),
            entry("https://a/small2", size=3, rank=2),
        ],
        "segments": [],
    }))

    # --- selectLimit dimension ---
    cases.append(("select-limit-basic", {
        "schema": 5, "selectLimit": 1,
        "entries": [
            entry("https://a/one"),
            entry("https://a/two"),
        ],
        "segments": [],
    }))
    cases.append(("select-limit-zero-selects-none", {
        "schema": 5, "selectLimit": 0,
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("select-limit-invalid-negative", {
        "schema": 5, "selectLimit": -1,
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("select-limit-invalid-bool", {
        "schema": 5, "selectLimit": False,
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("select-limit-invalid-float", {
        "schema": 5, "selectLimit": 1.5,
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("select-limit-invalid-string", {
        "schema": 5, "selectLimit": "2",
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("select-limit-above-count-noop", {
        "schema": 5, "selectLimit": 9,
        "entries": [
            entry("https://a/one"),
            entry("https://a/two"),
        ],
        "segments": [],
    }))
    cases.append(("select-limit-prefers-largest-set", {
        "schema": 5, "selectLimit": 2, "byteLimit": 10,
        "entries": [
            entry("https://a/one", size=5),
            entry("https://a/two", size=5),
            entry("https://a/three", size=5),
        ],
        "segments": [],
    }))

    # --- sizeResidue dimension ---
    cases.append(("size-residue-basic-match", {
        "schema": 5, "sizeResidue": 0,
        "entries": [
            entry("https://a/one", size=3),
            entry("https://a/two", size=4),
        ],
        "segments": [],
    }))
    cases.append(("size-residue-nonzero", {
        "schema": 5, "sizeResidue": 2,
        "entries": [
            entry("https://a/one", size=3),
            entry("https://a/two", size=4),
            entry("https://a/three", size=5),
        ],
        "segments": [],
    }))
    cases.append(("size-residue-invalid-thirteen", {
        "schema": 5, "sizeResidue": 13,
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("size-residue-invalid-negative", {
        "schema": 5, "sizeResidue": -1,
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("size-residue-invalid-bool", {
        "schema": 5, "sizeResidue": True,
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("size-residue-invalid-float", {
        "schema": 5, "sizeResidue": 2.0,
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("size-residue-invalid-string", {
        "schema": 5, "sizeResidue": "3",
        "entries": [entry("https://a/one")],
        "segments": [],
    }))
    cases.append(("size-residue-zero-valid", {
        "schema": 5, "sizeResidue": 0,
        "entries": [entry("https://a/one", size=13)],
        "segments": [],
    }))
    cases.append(("size-residue-infeasible-selects-none", {
        "schema": 5, "sizeResidue": 7,
        "entries": [
            entry("https://a/one", size=2),
            entry("https://a/two", size=2),
        ],
        "segments": [],
    }))
    cases.append(("size-residue-composes-byte-limit", {
        "schema": 5, "byteLimit": 8, "sizeResidue": 1,
        "entries": [
            entry("https://a/one", size=4),
            entry("https://a/two", size=4),
            entry("https://a/three", size=3),
        ],
        "segments": [],
    }))
    cases.append(("size-and-digest-residue-composed", {
        "schema": 5, "sizeResidue": 0, "digestResidue": 0,
        "entries": [
            entry("https://a/one", size=6, digests={"sha256": "31"}),
            entry("https://a/two", size=7, digests={"sha256": "62"}),
        ],
        "segments": [],
    }))

    # --- tag / allowedTags dimension ---
    cases.append(("tag-valid-in-allowed", {
        "schema": 5, "allowedTags": ["core"],
        "entries": [entry("https://a/one", tag="core")],
        "segments": [],
    }))
    cases.append(("tag-not-in-allowed-drops", {
        "schema": 5, "allowedTags": ["core"],
        "entries": [
            entry("https://a/one", tag="core"),
            entry("https://a/two", tag="extra"),
        ],
        "segments": [],
    }))
    cases.append(("tag-present-no-allowed-accepts-all", {
        "schema": 5,
        "entries": [
            entry("https://a/one", tag="anything"),
            entry("https://a/two", tag="goes"),
        ],
        "segments": [],
    }))
    cases.append(("tag-invalid-uppercase", {
        "schema": 5,
        "entries": [entry("https://a/one", tag="Core")],
        "segments": [],
    }))
    cases.append(("tag-invalid-underscore", {
        "schema": 5,
        "entries": [entry("https://a/one", tag="core_x")],
        "segments": [],
    }))
    cases.append(("tag-invalid-empty", {
        "schema": 5,
        "entries": [entry("https://a/one", tag="")],
        "segments": [],
    }))
    cases.append(("tag-invalid-too-long", {
        "schema": 5,
        "entries": [entry("https://a/one", tag="a" * 17)],
        "segments": [],
    }))
    cases.append(("tag-max-length-valid", {
        "schema": 5,
        "entries": [entry("https://a/one", tag="a" * 16)],
        "segments": [],
    }))
    cases.append(("tag-invalid-bool", {
        "schema": 5,
        "entries": [entry("https://a/one", tag=True)],
        "segments": [],
    }))
    cases.append(("tag-invalid-number", {
        "schema": 5,
        "entries": [entry("https://a/one", tag=7)],
        "segments": [],
    }))
    cases.append(("allowed-tags-invalid-not-list", {
        "schema": 5, "allowedTags": "core",
        "entries": [entry("https://a/one", tag="core")],
        "segments": [],
    }))
    cases.append(("allowed-tags-invalid-duplicate", {
        "schema": 5, "allowedTags": ["core", "core"],
        "entries": [entry("https://a/one", tag="core")],
        "segments": [],
    }))
    cases.append(("allowed-tags-invalid-bad-member", {
        "schema": 5, "allowedTags": ["core", "Bad_Tag"],
        "entries": [entry("https://a/one", tag="core")],
        "segments": [],
    }))
    cases.append(("allowed-tags-empty-drops-all-tagged", {
        "schema": 5, "allowedTags": [],
        "entries": [
            entry("https://a/one", tag="core"),
            entry("https://a/two"),
        ],
        "segments": [],
    }))
    cases.append(("allowed-tags-null-invalid", {
        "schema": 5, "allowedTags": None,
        "entries": [entry("https://a/one", tag="core")],
        "segments": [],
    }))

    # --- composed / interacting dimensions ---
    cases.append(("rank-select-and-tag-composed", {
        "schema": 5, "rankLimit": 3, "selectLimit": 1,
        "allowedTags": ["core"],
        "entries": [
            entry("https://a/one", rank=3, tag="core"),
            entry("https://a/two", rank=1, tag="extra"),
            entry("https://a/three", rank=2, tag="core"),
        ],
        "segments": [],
    }))
    cases.append(("all-dimensions-composed", {
        "schema": 5, "byteLimit": 12, "rankLimit": 4,
        "selectLimit": 2, "sizeResidue": 2,
        "allowedTags": ["core", "beta"],
        "entries": [
            entry("https://a/one", size=4, rank=2, tag="core"),
            entry("https://a/two", size=4, rank=2, tag="beta"),
            entry("https://a/three", size=4, rank=1, tag="extra"),
            entry("https://a/four", size=3, rank=1, tag="core"),
        ],
        "segments": [],
    }))
    cases.append(("dependency-with-rank-and-select-limit", {
        "schema": 5, "rankLimit": 3, "selectLimit": 2,
        "entries": [
            entry("https://a/root", rank=1, requires=[1]),
            entry("https://a/child", rank=1),
            entry("https://a/other", rank=3),
        ],
        "segments": [],
    }))
    cases.append(("dependency-tag-blocks-required", {
        "schema": 5, "allowedTags": ["core"],
        "entries": [
            entry("https://a/root", tag="core", requires=[1]),
            entry("https://a/child", tag="beta"),
        ],
        "segments": [],
    }))
    cases.append(("rank-tag-validation-order-tag-first", {
        "schema": 5,
        "entries": [entry("https://a/one", rank=99, tag="BAD")],
        "segments": [],
    }))
    cases.append(("rank-after-indexbytes-before-requires", {
        "schema": 5,
        "entries": [entry("https://a/one", rank=99, index_bytes=99)],
        "segments": [],
    }))
    cases.append(("tag-drop-reason-verified", {
        "schema": 5, "allowedTags": ["keep"],
        "entries": [
            entry("https://a/one", tag="keep"),
            entry("https://a/two", tag="drop"),
        ],
        "segments": [],
    }))

    # --- poolLimit / poolWeight dimension (pooled cross-capacity budget) ---
    # poolLimit couples size + indexBytes + poolWeight*digestSlots into one
    # budget, so an implementation that checks the three knapsacks
    # independently selects a different set whenever the pool binds.
    cases.append(("pool-limit-binds-to-smaller-set", {
        "schema": 5, "poolWeight": 3, "poolLimit": 20,
        "entries": [
            entry("https://a/big", size=10, index_bytes=5,
                  digests={"sha256": "1"}),
            entry("https://a/many", size=2, index_bytes=2,
                  digests={"sha256": "1", "md5": "1", "sha1": "1"}),
            entry("https://b/one", size=3, index_bytes=1,
                  digests={"sha256": "1"}),
            entry("https://b/two", size=3, index_bytes=1,
                  digests={"sha256": "1"}),
        ],
        "segments": [],
    }))
    cases.append(("pool-limit-zero-blocks-all", {
        "schema": 5, "poolWeight": 1, "poolLimit": 0,
        "entries": [entry("https://a/x")],
        "segments": [],
    }))
    cases.append(("pool-weight-zero-ignores-digest-slots", {
        "schema": 5, "poolWeight": 0, "poolLimit": 5,
        "entries": [
            entry("https://a/x", size=9, index_bytes=1,
                  digests={"sha256": "1"}),
            entry("https://b/y", size=1, index_bytes=1, digests={}),
        ],
        "segments": [],
    }))
    cases.append(("pool-weight-max-amplifies-slots", {
        "schema": 5, "poolWeight": 16, "poolLimit": 7,
        "entries": [
            entry("https://a/x", size=1, index_bytes=1,
                  digests={"sha256": "1"}),
            entry("https://b/y", size=1, index_bytes=1,
                  digests={"sha256": "1", "md5": "1"}),
            entry("https://c/z", size=2, index_bytes=1,
                  digests={"sha256": "1"}),
        ],
        "segments": [],
    }))
    cases.append(("pool-limit-invalid-negative", {
        "schema": 5, "poolLimit": -1,
        "entries": [entry("https://a/x")],
        "segments": [],
    }))
    cases.append(("pool-limit-invalid-bool", {
        "schema": 5, "poolLimit": True,
        "entries": [entry("https://a/x")],
        "segments": [],
    }))
    cases.append(("pool-limit-invalid-string", {
        "schema": 5, "poolLimit": "20",
        "entries": [entry("https://a/x")],
        "segments": [],
    }))
    cases.append(("pool-weight-invalid-negative", {
        "schema": 5, "poolWeight": -1, "poolLimit": 40,
        "entries": [entry("https://a/x")],
        "segments": [],
    }))
    cases.append(("pool-weight-invalid-zero", {
        "schema": 5, "poolWeight": 0, "poolLimit": 40,
        "entries": [entry("https://a/x")],
        "segments": [],
    }))
    cases.append(("pool-weight-invalid-bool", {
        "schema": 5, "poolWeight": True, "poolLimit": 40,
        "entries": [entry("https://a/x")],
        "segments": [],
    }))
    cases.append(("pool-limit-missing-no-constraint", {
        "schema": 5,
        "entries": [
            entry("https://a/x", size=1024, index_bytes=16,
                  digests={"sha256": "1", "md5": "1", "sha1": "1",
                           "blake2": "1"}),
        ],
        "segments": [],
    }))
    cases.append(("pool-limit-with-group-pages", {
        "schema": 5, "poolWeight": 2, "poolLimit": 12,
        "entries": [
            entry("https://a/x", size=3, index_bytes=2, index_group=1,
                  digests={"sha256": "1"}),
            entry("https://a/y", size=3, index_bytes=2, index_group=2,
                  digests={"sha256": "1"}),
            entry("https://b/z", size=2, index_bytes=1, index_group=1,
                  digests={"sha256": "1"}),
        ],
        "segments": [],
    }))
    cases.append(("pool-limit-with-rank-and-select", {
        "schema": 5, "poolWeight": 1, "poolLimit": 10,
        "rankLimit": 3, "selectLimit": 2,
        "entries": [
            entry("https://a/x", size=4, index_bytes=2, rank=2,
                  digests={"sha256": "1"}),
            entry("https://b/y", size=2, index_bytes=1, rank=1,
                  digests={"sha256": "1"}),
            entry("https://c/z", size=2, index_bytes=1, rank=1,
                  digests={"sha256": "1"}),
        ],
        "segments": [],
    }))
    cases.append(("pool-limit-with-digest-residue", {
        "schema": 5, "poolWeight": 2, "poolLimit": 14, "digestResidue": 2,
        "entries": [
            entry("https://a/x", size=3, index_bytes=1,
                  digests={"sha256": "1"}),
            entry("https://b/y", size=3, index_bytes=1,
                  digests={"sha256": "1"}),
            entry("https://c/z", size=2, index_bytes=1,
                  digests={"sha256": "1", "md5": "1"}),
        ],
        "segments": [],
    }))

    for label, document in cases:
        if label != "budget-missing" and isinstance(document, dict):
            document.setdefault("byteLimit", 1024)
        if label != "index-budget-missing" and isinstance(document, dict):
            document.setdefault("indexLimit", 16)
        if label != "digest-limit-missing" and isinstance(document, dict):
            document.setdefault("digestLimit", 4)

    return cases
