# Codexiom — Coding Task Factory

Innodata AI Hackathon 2026, Track 1. A reusable generator for realistic, opt-in Click features and Harbor 0.25.0 task packages. The reference solution and independent test oracle are emitted separately, and candidates only become accepted when actual Docker/Harbor evidence passes the validation gates.

## Fast start (existing Mac workspace)

Keep Docker Desktop running. From the project root:

```bash
source .venv/bin/activate
bash scripts/run_factory.sh doctor
bash scripts/run_factory.sh analyze
PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_factory.py
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --mutants 2
bash scripts/run_factory.sh report
```

The default `rules` provider runs without external model access. It uses an AST inventory to discover Click's conversion contracts, selects different reusable grammar operators, composes them where compatible, and synthesizes the feature specifications, source patches and independently computed black-box test cases. No five final task packages are stored in the generator or copied from the integration fixture. The grammar is intentionally limited to parameter type features; it is not a claim of general-purpose AI generation.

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

Use the actual folder names shown in the generation output. The validator requires an actual feature result, the calibrated regression manifest, exactly zero unexpected regression failures, and the official rewards (NOP 0.0, Oracle 1.0). A null reward or crash is a rejection, never a pass. New generated verifiers check that only the loopback interface exists, in addition to the Compose `network_mode: none` workaround for Docker Desktop. Direct calibration uses Docker `--network none`.

## Existing evidence vs. new work

The integration fixture has genuine participant-side Harbor results: NOP 0.0, Oracle 1.0, 14/14 feature tests passing on Oracle, 2,434 upstream Linux tests passing in each trial, 24 skipped, one expected failure, no exceptions. Click's default configuration deselects 31,000 stress cases. These are not claimed as five-task dataset results.

In the update authoring sandbox, the rule generator created 11 draft packages (seed 42). All 11 patches applied and their 254 individual feature tests failed on the clean source and passed on their respective patched source (local Python/pytest, not Harbor). A targeted upstream subset of 970 tests passed on the baseline and on each of the first five patched sources. The first five draft features accounted for 100 feature tests. See `docs/LOCAL_QA.md` for precise scope. Docker was not available to the authoring sandbox; the new five-task Harbor run must execute on the participant's machine before submission.

## Limitations and attribution

See `docs/HANDOVER.md`, `docs/FACTORY_ARCHITECTURE.md`, and `docs/BASELINE.md`. The current rule mode uses a finite grammar, with diverse rules and some compatible compositions. Exact-symbol searches of the baseline and locally available `origin/main` are evidence of API-name novelty, not proof of semantic novelty or an exhaustive review of current upstream changes. The Docker base image tag and a build-tool version range are inherited from the validated fixture, not fully digest-pinned. Mutation testing is optional and bounded. Failed candidates are rejected and subsequent candidates tried; automatic per-candidate LLM repair is not implemented. The official requirement is five accepted tasks; the final dataset is not complete until measured locally.

Development assistance: Claude Code (Haiku) created the initial fixture; ChatGPT completed the fixture and Phase 2 implementation. The participant executed setup and real Harbor validation. Disclose Codex or any live generation model if actually used later. Upstream Click is BSD-3-Clause; retain the upstream license included in each source archive. Do not commit API keys, virtual environments, or unrelated repositories.
