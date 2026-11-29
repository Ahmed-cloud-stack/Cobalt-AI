# Repair the exact absorbing-DAG auditor

Repair `/app/dag_audit.py` and create `/app/output/sample.json` for `/app/sample.json`. Run `python3 /app/dag_audit.py INPUT.json OUTPUT.json` with Python 3.12 and the standard library.

The input describes a directed acyclic multigraph. Nodes are numbered `0..n-1`; every arc goes from a smaller number to a larger number. Each node has `fallback`, either a string outcome or null. Each arc has a unique string `id`, endpoints `from` and `to`, a nonnegative integer `weight`, and exact rational `cost` written as an integer or `p/q` string.

At a node with positive total outgoing weight, choose a positive-weight arc proportionally to its weight, pay its cost, and continue. Zero-weight arcs are ignored. If the total is zero, stop at the node's fallback outcome. Null is a real absorbing outcome for cost moments but is omitted from visible outcome maps.

For a requested start node return:

- `probabilities`: every non-null outcome appearing anywhere in the input, in Unicode order, mapped to its exact probability.
- `expected_cost`: unconditional exact expected total cost, including paths ending at null.
- `variance`: unconditional exact variance.
- `conditional_cost`: the exact expected cost conditional on each visible outcome, or null when its probability is zero.
- `expected_steps` and `variance_steps`: unconditional moments of the number of arcs taken.
- `cost_steps_covariance`: the unconditional covariance of total cost and steps.
- `conditional_cost_variance`: exact cost variance conditional on each visible outcome, or null when its probability is zero.

Exact numbers are reduced strings: integers as `"7"`, otherwise `"p/q"` with a positive denominator. Numerators and denominators can exceed Python's integer-to-decimal digit limit; serialization must still succeed.

`base_queries` are answered for the original graph. `revisions` are topologically ordered nodes of a branching history. Each has unique `id`, `parent` equal to `base` or an earlier revision, an `edits` list, and `queries`. The list contains one to four edits, names distinct arcs, and is applied atomically. Each edit supplies a new `weight` and optionally a new `cost`; omitted costs are inherited. Sibling edits never leak, including when edited reverse dependency cones overlap.

Write `{"base":[...],"revisions":[{"id":ID,"answers":[...]},...]}`. Preserve query and revision input order.

Limits: 16 outcomes, 20,000 nodes, 40,000 arcs, 6,000 revisions, 24,000 queries, and 256 MiB/20 seconds per input. The sum of reverse dependency-cone sizes of edited arc tails is at most 400,000. Node depth can be 20,000. Edit only `dag_audit.py`, within 100 added plus removed lines relative to `/tests/original.py.txt`. The deployed implementation is structurally complete; repair it rather than replacing it.
