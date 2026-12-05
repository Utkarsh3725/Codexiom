# Phase 3 engineering report

Phase 3 adds repository-aware generation across five additional Click modules while preserving the existing parameter-type generator. Implementation milestone: `e58aee2`. Baseline: `pallets/click` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`; tracked starter files remain clean.

## Architecture and feature scope

The immutable registry in `src/codexiom/features.py` records required AST capabilities, target module, behavioral category, relative complexity, policy domains, public interface, acceptance requirements and baseline overlap. Discovery forms policy variants and uses deterministic seeded ranking to cover different families, modules, categories and complexity levels. The five-task gate rejects duplicate public APIs, families, modules and categories.

Reference code and independent behavioral tests are emitted by separate modules from the public specification. Test emitters cannot access reference source. Existing package building, actual node-ID calibration, Docker isolation and Harbor acceptance gates are reused. No final task packages are stored in the grammar. Each accepted package is generated from a commit-verified archive, public specification, generated tests and generated patch.

| New API | Target | Behavior and overlap review | Feature tests per package |
|---|---|---|---:|
| `echo_records` | `utils.py` | Streaming record output with numbering, empty-record filtering, prefixes and count. Composes `echo`; does not replace it or invoke a pager. | 14 |
| `ListFormatter` | `formatting.py` | Opt-in `HelpFormatter` subclass for marked/numbered lists and hanging indentation. Uses existing ANSI-aware wrapping; distinct from two-column `write_dl`. | 14 |
| `PrefixGroup` | `core.py` | Unique visible command prefixes, exact-name priority, minimum length, ambiguity and resilient parsing. Built-in opt-in policy at an existing custom-group extension point. | 16 |
| `confirm_token` | `termui.py` | Predetermined typed-token confirmation, bounded attempts and strip/casefold policies. Distinct from yes/no confirmation or repeating user-entered text. | 22 |
| `assert_output_lines` | `testing.py` | Exact or ordered-subsequence line assertions over stdout/stderr/mixed output with explicit normalization. Adds assertions to existing decoded `Result` streams. | 20 |

The original `types.py` grammar remains available as the default `--grammar types`. Phase 3 is selected explicitly with `--grammar multi-module`. Seed 42 and seed 0 select complementary defaults for all five families. These are policy variants within five families, not ten independent feature concepts.

## Actual completed validation

Tools used: project `.venv`, Python 3.12.14, Docker Desktop engine 29.10.1, Harbor 0.25.0, Git, pytest. Development assistant: Codex (GPT-6). Runtime provider: deterministic `rules`; no live model or model API was used.

The factory unit suite passed **34 tests**, including the original seven unchanged tests and 27 new checks. All ten policy variants produced parseable, baseline-applicable patches. Capability loss, deterministic ranking, policy variation, test/solution separation, patch scope, repeated package bytes, diversity rejection and scoped mutation generation were checked.

Primary completed run: [`phase3-harbor-42-b`](../evidence/factory/phase3-harbor-42-b/dataset_manifest.json).

- 5/5 accepted packages, zero rejected candidates.
- 10 actual successful Harbor trials; every NOP reward 0.0 and Oracle reward 1.0.
- 86 Oracle feature passes. All 86 corresponding feature tests fail individually on NOP, with no collection errors.
- 12,170 Oracle regression passes: 2,434 per package. Every NOP also passes the same 2,434 required regression IDs.
- Each default upstream suite records 24 skips and one expected failure; stress tests remain excluded by upstream configuration.
- 10/10 bounded mutations killed, zero survived, zero invalid. Mutation execution requires the complete calibrated feature manifest and every required regression ID passing.
- Actual network isolation reports pass in calibration, Harbor and mutation runs. No network guard or acceptance gate was weakened.

The read-only [audit output](../evidence/factory/phase3-harbor-42-b/audit.json) rechecks package checksums, raw Harbor reports, reward consistency and mutation outcomes. Accepted packages are under `generated_tasks/phase3-harbor-42-b/`.

## Complementary-policy validation

The second completed run, [`phase3-harbor-0`](../evidence/factory/phase3-harbor-0/dataset_manifest.json), also accepted 5/5 packages with zero rejected candidates. It recorded 10 successful Harbor trials, 86 Oracle feature passes, 12,170 Oracle regression passes and 10/10 killed mutations (zero survived or invalid). Its [raw-evidence audit](../evidence/factory/phase3-harbor-0/audit.json) passed.

| Completed run | Accepted | Harbor trials | NOP / Oracle | Oracle feature passes | Oracle regression passes | Killed mutations |
|---|---:|---:|---|---:|---:|---:|
| phase3-harbor-42-b | 5 | 10 | 0.0 / 1.0 for all | 86 | 12,170 | 10/10 |
| phase3-harbor-0 | 5 | 10 | 0.0 / 1.0 for all | 86 | 12,170 | 10/10 |
| Completed Phase 3 total | 10 | 20 | All expected rewards | 172 | 24,340 | 20/20 |

These two completed runs cover all ten default-policy specifications across five distinct families. Totals exclude the incomplete first Phase 3 run, prior Phase 2 datasets, direct calibration and mutation-suite test executions. Every NOP trial also passed its full required regression manifest. The original and incomplete datasets remain available separately.

## Failures retained and corrected

`phase3-harbor-42-a` remains an incomplete 4/5 run. Both `ListFormatter` policy variants were rejected with 13 passing feature tests and one failing test: the generated custom-help integration assertion expected two trailing newlines. Inspection of baseline `Command.get_help` showed it strips trailing newlines before Click emits one newline. The generator's exact-output expectation was corrected to the existing contract; the reference solution was unchanged. Neither upstream tests nor verifier assertions were changed. The run also records four duplicate-API rejections while trying remaining variants of already accepted families.

The original rejected test packages remain under `worktrees/factory/phase3-harbor-42-a/`; raw trial failures remain under `evidence/factory/phase3-harbor-42-a/`. Drafts `phase3-draft-42-a` and `phase3-draft-42-b` predate the correction. The corrected repeated drafts are `phase3-draft-42-c` and `phase3-draft-42-d`.

## Reproducibility and preservation

- Corrected repeated seed-42 generation: **75/75 identical package files** between `phase3-draft-42-c` and `phase3-draft-42-d`.
- Legacy seed-42 generation: same original five symbols and **65/65 identical non-calibrated package files** against the first preserved Phase 2 dataset. The ten manifest files are excluded because draft node-ID manifests are intentionally empty until actual Docker calibration. See `evidence/factory/phase3-types-compat-42/compatibility.json`.
- All three original completed datasets were re-audited against raw Harbor reports and package hashes: 15 accepted packages, 302 Oracle feature passes, 36,510 Oracle regression passes. Each original run has 9/9 detected mutations. These counts exclude Phase 3 and the fixture.
- No existing generated dataset, fixture evidence or baseline source was overwritten. No unrelated Docker container was stopped or removed. Nothing was published to GitHub.

## Files created and modified

Created:

- `src/codexiom/features.py`: capability contracts, family registry, specifications, policy discovery/ranking and candidate assembly.
- `src/codexiom/feature_solutions.py`: family reference-source emitters.
- `src/codexiom/feature_cases.py`: independent behavioral test emitters.
- `tests/test_features.py`: Phase 3 architecture and mutation-evidence unit checks.
- `scripts/audit_phase3.py`: read-only verification of actual evidence and repeated draft bytes.
- `docs/PHASE3_PLAN.md` and this report.
- New timestamp-independent run directories under `evidence/factory/`, `generated_tasks/` and `worktrees/factory/`; earlier directories retained.

Modified:

- `src/codexiom/cli.py`: explicit grammar selection.
- `src/codexiom/pipeline.py`: grammar routing, module/category diversity and metadata.
- `src/codexiom/mutation.py`: complete-manifest and exit-code checks; zero-budget handling.
- `README.md`, `docs/FACTORY_ARCHITECTURE.md`, `docs/HANDOVER.md`, `docs/DEVELOPMENT_STATUS.md`: current architecture, evidence and reproduction instructions.

`tests/test_factory.py`, the baseline clone, fixture scripts and network guards remain unchanged.

## Reproduction commands

From the existing workspace, with Docker Desktop running:

```bash
bash scripts/run_factory.sh doctor
PYTHONPATH=src .venv/bin/python -m pytest -q tests

# New run IDs are required; these names differ from the recorded runs.
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --grammar multi-module --mutants 2 --run-id phase3-reproduce-42
bash scripts/run_factory.sh generate --count 5 --seed 0 --provider rules --grammar multi-module --mutants 2 --run-id phase3-reproduce-0

bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --grammar multi-module --draft-only --run-id phase3-reproduce-draft-a
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --grammar multi-module --draft-only --run-id phase3-reproduce-draft-b
PYTHONPATH=src .venv/bin/python scripts/audit_phase3.py phase3-reproduce-42 --repeat phase3-reproduce-draft-a phase3-reproduce-draft-b
PYTHONPATH=src .venv/bin/python scripts/audit_phase3.py phase3-reproduce-0

# Inspect the actual preserved run without executing another trial.
bash scripts/run_factory.sh report --run-id phase3-harbor-42-b
PYTHONPATH=src .venv/bin/python scripts/audit_phase3.py phase3-harbor-42-b --repeat phase3-draft-42-c phase3-draft-42-d

# Legacy generation remains the default.
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --draft-only
```

## Remaining limitations

This is a disclosed finite grammar with five new families and ten default-policy specifications, in addition to the legacy type grammar. It does not invent unrestricted features or compose multiple new modules into one task. A multi-module run can accept at most five independent families; duplicate policy variants are rejected. Complexity levels are relative author-assigned categories, not measured task difficulty.

Semantic review is against the pinned source and nearby documented APIs, with exact-name checks against the baseline and locally available `origin/main`. It does not establish novelty against all Click extensions or current internet sources. Some features provide built-in conveniences for behavior users can implement with existing primitives.

Mutation testing negates a bounded set of conditions in newly added APIs. A 100% score on these probes is not exhaustive mutation coverage. There is no automated per-candidate repair loop. The Docker base image tag and build-tool range inherited from the fixture are not fully digest-pinned. Stress tests and live-model generation remain unverified. Reproducibility here means same-seed package bytes with the same baseline, generator and configuration; Harbor runtime logs/timings are not byte deterministic.
