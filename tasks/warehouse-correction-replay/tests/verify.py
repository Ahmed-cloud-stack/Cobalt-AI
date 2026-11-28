"""Evaluate the public contract in fresh, resource-limited CLI processes."""
from difflib import unified_diff
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile

from cases import accumulated_stock, archived_cases, archived_ladder, archived_small, copy_cases, copy_stress, direct_copy, drift_resets, adjustment_stress, branches, comb_stress, direct, direct_branches, distinct_skus, erase_stress, permuted_epochs, phase_stress, wide_encoded_epochs, small


APP = Path("/app/replay.py")
HERE = Path(__file__).resolve().parent


def limit():
    bound = 128 * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (bound, bound))
    if os.getuid() == 0:
        os.setgroups([])
        os.setgid(65534)
        os.setuid(65534)


def compare(path, expected):
    try:
        output = json.loads(path.read_text())
    except (OSError, ValueError):
        return "missing or invalid JSON"
    if not isinstance(output, list) or len(output) != len(expected):
        return "wrong request count"
    for i, (actual, wanted) in enumerate(zip(output, expected)):
        if (not isinstance(actual, list) or len(actual) != len(wanted)
                or any(type(value) is not int for value in actual) or actual != wanted):
            return f"request {i}: got {actual!r}, expected {wanted!r}"[:240]
    return None


def check(document, expected):
    with tempfile.TemporaryDirectory(prefix="warehouse-") as folder:
        directory = Path(folder)
        directory.chmod(0o755)
        source, output = directory / "input.json", directory / "output.json"
        source.write_text(json.dumps(document, separators=(",", ":")))
        source.chmod(0o444)
        output.touch()
        output.chmod(0o666)
        try:
            run = subprocess.run([sys.executable, "-I", "-S", str(APP), str(source), str(output)],
                                 cwd=directory, preexec_fn=limit, timeout=20, capture_output=True, text=True)
        except subprocess.TimeoutExpired:
            return "20-second limit exceeded"
        if run.returncode:
            tail = run.stderr.splitlines()[-1:] or ["no stderr"]
            return f"exit {run.returncode}: {tail[0][:140]}"
        return compare(output, expected)


def main():
    results = []
    def note(name, problem):
        results.append(problem is None)
        print(f"{name}: {problem or 'PASS'}", flush=True)

    old = (HERE / "original.py.txt").read_text().splitlines()
    new = APP.read_text().splitlines()
    patch = list(unified_diff(old, new, n=0))[2:]
    lines = sum(item.startswith(("+", "-")) for item in patch)
    note("patch", None if lines <= 343 else f"{lines}/343 lines")
    sample = json.loads(Path("/app/sample.json").read_text())
    note("sample", compare(Path("/app/output/sample.json"), archived_small(sample)))
    for name, document in small():
        note(name, check(document, direct(document)))
    for name, document in branches():
        note(name, check(document, direct_branches(document)))
    for name, document in copy_cases():
        note(name, check(document, direct_copy(document)))
    for name, document in archived_cases():
        note(name, check(document, archived_small(document)))
    for name, case in (("phase-ledger-120000", phase_stress), ("overwrite-120000", erase_stress), ("distinct-skus-120000", distinct_skus), ("branch-comb-40000", comb_stress), ("adjustment-branches-40000", adjustment_stress),
                       ("accumulated-stock-40000", accumulated_stock), ("shifted-copies-20000", copy_stress), ("archived-ladder-12000", archived_ladder),
                       ("drift-resets-12000", drift_resets), ("permuted-epochs-120000", permuted_epochs),
                       ("wide-encoded-epochs-120000", wide_encoded_epochs)):
        document, expected = case()
        note(name, check(document, expected))
    print(f"{sum(results)}/{len(results)} checks passed", flush=True)
    return int(not all(results))


if __name__ == "__main__":
    sys.exit(main())
