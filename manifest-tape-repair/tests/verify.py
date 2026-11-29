"""Grade the submitted CLI against the frozen input suite."""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from cases import held_out  # noqa: E402
from fingerprint import fingerprint  # noqa: E402
CASE_TIMEOUT = 60
ADDRESS_LIMIT = 4096 * 1024 * 1024


def constrain():
    resource.setrlimit(resource.RLIMIT_AS, (ADDRESS_LIMIT, ADDRESS_LIMIT))
    if os.getuid() == 0:
        os.setgroups([])
        os.setgid(65534)
        os.setuid(65534)


def attempt(program, data, expected):
    with tempfile.TemporaryDirectory(prefix="tape-repair-") as scratch:
        folder = Path(scratch)
        folder.chmod(0o755)
        output_dir = folder / "result"
        output_dir.mkdir()
        output_dir.chmod(0o777)
        source = folder / "input.json"
        source.write_text(
            json.dumps(data, separators=(",", ":"), ensure_ascii=False),
            encoding="utf-8",
        )
        source.chmod(0o444)
        output = output_dir / "output.json"
        output.touch()
        output.chmod(0o666)
        try:
            outcome = subprocess.run(
                [sys.executable, "-I", "-S", str(program), str(source), str(output)],
                cwd=folder,
                preexec_fn=constrain,
                timeout=CASE_TIMEOUT,
                capture_output=True,
                text=True,
            )
        except subprocess.TimeoutExpired:
            return f"{CASE_TIMEOUT}-second limit exceeded"
        if outcome.returncode:
            detail = outcome.stderr.strip().splitlines()[-1:] or ["no stderr"]
            return f"exit {outcome.returncode}: {detail[0][:240]}"
        try:
            answer = json.loads(output.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            return f"missing or invalid JSON: {exc}"
        if fingerprint(answer) != expected:
            return "incorrect output structure or values"
    return None


def main():
    program = Path(sys.argv[1] if len(sys.argv) == 2 else "/app/tape_repair.py").resolve()
    if not program.is_file():
        print(f"missing program: {program}", flush=True)
        return 1

    expected = json.loads((HERE / "expected_sha256.json").read_text(encoding="utf-8"))
    samples = json.loads((HERE / "samples_expected.json").read_text(encoding="utf-8"))
    cases = dict(held_out())
    if set(expected) != set(cases):
        print("suite fingerprint mismatch", flush=True)
        return 1

    failures = 0
    sample_path = program.parent / "output" / "sample.json"
    try:
        produced = json.loads(sample_path.read_text(encoding="utf-8"))
        sample_ok = fingerprint(produced) == fingerprint(samples["sample.json"])
    except (OSError, UnicodeError, ValueError):
        sample_ok = False
    print(f"sample artifact: {'PASS' if sample_ok else 'FAIL'}", flush=True)
    failures += int(not sample_ok)

    for label, data in cases.items():
        started = time.monotonic()
        issue = attempt(program, data, expected[label])
        print(
            f"{label}: {issue or 'PASS'} ({time.monotonic() - started:.2f}s)",
            flush=True,
        )
        failures += int(issue is not None)

    total = len(cases) + 1
    print(f"{total - failures}/{total} checks passed", flush=True)
    return int(failures != 0)


if __name__ == "__main__":
    sys.exit(main())
