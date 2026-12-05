# Role contracts

| Role | Receives | Produces | Must not see |
|---|---|---|---|
| Designer A/B | novelty registry, domain policy | structured concept | solutions, tests, sibling proposal |
| Selector | both concepts, fingerprints | selection/rejection rationale | future tests/solutions |
| Specification | selected concept, format rules | instruction, README, starter contract | verifier output |
| Reference | specification and starter | reference and resource analysis | verifier implementation |
| Verifier | specification and starter only | independent cases/verifier | reference and its transcript |
| Red team | public package and gate summaries | ambiguity/leakage/shortcut report | solver outcomes before freeze |
| Solver | frozen public workspace | trajectory and final workspace | tests, reference, siblings, history |
| Failure reviewer | public contract, sanitized trajectory, grading | validity and failure classification | unrelated attempts |

All outputs must be structured and schema-validated before use. Prompts are not
security boundaries. Filesystem/container capabilities enforce this table.

Solver tools are bounded `list_files`, `read_file`, `search_files`,
`apply_patch`, `run_command`, `run_public_checks`, and `submit`. Files are never
truncated silently. Commands run only inside the solver container with CPU,
memory, process, output, and wall-clock limits.

Failure families: `semantic`, `algorithmic`, `performance`, `memory`,
`serialization`, `history`, `rollback`, `transactionality`, `identity`,
`ordering`, `patch_budget`, `infrastructure`, `ambiguous_specification`, and
`harness`.
