#!/usr/bin/env python3
"""Fast, deterministic preflight gates for generated Harbor task packages.

These checks are intentionally model-free.  They finish quickly and return a
machine-readable report that the fast factory can use before spending quota on
calibration.  Oracle and NOP commands are optional because their exact runner
depends on the local Harbor installation.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence


README_SECTIONS = (
    "Summary",
    "What the agent sees",
    "What the agent must get right",
    "What makes it hard",
    "How the answers are produced",
    "Checks run",
    "Running it",
)
REQUIRED_FILES = (
    "README.md",
    "instruction.md",
    "task.toml",
    "environment/Dockerfile",
    "solution/solve.sh",
    "tests/test.sh",
)
FORBIDDEN_COMPOSE = ("network_mode", "harbor-docker-egress-control-sidecar")
PLACEHOLDERS = re.compile(r"(?i)(replace[-_ ]?me|tbd|todo|fill (?:this|me)|lorem ipsum)")
SECRET_PATTERNS = (
    ("OpenAI-style API key", re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{16,}")),
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"(?<![A-Z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Z0-9])")),
    ("GitHub token", re.compile(r"(?<![A-Za-z0-9])gh[opsu]_[A-Za-z0-9]{30,}")),
)


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str
    duration_ms: int | None = None


@dataclass(frozen=True)
class GateReport:
    package: str
    passed: bool
    checks: tuple[Check, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def _read(path: Path, limit: int = 2_000_000) -> str:
    data = path.read_bytes()
    if len(data) > limit:
        raise ValueError(f"file exceeds {limit} byte inspection limit")
    return data.decode("utf-8")


def _package_size(root: Path) -> int:
    return sum(p.lstat().st_size for p in root.rglob("*") if p.is_file() or p.is_symlink())


def _readme_check(path: Path) -> Check:
    if not path.is_file():
        return Check("readme_sections", False, "README.md is missing")
    try:
        text = _read(path)
    except (OSError, UnicodeError, ValueError) as exc:
        return Check("readme_sections", False, str(exc))
    missing, empty = [], []
    for index, heading in enumerate(README_SECTIONS):
        match = re.search(rf"(?m)^## {re.escape(heading)}\s*$", text)
        if not match:
            missing.append(heading)
            continue
        next_heading = re.search(r"(?m)^##\s+", text[match.end() :])
        end = match.end() + next_heading.start() if next_heading else len(text)
        body = text[match.end() : end].strip()
        if not body or PLACEHOLDERS.search(body):
            empty.append(heading)
    detail = []
    if missing:
        detail.append("missing: " + ", ".join(missing))
    if empty:
        detail.append("empty/placeholder: " + ", ".join(empty))
    return Check("readme_sections", not detail, "; ".join(detail) or "all required sections are populated")


def _task_toml_check(path: Path) -> Check:
    if not path.is_file():
        return Check("task_toml_network", False, "task.toml is missing")
    try:
        data = tomllib.loads(_read(path))
    except (OSError, UnicodeError, ValueError, tomllib.TOMLDecodeError) as exc:
        return Check("task_toml_network", False, f"invalid task.toml: {exc}")
    environment = data.get("environment")
    mode = environment.get("network_mode") if isinstance(environment, dict) else None
    ok = isinstance(mode, str) and bool(mode.strip())
    return Check("task_toml_network", ok, f"network_mode={mode!r}" if ok else "[environment].network_mode must be set")


def _dockerfile_check(path: Path) -> Check:
    if not path.is_file():
        return Check("dockerfile_tmux", False, "environment/Dockerfile is missing")
    try:
        text = _read(path)
    except (OSError, UnicodeError, ValueError) as exc:
        return Check("dockerfile_tmux", False, str(exc))
    installs = bool(re.search(r"(?is)apt-get\s+install[^\n]*\btmux(?:=\S+)?\b", text))
    verifies = bool(re.search(r"\bcommand\s+-v\s+tmux\b", text)) and "tmux -V" in text
    return Check("dockerfile_tmux", installs and verifies, "tmux install and verification found" if installs and verifies else "must apt-install tmux and run command -v tmux plus tmux -V")


def _compose_check(root: Path) -> Check:
    offenders = []
    for path in sorted((*root.glob("compose*.yml"), *root.glob("compose*.yaml"), *root.glob("docker-compose*.yml"), *root.glob("docker-compose*.yaml"))):
        try:
            text = _read(path)
        except (OSError, UnicodeError, ValueError) as exc:
            offenders.append(f"{path.name}: {exc}")
            continue
        found = [token for token in FORBIDDEN_COMPOSE if token in text]
        if found:
            offenders.append(f"{path.name}: {', '.join(found)}")
    return Check("compose_managed_fields", not offenders, "; ".join(offenders) or "no managed network/sidecar overrides")


def _secret_check(root: Path) -> Check:
    findings = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 2_000_000:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                findings.append(f"{path.relative_to(root)}: {label}")
    return Check("secret_scan", not findings, "; ".join(findings[:20]) or "no credential patterns found")


def _command_check(name: str, root: Path, command: Sequence[str], timeout: int, expected: int) -> Check:
    import time

    started = time.monotonic()
    try:
        result = subprocess.run(
            list(command), cwd=root, capture_output=True, text=True,
            timeout=timeout, env={**os.environ, "TASK_FACTORY_GATE": name}, shell=False,
        )
        elapsed = round((time.monotonic() - started) * 1000)
        tail = (result.stdout + "\n" + result.stderr).strip()[-1000:]
        detail = f"exit={result.returncode}, expected={expected}" + (f"; {tail}" if tail else "")
        return Check(name, result.returncode == expected, detail, elapsed)
    except subprocess.TimeoutExpired:
        elapsed = round((time.monotonic() - started) * 1000)
        return Check(name, False, f"timed out after {timeout}s", elapsed)
    except OSError as exc:
        elapsed = round((time.monotonic() - started) * 1000)
        return Check(name, False, f"could not start: {exc}", elapsed)


def validate_package(
    package: str | Path,
    *,
    oracle_command: Sequence[str] | None = None,
    nop_command: Sequence[str] | None = None,
    command_timeout: int = 300,
    max_bytes: int = 2_500_000,
) -> GateReport:
    """Validate *package* and optionally run bounded Oracle/NOP commands.

    Oracle succeeds only with exit code 0.  NOP succeeds only with a non-zero
    test exit (represented here by expected code 1); callers whose harness uses
    another convention should wrap it in a command that maps failure to 1.
    """
    root = Path(package).resolve()
    if not root.is_dir():
        check = Check("package_directory", False, f"not a directory: {root}")
        return GateReport(str(root), False, (check,))
    checks: list[Check] = []
    missing = [name for name in REQUIRED_FILES if not (root / name).is_file()]
    checks.append(Check("required_files", not missing, "missing: " + ", ".join(missing) if missing else "all required files present"))
    size = _package_size(root)
    checks.append(Check("package_size", size <= max_bytes, f"{size} bytes (limit {max_bytes})"))
    caches = [str(p.relative_to(root)) for p in root.rglob("__pycache__") if p.is_dir()]
    checks.append(Check("package_hygiene", not caches, "found: " + ", ".join(caches) if caches else "no __pycache__ directories"))
    checks.extend((_readme_check(root / "README.md"), _task_toml_check(root / "task.toml"), _dockerfile_check(root / "environment/Dockerfile"), _compose_check(root), _secret_check(root)))
    if oracle_command:
        checks.append(_command_check("oracle", root, oracle_command, command_timeout, 0))
    if nop_command:
        checks.append(_command_check("nop", root, nop_command, command_timeout, 1))
    return GateReport(str(root), all(check.passed for check in checks), tuple(checks))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package")
    parser.add_argument("--oracle", nargs="+", help="Oracle command argv (expected exit 0)")
    parser.add_argument("--nop", nargs="+", help="NOP command argv (expected exit 1)")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--max-bytes", type=int, default=2_500_000)
    args = parser.parse_args()
    report = validate_package(args.package, oracle_command=args.oracle, nop_command=args.nop, command_timeout=args.timeout, max_bytes=args.max_bytes)
    print(json.dumps(report.to_dict(), indent=2))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
