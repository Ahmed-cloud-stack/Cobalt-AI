# RTL-001 file manifest

| Path | Purpose |
| --- | --- |
| GUIDELINES.md | Repeatable submission and provenance rules |
| SPEC.md | Ready/valid interface and behavior |
| CHANGE-ORDER.md | CO-001 reproduction, fix scope, and acceptance |
| before/elastic_buffer.sv | RTL-001-B baseline |
| after/elastic_buffer.sv | RTL-001-A revised design |
| tests/tb.sv | Independent scoreboard and stimulus |
| tests/run.sh | Shared compile and simulation runner |
| tests/Dockerfile | Optional reproducible simulator environment |
| evidence/simulation.txt | Captured local simulation result |
| evidence/SHA256SUMS | Checksums for design and verification files |
| INTAKE.md | Draft intake answers and dated revision references |
| MANIFEST.md | This manifest |

The ZIP is a Git archive prepared December 3, 2026, after the RTL commits.
Both RTL revisions were created on that same date. No earlier exports or
redactions were made. The ZIP records packaging, and the Git commits record
the design history. SHA-256 checksums verify file contents.

No third-party RTL or tests are bundled. External build dependencies are
Icarus Verilog 11.0, a POSIX shell and standard utilities. The optional
Docker workflow pulls Debian and installs Icarus Verilog through APT.
No public release or prior private sharing outside this workspace was
performed during preparation. The submitter should confirm any other
sharing and provide ownership documentation or signed releases separately
through secure intake if required.
