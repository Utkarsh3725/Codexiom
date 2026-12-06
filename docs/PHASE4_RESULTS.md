# Phase 4 engineering report

Implementation milestone: `665db02`. Development assistant: Codex (GPT-6); runtime provider: deterministic rules, with no live model calls or mandatory paid API. Python 3.12.14, Docker 29.10.1 and Harbor 0.25.0 were used. Baseline remains pallets/click at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` with tracked starter files clean.

## Independently verified starting metrics

The audit read package hashes, actual calibration manifests, raw Harbor job/trial/verifier records, network evidence and mutation outcomes. The five completed pre-Phase-4 runs contain:

| Measure | Verified value | Interpretation |
|---|---:|---|
| Accepted package executions | 25 | Across five complete runs, not 25 unique feature concepts |
| Successful Harbor trials | 50 | NOP and Oracle per accepted package |
| Oracle feature test executions | 474 | Includes repeated tests across runs |
| Oracle regression executions | 60,850 | Repeated execution of 2,434 distinct required node IDs |
| Distinct package hashes | 20 | Byte identity, not semantic uniqueness |
| Distinct reference patch hashes | 16 | Includes different policy defaults |
| API symbols / families | 11 | Six type families and five multi-module families |
| Distinct test-source hashes | 20 | Same file can execute in multiple runs |
| Distinct (test-source hash, node ID) pairs | 374 | Better identity than bare IDs, which collide across packages |
| Mutation executions | 47/47 killed | Three runs of 9 plus two runs of 10 |
| Distinct mutant patch hashes | 31 | Repeated mutations are not unique mutations |
| Existing factory unit tests | 34 passed | Verified before implementation |

The reported 29/29 mutation total combines only one original 9-mutant run and the two 10-mutant Phase 3 runs; it is not the full cumulative execution count. Incomplete runs and the integration fixture are excluded throughout. See [`historical_audit.json`](../evidence/phase4/historical_audit.json). Raw historical evidence was not rewritten.

## Architecture

- `semantic.py` builds an offline corpus of named AST definitions, method/constructor signatures, docstrings, documentation sections and parseable documented recipes. It ranks structural, parameter-name, call-name and lexical contract similarities. Curated behavioral findings are separately labeled, with source paths, line references and source hashes. Exact-symbol rejection remains intact.
- `advanced_mutation.py` emits deterministic single-site AST changes only inside newly introduced definitions. Operator-diverse selection precedes second sites. Decorators and surrounding baseline source are preserved. The legacy engine and CLI default remain available.
- `behavioral.py` maps eight quality dimensions to actual generated test functions and calibrated node IDs; missing anchors are visible review gaps. New tests add numbering boundaries, minimum-prefix boundaries/defaults, combined token normalization/exhaustion and normalization of expected empty lines. Existing assertions and reference implementations are retained.
- `integrity.py` and `evidence.py` provide confined paths, duplicate-free node manifests, export screening and raw-evidence verification independent of historical absolute paths. Job/trial agent identity, calibration, network evidence, package hashes, mutation outcomes and source-run binding are checked.
- `exporter.py` creates exactly five selected validated packages plus raw provenance, normalized portable metadata, checksums and a standard-library-only verifier/reproducer. Export fails on unsafe paths, suspicious secrets, incomplete evidence or an existing destination.
- The pipeline records semantic and behavioral reports per candidate. New packages add Docker capability/PID restrictions. Host acceptance schemas and mutation accounting are stricter; no existing gate is weakened.

## Semantic novelty findings

| Family | Overlap assessment | Evidence and added contract |
|---|---|---|
| `echo_records` | Moderate | `utils.echo`, `termui.secho`, `echo_via_pager` and docs/utils.md already cover output/iterables. Prefixing, numbering, filtering and emitted-count behavior are convenience policies over existing primitives. |
| `ListFormatter` | Moderate | `HelpFormatter.write_dl`, `write_usage` and `wrap_text` supply formatting/wrapping. List enumeration and hanging-list layout are the added interface, not a new wrapping algorithm. |
| `PrefixGroup` | **High** | docs/extending-click.md contains `AliasedGroup.get_command`, with the same central unique-prefix behavior. The new policies are minimum prefix length, hidden-command exclusion and resilient parsing. It should not be presented as a novel command-resolution concept. |
| `confirm_token` | Moderate | `prompt`, `confirm` and docs/prompts.md already implement prompting/confirmation. A predetermined token and finite attempt budget are incremental opt-in behavior. |
| `assert_output_lines` | Moderate | `Result` already decodes streams and docs/testing.md demonstrates output assertions. Ordered-subsequence matching and explicit normalization provide a reusable testing convenience. |

For `PrefixGroup.get_command`, the documented `AliasedGroup.get_command` ranked first with a heuristic score of 0.4879. That number is a review rank, **not a probability or proof of novelty**. Some unrelated definitions rank highly for other families (for example `_compat.open_stream` for the output assertion helper), demonstrating why numeric scores cannot replace behavioral review. The corpus includes publicly named functions in private modules; that does not make them stable public APIs. All comparisons are against the pinned repository, not the current internet or all Click extensions.

Every new candidate has `semantic_novelty.json` and `behavioral_quality.json` in its evidence directory. Quality maps cover positive/negative behavior, boundaries, invalid inputs, defaults, backward compatibility, error handling and integration. Actual upstream regression execution supplies backward-compatibility evidence; source mapping alone does not. KeyboardInterrupt propagation is inherited through prompt but is not directly simulated by the black-box suite.

## Actual Phase 4 validation

Run: [`phase4-harbor-42`](../evidence/factory/phase4-harbor-42/dataset_manifest.json).

| Task | NOP | Oracle | Oracle feature passes | Required regression passes | Mutations killed / attempted |
|---|---:|---:|---:|---:|---:|
| confirm_token | 0.0 | 1.0 | 23 | 2,434 | 9/10 |
| assert_output_lines | 0.0 | 1.0 | 21 | 2,434 | 10/10 |
| echo_records | 0.0 | 1.0 | 17 | 2,434 | 10/10 |
| PrefixGroup | 0.0 | 1.0 | 19 | 2,434 | 9/10 |
| ListFormatter | 0.0 | 1.0 | 14 | 2,434 | 10/10 |
| Total | All expected | All expected | **94** | **12,170** | **48/50** |

All five candidates were accepted with zero rejected candidates and ten successful Harbor trials. Every NOP feature test failed individually; every NOP also passed all 2,434 required regressions. Each default upstream suite had 24 skips and one expected failure. Stress cases remain excluded. There were no invalid mutation executions.

The final factory suite passed **85 tests**, including the original 34 unchanged tests and 51 additional Phase 4 checks. Tests cover every operator, deterministic scoped mutations, recipe parsing, evidence schemas, path/symlink rejection, credential screening, exact-five selection, cross-run contamination, tampering and isolated verification after relocation.

## Mutation operators and actual results

| Operator | Killed | Survived | Notes |
|---|---:|---:|---|
| Boundary condition | 6 | 0 | Strict/inclusive comparator changes |
| Comparison replacement | 7 | 0 | Equality, direction, membership or identity replacement |
| Boolean replacement | 6 | 0 | And/Or replacement |
| Return value | 4 | 0 | Replace returned value |
| Validation bypass | 5 | 0 | Disable a raising guard |
| Exception handling/type | 5 | 0 | Runtime campaign changed raised exception types; handler broadening is supported and unit-tested |
| Default value | 5 | 0 | Change declared defaults |
| Output ordering | 3 | 2 | Reverse iteration |
| State-update omission | 2 | 0 | Omit augmented assignments |
| Legacy-style condition negation | 5 | 0 | Negate an If condition |

Score: **96% (48/50)**, with both survivors retained in the denominator. Reversing `confirm_token`'s range loop leaves its iteration value unused and was automatically annotated `potentially_equivalent`; no equivalence proof is claimed. Reversing PrefixGroup's command search also survived. Under the declared contract, unique matches and sorted ambiguity diagnostics may be order-insensitive; the engine conservatively leaves this as a survivor. No internal-order assertion was added merely to kill it. All raw mutant patches and actual reports are preserved.

## Portability and integrity

Final bundle: [`submissions/phase4-submission-release`](../submissions/phase4-submission-release/README.md).

```text
phase4-submission-release/
  README.md, LIMITATIONS.md
  dataset_manifest.json              # normalized, bundle-relative paths
  checksums.json                     # SHA-256 inventory
  verify.py                          # offline, standard library only
  reproduce.py                       # actual Harbor and saved mutation reruns
  tools/codexiom/                    # explicit verifier runtime, no venv/cache
  tasks/<five task directories>/     # byte-preserved validated packages
  evidence/raw/dataset_manifest.json # original bytes, original paths retained
  evidence/raw/candidates/...        # calibration, Harbor, mutation, novelty,
                                    # behavioral and network evidence
  evidence/normalized/
    provenance.json                 # source-relative copy hashes
    validation_summary.json
```

The release contains exactly five task packages and verifies 873 payload files plus its checksum inventory. Original raw paths are never followed. Original-copy hashes cover all task and raw-evidence files. The release was verified with isolated Python after copying to a new `/private/tmp` location. Tamper tests reject modified/missing/extra files, symlinks, traversal and changed provenance.

A relocated copy of the same five task packages also reproduced `confirm_token`: genuine NOP 0.0, Oracle 1.0, 23 Oracle feature passes, 2,434 Oracle regression passes and one killed saved mutant. This was a **single-task smoke reproduction**, not a claim of rerunning all five after relocation. Its raw evidence is preserved under `evidence/phase4/portable_reproduction_final/`. Two live reproduction containers were independently inspected for actual Docker configuration; see the security audit. Offline verification of the final release additionally checks strengthened source-run provenance.

An earlier export smoke reproduction also succeeded; smoke runs are excluded from the dataset totals. Historical and intermediate exports remain unchanged. Repeated generation produced 75/75 identical package files and 20/20 identical candidate JSON reports. Repeated export produced 874/874 identical files, including the checksum inventory. These comparisons are recorded in `evidence/phase4/determinism.json`.

## Security findings and meaningful corrections

See [PHASE4_SECURITY.md](PHASE4_SECURITY.md) for the detailed audit and trust boundaries. Fixed concrete gaps include malformed report acceptance, empty/duplicate manifests, path/symlink handling, bind-path ambiguity, evidence-directory reuse and cross-run provenance binding. New Harbor packages drop capabilities and prohibit privilege escalation. Live inspection confirmed `network_mode=none`, `privileged=false`, `CapDrop=[ALL]`, `no-new-privileges`, PID limit 256 and no host mounts in both smoke trials.

During implementation, the semantic recipe parser initially missed AliasedGroup because an empty Markdown directive confused a regex fence parser. A failing unit test exposed this; a line-oriented fence parser fixed it. Harbor also omits default Oracle settings from some job configs; the auditor now handles that serialized default while independently verifying explicit trial agent identities. An initial post-run Docker inspection found no retained containers and was not counted as a pass; a subsequent live observer captured both trials successfully. These corrections did not alter historical reports, reference implementations or upstream tests. No Phase 4 candidate was rejected during the completed run.

## Files created and modified

Created: `semantic.py`, `advanced_mutation.py`, `behavioral.py`, `integrity.py`, `evidence.py`, `exporter.py` under `src/codexiom/`; `tests/test_phase4.py`; `scripts/inspect_run_containers.py`; Phase 4 plan/results/security documents; the new dataset, evidence and portable release.

Modified: `builder.py`, `cli.py`, `feature_cases.py`, `mutation.py`, `network_guard.py`, `pipeline.py`, `validator.py`; README, architecture, handover and status documentation. Original tests, source emitters, pinned Click repository, fixture and prior datasets/evidence remain unchanged. No GitHub publishing occurred.

## Exact reproduction commands

Use the existing project `.venv` and Docker Desktop. New run/export names must not already exist.

```bash
bash scripts/run_factory.sh doctor
PYTHONPATH=src .venv/bin/python -m pytest -q tests
bash scripts/run_factory.sh audit
bash scripts/run_factory.sh audit --run-id phase4-harbor-42

bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --grammar multi-module --mutation-mode advanced --mutants 10 --run-id phase4-reproduce-42
bash scripts/run_factory.sh export --run-id phase4-reproduce-42 --name phase4-reproduced-submission
bash scripts/run_factory.sh verify-export submissions/phase4-reproduced-submission

# Existing delivered release, no Docker needed for verification:
.venv/bin/python -I submissions/phase4-submission-release/verify.py
# Genuine rerun; output is new and outside the bundle:
.venv/bin/python -I submissions/phase4-submission-release/reproduce.py --output /private/tmp/codexiom-phase4-reproduction-new --mutants 10

# Legacy default remains supported:
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --draft-only
```

## Remaining limitations

Finite rule grammar; five new families and ten default policies, not unrestricted feature invention or cross-module composition. Similarity is heuristic and baseline-scoped. Mutation coverage is bounded with two survivors, one automatic potential-equivalence annotation. No signed provenance or adversarial grading attestation: generated code and reports share a container trust boundary. Credential patterns are defense in depth. Image tags/build ranges are not fully digest-pinned, build registries may be needed, stress tests are excluded, and live-model generation remains unverified. Complete relocated five-task reruns are supported by the script but only a single-task relocated smoke reproduction was executed.
