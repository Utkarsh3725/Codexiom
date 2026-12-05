# Development handover

## Current checkpoint

Phase 3 implementation milestone: `e58aee2`, following the participant's working checkpoint `e25e085`. Read `PHASE3_RESULTS.md` for the full file inventory, commands, evidence, failure disclosure and limitations. Baseline remains `pallets/click` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, with tracked starter files clean. Do not restart or replace the preserved datasets.

## Verified prior evidence

The integration fixture remains separate from benchmark tasks. Its participant-side evidence has NOP 0.0, Oracle 1.0, 14 feature passes and 2,434 Linux regression passes per trial. The three complete Phase 2 runs contain 15 accepted packages, 30 successful Harbor trials, 302 Oracle feature passes and 36,510 Oracle regression passes. Their raw reports and package hashes were re-audited during Phase 3. The first original run detected 9/9 mutations; the other two also record 9/9 each.

Historical authoring-sandbox local checks are retained in `LOCAL_QA.md`; they should not be confused with the later actual Harbor datasets.

## Phase 3 delivered

A capability-checked finite multi-module grammar, independent solution and test emitters, deterministic policy selection and diversity ranking, module/category/complexity metadata, stronger mutation evidence checks, 34 passing factory unit tests and a read-only evidence audit script. Existing types generation is the CLI default; select new families with `--grammar multi-module`.

New families cover `utils.py` (`echo_records`), `formatting.py` (`ListFormatter`), `core.py` (`PrefixGroup`), `termui.py` (`confirm_token`) and `testing.py` (`assert_output_lines`). Existing `types.py` families remain supported. Each new specification includes a baseline overlap review.

Completed primary run: `phase3-harbor-42-b`, 5/5 accepted, zero rejected, 10 actual Harbor trials, all NOP 0.0 / Oracle 1.0, 86 Oracle feature passes, 12,170 Oracle regression passes, 10/10 mutations killed with no invalid probes. Network isolation is checked in all execution modes. Corrected repeated drafts `phase3-draft-42-c` and `phase3-draft-42-d` have 75/75 identical files.

Complementary-policy run `phase3-harbor-0` also completed 5/5 with zero rejections, 86 Oracle feature passes, 12,170 Oracle regression passes and 10/10 mutation kills. Together the two complete runs cover all ten default-policy variants: 20 successful Harbor trials, 172 Oracle feature passes, 24,340 Oracle regression passes and 20/20 mutation kills. These totals exclude the incomplete run and prior Phase 2 evidence.

The incomplete `phase3-harbor-42-a` and its rejected formatter trials are retained. A generated help-output expectation incorrectly included an extra newline; it was corrected to match the baseline `get_help` contract. Reference implementations and upstream tests were unchanged by that correction.

## Commands

```bash
bash scripts/run_factory.sh doctor
PYTHONPATH=src .venv/bin/python -m pytest -q tests
bash scripts/run_factory.sh report --run-id phase3-harbor-42-b
PYTHONPATH=src .venv/bin/python scripts/audit_phase3.py phase3-harbor-42-b --repeat phase3-draft-42-c phase3-draft-42-d
bash scripts/run_factory.sh generate --count 5 --seed 42 --provider rules --grammar multi-module --mutants 2
```

Use new run IDs or automatic timestamps. Never overwrite a previous run. No GitHub publishing has been performed.

## Remaining work and boundaries

The optional live provider is still unverified and separate from the development assistant. Rule mode is a finite grammar, not live model generation. Five new families have ten default-policy variants; variants are not counted as new independent families. Cross-module composition and automated candidate repair remain future work. Mutation probes are bounded, semantic novelty is scoped to reviewed baseline contracts, stress cases are excluded, and the fixture's image/build dependency pins remain incomplete. Public submission and presentation work are not part of this update.

Keep network guards, regression gates, original datasets and fixture evidence. Do not stop unrelated Docker containers. Use the project `.venv`, not Anaconda base. Development assistance for Phase 3: Codex (GPT-6); runtime generation: rules only.
