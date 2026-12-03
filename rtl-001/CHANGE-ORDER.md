# CO-001 — Preserve occupancy on simultaneous pop and push

**Baseline reproduction:** Enqueue A1 into the empty buffer. On the next
edge, assert output ready and offer B2. Both transfers handshake and the
consumer receives A1. The following cycle should present valid B2. In the
baseline, the pop assignment takes priority and clears occupancy, so B2
is lost.

**Requested change:** Clear occupancy only for a pop without a push. Preserve
the interface, reset precedence, single-entry capacity, and no-bypass behavior.

**Acceptance:** Use the same scoreboard for both snapshots. Require an
occupancy mismatch immediately after simultaneous replacement on the
baseline and a clean run on the revision. The revision must also pass a
reset while occupied and all 1,024 five-cycle combinations of input valid
and output ready from empty, followed by a drain.
