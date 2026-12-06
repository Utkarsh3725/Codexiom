# Development status

| Milestone | Actual status |
|---|---|
| Baseline | Clean pinned Click commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 |
| Historical five-run audit | 25 package executions, 50 trials, 474 Oracle feature passes, 60,850 regression passes |
| Historical uniqueness | 20 package hashes, 16 patch hashes, 11 API families, 2,434 regression IDs |
| Historical mutations | 47/47 executions killed, 31 unique mutant patches; prior 29/29 was not cumulative |
| Phase 4 semantic QA | Evidence-based reports for all five families; PrefixGroup high documented overlap |
| Phase 4 dataset | phase4-harbor-42: 5/5 accepted, no rejections |
| Phase 4 Harbor | 10 successful trials; every NOP 0.0 / Oracle 1.0 |
| Phase 4 Oracle tests | 94 feature passes, 12,170 regression passes |
| Phase 4 advanced mutations | 48 killed, 2 survived, 0 invalid; 1 survivor flagged potentially equivalent |
| Factory unit suite | 85 passed; original 34 unchanged |
| Determinism | 75/75 package files, 20/20 candidate reports, 874/874 export files identical |
| Portable release | Exactly five packages, raw evidence, normalized metadata, checksums and scripts |
| Portability validation | Isolated offline verification after relocation; genuine single-task Harbor/mutation smoke reproduction |
| Network and privileges | Actual no-network reports; two live Docker snapshots confirm cap-drop/no-new-privileges/PID controls |
| Security regression checks | Traversal, symlink, malformed-report, empty-manifest, tamper and cross-run rejection tests pass |
| Live provider | Still unverified; no mandatory paid API |
| Publishing | No GitHub publishing performed |

See PHASE4_RESULTS.md and PHASE4_SECURITY.md. Executions are not unique tasks. Mutation survivors and uncertainty remain visible. Incomplete runs, fixtures, drafts and smoke reproductions are excluded from complete-dataset totals.
