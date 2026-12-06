# Phase 5 engineering plan

## Initial audit

Read AGENTS.md, README, HANDOVER, FACTORY_ARCHITECTURE, PHASE4_RESULTS,
PHASE4_SECURITY and the generation, provider, semantic, mutation, validator,
integrity, evidence and export modules. Inspected pinned Click AST inventory,
core parameter-source contracts and documented AliasedGroup recipe. Baseline
HEAD is cf19179e8e2fd54c601378cec9e0d21bb12b6fb1; tracked tree is clean.

Existing suite: 85 passed. Phase 4 release: five packages, ten verified Harbor
trials, 94 Oracle feature executions and 12,170 regression executions; 873
checksummed payload files. Historical audit: 30 accepted executions, 60 trials,
568 feature executions, 73,020 regression executions; 25 package hashes, 16
patch hashes, 11 public symbols, 454 test-source/node-ID pairs and 2,434 unique
regression node IDs. These identity measures are not semantic uniqueness.

Ollama has qwen2.5-coder:7b and :14b. No external provider credentials are
configured. Localhost access needs the execution environment's sandbox
permission; no model downloads or paid requests are authorized. An initial
test command omitted PYTHONPATH and failed collection; the corrected command
passed all 85 tests. This invocation error did not alter repository files.

## Incremental implementation

1. Add native Ollama and explicit external-provider adapters with bounded
   budgets, validated JSON, model identity, immutable redacted provenance,
   availability probes and model unloading. Test 7b before using 14b.
2. Add transparent semantic selection using source/API/AST/signature, docs
   and test evidence, configurable thresholds and dataset duplicate checks.
   Reject the documented PrefixGroup overlap in the new selection mode.
3. Generate open-ended contracts, independent tests and additive scoped
   implementations. Freeze contracts/tests during bounded implementation
   repair; preserve failed attempts. Existing deterministic grammar remains.
4. Reuse actual Docker calibration, Harbor NOP/Oracle, regression, mutation,
   network checks and integrity/export verification. Prioritize one genuine
   local-model task, then four diverse lower-overlap existing rule families.
5. Add architecture/security/repair/provider tests; inspect mutation survivors,
   verify deterministic rule reproduction and export portability. Document
   measured outcomes and limitations. Commit implementation and evidence
   separately; no publishing or history rewriting.

## Initial blockers and boundaries

Local-model quality and latency are unverified. Neither ChatGPT/Codex access
nor model installation proves successful runtime generation. The final live
task must be produced by real recorded model calls, not a predefined family.
Cross-module implementation is conditional on a meaningful contract. Scores
rank evidence and do not prove originality. Previous mutation survivors stay
in historical denominators. Preserve all historical datasets, failures and
phase4-submission-release. Allow time before the December 6 23:55 IST deadline
for the user's solution deck, demo and submission.
