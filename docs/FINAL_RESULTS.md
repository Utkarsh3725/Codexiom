# Final submission results

**Codexiom · Innodata AI Hackathon 2026 · Track 1**

This document summarizes the final participant-executed run and the reported local verification outputs. The original machine-generated evidence remains unchanged in the run directory and portable release. This documentation update does not rerun Docker or Harbor.

## Release identity

- Run ID: `phase5-final-rules`
- Runtime provider: `rules`; grammar: `mixed`; seed: `42`; advanced mutation budget: `10` per task.
- Upstream: `pallets/click`, full commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.
- Source checkpoint: `477a0f7`; published evidence checkpoint: `1c7f380`.
- Release: [phase5-final-rules-release](../submissions/phase5-final-rules-release/).

| API | Module | NOP feature pass/total | Oracle feature pass/total | Passing regressions per trial | Mutants killed/attempted |
|---|---|---:|---:|---:|---:|
| confirm_token | termui.py | 0/23 | 23/23 | 2434 | 9/10 |
| assert_output_lines | testing.py | 0/21 | 21/21 | 2434 | 10/10 |
| echo_records | utils.py | 0/17 | 17/17 | 2434 | 10/10 |
| ListFormatter | formatting.py | 0/14 | 14/14 | 2434 | 10/10 |
| DelimitedText | types.py | 0/24 | 24/24 | 2434 | 10/10 |
| Total | 5 distinct modules | 0/99 | 99/99 | 12,170 across five Oracle trials | 49/50 |

All five NOP rewards were 0.0 and all five Oracle rewards were 1.0. Each Linux trial reported 2,434 passes, 24 skips and one expected failure in the upstream default suite. The default suite excludes stress tests. No unexpected regression failure was reported. All ten final trials recorded verified network isolation. One surviving mutant is flagged potentially equivalent; that flag is not a separate additional execution.

## Verification commands

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q tests
bash scripts/run_factory.sh audit --run-id phase5-final-rules
.venv/bin/python -I submissions/phase5-final-rules-release/verify.py
```

The participant reported 141 passing factory tests in 15.03 seconds, an audit of five accepted packages and ten Harbor trials, and successful portable verification of 879 payload files. The checksum inventory itself is the additional 880th tracked release file. See the [manifest](../submissions/phase5-final-rules-release/dataset_manifest.json), [validation summary](../evidence/factory/phase5-final-rules/validation_summary.md) and [raw evidence](../submissions/phase5-final-rules-release/evidence/raw/).

## Historical context (not the final dataset)

The participant's earlier audits and the final run together report 35 accepted package executions, 70 successful Harbor trials, 667 Oracle feature passes, 85,190 Oracle regression passes and 144 of 147 recorded mutation executions detected across seven completed runs. These are cumulative execution totals, not unique task, test or mutant counts. Some historical runs are retained locally and are not included in the public final release. The final submission contains exactly five tasks, and its metrics should be the primary evaluation figures.

Reproducibility checks covered two accepted seed-42 runs (75/75 identical package files), two mixed-grammar seed-42 draft runs (75/75 identical files), and a prior Phase 4 export comparison (874/874 files). Drafts were never counted as accepted tasks. These comparisons concern artifact bytes in specific tested runs, not timing or live-model determinism.

## Experimental model path

Local Ollama inference succeeded with installed Qwen2.5-Coder models, and structured proposals were recorded. No end-to-end LLM-authored benchmark was accepted. The two final experiments returned:

- `phase5-live-final-01`: 14B; infrastructure endpoint unavailable or timed out; 0 accepted.
- `phase5-live-final-02`: 7B; output token budget exhausted; 0 accepted.

These are preserved local experimental outcomes, not successful Harbor trials. The release uses deterministic rules only. The provider integration and bounded repair architecture remain experimental; the source implementation and mock/unit tests do not prove live benchmark generation quality.

See [Phase 5 architecture](PHASE5_ARCHITECTURE.md), [completion update](PHASE5_COMPLETION.md) and the [release limitations](../submissions/phase5-final-rules-release/LIMITATIONS.md).
