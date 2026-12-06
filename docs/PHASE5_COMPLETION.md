# Phase 5 completion path

The Phase 4 release remains a separately verified fallback. This small update
adds `--provider rules --grammar mixed`, combining the existing capability-aware
multi-module and parameter-type grammars. It enables the existing intelligent
selection gate automatically. PrefixGroup is considered and rejected against the
pinned AliasedGroup documentation; the generator then considers a parameter-type
candidate. It does not relabel rule-generated tasks as LLM-generated.

The live test/reference prompts now require raw Python in JSON string fields.
Contract review asks for precise parameter-source semantics, and the test prompt
requires declared Click options/arguments and distinguishes defaults from explicit
command-line inputs. These prompt changes are not a guarantee of model quality.
No validation gates, reference solutions or existing behavioral tests were weakened.

## Review evidence (separate environment)

The source archive was inspected with the pinned Click checkout recovered from
an earlier project backup. The original Phase 5 suite passed 140 tests; after
this update 141 passed under Python 3.13.5. The Phase 4 portable verifier also
passed (five packages, ten recorded Harbor trials, 873 checked payload files).
The historical audit confirmed 30 accepted executions, 60 Harbor trials, 568
Oracle feature passes, 73,020 Oracle regression passes and 95/97 mutation kills.
The five Phase 5 hybrid experiments in the supplied archive had zero accepted
tasks. The saved 7B local structured inference is genuine recorded provider
activity; it is not a validated benchmark task.

Two fresh mixed seed-42 draft runs each produced five distinct-module packages:
confirm_token, assert_output_lines, echo_records, ListFormatter and DelimitedText.
Both rejected PrefixGroup and had 75/75 identical package files. An earlier
review draft process timed out after two drafts; a fresh retry completed.
Drafts are not accepted packages. No Docker or Ollama service was available in
the review environment, so fresh Harbor, mutation and live-model validation must
run locally before any new dataset is described as accepted.

## Local validation and export

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q tests
bash scripts/run_factory.sh generate --provider rules --grammar mixed --count 5 --seed 42 --mutation-mode advanced --mutants 10 --run-id phase5-final-rules
bash scripts/run_factory.sh audit --run-id phase5-final-rules
bash scripts/run_factory.sh export --run-id phase5-final-rules --name phase5-final-rules-release
.venv/bin/python -I submissions/phase5-final-rules-release/verify.py
```

Only export after the generation command completes successfully with five accepted
packages. If a run is interrupted, use a new run ID; never overwrite earlier
runs or the Phase 4 release. Preserve and disclose all actual mutation outcomes.

Development assistance: Codex, Claude Code and ChatGPT were used in the project;
this incremental review update was prepared with ChatGPT. Runtime rule generation
is deterministic; any separately validated local-model tasks must be attributed
using actual recorded model provenance. No signed provider attestation is claimed.
