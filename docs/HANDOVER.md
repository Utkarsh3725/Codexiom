# Development handover

## Current milestone

Phase 5 implementation is in validation. Read `PHASE5_PLAN.md`,
`PHASE5_ARCHITECTURE.md`, `PHASE5_SECURITY.md` and `PHASE5_MUTATION_REVIEW.md`.
The integrated factory suite has passed 139 tests. The genuine local 7b probe
succeeded; native 14b feature generation is ongoing. Do not count probes,
rejected proposals or interrupted runs as accepted coding tasks. New evidence
is under `evidence/providers/`, `evidence/phase5/` and `evidence/factory/phase5-*`.
The verified Phase 4 release remains the submission fallback.

Phase 4 implementation: `665db02`, following Phase 3 milestones `e58aee2` and `bd835cd`. Read `PHASE4_RESULTS.md`, `PHASE4_SECURITY.md` and the preserved Phase 3 report before continuing. The pinned Click starter remains clean at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. No GitHub publishing has occurred.

## Evidence accounting

The five completed pre-Phase-4 runs were independently re-audited: 25 package executions, 50 successful Harbor trials, 474 Oracle feature executions and 60,850 Oracle regression executions. These correspond to 20 package hashes, 16 reference-patch hashes, 11 API families and 2,434 unique regression node IDs. Historical mutation results are 47/47 killed executions across 31 distinct mutant patches; the earlier 29/29 number did not cover all runs. Fixture, incomplete-run and draft evidence remain separate.

New run `phase4-harbor-42`: 5/5 accepted, zero rejected; 10 successful Harbor trials; NOP 0.0 / Oracle 1.0 throughout; 94 Oracle feature passes; 12,170 Oracle regression passes; 48/50 advanced mutation kills, two survivors, zero invalid. One survivor is automatically flagged potentially equivalent, still in the score denominator. The original reference implementations and upstream tests were not changed.

Across the six complete datasets the cumulative executions are now 30 accepted packages, 60 successful Harbor trials, 568 Oracle feature passes, 73,020 Oracle regression passes and 95 kills out of 97 mutation executions. These totals do not represent unique tasks/tests and exclude smoke reproductions, incomplete runs and the fixture.

## Delivered work

- Deterministic semantic evidence reports: AST shape, signatures, calls, docs/docstrings, contracts and documented recipes. PrefixGroup has high overlap with Click's AliasedGroup documentation; no proof-of-novelty claim.
- Ten mutation operator classes, with scoped single-site edits and honest killed/survived/invalid/potential-equivalence reporting. Legacy condition-negation mode remains available.
- Behavioral review maps plus stronger boundary/default/normalization tests. Final factory suite: 85 passed; original 34 tests unchanged.
- Path, manifest, reward-schema, network-schema and cross-run provenance hardening; new Docker capability/PID restrictions.
- Portable five-task release at `submissions/phase4-submission-release/`. Raw records are byte-preserved; normalized metadata uses relative paths. Checksums cover 873 payload files plus the inventory itself.
- 75/75 repeated package files, 20/20 candidate reports and 874/874 repeated export files identical. Offline verification passed after relocation. A relocated copy of the same task packages reproduced one real NOP/Oracle pair and a killed saved mutant; this is a single-task smoke reproduction, not a full relocated five-task campaign.

## Commands

```bash
bash scripts/run_factory.sh doctor
PYTHONPATH=src .venv/bin/python -m pytest -q tests
bash scripts/run_factory.sh audit
bash scripts/run_factory.sh audit --run-id phase4-harbor-42
bash scripts/run_factory.sh verify-export submissions/phase4-submission-release
.venv/bin/python -I submissions/phase4-submission-release/verify.py
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --grammar multi-module --mutation-mode advanced --mutants 10
```

Use new run/export names. Do not overwrite old evidence. Raw portable-reproduction evidence and live Docker configuration observations are in `evidence/phase4/`. The first failed after-the-fact container observation is documented separately; it was not counted as successful security verification.

## Remaining boundaries

Finite grammar; no unrestricted live generation or cross-module composition. Heuristic similarity is baseline-scoped and can rank unrelated APIs. Two mutation survivors remain disclosed. KeyboardInterrupt inheritance is not directly simulated. Stress tests and live providers remain unverified. Image/build dependency pins are incomplete. Checksums are not signatures; in-container self-reports are not secure attestation against hostile generated code. Secret screening is defense in depth. See the detailed security report before using the optional live adapter with untrusted models.

Keep all prior datasets and fixture evidence. Use the existing `.venv`, never Anaconda base. Do not stop unrelated Docker containers or publish without a new instruction. Development assistance: Codex (GPT-6); runtime generation: rules only.
