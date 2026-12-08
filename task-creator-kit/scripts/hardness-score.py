#!/usr/bin/env python3
"""Deterministic, offline structural hardness estimator for Harbor tasks.

This deliberately scores transferable structure rather than counting local-model
failures. It uses only the Python standard library and never executes task code.
"""
from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

VERSION = "1.0.0"
REQUIRED_README = (
    "summary", "what the agent sees", "what the agent must get right",
    "what makes it hard", "how the answers are produced", "checks run", "running it",
)
CLUSTERS = {
    "exactness": r"\b(exact|rational|canonical|precision|serialize|digest)\b",
    "history": r"\b(history|historical|revision|rollback|replay|branch)\b",
    "deep_structure": r"\b(nested|depth|non[- ]recursive|stack|tree|graph)\b",
    "sparse_scale": r"\b(sparse|large domain|asymptotic|complexity|million|billion)\b",
    "transactionality": r"\b(atomic|transaction|reject.*state|all[- ]or[- ]nothing)\b",
    "identity": r"\b(alias|identity|ownership|deduplicat|shared)\b",
    "incremental": r"\b(incremental|stream|online|update|query)\b",
    "ordering": r"\b(ordering|deterministic|stable|tie[- ]break|concurrent)\b",
    "bounded_resources": r"\b(memory|timeout|bounded|performance|limit)\b",
    "scientific_model": r"\b(likelihood|probability|statistical|covariance|interpolat|numerical model|scientific)\b",
    "geometry": r"\b(geometry|geometric|coordinate|intersection|topology|polygon|curve)\b",
}
LEAK_RE = re.compile(r"\b(BUG|FIXME|TODO|broken|incorrectly|should instead|deliberate defect)\b", re.I)
SECRET_RE = re.compile(r"(?:sk-[A-Za-z0-9_-]{16,}|api[_-]?key\s*[=:]\s*['\"]?[^\s'\"]{12,})", re.I)


@dataclass
class Report:
    source: str
    root: str
    features: dict = field(default_factory=dict)
    components: dict = field(default_factory=dict)
    gates: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    caps: list = field(default_factory=list)
    score: int = 0
    decision: str = "REJECT"

    def gate(self, name: str, passed: bool, evidence: str, mandatory: bool = True) -> None:
        self.gates.append({"name": name, "passed": passed, "mandatory": mandatory, "evidence": evidence})


def text(path: Path, limit: int = 2_000_000) -> str:
    try:
        return path.read_bytes()[:limit].decode("utf-8", "replace")
    except OSError:
        return ""


def safe_extract(archive: Path, dest: Path) -> None:
    with zipfile.ZipFile(archive) as zf:
        for item in zf.infolist():
            target = (dest / item.filename).resolve()
            if dest.resolve() not in target.parents and target != dest.resolve():
                raise ValueError(f"unsafe archive member: {item.filename}")
        zf.extractall(dest)


def task_root(base: Path) -> Path:
    candidates = [p.parent for p in base.rglob("task.toml")]
    if len(candidates) != 1:
        raise ValueError(f"expected exactly one task.toml, found {len(candidates)}")
    return candidates[0]


def py_metrics(paths: Iterable[Path]) -> dict:
    metrics = {"files": 0, "loc": 0, "functions": 0, "classes": 0, "branches": 0,
               "loops": 0, "calls": 0, "max_ast_depth": 0, "parse_errors": 0}
    for path in paths:
        src = text(path)
        metrics["files"] += 1
        metrics["loc"] += len([x for x in src.splitlines() if x.strip()])
        try:
            tree = ast.parse(src)
        except SyntaxError:
            metrics["parse_errors"] += 1
            continue
        for node in ast.walk(tree):
            metrics["functions"] += isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            metrics["classes"] += isinstance(node, ast.ClassDef)
            metrics["branches"] += isinstance(node, (ast.If, ast.IfExp, ast.Match, ast.Try))
            metrics["loops"] += isinstance(node, (ast.For, ast.AsyncFor, ast.While))
            metrics["calls"] += isinstance(node, ast.Call)
        stack = [(tree, 1)]
        while stack:
            node, depth = stack.pop()
            metrics["max_ast_depth"] = max(metrics["max_ast_depth"], depth)
            stack.extend((child, depth + 1) for child in ast.iter_child_nodes(node))
    return metrics


def changed_lines(a: str, b: str) -> int:
    return sum(1 for line in difflib.unified_diff(a.splitlines(), b.splitlines(), n=0, lineterm="")
               if line[:1] in "+-" and not line.startswith(("+++", "---")))


def infer_pair(root: Path) -> tuple[Path | None, Path | None, int, float]:
    refs = [p for p in (root / "solution").rglob("*.py")] if (root / "solution").exists() else []
    starters = [p for p in (root / "environment").rglob("*.py")] if (root / "environment").exists() else []
    original = root / "tests" / "original.py.txt"
    best: tuple[Path | None, Path | None, int, float] = (None, None, 0, 0.0)
    for ref in refs:
        for starter in starters:
            a = text(original) if original.exists() and len(starters) == 1 else text(starter)
            b = text(ref)
            sim = difflib.SequenceMatcher(None, a, b).ratio()
            delta = changed_lines(a, b)
            if sim > best[3]:
                best = (starter, ref, delta, sim)
    return best


def count_cases(root: Path) -> tuple[int, int]:
    case_dir = root / "tests" / "cases"
    files = list(case_dir.glob("*")) if case_dir.exists() else []
    named = {re.sub(r"\.(in|out|expected)(\.gz)?(\.hex)?$", "", p.name) for p in files if p.is_file()}
    bytes_total = sum(p.stat().st_size for p in files if p.is_file())
    return len(named), bytes_total


def score_task(root: Path, source: str) -> Report:
    r = Report(source=source, root=str(root))
    files = [p for p in root.rglob("*") if p.is_file()]
    rels = [str(p.relative_to(root)) for p in files]
    total_size = sum(p.stat().st_size for p in files)
    instruction = text(root / "instruction.md")
    readme = text(root / "README.md")
    task_toml = text(root / "task.toml")
    dockerfile = text(root / "environment" / "Dockerfile")
    public = (instruction + "\n" + readme).lower()

    required = {name: name in readme.lower() for name in REQUIRED_README}
    r.gate("package_structure", all((root / x).exists() for x in ("instruction.md", "README.md", "task.toml", "environment", "tests", "solution")), str(rels))
    r.gate("package_size", total_size < 2_500_000, f"{total_size} bytes")
    r.gate("readme_sections", all(required.values()), json.dumps(required, sort_keys=True))
    r.gate("tmux_installed", bool(re.search(r"apt-get\s+install[^\n]*\btmux\b", dockerfile)), "Dockerfile")
    r.gate("network_mode_location", "network_mode" in task_toml, "task.toml")
    hygiene_bad = [x for x in rels if re.search(r"(__pycache__|\.pyc$|\.log$|scratch|attempt-|\.env$)", x)]
    r.gate("archive_hygiene", not hygiene_bad, str(hygiene_bad))
    all_text = "\n".join(text(p) for p in files if p.stat().st_size < 500_000)
    r.gate("no_secrets", not SECRET_RE.search(all_text), "credential-pattern scan")

    starter_files = [p for p in (root / "environment").rglob("*.py")] if (root / "environment").exists() else []
    starter_text = "\n".join(text(p) for p in starter_files)
    leak_hits = sorted(set(m.group(0) for m in LEAK_RE.finditer(starter_text)))
    r.gate("no_defect_leakage", not leak_hits, str(leak_hits))

    clusters = sorted(name for name, pattern in CLUSTERS.items() if re.search(pattern, public, re.I | re.S))
    starter_metrics = py_metrics(starter_files)
    test_py = list((root / "tests").rglob("*.py")) if (root / "tests").exists() else []
    test_metrics = py_metrics(test_py)
    starter, ref, delta, similarity = infer_pair(root)
    fixture_case_count, fixture_bytes = count_cases(root)
    expected_path = root / "tests" / "expected_sha256.json"
    expected_count = 0
    if expected_path.exists():
        try: expected_count = len(json.loads(text(expected_path)))
        except json.JSONDecodeError: pass
    # Some strong packages generate cases analytically in Python instead of
    # storing one fixture per case. Count frozen expectations and substantive
    # test functions so that representation choice does not create a penalty.
    cases = max(fixture_case_count, expected_count, max(0, test_metrics["functions"] - 3))

    declared_numbers = [int(x.replace("_", "")) for x in re.findall(r"\b\d[\d_]{2,}\b", instruction)]
    declared_max = max(declared_numbers, default=0)
    scale_words = len(re.findall(r"\b(stress|performance|timeout|memory|maximum|max|large|depth|operations|queries)\b", instruction, re.I))
    test_scale_words = len(re.findall(r"\b(stress|performance|timeout|memory|large|deep|random)\b", "\n".join(text(p) for p in test_py), re.I))

    r.features.update({"total_size": total_size, "file_count": len(files), "clusters": clusters,
        "cluster_count": len(clusters), "starter": str(starter.relative_to(root)) if starter else None,
        "reference": str(ref.relative_to(root)) if ref else None, "reference_changed_lines": delta,
        "starter_reference_similarity": round(similarity, 4), "case_count": cases,
        "expected_count": expected_count, "fixture_bytes": fixture_bytes, "declared_max_number": declared_max,
        "instruction_scale_terms": scale_words, "test_scale_terms": test_scale_words,
        "starter_metrics": starter_metrics, "test_metrics": test_metrics})

    # Components total 100. Hard caps below prevent superficial packages from gaming prose features.
    structural = min(24, len(clusters) * 3 + min(6, starter_metrics["functions"] + starter_metrics["classes"]) + min(6, starter_metrics["branches"] // 2))
    architecture = min(20, delta // 8 + (6 if starter_metrics["files"] >= 3 else 0) + (5 if delta >= 80 else 0))
    verification = min(18, cases + min(5, test_metrics["branches"] // 2) + min(5, test_metrics["functions"] // 2))
    scale = min(14, min(5, scale_words) + min(5, test_scale_words) + (4 if fixture_bytes >= 100_000 else 0))
    partial_resistance = min(12, len(clusters) * 2 + (4 if delta >= 60 else 0))
    novelty_proxy = min(6, len(clusters) + (2 if starter_metrics["files"] >= 3 else 0))
    quality = 6
    quality -= 2 if leak_hits else 0
    quality -= 2 if not all(required.values()) else 0
    quality -= 2 if cases < 5 else 0
    r.components = {"structural_depth": structural, "architectural_distance": architecture,
        "verification_strength": verification, "scale_evidence": scale,
        "partial_repair_resistance": partial_resistance, "novelty_proxy": novelty_proxy,
        "package_quality": max(0, quality)}
    raw = sum(r.components.values())

    mandatory_failed = [g["name"] for g in r.gates if g["mandatory"] and not g["passed"]]
    if mandatory_failed:
        r.caps.append({"max": 39, "reason": "mandatory package gates failed: " + ", ".join(mandatory_failed)})
    if len(clusters) < 4:
        r.caps.append({"max": 44, "reason": f"only {len(clusters)} detectable difficulty clusters"})
    if delta < 50:
        r.caps.append({"max": 44, "reason": f"localized reference distance: {delta} changed lines"})
    if starter_metrics["files"] <= 1 and delta < 80:
        r.caps.append({"max": 49, "reason": "single-file localized repair"})
    if starter_metrics["loc"] < 80 and delta >= 120:
        r.caps.append({"max": 54, "reason": "tiny starter replaced by a much larger reference; likely greenfield implementation rather than deep repair"})
    if cases < 10:
        r.caps.append({"max": 49, "reason": f"only {cases} held-out case groups"})
    if test_scale_words == 0 or (fixture_bytes < 10_000 and test_metrics["loc"] < 300 and test_scale_words < 3):
        r.caps.append({"max": 54, "reason": "no convincing measured scale evidence"})
    if similarity > 0.85:
        r.caps.append({"max": 54, "reason": "starter/reference are highly similar"})
    cap = min((x["max"] for x in r.caps), default=100)
    r.score = max(0, min(raw, cap, 100))
    r.decision = "FRONTIER_CANDIDATE" if r.score >= 80 else "HARDEN" if r.score >= 55 else "REJECT"
    if r.score >= 90: r.decision = "FUTURE_FRONTIER_CANDIDATE"
    r.features["raw_score_before_caps"] = raw
    r.features["report_sha256"] = hashlib.sha256(json.dumps(r.features, sort_keys=True).encode()).hexdigest()
    return r


def render(report: Report) -> str:
    lines = [f"Hardness Score: {report.score}/100", f"Decision: {report.decision}",
             f"Raw score: {report.features['raw_score_before_caps']}/100", "", "Components:"]
    lines += [f"  {k}: {v}" for k, v in report.components.items()]
    lines += ["", "Hard caps:"] + ([f"  <= {x['max']}: {x['reason']}" for x in report.caps] or ["  none"])
    lines += ["", "Gates:"] + [f"  {'PASS' if g['passed'] else 'FAIL'} {g['name']}: {g['evidence']}" for g in report.gates]
    lines += ["", "Key evidence:", f"  clusters: {', '.join(report.features['clusters']) or 'none'}",
              f"  reference changed lines: {report.features['reference_changed_lines']}",
              f"  held-out case groups: {report.features['case_count']}",
              f"  fixture bytes: {report.features['fixture_bytes']}"]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("task", type=Path, help="Harbor task directory or .zip")
    ap.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    ap.add_argument("--output", type=Path, help="also write the report to this file")
    ap.add_argument("--version", action="version", version=VERSION)
    args = ap.parse_args()
    try:
        if args.task.is_file() and args.task.suffix.lower() == ".zip":
            with tempfile.TemporaryDirectory(prefix="hardness-score-") as td:
                safe_extract(args.task.resolve(), Path(td)); root = task_root(Path(td)); report = score_task(root, str(args.task))
        else:
            root = task_root(args.task.resolve()) if not (args.task / "task.toml").exists() else args.task.resolve()
            report = score_task(root, str(args.task))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"error: {exc}", file=sys.stderr); return 2
    output = json.dumps(report.__dict__, indent=2, sort_keys=True) if args.json else render(report)
    print(output)
    if args.output: args.output.write_text(output + "\n", encoding="utf-8")
    return 0 if report.decision in {"FRONTIER_CANDIDATE", "FUTURE_FRONTIER_CANDIDATE"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
