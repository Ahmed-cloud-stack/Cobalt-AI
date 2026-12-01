# CLI task factory core

This is a local, frontend-free orchestration core. It provides SQLite state, resumable batches, fixed role pipelines, isolated job directories, command adapters, logs, events, and job dependency scheduling.

## Install

```bash
cd task-creator-kit/factory
python3 -m pip install -e .
```

## Connect Cursor or another command agent

The command must accept workspace/prompt paths and ideally write `{result_file}`.

```bash
task-factory --root /workspace/factory-state adapter-add cursor \
  --command 'cursor-agent --workspace {workspace} --prompt-file {prompt_file}'
```

Never put API keys in the command or repository. Export them in the environment inherited by the factory process.

## Create and run

```bash
BATCH=$(task-factory --root /workspace/factory-state create-batch \
  --domain systems --count 4 --adapter cursor)

task-factory --root /workspace/factory-state run "$BATCH" --max-jobs 10
task-factory --root /workspace/factory-state status "$BATCH"
```

Jobs are deliberately sequential in this first safe core. Performance grading should remain sequential. A later UI can call the same SQLite/controller layer.

## Important boundary

The role pipeline provides orchestration and auditability, not automatic truth. Deterministic Oracle/NOP, mutation, freeze, proxy, and package scripts in the parent creator kit remain the gates. Configure qualified model runners before treating calibration as portal evidence.
