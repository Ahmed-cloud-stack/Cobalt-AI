#!/usr/bin/env python3
"""Five-lane, single-round task generator for the fast factory.

This module deliberately makes one completion per specialist and one synthesis
completion.  It never persists API keys.  Longer blind calibration belongs to
the separate quality pipeline and is not disguised as five-minute generation.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import tempfile
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_BASE_URL = "https://token.sensenova.ai/v1"
DEFAULT_MODEL = "sensenova-6.8-flash"
KEY_NAMES = tuple(f"TASK_FACTORY_API_KEY_{n}" for n in range(1, 6))
ROLES = (
    ("architect", "Design a novel realistic repair task. Select 3-4 interacting difficulty clusters, a defective deployed program, public behavior, and a compact patch surface. Avoid clones, riddles, hidden requirements, and performance-only traps."),
    ("spec_reference", "Turn the brief into an unambiguous public contract, examples, a correct reference approach, and a realistic defective starter design. Focus on exact semantics, boundary cases, and feasible resource bounds."),
    ("verifier", "Design an independent verifier and deterministic cases without relying on the reference implementation. Include Oracle/NOP controls, analytical large cases, mutations, time/memory checks, and package checks."),
    ("adversary", "Attack the proposed task as a frontier coding agent. Predict easy solution shortcuts, ambiguity, leaks, common partial fixes, and correlated tests. Recommend structural hardening that remains fair."),
    ("packager", "Specify the complete Harbor package layout, Docker/task.toml rules, README sections, reproducible commands, freeze manifest, and a five-minute local validation sequence."),
)


@dataclass(frozen=True)
class AgentConfig:
    slot: int
    key: str
    base_url: str
    model: str


def _utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _agent_configs(model_override: str = "") -> list[AgentConfig]:
    fallback = os.environ.get("TASK_FACTORY_API_KEY", "").strip()
    configs: list[AgentConfig] = []
    for slot, env_name in enumerate(KEY_NAMES, 1):
        key = os.environ.get(env_name, "").strip() or fallback
        if not key:
            raise RuntimeError(
                f"Missing {env_name}. Configure five rotated keys in the local environment; keys are never stored."
            )
        configs.append(
            AgentConfig(
                slot,
                key,
                os.environ.get(f"TASK_FACTORY_BASE_URL_{slot}", os.environ.get("TASK_FACTORY_BASE_URL", DEFAULT_BASE_URL)),
                model_override or os.environ.get(f"TASK_FACTORY_MODEL_{slot}", os.environ.get("TASK_FACTORY_MODEL", DEFAULT_MODEL)),
            )
        )
    return configs


def _completion(config: AgentConfig, system: str, user: str, timeout: int) -> str:
    payload = {
        "model": config.model,
        "temperature": 0.15,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    request = urllib.request.Request(
        config.base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + config.key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        # Provider bodies are omitted because gateways may echo request headers.
        raise RuntimeError(f"agent {config.slot} HTTP {exc.code}") from exc
    return data["choices"][0]["message"]["content"]


def _json_content(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError("agent response must be a JSON object")
    return value


def _specialist(role: str, instruction: str, config: AgentConfig, brief: str, template: str, timeout: int) -> dict[str, Any]:
    system = (
        "You are one specialist in a fast Harbor task factory. Work independently. "
        "Return strict JSON with keys role, findings, proposed_files, risks, and acceptance_checks. "
        "Do not claim calibration was run. Never include credentials."
    )
    user = f"ROLE: {role}\nTASK BRIEF: {brief}\nROLE INSTRUCTION: {instruction}\nPREBUILT TEMPLATE:\n{template[:30000]}"
    result = _json_content(_completion(config, system, user, timeout))
    result["role"] = role
    result["agent_slot"] = config.slot
    result["model"] = config.model
    return result


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
        temporary = Path(stream.name)
    temporary.replace(path)


def _write_package(root: Path, synthesis: dict[str, Any]) -> list[str]:
    files = synthesis.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("synthesizer must return a non-empty files object")
    written: list[str] = []
    package = root / "package"
    for relative, content in files.items():
        if not isinstance(relative, str) or not isinstance(content, str):
            raise ValueError("files must map relative paths to text")
        target = (package / relative).resolve()
        if target != package.resolve() and package.resolve() not in target.parents:
            raise ValueError(f"unsafe synthesized path: {relative}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        written.append(relative)
    return sorted(written)


def generate(brief: str, output_dir: str | Path, template: str = "", timeout: int = 240, model: str = "") -> dict[str, Any]:
    """Generate one candidate using five specialists concurrently, then synthesize it."""
    configs = _agent_configs(model)
    root = Path(output_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    run_id = "fast_" + uuid.uuid4().hex[:12]
    state: dict[str, Any] = {"id": run_id, "status": "running", "started": _utcnow(), "brief": brief}
    _atomic_json(root / "run.json", state)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=5, thread_name_prefix="factory-agent") as pool:
            futures = {
                pool.submit(_specialist, role, instruction, config, brief, template, timeout): role
                for (role, instruction), config in zip(ROLES, configs)
            }
            specialist_results = []
            for future in concurrent.futures.as_completed(futures):
                specialist_results.append(future.result())
        specialist_results.sort(key=lambda result: [role for role, _ in ROLES].index(result["role"]))
        _atomic_json(root / "specialists.json", specialist_results)
        synthesis_system = (
            "You are the lead Harbor task engineer. Reconcile five independent reviews into one complete, fair repair task. "
            "Return strict JSON with: task_name, rationale, unresolved_risks, five_minute_checks, files. "
            "files maps safe relative paths to full UTF-8 contents and must include instruction.md, README.md, task.toml, "
            "environment/Dockerfile, environment/deployed_program.py, tests/test.sh, tests/verify.py, solution/solve.sh, "
            "and solution/reference.py. The solution must pass and untouched starter must fail by construction. "
            "Do not invent calibration results or include credentials."
        )
        synthesis_user = json.dumps({"brief": brief, "template": template[:30000], "specialists": specialist_results})
        synthesis = _json_content(_completion(configs[0], synthesis_system, synthesis_user, timeout))
        written = _write_package(root, synthesis)
        _atomic_json(root / "synthesis.json", synthesis)
        state.update({"status": "generated", "finished": _utcnow(), "files": written, "specialists": 5})
    except Exception as exc:
        state.update({"status": "failed", "finished": _utcnow(), "error": str(exc)})
        _atomic_json(root / "run.json", state)
        raise
    _atomic_json(root / "run.json", state)
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a Harbor task with five concurrent API agents")
    parser.add_argument("--brief", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--template-file")
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--model", default="")
    args = parser.parse_args()
    template = Path(args.template_file).read_text(encoding="utf-8") if args.template_file else ""
    print(json.dumps(generate(args.brief, args.output, template, args.timeout, args.model), indent=2))


if __name__ == "__main__":
    main()
