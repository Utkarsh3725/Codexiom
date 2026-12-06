# Codexiom — Coding Task Factory

Innodata AI Hackathon 2026, Track 1. A reusable generator for realistic, opt-in Click features and Harbor 0.25.0 task packages. The reference solution and independent test oracle are emitted separately, and candidates only become accepted when actual Docker/Harbor evidence passes the validation gates.

## Phase 5 intelligent generation (in validation)

The incremental native provider path adds structured local Ollama generation,
contract review, independent tests/reference authors, bounded reference repair,
semantic selection and portable live-response provenance. The existing finite
rule modes and working Phase 4 release remain available. Current factory suite:
139 tests passed. A genuine 7b JSON probe succeeded; 14b feature generation is
being validated. A provider probe is not an accepted coding task.

See [architecture](docs/PHASE5_ARCHITECTURE.md), [plan](docs/PHASE5_PLAN.md),
[security review](docs/PHASE5_SECURITY.md) and [historical survivor review](docs/PHASE5_MUTATION_REVIEW.md).

```bash
bash scripts/run_factory.sh provider-check --model qwen2.5-coder:7b --run-id NEW_PROBE --infer
bash scripts/run_factory.sh generate --provider hybrid --model qwen2.5-coder:14b --intelligent --count 5 --run-id NEW_RUN --mutation-mode advanced --mutants 10
bash scripts/run_factory.sh performance --run-id NEW_RUN
```

Use new names; do not overwrite submissions. No model downloads or paid API
requests are needed for Ollama. External adapters remain unverified and require
explicit `--allow-paid` authorization as well as credentials. Local-model output
quality and semantic novelty are not guaranteed.

## Phase 4 quality assurance and portable submission

Phase 4 adds evidence-based semantic overlap reports, ten mutation operator classes, behavioral coverage reviews, stricter evidence/path checks and a portable five-task export. The new run accepted 5/5 packages: 10 successful Harbor trials, 94 Oracle feature passes, 12,170 Oracle regression passes and 48/50 detected advanced mutations (two survivors, zero invalid). The factory suite has 85 passing tests.

The historical audit confirms the reported 25 package executions / 50 trials / 474 feature passes / 60,850 regression passes across the five earlier completed runs. Those are cumulative executions: 20 distinct package hashes, 16 patch hashes and 11 API families. Historical mutation executions total 47/47, not 29/29. See [Phase 4 results](docs/PHASE4_RESULTS.md) and [security findings](docs/PHASE4_SECURITY.md).

```bash
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --grammar multi-module --mutation-mode advanced --mutants 10
bash scripts/run_factory.sh audit --run-id phase4-harbor-42
bash scripts/run_factory.sh verify-export submissions/phase4-submission-release
.venv/bin/python -I submissions/phase4-submission-release/verify.py
```

To export another completed run, use `export --run-id RUN_ID --name NEW_EXPORT_NAME`. Exactly five distinct validated families are required. Raw evidence is copied unchanged; a separate manifest uses relative paths. The delivered [portable release](submissions/phase4-submission-release/README.md) includes all five packages, genuine calibration/Harbor/mutation/network evidence, SHA-256 checksums, reproduction scripts, limitations and AI disclosure.

Semantic similarity is not proof of novelty: `PrefixGroup` substantially overlaps Click's documented `AliasedGroup` recipe. Both surviving mutants remain in the mutation-score denominator. Checksums are integrity checks, not signed provenance or adversarial execution attestation.

## Fast start (existing Mac workspace)

Keep Docker Desktop running. From the project root:

```bash
source .venv/bin/activate
bash scripts/run_factory.sh doctor
bash scripts/run_factory.sh analyze
PYTHONPATH=src .venv/bin/python -m pytest -q tests
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --mutants 2
bash scripts/run_factory.sh report
```

The default `rules` provider runs without external model access. It uses an AST inventory to discover Click's conversion contracts, selects different reusable grammar operators, composes them where compatible, and synthesizes the feature specifications, source patches and independently computed black-box test cases. No five final task packages are stored in the generator or copied from the integration fixture. The default `--grammar types` preserves Phase 2 behavior. Phase 3 adds `--grammar multi-module` for five other modules. Both are finite rule grammars, not general-purpose AI generation or live model calls.

For a quick non-Docker package check only:

```bash
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --draft-only
```

Drafts are stored under `worktrees/factory/` and have no measured Harbor rewards. **Do not submit them as accepted tasks.** A full generation run executes Docker baseline calibration and genuine Harbor NOP/Oracle checks for every accepted candidate.

## Reproduce from a fresh clone

Requirements: Python 3.12, Git, Docker running (Linux containers), Harbor 0.25.x, uv (or an isolated virtual environment). From this submission repository:

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install 'harbor==0.25.0' pytest
mkdir -p repositories
git clone https://github.com/pallets/click.git repositories/click
git -C repositories/click checkout --detach cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
bash scripts/run_factory.sh doctor
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --mutants 2
```

The fixture is infrastructure, not one of the final automatically generated tasks. It preserves the Dockerfile, verifier and Harbor layout proven on the participant's machine. Each new package includes a commit-verified source archive created from `git archive`, not from a modified working tree.

## Optional live model generation

The same validation engine can accept live, repository-aware candidates from a separately authorized OpenAI-compatible model endpoint. Live mode performs three separate calls: a feature specification, tests generated without the solution, and exact anchored source edits generated without tests. It uses the same package builder and validation gates. No external API is needed for rule mode.

If an Ollama model is already installed and serving locally:

```bash
ollama list
# Select an actual installed model name, do not use a placeholder.
bash scripts/run_factory.sh generate --count 5 --provider ollama --model YOUR_INSTALLED_MODEL
```

For another authorized endpoint, set `CODEXIOM_API_BASE`, `CODEXIOM_API_KEY` and `CODEXIOM_MODEL` in the shell without committing them. Then use `--provider openai`. Development-assistant subscriptions do not imply API access. The live adapter was implemented but has not been tested against an actual model endpoint in this update. Never claim a live generation run when using rules mode.

## Outputs

- `generated_tasks/<run-id>/<task>/`: only accepted Harbor packages; each has `instruction.md`, `task.toml`, `environment/`, `solution/`, `tests/`.
- `evidence/factory/<run-id>/dataset_manifest.json`: accepted, rejected, and draft candidates; seed, baseline commit, model/provider, validation summaries, package checksums and optional mutation results.
- `evidence/factory/<run-id>/validation_summary.md`: concise readable report.
- `evidence/factory/<run-id>/candidates/`: specifications, novelty checks, direct Docker calibration and raw Harbor job/trial/verifier evidence. Rejected candidates and reasons remain visible.

Revalidate a calibrated package using:

```bash
bash scripts/run_factory.sh validate generated_tasks/<run-id>/<task>
```

Use the actual folder names shown in the generation output. The validator requires an actual feature result, the calibrated regression manifest, exactly zero unexpected regression failures, and the official rewards (NOP 0.0, Oracle 1.0). A null reward or crash is a rejection, never a pass. Generated verifiers check that no non-loopback interface is active and no non-loopback route exists, in addition to the Compose `network_mode: none` workaround for Docker Desktop. Direct calibration uses Docker `--network none`.

## Phase 3 multi-module generation

```bash
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --grammar multi-module --mutants 2
```

The new registry uses discovered AST capabilities, public behavioral contracts and policy domains. It generates instructions, independent black-box tests and reference implementations separately. Seeded selection favors distinct target modules, behavioral categories and complexity levels. The existing types generator and its default CLI invocation are unchanged.

| Module | New opt-in API | Behavior |
|---|---|---|
| `utils.py` | `echo_records` | Stream records with filtering, prefixes, numbering and an emitted count |
| `formatting.py` | `ListFormatter` | Marked or numbered lists with wrapping and hanging indentation |
| `core.py` | `PrefixGroup` | Unique visible command prefixes, exact-match priority and ambiguity handling |
| `termui.py` | `confirm_token` | Typed-token confirmation with bounded attempts and normalization policies |
| `testing.py` | `assert_output_lines` | Exact or ordered-subsequence assertions over captured streams |
| `types.py` | Existing Phase 2 grammar | Conversion, normalization, numeric constraints and collections |

Each Phase 3 family has two generated default-policy variants; options expose the full contract at runtime. Variants of one family do **not** count as distinct accepted tasks. Multi-module mode currently supports at most five independent accepted families per run. See [Phase 3 engineering report](docs/PHASE3_RESULTS.md) for actual results, preserved failures, file inventory and reproduction commands.

## Preserved evidence

The original integration fixture and three Phase 2 datasets are preserved. Their manifests and raw reports confirm 15 accepted packages, 30 successful Harbor trials, 302 Oracle feature passes and 36,510 Oracle regression passes. Each accepted package has NOP 0.0 and Oracle 1.0. Each original five-task run detected 9/9 bounded mutations. These counts exclude the fixture and Phase 3 runs.

The historical authoring-sandbox results in `docs/LOCAL_QA.md` remain distinct from actual Harbor results. Current status and Phase 3 evidence are in `docs/HANDOVER.md` and `docs/PHASE3_RESULTS.md`.

## Limitations and attribution

See `docs/HANDOVER.md`, `docs/FACTORY_ARCHITECTURE.md`, and `docs/BASELINE.md`. Rule mode uses finite grammars, with composable type operators and capability-checked multi-module families. Exact-symbol searches of the baseline and locally available `origin/main` are evidence of API-name novelty, not proof of semantic novelty or an exhaustive review of current upstream changes. The Docker base image tag and a build-tool version range are inherited from the validated fixture, not fully digest-pinned. Mutation testing is optional and bounded. Failed candidates are rejected and subsequent candidates tried; automatic per-candidate LLM repair is not implemented. Only complete manifests supported by actual Harbor evidence count as completed datasets. Phase 3 includes baseline semantic-overlap reviews, not claims of globally novel functionality.

Development assistance: Claude Code (Haiku) created the initial fixture; ChatGPT completed the fixture and Phase 2 implementation. The participant executed setup and real Harbor validation. Phase 3 development assistance: Codex (GPT-6); runtime provider: deterministic rules, with no live model generation. See the Phase 3 report for measured Docker/Harbor runs. Upstream Click is BSD-3-Clause; retain the upstream license included in each source archive. Do not commit API keys, virtual environments, or unrelated repositories.
