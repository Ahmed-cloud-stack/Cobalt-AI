# RTL revision submission guidelines

1. Allocate an ID and write the interface contract before changing the design.
2. Freeze the baseline. File a change order with a reproducible symptom,
   scope, and measurable acceptance criteria.
3. Use the same self-checking tests on both revisions. Require the baseline
   to fail at the stated symptom and the revision to pass every check.
4. Record the actual tool versions, commands, outputs, and revision hashes.
5. Preserve original dates and source records. Record the first actual
   existence date of each version separately from simulation and packaging
   dates. A local Git timestamp is a project record with no independent
   timestamp attestation. Use contemporaneous corroboration when available.
6. Confirm intake eligibility, ownership, and sharing history before
   submission. List dependencies and later exports, redactions, or packaging
   in the manifest. Use the secure intake route for releases or personal data.
7. Package one archive under 5 GiB. Check it extracts and the documented tests
   reproduce. The requested tier is subject to the buyer's written acceptance.
