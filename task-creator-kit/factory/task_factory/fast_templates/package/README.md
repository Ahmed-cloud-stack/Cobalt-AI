# {{TASK_TITLE}}

## Summary

{{SUMMARY}}

## What the agent sees

The agent receives `instruction.md` and the files in `environment/`.

## What the agent must get right

{{MUST_GET_RIGHT}}

## What makes it hard

{{HARDNESS}}

## How the answers are produced

Expected answers are derived independently from the public contract; small cases use a simple oracle and large cases use analytical constructions.

## Checks run

Oracle, NOP, mutation, determinism, resource, package-hygiene, and blind-calibration checks.

## Running it

```bash
bash tests/test.sh
```
