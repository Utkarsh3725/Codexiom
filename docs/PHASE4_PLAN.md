# Phase 4 engineering plan

Inspected the current code, unchanged original tests, generated reference patches/test sources, fixture verifier and Docker configuration, Phase 3 reports, pinned Click source and documentation, and raw evidence for every completed run. Starting unit result: 34 passed; Docker 29.10.1 and Harbor 0.25.0 available. Starter remains clean at cf19179e8e2fd54c601378cec9e0d21bb12b6fb1.

Verified scope before implementation: five complete runs contain 25 accepted package executions, 50 successful Harbor trials, 474 Oracle feature executions and 60,850 Oracle regression executions. There are 20 unique package hashes, 16 reference patch hashes, 11 API symbols/families, 20 test-source hashes, 374 distinct (test-source hash, feature node-ID) pairs and 2,434 distinct passing regression IDs. Bare feature IDs collide across tasks and are not unique test identities. Mutation history totals 47/47 killed executions, 31 distinct mutant patch hashes; 29/29 is not the full cumulative count. Incomplete runs and fixture evidence are excluded from those totals.

1. Add deterministic semantic evidence reports: compare generated API AST shape, signatures, calls, docstrings and contracts with pinned public source and documentation, including documented code recipes. Preserve exact-symbol checks and disclose heuristic uncertainty. Explicitly flag PrefixGroup's overlap with docs/extending-click.md AliasedGroup.
2. Add advanced, single-site mutation operators scoped to introduced definitions, deterministic operator-diverse selection, valid-execution classification and conservative potential-equivalence annotations. Keep legacy condition-negation mode available. Never treat invalid runs as kills or infer equivalence merely from survival.
3. Map behavioral quality dimensions to actual generated test functions and calibrated node IDs, record gaps and add public-behavior tests where warranted. Retain existing assertions.
4. Harden concrete integrity/path/isolation issues found in review; regression-test rejection behavior. Document residual limits of in-container self-reporting and live-generated code.
5. Generate a fresh multi-module dataset with genuine Harbor NOP/Oracle validation and advanced Docker mutation trials. Retain any failures and survivors.
6. Export exactly five verified packages plus byte-preserved raw evidence, clearly labeled normalized relative-path manifests, SHA-256 inventory, portable verification/reproduction scripts, limitations and AI disclosure. Reject unsafe paths, symlinks, secrets and overwrites. Validate the export after relocation and tamper probes.
7. Update documentation, independently audit measured results, review staged files and create local Git milestones. Do not publish remotely.

Development assistant: Codex (GPT-6). Runtime provider: deterministic rules; no paid API or live model dependency.
