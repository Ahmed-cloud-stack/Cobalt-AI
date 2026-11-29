"""Grade the repaired absorbing-DAG command against independent exact cases."""
from difflib import unified_diff
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time

from cases import exact_output, large_cases, small_cases

HERE = Path(__file__).resolve().parent

def constrain():
    limit = 256 * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    if os.getuid() == 0:
        os.setgroups([]); os.setgid(65534); os.setuid(65534)

def check(program, data, expected):
    with tempfile.TemporaryDirectory(prefix="dag-audit-") as work:
        root = Path(work); root.chmod(0o755)
        source, output = root / "input.json", root / "output.json"
        source.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        source.chmod(0o444); output.touch(mode=0o666); output.chmod(0o666)
        try:
            ran = subprocess.run([sys.executable, "-I", "-S", str(program), str(source), str(output)],
                cwd=root, preexec_fn=constrain, timeout=20, capture_output=True, text=True)
        except subprocess.TimeoutExpired:
            return "20-second limit exceeded"
        if ran.returncode:
            detail = ran.stderr.strip().splitlines()[-1:] or ["no stderr"]
            return f"exit {ran.returncode}: {detail[0][:220]}"
        try:
            actual = json.loads(output.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return f"missing or invalid JSON: {exc}"
        return None if actual == expected else "incorrect exact audit or output structure"

def main():
    program = Path(sys.argv[1] if len(sys.argv) == 2 else "/app/dag_audit.py").resolve()
    before = (HERE / "original.py.txt").read_text(encoding="utf-8").splitlines()
    after = program.read_text(encoding="utf-8").splitlines()
    changes = sum(line[:1] in ("+", "-") for line in list(unified_diff(before, after, n=0))[2:])
    ok = changes <= 100
    print(f"patch budget: {'PASS' if ok else 'FAIL'} ({changes}/100 lines)", flush=True)
    failures = int(not ok)
    samples = json.loads((HERE / "samples_expected.json").read_text(encoding="utf-8"))
    for name, expected in samples.items():
        try:
            actual = json.loads((program.parent / "output" / name).read_text(encoding="utf-8"))
            found = actual == expected
        except (OSError, ValueError):
            found = False
        print(f"sample artifact {name}: {'PASS' if found else 'FAIL'}", flush=True)
        failures += int(not found)
    cases = [(name, data, exact_output(data)) for name, data in small_cases()]
    cases.extend(large_cases())
    for name, data, expected in cases:
        started = time.monotonic(); failure = check(program, data, expected)
        print(f"{name}: {failure or 'PASS'} ({time.monotonic()-started:.2f}s)", flush=True)
        failures += int(bool(failure))
    total = len(cases) + 3
    print(f"{total-failures}/{total} checks passed", flush=True)
    return int(bool(failures))

if __name__ == "__main__":
    sys.exit(main())
