"""Regenerate fingerprints after independent checks of the expected answers.

Run from the task root:  python3 tests/generate.py
"""
import copy
import importlib.util
import json
import sys
from pathlib import Path

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import oracle  # noqa: E402
from cases import held_out, public_sample  # noqa: E402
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
        "entries": {"total": "1", "bytes": "1", "byError": {}},
        "digests": {"total": "1", "byAlgorithm": {"sha256": "1"}},
        "checksum": "1",
    }

    checks["schema-low"] = {
        "status": 3,
        "log": ["schema=invalid"],
        "errors": ["bad-schema"],
        "entries": {"total": "1", "bytes": "1", "byError": {}},
        "digests": {"total": "1", "byAlgorithm": {"sha256": "1"}},
        "checksum": str(10 * 1009 + 1),
    }

    checks["root-list"] = {
        "status": 3,
        "log": ["schema=invalid"],
        "errors": ["invalid-root"],
        "entries": {"total": "0", "bytes": "0", "byError": {}},
        "digests": {"total": "0", "byAlgorithm": {}},
        "checksum": str(len("invalid-root") * 1009),
    }

    checks["segment-prefix-conflict"] = {
        "status": 0,
        "log": ["schema=4", "entry-0"],
        "errors": ["no-entries", "segment-URI-prefix"],
        "entries": {
            "total": "0", "bytes": "0",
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
            "total": "0", "bytes": "0",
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
    assert log_case["digests"] == {"total": "0", "byAlgorithm": {}}

    stress = reports["stress-16000"]
    dropped = 16
    kept = 1024
    total = kept
    assert stress["entries"]["total"] == str(kept)
    assert stress["entries"]["bytes"] == str(kept)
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
    assert indexed["entries"]["total"] == "1024"
    assert indexed["entries"]["bytes"] == "1024"
    assert indexed["entries"]["byError"] == {"entry-not-selected": "48976"}
    assert indexed["digests"]["total"] == "1024"
    assert indexed["digests"]["byAlgorithm"] == {"sha256": "1024"}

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
    assert prefix_stress["entries"]["total"] == "1024"
    assert prefix_stress["entries"]["bytes"] == "1024"
    assert prefix_stress["entries"]["byError"] == {
        "entry-not-selected": "46976",
    }

    dense = reports["budget-dp-stress"]
    assert dense["entries"]["total"] == "290"
    assert dense["entries"]["bytes"] == "1022"
    assert dense["entries"]["byError"] == {"entry-not-selected": "48910"}

    schema = reports["invalid-schema-keeps-entries"]
    assert schema["status"] == 3
    assert schema["errors"] == ["bad-schema"]
    assert schema["entries"]["total"] == "1"
    assert schema["digests"]["total"] == "7"

    unicode_case = reports["unicode-valid"]
    assert unicode_case["entries"]["total"] == "0"
    assert unicode_case["entries"]["byError"] == {"segment-URI-prefix": "1"}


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

    sample = oracle.report(copy.deepcopy(public_sample()))
    assert sample == reference.build_report(copy.deepcopy(public_sample()))
    assert sample["status"] == 0
    assert sample["entries"]["total"] == "2"
    assert sample["entries"]["bytes"] == "3"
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
