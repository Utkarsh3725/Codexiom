<div align="center">
  <img src="assets/codexiom-logo.png" alt="Codexiom logo" width="220" />
  <h1>Codexiom</h1>
  <p><strong>From open-source repositories to verified coding benchmarks.</strong></p>
  <p>Repository-aware task synthesis · Independent behavioral tests · Harbor validation · Portable evidence</p>
  <p><strong>Innodata AI Hackathon 2026 · Track 1 — Coding Task Factory</strong></p>
  <p>
    <a href="#verify-the-submission">Verify the submission</a> ·
    <a href="#validated-dataset">Explore the tasks</a> ·
    <a href="#architecture">Architecture</a> ·
    <a href="#reproduce-from-a-fresh-clone">Reproduce the run</a>
  </p>
</div>

## At a glance

Codexiom is a repository-aware framework for automatically constructing feature-development benchmarks against a pinned open-source codebase. It synthesizes feature contracts, reference patches and separately emitted behavioral tests; packages them for Harbor; executes real baseline and reference trials; and exports the accepted dataset with auditable evidence.

The submitted dataset was generated using the **deterministic mixed-grammar engine**, without paid API access or runtime LLM calls. An optional intelligent generation path supports open-ended, model-assisted proposals, but is experimental.

| Final release metric | Measured result |
| :--- | ---: |
| Accepted benchmark tasks | **5/5** |
| Distinct target implementation modules | **5** |
| Successful Harbor trials (NOP + Oracle) | **10/10** |
| New feature tests passing on Oracle | **99/99** |
| New feature tests passing on NOP | **0/99** |
| Required upstream regression executions passing on Oracle | **12,170** |
| Unexpected regression failures | **0** |
| Advanced mutation detection | **49/50 (98%)** |
| Factory unit tests passing | **141/141** |
| Portable payload files integrity-checked | **879** |

> **Submission run:** `phase5-final-rules` · **Seed:** `42` · **Runtime provider:** `rules` · **Grammar:** `mixed` · **Harbor:** `0.25.0`

## Verify the submission

The [final portable release](submissions/phase5-final-rules-release/) includes exactly five validated tasks, raw and normalized validation evidence, a checksum inventory, an offline verifier and execution-reproduction tools. The release is already checked into this repository.

With Python 3.12 or newer, run from the repository root:

```bash
python3 -I submissions/phase5-final-rules-release/verify.py
```

No Docker, Harbor, model credentials or external network access is needed for this **offline evidence verification**. It does not rerun the benchmarks.

Expected output from the submitted release:

```json
{
  "verified": true,
  "run_id": "phase5-final-rules",
  "packages": 5,
  "files_checked": 879,
  "harbor_trials": 10,
  "oracle_feature_passes": 99,
  "oracle_regression_passes": 12170,
  "raw_evidence_unchanged": true,
  "absolute_raw_paths_followed": false
}
```

**Judge shortcuts:** [Dataset manifest](submissions/phase5-final-rules-release/dataset_manifest.json) · [Task packages](submissions/phase5-final-rules-release/tasks/) · [Raw evidence](submissions/phase5-final-rules-release/evidence/raw/) · [Run summary](evidence/factory/phase5-final-rules/validation_summary.md) · [Final results and scope](docs/FINAL_RESULTS.md) · [Limitations](submissions/phase5-final-rules-release/LIMITATIONS.md).

## Problem and approach

Reliable coding-agent evaluations require more than a plausible prompt and a reference patch. A benchmark must distinguish missing functionality from a correct implementation, protect existing behavior, avoid flaky or unrelated tests, and preserve enough evidence for another evaluator to reproduce the result. Creating and checking those artifacts manually is time-consuming.

Codexiom automates the process for additive, opt-in features on Click. Instead of treating a generated task as valid by default, it checks candidate scope and novelty, calibrates tests against the clean baseline and accepts tasks only after the required execution gates succeed. Bounded mutation analysis then measures how well the new tests distinguish deliberately incorrect implementations.

## Architecture

```mermaid
flowchart TD
    A["Pinned Click repository"] --> B["AST inventory and capability discovery"]
    B --> C["Seeded feature grammars"]
    B -.-> L["Experimental LLM proposal and review"]
    C --> D["Candidate contract, patch and tests"]
    L -.-> D
    D --> E{"Novelty, diversity and scope checks"}
    E -->|Reject| X["Record rejection; try next candidate"]
    E -->|Eligible| F["Harbor package builder"]
    F --> G["Isolated Docker calibration"]
    G --> H["Actual Harbor NOP and Oracle trials"]
    H --> I{"Rewards, regressions and network evidence valid?"}
    I -->|No| X
    I -->|Yes| J["Accepted task"]
    J --> K["Bounded mutation analysis"]
    K --> M["Manifest and portable evidence export"]
    M --> N["Offline integrity verifier"]
```

The deterministic engine uses discovered repository capabilities to choose compatible feature families and policy configurations. Reference implementations and test cases are emitted separately. The semantic selection gate uses source, API, documentation and behavioral similarity as review signals rather than proof of originality.

The optional intelligent provider path freezes a reviewed contract, requests tests and reference code separately, checks generated source scope, and supports bounded reference-only repair against frozen tests. This path is implemented and unit-tested but has not yet produced an accepted end-to-end LLM-authored benchmark. See [intelligent architecture](docs/PHASE5_ARCHITECTURE.md) and [completion update](docs/PHASE5_COMPLETION.md).

## Validated dataset

All five tasks add new, opt-in public APIs to **[pallets/click](https://github.com/pallets/click)** rather than fixing existing bugs. They cover five different implementation modules and behavioral categories.

| Task / public API | Module | Behavioral objective | Feature tests | Mutants detected |
| :--- | :--- | :--- | ---: | ---: |
| [`confirm_token`](submissions/phase5-final-rules-release/tasks/confirm-token/) | `termui.py` | Typed-token confirmation with bounded attempts and normalization | 23 | 9/10 |
| [`assert_output_lines`](submissions/phase5-final-rules-release/tasks/assert-output-lines/) | `testing.py` | Exact or ordered-subsequence assertions on captured output | 21 | 10/10 |
| [`echo_records`](submissions/phase5-final-rules-release/tasks/echo-records/) | `utils.py` | Filtered and numbered record output with configurable policies | 17 | 10/10 |
| [`ListFormatter`](submissions/phase5-final-rules-release/tasks/list-formatter/) | `formatting.py` | Wrapped lists with markers and hanging indentation | 14 | 10/10 |
| [`DelimitedText`](submissions/phase5-final-rules-release/tasks/delimited-text/) | `types.py` | Convert delimited input into validated text collections | 24 | 10/10 |
| **Total** | **5 modules** | | **99** | **49/50** |

Each task has **NOP reward 0.0**, **Oracle reward 1.0**, **2,434 required regression tests passing** in each trial and verified network-isolation reports. See the individual task instructions for exact public contracts.

### Pinned baseline

| Property | Value |
| :--- | :--- |
| Upstream repository | `pallets/click` |
| Baseline release | `8.5.1` |
| Full base commit | `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` |
| Upstream license | BSD-3-Clause |
| Linux default test suite | 2,434 passed, 24 skipped, 1 xfailed |

Every task embeds a source archive produced from the pinned commit, rather than a changed working tree. The upstream default excludes stress tests; the 31,000 deselected stress cases were not validated. See [baseline documentation](docs/BASELINE.md).

### Semantic originality and diversity

The mixed grammar combines capability-aware multi-module features with parameter-type operators. Candidate selection considers module diversity, behavior, existing APIs, AST structure, signatures, documentation and upstream tests. A previous `PrefixGroup` candidate overlapped with Click's documented `AliasedGroup` recipe; the final mixed run excludes it and selects `DelimitedText` instead. This demonstrates evidence-based rejection, not a claim that all accepted ideas are globally novel.

## Validation and quality gates

```mermaid
flowchart LR
    A["Clean baseline + task tests"] --> B["NOP: no patch"]
    A --> C["Oracle: reference patch"]
    B --> D["0 / feature tests pass; regressions pass"]
    C --> E["All feature tests and regressions pass"]
    D --> F{"Evidence and isolation valid?"}
    E --> F
    F -->|Yes| G["Accept and record rewards"]
    F -->|No| H["Reject and preserve evidence"]
    G --> I["Mutate introduced code; measure test sensitivity"]
```

- **Calibration:** derive real `fail_to_pass.json` and `pass_to_pass.json` node IDs from test execution, rejecting collection or infrastructure errors.
- **NOP:** all new feature tests must fail against the unmodified baseline, while required regressions pass. Target reward: `0.0`.
- **Oracle:** the reference patch must make all feature tests pass without breaking the required regressions. Target reward: `1.0`.
- **Reward protection:** the generated verifier and outer validation checks enforce the required regression set, reject incomplete results and distinguish infrastructure failures from valid measured rewards.
- **Mutation analysis:** ten operator categories cover boundaries, comparisons, Boolean logic, return values, validation bypass, exception behavior, defaults, output ordering, state omission and condition negation. Mutations are scoped to introduced implementations.

The final dataset detected 49 of 50 tested mutants. The one survivor is flagged as potentially equivalent, but remains in the denominator. Mutation analysis is bounded and is not proof of complete behavioral coverage.

## Security and reproducibility

Generated test execution is isolated in Docker. Controls include disabled networking, non-loopback interface and route checks, dropped capabilities, prohibited privilege escalation and resource limits. The export layer checks paths, rejects symlinks and validates SHA-256 inventories and raw evidence mappings. The upstream source archive and required regression IDs are checked rather than assumed.

The repeated mixed-grammar seed-42 **draft** comparison produced 75/75 identical package files. Earlier accepted seed-42 runs also produced 75/75 identical package files. A prior Phase 4 export comparison produced 874/874 identical files. These are measured comparisons under the tested configuration, not a guarantee of deterministic live inference or identical execution timestamps across environments.

The offline verifier checks consistency of archived records and checksums. It is not a digital signature, a hostile-code attestation service or a substitute for rerunning Harbor. See the [security review](docs/PHASE5_SECURITY.md) and [Phase 4 security findings](docs/PHASE4_SECURITY.md).

## Reproduce from a fresh clone

Requirements: Python 3.12+, Git, Docker with Linux containers, Harbor 0.25.0, and `uv` or an equivalent isolated Python environment. The original environment used macOS on Apple Silicon with Docker Desktop. Image builds may require package-registry access; generated test execution is network-isolated.

```bash
git clone https://github.com/Utkarsh3725/Codexiom.git
cd Codexiom

uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install 'harbor==0.25.0' pytest

mkdir -p repositories
git clone https://github.com/pallets/click.git repositories/click
git -C repositories/click checkout --detach cf19179e8e2fd54c601378cec9e0d21bb12b6fb1

bash scripts/run_factory.sh doctor
bash scripts/run_factory.sh analyze
PYTHONPATH=src .venv/bin/python -m pytest -q tests
```

With Docker running, reproduce the submitted generation configuration using a **new** run identifier:

```bash
bash scripts/run_factory.sh generate \
  --provider rules --grammar mixed --count 5 --seed 42 \
  --mutation-mode advanced --mutants 10 \
  --run-id judge-reproduction-42

bash scripts/run_factory.sh audit --run-id judge-reproduction-42
bash scripts/run_factory.sh export \
  --run-id judge-reproduction-42 --name judge-reproduction-release

.venv/bin/python -I submissions/judge-reproduction-release/verify.py
```

Use another unused run ID and export name if these directories already exist. Export only after five tasks have been accepted. The generator does not overwrite the original submission.

### Reproduce the saved packages directly

After installing Harbor and starting Docker, use the portable release's own reproduction tool. This reruns actual Harbor trials on the saved artifacts, rather than regenerating the dataset. The output path must be new and outside the bundle.

```bash
.venv/bin/python -I submissions/phase5-final-rules-release/reproduce.py \
  --output ./judge-harbor-reproduction --mutants 1
```

For a single-task smoke reproduction, add `--task confirm_token`. For offline inspection only, use `verify.py` instead. See the [portable release instructions](submissions/phase5-final-rules-release/README.md).

### Generation modes

| Mode | Status and scope |
| :--- | :--- |
| `rules --grammar types` | Validated parameter-type grammar; seeded and API-independent |
| `rules --grammar multi-module` | Validated multi-module feature grammar |
| `rules --grammar mixed` | **Submitted mode**; combines grammars and enables novelty selection |
| `ollama --intelligent` | Experimental open-ended generation; genuine local inference and proposal records, no accepted end-to-end task |
| `hybrid --intelligent` | Experimental live/rule orchestration; per-task provider attribution retained |
| `openai` / `anthropic` | Implemented adapters, not live-validated; explicit authorization and credentials required |

A local provider probe can be run with an already installed Ollama model:

```bash
bash scripts/run_factory.sh provider-check \
  --provider ollama --model qwen2.5-coder:7b \
  --run-id judge-local-probe --infer
```

A successful provider probe is not a validated benchmark. No model download or external API credentials are needed for the submitted deterministic mode. Do not use paid providers without explicit authorization. The final 14B experiment timed out; the final 7B experiment exhausted its output-token budget. No experimental candidate was counted as accepted.

## Repository structure

```text
Codexiom/
├── src/codexiom/                 # Factory, CLI, generation, QA and providers
├── tests/                        # Factory unit tests
├── scripts/                      # CLI entry point and engineering audits
├── fixtures/                     # Harbor integration fixture (not a final task)
├── generated_tasks/
│   └── phase5-final-rules/        # Five accepted task packages
├── evidence/factory/
│   └── phase5-final-rules/        # Run manifest and raw validation evidence
├── submissions/
│   └── phase5-final-rules-release/
│       ├── tasks/                # Standalone copies of the five tasks
│       ├── evidence/             # Raw records and normalized metadata
│       ├── tools/codexiom/       # Portable verification/reproduction code
│       ├── dataset_manifest.json
│       ├── checksums.json
│       ├── verify.py
│       └── reproduce.py
└── docs/                         # Architecture, engineering history and limitations
```

A task contains `instruction.md`, `task.toml`, `environment/`, `solution/` and `tests/`, including a reference patch, solver, Docker configuration, verifier and real feature/regression manifests.

**Technology stack:** Python, Python AST, pytest, Git, Docker and Docker Compose, Harbor 0.25.0, JSON manifests, SHA-256 and optional Ollama inference.

## Limitations and disclosure

- Deterministic generation is bounded by finite, Click-specific feature grammars; it is not unrestricted autonomous software development. No generalization to a different repository has been demonstrated.
- Semantic similarity is heuristic. The repository corpus is not an exhaustive current upstream or third-party ecosystem survey.
- Mutation coverage is bounded; potentially equivalent mutants remain counted as survivors. The upstream stress suite is excluded.
- The pinned source commit does not imply full image or dependency digest pinning. Exact results may depend on the runtime environment.
- The native LLM path has genuine local model inference and proposal evidence, but no fully LLM-authored candidate passed all acceptance gates. External provider integrations are unverified in live execution. Cross-module live generation and repair are implemented capabilities, not demonstrated accepted tasks.
- Checksums and container-produced reports do not provide cryptographic attestation against malicious code or coordinated replacement of evidence. Container restrictions are defense in depth, not a guarantee of absolute sandbox security.

**Development assistance:** Utkarsh Arya (team Codexiom) directed the project, ran local validations and prepared the submission with assistance from Claude Code (initial fixture), ChatGPT (fixture, factory development and completion updates) and Codex (multi-module generation, advanced QA and intelligent generation). Runtime attribution for the final five benchmarks is deterministic rules; no live LLM authored the accepted final tasks. Experimental Ollama inference used installed Qwen2.5-Coder 7B and 14B models.

**License and acknowledgments:** Click is maintained by the Pallets project and distributed under BSD-3-Clause; its upstream license is retained in the source archives. Harbor provides the benchmark execution framework. No separate license for Codexiom's own source is asserted here unless explicitly supplied by the author.

## Engineering reports

[Final results](docs/FINAL_RESULTS.md) · [Factory architecture](docs/FACTORY_ARCHITECTURE.md) · [Phase 3 results](docs/PHASE3_RESULTS.md) · [Phase 4 results](docs/PHASE4_RESULTS.md) · [Phase 5 architecture](docs/PHASE5_ARCHITECTURE.md) · [Phase 5 completion](docs/PHASE5_COMPLETION.md) · [Phase 5 security](docs/PHASE5_SECURITY.md) · [Mutation survivor review](docs/PHASE5_MUTATION_REVIEW.md).
