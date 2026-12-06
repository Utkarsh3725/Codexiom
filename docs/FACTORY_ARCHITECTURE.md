# Factory architecture and trade-offs

1. `repository.py` verifies the pinned Git commit and tracked cleanliness, extracts a commit-based archive, indexes actual Python AST definitions, and searches baseline plus locally available upstream main for public symbol conflicts.
2. `rules.py` discovers conversion capabilities from the inventory and synthesizes compatible public feature definitions from reusable operators. The rule families have different behavior: inclusive text length, casefold-aware prefix, Unicode normalization, integer divisibility, integer exclusion, finite float enforcement, and delimited collection parsing. Compatible operators can be composed in order to create new interactions.
3. `cases.py` independently evaluates specification-level rules against seeded input/configuration domains, writes concrete expected values, and emits black-box pytest cases including real Click `CliRunner` integration. The oracle never sees the generated source. Missing APIs are resolved inside tests, avoiding collection failures on NOP.
4. `providers.py` optionally replaces the grammar with three independent model requests (specification, hidden test generation, reference edits) using an authorized endpoint. Source changes are limited to existing selected Click modules and must parse. This provider is unverified against a live endpoint.
5. `builder.py` copies only the proven infrastructure from the fixture, not the fixture feature, patch, instruction or test manifests. It emits a real unified patch, builds a clean baseline environment and prepares the standard Harbor package. Manifest IDs come from actual execution.
6. `validator.py` first uses direct Docker `--network none` to run the full default baseline suite and feature tests, recording real node IDs. The candidate must have all feature tests fail and all required regressions pass. It then runs Harbor NOP and Oracle with one trial and concurrency one. The gate compares raw reports, verifier counts, job rewards, network evidence and manifests before acceptance. Rejected candidates are moved out of the accepted dataset.
7. `mutation.py` retains legacy condition negation and can route to the advanced single-site engine. It creates separate patches and runs the suite in Docker. Invalid execution or collection does not count as a detected mutant. This is a bounded probe, not exhaustive mutation testing; equivalent mutants may survive.
8. `pipeline.py` orchestrates the run, enforces feature-family diversity for the five-task rule dataset, records failures, and writes machine-readable and human-readable evidence. The seed deterministically selects rule variants and test cases. Live model determinism is not guaranteed. A failed candidate is rejected; the next distinct candidate is attempted within the configured bound.

## Validation matrix

| Pass | Feature outcomes | Regression outcomes | Reward |
|---|---|---|---|
| Direct Docker calibration | all individual failures | default suite clean | not a Harbor result |
| Harbor NOP | all individual failures | required IDs pass; default suite clean | exactly 0.0 |
| Harbor Oracle | all pass | required IDs pass; default suite clean | exactly 1.0 |
| Infrastructure/collection failure | not a legitimate test outcome | not valid | reject/null |

The previously tested Harbor `public` network policy plus task Compose `network_mode: none` avoids a known Docker Desktop capability error. The installed Harbor 0.25.0 source explicitly supports task Compose overrides. New verifier code refuses to execute generated tests if a non-loopback interface is observed. The guard has been confirmed in preserved Phase 2 runs and is retained for Phase 3. Dormant kernel tunnel interfaces are allowed only when down; active non-loopback interfaces or routes are rejected. Network isolation may prevent using in-container remote model agents without a separately configured evaluation setup; this submission focuses on NOP/Oracle and offline verification.

## Meaningful variation and limitations

Seed 42 draft generation selected a delimited collection parser, divisibility constraint, finite float check, Unicode normalizer, and integer exclusion constraint as its first five distinct families. These are behaviorally different, not renamed copies; nevertheless they are all parameter type extensions. Phase 3 adds a deterministic multi-module grammar; the optional live provider can also propose features in other modules but remains unverified. Neither an exact-name check nor a model's novelty statement guarantees semantic novelty: review candidates against upstream documentation before publishing. Existing Click custom callbacks can express many behaviors; the proposed features aim to add reusable built-in types without changing defaults.

## Security and reproducibility

No arbitrary model-generated shell commands are run on the host. The pipeline only writes patches and Python test source, executes generated code in Docker, and keeps API credentials out of task packages. Tests have no network dependency. Do not pass credential files, privileged flags, unrelated bind mounts, or a Docker socket into candidate containers. The local clone remains unchanged. Pin exact dependencies and image digests in a future refinement if judging time permits; the fixture's image tag is currently mutable.

## Phase 3 extension

`features.py` is the public-contract registry. Frozen `Family`, `Capability` and `FeatureSpec` records define module, required discovered symbols/methods, behavioral category, complexity, policy domains, interface, acceptance requirements and overlap review. Discovery forms the Cartesian product of policy domains, then ranks candidates using seeded tie ordering and novelty of family, module, category and complexity. Five different families precede policy variants. The gate rejects duplicate APIs and, for datasets of up to five tasks, duplicate modules/categories/families. Complexity is a declared relative level (1–3), not a measured difficulty score.

`feature_solutions.py` contains reusable family source emitters. `feature_cases.py` independently emits black-box scenarios and concrete expected outcomes from the public policies. Neither imports the other's emitter. The tests resolve APIs lazily so baseline absence causes individual failures instead of collection errors. The family templates are human-authored grammar definitions, not stored final task packages. This is a bounded synthesizer: five families and ten default-policy specifications, not unbounded semantic generation. It does not yet compose operations across these modules into a single feature.

The five extension contracts are record-aware output, hanging list formatting, visible command-prefix resolution, bounded confirmation-token input and normalized captured-output assertions. Every specification records its overlap with nearby Click functionality. The reference implementations use existing `echo`, `wrap_text`, `Group`, `prompt` and `Result` contracts. The original type grammar, case oracle, public CLI defaults and package layout remain compatible.

`pipeline.py` selects `--grammar types` (default) or `--grammar multi-module`, stores the selected grammar in the manifest and records module/category/complexity metadata for new families. Existing model-provider behavior is unchanged; an explicit multi-module grammar with a live provider is rejected rather than silently ignored.

`mutation.py` scopes condition negation to newly introduced symbols, covering all new families. A mutation outcome is valid only with exactly the calibrated feature IDs, all required regression IDs passing, clean collection, consistent exit codes and verified network isolation. Invalid runs never count as kills. `scripts/audit_phase3.py` rechecks package hashes, raw Harbor evidence, mutation outcomes and optional repeated draft bytes without running trials.

`tests/test_features.py` checks capability loss, missing methods, seeded ranking and complexity coverage, policy variation, source/test separation, all variant patches, repeated package checksums, diversity rejection, scoped mutations, evidence classification and overwrite refusal. Existing factory tests remain unchanged. See `PHASE3_RESULTS.md` for actual execution results.

## Phase 4 extension

`semantic.py` augments exact-symbol rejection with deterministic AST/signature/call/docstring/contract/documentation comparisons, including parsed documentation recipes. Reports separate numeric review rankings from curated overlap findings. High overlap is disclosed for PrefixGroup rather than silently converted into a novelty pass. No heuristic claims semantic proof.

`advanced_mutation.py` adds boundary, comparison, Boolean, return, validation-bypass, exception, default-value, output-order and state-omission mutations, alongside condition negation. Only introduced definitions are eligible. The selection favors operator coverage, records stable identities and source sites, and preserves surrounding source. `mutation.py` distinguishes valid kills, survivors and invalid execution; potential-equivalence assessments remain a subset of survivors and do not inflate scores. Legacy mode remains default.

`behavioral.py` maps eight reviewed quality dimensions to actual test functions/node IDs and records limitations. Additional assertions strengthen public behavior without changing the reference implementations or original tests. The new five-task run uses 94 feature cases, compared with Phase 3's 86 per run.

`integrity.py` provides path confinement, symlink rejection, nonempty unique node manifests and export screening. `evidence.py` independently checks calibration, job/trial/verifier consistency, agent identity, network reports, package hashes, mutation results and source-run provenance. Historical absolute paths are never followed. Existing unit-fixture validation remains compatible; malformed report types and missing evidence fail closed.

`exporter.py` re-audits a completed source run and selects exactly five distinct validated families. It copies package/raw evidence bytes, writes a separate normalized manifest and provenance hash map, includes a minimal standard-library verification runtime, and checks every payload file. The portable verifier rejects extra/missing files, unsafe paths, normalized metadata changes beyond approved paths and raw-evidence inconsistencies. `reproduce.py` runs actual Harbor and saved mutation patches into a fresh external directory. No baseline checkout or factory venv is copied into the bundle.

New packages add capability dropping, privilege-escalation prevention and PID limits to the existing no-network Compose override. The fixture and historical packages remain unchanged. See PHASE4_RESULTS.md and PHASE4_SECURITY.md for actual outcomes, failure corrections and the remaining container/evidence trust boundary.
