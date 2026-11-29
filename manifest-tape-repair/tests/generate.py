"""Regenerate fingerprints after independent checks of the expected answers.

Run from the task root:  python3 tests/generate.py
"""
import copy
import importlib.util
import json
import random
import sys
from pathlib import Path

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import oracle  # noqa: E402
from cases import entry, held_out, public_sample  # noqa: E402
from fingerprint import fingerprint  # noqa: E402


def load_reference():
    path = HERE.parent / "solution" / "reference.py"
    spec = importlib.util.spec_from_file_location("tape_reference", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact_checks():
    """Small reports worked out by hand from the public contract."""
    checks = {}

    checks["valid-minimal"] = {
        "status": 0,
        "log": ["schema=3"],
        "errors": [],
        "entries": {
            "total": "1", "bytes": "1", "indexBytes": "1",
            "digestSlots": "1", "byError": {},
        },
        "digests": {"total": "1", "byAlgorithm": {"sha256": "1"}},
        "checksum": "1",
    }

    checks["schema-low"] = {
        "status": 3,
        "log": ["schema=invalid"],
        "errors": ["bad-schema"],
        "entries": {
            "total": "1", "bytes": "1", "indexBytes": "1",
            "digestSlots": "1", "byError": {},
        },
        "digests": {"total": "1", "byAlgorithm": {"sha256": "1"}},
        "checksum": str(10 * 1009 + 1),
    }

    checks["root-list"] = {
        "status": 3,
        "log": ["schema=invalid"],
        "errors": ["invalid-root"],
        "entries": {
            "total": "0", "bytes": "0", "indexBytes": "0",
            "digestSlots": "0", "byError": {},
        },
        "digests": {"total": "0", "byAlgorithm": {}},
        "checksum": str(len("invalid-root") * 1009),
    }

    checks["segment-prefix-conflict"] = {
        "status": 0,
        "log": ["schema=4", "entry-0"],
        "errors": ["no-entries", "segment-URI-prefix"],
        "entries": {
            "total": "0", "bytes": "0", "indexBytes": "0",
            "digestSlots": "0",
            "byError": {"segment-URI-prefix": "1"},
        },
        "digests": {"total": "0", "byAlgorithm": {}},
        "checksum": str((len("no-entries") + len("segment-URI-prefix")) * 1009),
    }

    checks["entry-digests-leading-zero"] = {
        "status": 0,
        "log": ["schema=4", "entry-0"],
        "errors": ["bad-digests", "no-entries"],
        "entries": {
            "total": "0", "bytes": "0", "indexBytes": "0",
            "digestSlots": "0",
            "byError": {"bad-digests": "1"},
        },
        "digests": {"total": "0", "byAlgorithm": {}},
        "checksum": str((len("bad-digests") + len("no-entries")) * 1009),
    }

    return checks


def invariant_checks(reports):
    """Independent arithmetic and structural checks on selected large cases."""
    log_case = reports["log-cap-40002"]
    assert log_case["log"][0] == "schema=4"
    assert len(log_case["log"]) == 40001, len(log_case["log"])
    assert log_case["log"][1] == "entry-0"
    assert log_case["log"][-1] == "entry-39999"
    assert log_case["entries"]["byError"] == {"bad-entry-URI": "40002"}
    assert log_case["entries"]["total"] == "0"
    assert log_case["entries"]["bytes"] == "0"
    assert log_case["entries"]["indexBytes"] == "0"
    assert log_case["digests"] == {"total": "0", "byAlgorithm": {}}

    stress = reports["stress-16000"]
    dropped = 16
    kept = 4
    total = kept
    assert stress["entries"]["total"] == str(kept)
    assert stress["entries"]["bytes"] == str(kept)
    assert stress["entries"]["indexBytes"] == str(kept)
    assert stress["entries"]["digestSlots"] == str(kept)
    assert stress["entries"]["byError"] == {
        "entry-not-selected": str(16000 - dropped - kept),
        "segment-URI-prefix": str(dropped),
    }
    assert stress["digests"]["total"] == str(total)
    assert stress["digests"]["byAlgorithm"] == {"sha256": str(total)}
    assert stress["checksum"] == str(
        sum(len(item) for item in stress["errors"]) * 1009 + total % (1 << 64)
    )

    large = reports["large-digests"]
    total = (2**63 - 1) + 2**64 + (2**64 + 12345)
    assert large["digests"]["total"] == str(total)
    assert large["digests"]["byAlgorithm"]["sha256"] == str(2**63 - 1)
    assert large["digests"]["byAlgorithm"]["md5"] == str(2**64)
    assert large["digests"]["byAlgorithm"]["crc32"] == str(2**64 + 12345)
    assert large["checksum"] == str(total % (1 << 64))

    arbitrary = reports["arbitrary-precision-digest"]
    huge_value = "1" + "0" * 5000 + "7"
    assert arbitrary["digests"]["total"] == huge_value
    assert arbitrary["digests"]["byAlgorithm"] == {"sha256": huge_value}
    assert arbitrary["checksum"] == str(int(huge_value) % (1 << 64))

    indexed = reports["prefix-index-stress"]
    assert indexed["entries"]["total"] == "4"
    assert indexed["entries"]["bytes"] == "4"
    assert indexed["entries"]["indexBytes"] == "4"
    assert indexed["entries"]["digestSlots"] == "4"
    assert indexed["entries"]["byError"] == {"entry-not-selected": "49996"}
    assert indexed["digests"]["total"] == "4"
    assert indexed["digests"]["byAlgorithm"] == {"sha256": "4"}

    descendants = reports["prefix-select-descendants"]
    assert descendants["entries"]["total"] == "3"
    assert descendants["entries"]["byError"] == {"entry-not-selected": "1"}
    assert descendants["log"] == ["schema=4", "entry-0"]
    assert descendants["digests"]["total"] == "3"

    tied = reports["prefix-select-tie-parent"]
    assert tied["entries"]["total"] == "1"
    assert tied["entries"]["byError"] == {"entry-not-selected": "1"}
    assert tied["digests"]["total"] == "1"

    duplicate = reports["prefix-duplicate-base"]
    assert duplicate["entries"]["total"] == "1"
    assert duplicate["entries"]["byError"] == {"entry-not-selected": "1"}
    assert duplicate["digests"]["total"] == "11"

    duplicate_size = reports["prefix-duplicate-size"]
    assert duplicate_size["entries"]["total"] == "1"
    assert duplicate_size["entries"]["bytes"] == "1"
    assert duplicate_size["entries"]["indexBytes"] == "1"
    assert duplicate_size["entries"]["digestSlots"] == "1"
    assert duplicate_size["digests"]["total"] == "22"

    min_bytes = reports["budget-min-bytes"]
    assert min_bytes["entries"]["total"] == "2"
    assert min_bytes["entries"]["bytes"] == "4"
    assert min_bytes["digests"]["total"] == "70"

    tree_budget = reports["prefix-budget-choice"]
    assert tree_budget["entries"]["total"] == "2"
    assert tree_budget["entries"]["bytes"] == "4"
    assert tree_budget["digests"]["total"] == "5"

    cheaper = reports["prefix-tie-smaller-descendant"]
    assert cheaper["entries"]["total"] == "1"
    assert cheaper["entries"]["bytes"] == "1"
    assert cheaper["digests"]["total"] == "22"

    equal_size = reports["prefix-tie-equal-size-parent"]
    assert equal_size["entries"]["total"] == "1"
    assert equal_size["entries"]["bytes"] == "2"
    assert equal_size["digests"]["total"] == "11"

    sibling = reports["budget-sibling-stable-tie"]
    assert sibling["entries"]["total"] == "1"
    assert sibling["entries"]["bytes"] == "1"
    assert sibling["digests"]["total"] == "80"

    nested = reports["prefix-nested-optimum"]
    assert nested["entries"]["total"] == "3"
    assert nested["entries"]["byError"] == {"entry-not-selected": "2"}

    prefix_stress = reports["prefix-selection-stress"]
    assert prefix_stress["entries"]["total"] == "4"
    assert prefix_stress["entries"]["bytes"] == "4"
    assert prefix_stress["entries"]["indexBytes"] == "4"
    assert prefix_stress["entries"]["digestSlots"] == "4"
    assert prefix_stress["entries"]["byError"] == {"entry-not-selected": "47996"}

    dense = reports["budget-dp-stress"]
    assert dense["entries"]["total"] == "4"
    assert dense["entries"]["bytes"] == "52"
    assert dense["entries"]["indexBytes"] == "16"
    assert dense["entries"]["digestSlots"] == "4"
    assert dense["entries"]["byError"] == {"entry-not-selected": "6146"}

    two_resource = reports["two-resource-choice"]
    assert two_resource["entries"]["total"] == "2"
    assert two_resource["entries"]["bytes"] == "5"
    assert two_resource["entries"]["indexBytes"] == "3"

    duplicate_alternatives = reports["duplicate-base-resource-alternatives"]
    assert duplicate_alternatives["entries"]["total"] == "2"
    assert duplicate_alternatives["entries"]["bytes"] == "5"
    assert duplicate_alternatives["entries"]["indexBytes"] == "2"
    assert duplicate_alternatives["digests"]["total"] == "55"

    tie_index = reports["tie-smaller-indexBytes"]
    assert tie_index["entries"]["total"] == "2"
    assert tie_index["entries"]["bytes"] == "4"
    assert tie_index["entries"]["indexBytes"] == "2"
    assert tie_index["entries"]["digestSlots"] == "2"

    digest_choice = reports["digest-slot-selection"]
    assert digest_choice["entries"]["total"] == "3"
    assert digest_choice["entries"]["digestSlots"] == "3"
    assert digest_choice["digests"]["total"] == "12"

    tie_digest = reports["tie-fewer-digest-slots"]
    assert tie_digest["entries"]["total"] == "2"
    assert tie_digest["entries"]["bytes"] == "4"
    assert tie_digest["entries"]["indexBytes"] == "2"
    assert tie_digest["entries"]["digestSlots"] == "2"
    assert tie_digest["digests"]["total"] == "7"

    group_overhead = reports["index-group-page-overhead"]
    assert group_overhead["entries"]["total"] == "3"
    assert group_overhead["entries"]["indexBytes"] == "4"
    assert group_overhead["entries"]["digestSlots"] == "3"

    group_tie = reports["index-group-mask-tie"]
    assert group_tie["entries"]["total"] == "4"
    assert group_tie["entries"]["indexBytes"] == "5"
    assert group_tie["digests"]["total"] == "10"

    for label in (
        "index-group-invalid-bool",
        "index-group-invalid-float",
        "index-group-out-of-range",
        "index-group-null",
    ):
        assert reports[label]["entries"]["byError"] == {"bad-indexGroup": "1"}

    grouped_dependency = reports["dependency-shared-index-group"]
    assert grouped_dependency["entries"]["total"] == "2"
    assert grouped_dependency["entries"]["indexBytes"] == "3"

    residue_pair = reports["digest-residue-selects-pair"]
    assert residue_pair["entries"]["total"] == "2"
    assert residue_pair["digests"]["total"] == "3"

    residue_dependency = reports["digest-residue-with-dependency-and-group"]
    assert residue_dependency["entries"]["total"] == "2"
    assert residue_dependency["entries"]["indexBytes"] == "3"
    assert residue_dependency["digests"]["total"] == "10"

    residue_arbitrary = reports["digest-residue-arbitrary-precision"]
    assert residue_arbitrary["entries"]["total"] == "1"
    assert residue_arbitrary["digests"]["total"] == "1" + "0" * 5000 + "7"

    for label in (
        "digest-residue-invalid-bool",
        "digest-residue-invalid-float",
        "digest-residue-out-of-range",
        "digest-residue-null",
    ):
        report = reports[label]
        assert report["errors"] == [
            "entry-not-selected", "invalid-digestResidue", "no-entries",
        ]
        assert report["entries"]["total"] == "0"
        assert report["entries"]["byError"] == {"entry-not-selected": "1"}

    dependency_choice = reports["dependency-closure-resource-choice"]
    assert dependency_choice["entries"]["total"] == "2"
    assert dependency_choice["entries"]["bytes"] == "2"
    assert dependency_choice["entries"]["byError"] == {
        "entry-not-selected": "1",
    }

    dependency_conflict = reports["dependency-prefix-conflict"]
    assert dependency_conflict["entries"]["total"] == "3"
    assert dependency_conflict["entries"]["byError"] == {
        "entry-not-selected": "1",
    }

    invalid_dependency = reports["dependency-invalid-target"]
    assert invalid_dependency["entries"]["total"] == "1"
    assert invalid_dependency["entries"]["byError"] == {
        "bad-size": "1",
        "entry-not-selected": "1",
    }

    dependency_cycle = reports["dependency-cycle"]
    assert dependency_cycle["entries"]["total"] == "3"
    assert dependency_cycle["entries"]["byError"] == {}

    dependency_tie = reports["dependency-lexicographic-tie"]
    assert dependency_tie["entries"]["total"] == "2"
    assert dependency_tie["entries"]["bytes"] == "2"

    dependency_boundary = reports["dependency-input-boundary"]
    assert dependency_boundary["entries"]["total"] == "2"
    assert dependency_boundary["entries"]["byError"] == {
        "bad-entry-URI": "22",
    }

    dependency_oversized = reports["dependency-input-too-large"]
    assert dependency_oversized["entries"]["total"] == "4"
    assert dependency_oversized["entries"]["byError"] == {
        "bad-requires": "1",
        "entry-not-selected": "20",
    }

    grouped_stress = reports["shared-index-group-cross-trie-stress"]
    assert grouped_stress["entries"]["total"] == "4"
    assert grouped_stress["entries"]["bytes"] == "4"
    assert grouped_stress["entries"]["indexBytes"] == "6"
    assert grouped_stress["entries"]["digestSlots"] == "4"
    assert grouped_stress["entries"]["byError"] == {
        "entry-not-selected": "508",
    }

    grouped_max = reports["shared-index-group-max-entry-stress"]
    assert grouped_max["entries"]["total"] == "4"
    assert grouped_max["entries"]["bytes"] == "4"
    assert grouped_max["entries"]["indexBytes"] == "6"
    assert grouped_max["entries"]["digestSlots"] == "4"
    assert grouped_max["entries"]["byError"] == {
        "entry-not-selected": "49996",
    }

    residue_max = reports["digest-residue-grouped-max-entry-stress"]
    assert residue_max["entries"]["total"] == "4"
    assert residue_max["entries"]["indexBytes"] == "6"
    assert residue_max["digests"]["total"] == "20"
    assert residue_max["entries"]["byError"] == {
        "entry-not-selected": "49996",
    }

    schema = reports["invalid-schema-keeps-entries"]
    assert schema["status"] == 3
    assert schema["errors"] == ["bad-schema"]
    assert schema["entries"]["total"] == "1"
    assert schema["digests"]["total"] == "7"

    unicode_case = reports["unicode-valid"]
    assert unicode_case["entries"]["total"] == "0"
    assert unicode_case["entries"]["byError"] == {"segment-URI-prefix": "1"}


def randomized_dependency_checks(reference):
    """Compare the exact selector with the independent exhaustive oracle."""
    generator = random.Random(73129)
    for trial in range(100):
        count = generator.randint(2, 9)
        entries = []
        for index in range(count):
            entry_requires = (
                [count - 1]
                if index == 0
                else [
                    required
                    for required in range(count)
                    if generator.random() < 0.15
                ]
            )
            item = entry(
                uri=(
                    f"https://random.example/group{generator.randrange(4)}"
                    f"/node{generator.randrange(6)}"
                ),
                size=generator.randint(1, 7),
                index_bytes=generator.randint(1, 4),
                requires=entry_requires,
                index_group=generator.choice([None, 0, 1, 2]),
            )
            if generator.random() < 0.08:
                item["size"] = 1025
            if generator.random() < 0.4:
                item["rank"] = generator.randint(1, 8)
            if generator.random() < 0.4:
                item["tag"] = generator.choice(["core", "extra", "beta"])
            entries.append(item)
        document = {
            "schema": 5,
            "byteLimit": generator.randint(0, 20),
            "indexLimit": generator.randint(0, 12),
            "digestLimit": generator.randint(0, 4),
            "entries": entries,
            "segments": [],
        }
        if trial % 2 == 0:
            document["digestResidue"] = generator.randrange(31)
        if trial % 3 == 0:
            document["sizeResidue"] = generator.randrange(13)
        if trial % 4 == 0:
            document["rankLimit"] = generator.randint(0, 16)
        if trial % 5 == 0:
            document["selectLimit"] = generator.randint(0, 6)
        if trial % 6 == 0:
            document["allowedTags"] = generator.choice(
                [["core"], ["core", "extra"], ["beta"], ["core", "extra", "beta"]]
            )
        if trial % 3 == 1:
            document["poolWeight"] = generator.choice([0, 1, 2, 3, 16])
            document["poolLimit"] = generator.randint(0, 40)
        expected = oracle.report(copy.deepcopy(document))
        shipped = reference.build_report(copy.deepcopy(document))
        assert expected == shipped, f"dependency selector mismatch on trial {trial}"


def randomized_group_checks(reference):
    """Check grouped trie selection against exhaustive small-instance search."""
    generator = random.Random(48017)
    bases = (
        "https://random.example/a",
        "https://random.example/a/child",
        "https://random.example/a/sibling",
        "https://random.example/b",
        "https://random.example/b/child",
        "https://random.example/c",
    )
    for trial in range(120):
        count = generator.randint(4, 10)
        document_entries = []
        for index in range(count):
            group = 0 if index == 0 else generator.choice([None, 0, 1, 2, 3])
            item = entry(
                uri=generator.choice(bases),
                digests={f"alg{index:02d}": str(1 << index)},
                size=generator.randint(1, 8),
                index_bytes=generator.randint(1, 4),
                index_group=group,
            )
            if generator.random() < 0.4:
                item["rank"] = generator.randint(1, 8)
            if generator.random() < 0.4:
                item["tag"] = generator.choice(["core", "extra", "beta"])
            document_entries.append(item)
        document = {
            "schema": 5,
            "byteLimit": generator.randint(1, 20),
            "indexLimit": generator.randint(1, 16),
            "digestLimit": generator.randint(1, 4),
            "entries": document_entries,
            "segments": [],
        }
        if trial % 3:
            document["digestResidue"] = generator.randrange(31)
        if trial % 4 == 0:
            document["sizeResidue"] = generator.randrange(13)
        if trial % 5 == 0:
            document["rankLimit"] = generator.randint(0, 20)
        if trial % 7 == 0:
            document["selectLimit"] = generator.randint(0, 8)
        if trial % 6 == 0:
            document["allowedTags"] = generator.choice(
                [["core"], ["core", "extra"], ["beta"], ["core", "extra", "beta"]]
            )
        if trial % 3 == 1:
            document["poolWeight"] = generator.choice([0, 1, 2, 3, 16])
            document["poolLimit"] = generator.randint(0, 40)
        expected = oracle.report(copy.deepcopy(document))
        shipped = reference.build_report(copy.deepcopy(document))
        assert expected == shipped, f"grouped implementations disagree on trial {trial}"

        best_score = None
        for mask in range(1 << count):
            indices = [index for index in range(count) if mask & (1 << index)]
            chosen = [document_entries[index] for index in indices]
            bases_used = [item["uri"].rstrip("/") for item in chosen]
            if any(
                left == right
                or left.startswith(right + "/")
                or right.startswith(left + "/")
                for position, left in enumerate(bases_used)
                for right in bases_used[position + 1:]
            ):
                continue
            size = sum(item["size"] for item in chosen)
            groups = {
                item["indexGroup"]
                for item in chosen
                if "indexGroup" in item
            }
            index_bytes = (
                sum(item["indexBytes"] for item in chosen) + len(groups)
            )
            digest_slots = sum(len(item["digests"]) for item in chosen)
            digest_residue = sum(
                int(value)
                for item in chosen
                for value in item["digests"].values()
            ) % 31
            size_residue = size % 13
            rank_total = sum(item.get("rank", 0) for item in chosen)
            if any(
                "tag" in item
                and "allowedTags" in document
                and item["tag"] not in document["allowedTags"]
                for item in chosen
            ):
                continue
            if (
                size > document["byteLimit"]
                or index_bytes > document["indexLimit"]
                or digest_slots > document["digestLimit"]
                or (
                    "digestResidue" in document
                    and digest_residue != document["digestResidue"]
                )
                or (
                    "sizeResidue" in document
                    and size_residue != document["sizeResidue"]
                )
                or (
                    "rankLimit" in document
                    and rank_total > document["rankLimit"]
                )
                or (
                    "selectLimit" in document
                    and len(chosen) > document["selectLimit"]
                )
                or (
                    "poolLimit" in document
                    and (
                        size
                        + index_bytes
                        + document.get("poolWeight", 1) * digest_slots
                    )
                    > document["poolLimit"]
                )
            ):
                continue
            score = (
                len(chosen),
                -size,
                -index_bytes,
                -digest_slots,
                -sum(1 << group for group in groups),
                -rank_total,
            )
            if best_score is None or score > best_score:
                best_score = score

        report = shipped
        chosen_indices = [
            index for index in range(count)
            if f"alg{index:02d}" in report["digests"]["byAlgorithm"]
        ]
        chosen = [document_entries[index] for index in chosen_indices]
        selected_groups = {
            item["indexGroup"]
            for item in chosen
            if "indexGroup" in item
        }
        actual_score = (
            len(chosen),
            -sum(item["size"] for item in chosen),
            -(
                sum(item["indexBytes"] for item in chosen)
                + len(selected_groups)
            ),
            -sum(len(item["digests"]) for item in chosen),
            -sum(1 << group for group in selected_groups),
            -sum(item.get("rank", 0) for item in chosen),
        )
        if best_score is None:
            assert not chosen, f"unexpected selection on infeasible trial {trial}"
        else:
            assert actual_score == best_score, f"grouped optimum mismatch on trial {trial}"


def run():
    cases = dict(held_out())
    reference = load_reference()
    reports = {}
    for label, data in cases.items():
        expected = oracle.report(copy.deepcopy(data))
        shipped = reference.build_report(copy.deepcopy(data))
        assert expected == shipped, f"implementations disagree on {label}"
        reports[label] = expected

    for label, wanted in exact_checks().items():
        assert reports[label] == wanted, (label, reports[label], wanted)
    invariant_checks(reports)
    randomized_dependency_checks(reference)
    randomized_group_checks(reference)

    sample = oracle.report(copy.deepcopy(public_sample()))
    assert sample == reference.build_report(copy.deepcopy(public_sample()))
    assert sample["status"] == 0
    assert sample["entries"]["total"] == "2"
    assert sample["entries"]["bytes"] == "3"
    assert sample["entries"]["indexBytes"] == "4"
    assert sample["entries"]["digestSlots"] == "3"
    assert sample["digests"]["total"] == "7777777766"

    digests = {label: fingerprint(report) for label, report in reports.items()}
    (HERE / "expected_sha256.json").write_text(
        json.dumps(digests, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (HERE / "samples_expected.json").write_text(
        json.dumps({"sample.json": sample}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {len(digests)} fingerprints and 1 sample answer")


if __name__ == "__main__":
    run()
