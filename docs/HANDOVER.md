# Development handover

## Verified participant-side milestone

Commit `a236193` contains the initial Harbor integration fixture. The user executed Harbor NOP 0.0 / Oracle 1.0, 14 feature tests, 2,434 passing Linux regression tests in both runs, no exceptions. Baseline commit: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Fixture is infrastructure, not a member of the final dataset.

## Phase 2 delivered

A Python CLI, AST repository analyzer, rule synthesis grammar, separate case oracle, optional OpenAI-compatible model adapter, package builder, real Docker calibration, Harbor validation gate, optional semantic mutation probe, candidate diversity gate, evidence reporting and unit checks. `scripts/run_factory.sh` uses the existing virtual environment without reinstalling dependencies. The update does not overwrite the fixture or baseline evidence.

## Tests actually performed by update author

- Actual repository inventory: 17 Python modules, 148 public definitions, 43 test files.
- Eleven deterministic draft packages generated from the pinned repo and exact public-symbol searches checked against its baseline and available upstream main.
- All eleven patches applied to fresh source copies; 254 local feature tests failed on baseline and passed on corresponding reference sources; no collection errors. First five drafts: 100 tests total.
- 970 targeted upstream regression tests passed on the unmodified source and on each of the first five patched sources.
- These are local Linux Python 3.13.5/pytest 9.0.2 tests, not the participant's Docker/Harbor environment. See `docs/LOCAL_QA.md`.

## Next action

```bash
bash scripts/run_factory.sh doctor
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --mutants 2
bash scripts/run_factory.sh report
```

Inspect candidate rejection logs if any. If a task fails the network guard, inspect Harbor Compose configuration; do not simply remove the guard or invent successful rewards. If Docker builds fail, inspect `evidence/factory/<run-id>/docker_build.log`. If Harbor reports invalid results, inspect each candidate's `harbor/nop.log` and `harbor/oracle.log` plus raw verifier files. Preserve failures. A new generation command creates a new unique run directory instead of overwriting evidence.

## Pending

Actual five-task Docker/Harbor execution on the Mac; actual mutation results; semantic novelty and feature-quality review; broader live model generation (optional and unverified); final reproducibility review and submission artifacts. Automated candidate rejection/replacement exists, but per-candidate LLM repair is not implemented. Never claim a completed final dataset until the manifest shows five accepted tasks and actual raw evidence supports them. Do not overwrite validated work or mutate the baseline clone.
