# Phase 3 engineering plan

Baseline inspection: Click cf19179e8e2fd54c601378cec9e0d21bb12b6fb1, clean tracked source; checkpoint e25e085. Read repository instructions, README, all six existing technical documents, factory modules/tests, fixture verifier, preserved manifests and Click source/tests for the six target modules. Existing unit suite: 7 passed. Actual preserved manifests: three complete five-task runs, 302 Oracle feature passes, 36,510 Oracle regression passes. Docker 29.10.1 and Harbor 0.25.0 available.

1. Preserve the existing types grammar and default CLI behavior; add explicit `--grammar multi-module` using a capability-checked registry and immutable specifications. Rank candidates deterministically by module, behavior and complexity coverage.
2. Introduce opt-in streaming record output (utils), hanging list formatting (formatting), unique command-prefix resolution (core), bounded typed-token confirmation (termui), and captured-line assertions (testing). Generate policy variants from family definitions, not stored task packages. Resolve new APIs inside tests so missing features fail tests without collection errors.
3. Separate public contracts, source emitters and behavioral test emitters. Review nearby baseline functionality and document semantic overlap; do not claim invention of capabilities expressible with custom code.
4. Test capability rejection, determinism, policy variation, diversity, patch scope and mutation generation. Exercise generated tests and upstream regressions in isolated Docker; retain all rejection evidence and repair generator defects, never upstream tests or gates.
5. Run a new five-task Harbor dataset and bounded mutations. Compare repeated same-seed generated artifacts. Retain network checks and actual node-ID manifests unchanged.
6. Update architecture/status/handover and reproduction instructions with measured results and limitations. Review staged changes and create local milestones only; no GitHub publishing.

Development assistance: Codex (GPT-6); runtime provider: deterministic rules, no live model calls.
