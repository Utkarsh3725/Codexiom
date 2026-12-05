# Phase 2 architecture and trade-offs

1. `repository.py` verifies the pinned Git commit and tracked cleanliness, extracts a commit-based archive, indexes actual Python AST definitions, and searches baseline plus locally available upstream main for public symbol conflicts.
2. `rules.py` discovers conversion capabilities from the inventory and synthesizes compatible public feature definitions from reusable operators. The rule families have different behavior: inclusive text length, casefold-aware prefix, Unicode normalization, integer divisibility, integer exclusion, finite float enforcement, and delimited collection parsing. Compatible operators can be composed in order to create new interactions.
3. `cases.py` independently evaluates specification-level rules against seeded input/configuration domains, writes concrete expected values, and emits black-box pytest cases including real Click `CliRunner` integration. The oracle never sees the generated source. Missing APIs are resolved inside tests, avoiding collection failures on NOP.
4. `providers.py` optionally replaces the grammar with three independent model requests (specification, hidden test generation, reference edits) using an authorized endpoint. Source changes are limited to existing selected Click modules and must parse. This provider is unverified against a live endpoint.
5. `builder.py` copies only the proven infrastructure from the fixture, not the fixture feature, patch, instruction or test manifests. It emits a real unified patch, builds a clean baseline environment and prepares the standard Harbor package. Manifest IDs come from actual execution.
6. `validator.py` first uses direct Docker `--network none` to run the full default baseline suite and feature tests, recording real node IDs. The candidate must have all feature tests fail and all required regressions pass. It then runs Harbor NOP and Oracle with one trial and concurrency one. The gate compares raw reports, verifier counts, job rewards, network evidence and manifests before acceptance. Rejected candidates are moved out of the accepted dataset.
7. `mutation.py` optionally negates selected conditions in introduced APIs, creates separate patches and runs the suite in Docker. Invalid execution or collection does not count as a detected mutant. This is a bounded probe, not exhaustive mutation testing; equivalent mutants may survive.
8. `pipeline.py` orchestrates the run, enforces feature-family diversity for the five-task rule dataset, records failures, and writes machine-readable and human-readable evidence. The seed deterministically selects rule variants and test cases. Live model determinism is not guaranteed. A failed candidate is rejected; the next distinct candidate is attempted within the configured bound.

## Validation matrix

| Pass | Feature outcomes | Regression outcomes | Reward |
|---|---|---|---|
| Direct Docker calibration | all individual failures | default suite clean | not a Harbor result |
| Harbor NOP | all individual failures | required IDs pass; default suite clean | exactly 0.0 |
| Harbor Oracle | all pass | required IDs pass; default suite clean | exactly 1.0 |
| Infrastructure/collection failure | not a legitimate test outcome | not valid | reject/null |

The previously tested Harbor `public` network policy plus task Compose `network_mode: none` avoids a known Docker Desktop capability error. The installed Harbor 0.25.0 source explicitly supports task Compose overrides. New verifier code refuses to execute generated tests if a non-loopback interface is observed. This guard still needs confirmation in an actual generated-task Harbor run. Network isolation may prevent using in-container remote model agents without a separately configured evaluation setup; this submission focuses on NOP/Oracle and offline verification.

## Meaningful variation and limitations

Seed 42 draft generation selected a delimited collection parser, divisibility constraint, finite float check, Unicode normalizer, and integer exclusion constraint as its first five distinct families. These are behaviorally different, not renamed copies; nevertheless they are all parameter type extensions. For broader module coverage, the optional live provider can propose new features in other Click modules. Neither an exact-name check nor a model's novelty statement guarantees semantic novelty: review candidates against upstream documentation before publishing. Existing Click custom callbacks can express many behaviors; the proposed features aim to add reusable built-in types without changing defaults.

## Security and reproducibility

No arbitrary model-generated shell commands are run on the host. The pipeline only writes patches and Python test source, executes generated code in Docker, and keeps API credentials out of task packages. Tests have no network dependency. Do not pass credential files, privileged flags, unrelated bind mounts, or a Docker socket into candidate containers. The local clone remains unchanged. Pin exact dependencies and image digests in a future refinement if judging time permits; the fixture's image tag is currently mutable.
