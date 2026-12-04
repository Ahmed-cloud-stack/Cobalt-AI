# Harbor Task-Creator Factory

A local one-click factory that uses five API agents concurrently with prebuilt Harbor templates. It targets roughly five minutes for one generated candidate; slower executable Oracle/NOP and blind frontier calibration remain separate proof stages.

This is a factory controller, not a promise that proxy-model calibration perfectly predicts portal results. Oracle, NOP, mutation, ambiguity review, and genuine-failure review remain mandatory gates. A `0/5` proxy result is evidence—not a guarantee—against different frontier models.

## Quick start on Ubuntu

Install Docker with Compose, clone the repository, then from this directory:

```bash
cp .env.example .env
# Edit .env and set five newly rotated TASK_FACTORY_API_KEY_1..5 values.
docker compose up --build -d
```

Open <http://localhost:8000>, choose a domain, and click **Create task**. Use one candidate for the fastest result.

Do not commit `.env`, paste credentials into prompts, or expose port 8000 publicly. The Compose file binds only to localhost. The Docker socket gives the factory high privilege on the local machine, so run only trusted factory code.

## Included SenseNova profiles

- `sensenova-flash` uses `sensenova-6.8-flash`
- `sensenova-flash-lite` uses `sensenova-6.8-flash-lite`

Configuration is read only at runtime:

```bash
export TASK_FACTORY_BASE_URL=https://token.sensenova.ai/v1
export TASK_FACTORY_API_KEY_1='rotated-key-1'
# Repeat through TASK_FACTORY_API_KEY_5.
export TASK_FACTORY_MODEL=sensenova-6.8-flash
```

Keys are never returned by the API or written to generated artifacts. Rotate every key previously posted in chat before use.

## Five-agent fast path

Architect, builder, independent verifier, adversary, and packager calls run concurrently. A lead synthesis creates the complete package, then deterministic checks cover required files, README sections, size, tmux, network configuration, forbidden Compose fields, hygiene, and secrets.

Generated code is not executed directly on the host. The downloaded report therefore labels container Oracle/NOP and blind calibration as pending. This prevents a fast generation shortcut from being mistaken for proven `0/5` frontier difficulty.

Each job receives its own directory and only authorized predecessor summaries. The included worker confines file tools to that directory. For adversarial or untrusted models, run adapters inside an OS/container sandbox as well; application-level path checks are not a security boundary.

## CLI and custom agents

```bash
python3 -m pip install -e .
task-factory --root /workspace/factory-state adapter-add cursor \
  --command 'cursor-agent --workspace {workspace} --prompt-file {prompt_file}'

BATCH=$(task-factory --root /workspace/factory-state create-batch \
  --domain systems --count 20 --adapter cursor)
task-factory --root /workspace/factory-state run "$BATCH" --max-jobs 400
task-factory --root /workspace/factory-state status "$BATCH"
```

Supported command placeholders are `{workspace}`, `{prompt_file}`, `{result_file}`, and `{candidate_root}`. Agents should write JSON to `{result_file}`. A `status` of `failed`, `rejected`, or `blocked` stops that candidate.

## Development checks

```bash
python3 -m pytest -q
node --check task_factory/static/app.js
docker compose config
```

The service API is documented at <http://localhost:8000/docs>. Runtime files live under `TASK_FACTORY_ROOT` (default `/data` in Docker).

## Current safety boundary

The scheduler is deliberately sequential so timing measurements and blind attempts do not interfere. It is resumable across service restarts, but a process killed during a running job may require manual inspection of that job. Publishing to Git or an external portal should remain an explicit authenticated adapter action rather than silently using host credentials.
