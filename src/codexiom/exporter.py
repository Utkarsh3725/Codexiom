"""Portable, integrity-checked five-task submission bundles.

Raw copies are byte-preserved. Only separately labeled normalized metadata is
rewritten. Verification is offline and never executes generated task code.
"""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import shutil
from . import evidence, repository
from .builder import write_json
from .integrity import IntegrityError, contained, exportable, files, run_name, sha256

RUNTIME = ('__init__.py', 'integrity.py', 'repository.py', 'builder.py', 'validator.py',
           'network_guard.py', 'mutation.py', 'advanced_mutation.py', 'evidence.py', 'exporter.py', 'provenance.py')
LIMITATIONS = '''# Technical limitations and disclosure

Runtime attribution is recorded per task in the dataset manifest. Rule-generated
tasks use a finite deterministic grammar. LLM-generated tasks require recorded
provider provenance; neither mode establishes semantic originality.
Development assistance: Codex (GPT-6), plus the prior Claude Code/ChatGPT work
attributed in the source project. No paid API is required to verify this bundle.

The five packages are opt-in features against pallets/click at
cf19179e8e2fd54c601378cec9e0d21bb12b6fb1. Similarity reports are heuristic review
evidence, not proof of semantic novelty. In particular, PrefixGroup overlaps
with Click's documented AliasedGroup recipe. Other families compose existing
Click primitives into additional policies. No live upstream or ecosystem-wide
novelty claim is made. Historical PrefixGroup overlap remains documented even
when that family is excluded from a later dataset.

Mutation testing is bounded and single-site. Potential equivalence is a review
hint within survivors; all survivors remain in the mutation score denominator.
Invalid/infrastructure executions never count as detections. Stress tests are
excluded by the upstream default configuration. Base image tags and the build
backend dependency range are not fully digest-pinned. Building images may need
network/package registries; generated test execution has no network dependency.

Checksums detect changes relative to this bundle, not malicious coordinated
replacement of both artifacts and checksums. They are not digital signatures.
Reports are produced inside test containers and are not cryptographic attestation
against adversarial generated Python. Static import checks are not a sandbox.
Docker, local tools and the host are trusted. Model validation claims apply only
to the specific recorded accepted tasks. No Docker socket, credentials, privileged mode or host networking is
mounted/passed to generated execution. Only task-specific evidence mounts write
to the host. The baseline clone is never modified.

`evidence/raw/` contains byte-preserved historical records, including original
absolute host paths and timestamps. Those strings are provenance only, never
followed by portable verification. `dataset_manifest.json` and
`evidence/normalized/` are explicitly normalized copies using bundle-relative
paths. Original repository evidence was not edited. Caches, virtual environments,
worktrees, credentials and unrelated repository files are excluded.
'''
VERIFY = '''#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
from codexiom.exporter import verify_export
import json
print(json.dumps(verify_export(Path(__file__).resolve().parent), indent=2))
'''
REPRODUCE = '''#!/usr/bin/env python3
"""Run actual Harbor trials and optional saved mutation patches outside the bundle."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import argparse
import json
import os
from datetime import datetime, timezone
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'tools'))
from codexiom.exporter import verify_export
from codexiom.integrity import contained, nodeids
from codexiom import validator
from codexiom.mutation import classify
from codexiom.builder import write_json
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--task', help='Optional single task symbol for a smoke reproduction; default is all five')
parser.add_argument('--mutants', type=int, default=0, help='Number of saved mutants per task to rerun')
args = parser.parse_args()
verify_export(root)
out = args.output.resolve()
if out == root or out.is_relative_to(root) or root.is_relative_to(out) or out.exists():
    raise SystemExit('Output must be a new directory outside the bundle')
if args.mutants < 0:
    raise SystemExit('Mutant count must be nonnegative')
manifest = json.loads((root / 'dataset_manifest.json').read_text())
selected = [r for r in manifest['accepted'] if args.task is None or r['symbol'] == args.task]
if not selected:
    raise SystemExit('Unknown task symbol')
os.environ['PATH'] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get('PATH', '')
import subprocess
version = subprocess.check_output([validator.harbor_executable(root), '--version'], text=True).strip()
if not version.startswith('0.25.'):
    raise SystemExit('Harbor 0.25.x is required')
out.mkdir(parents=True)
results = []
image = 'codexiom-export:' + manifest['baseline_archive_sha256'][:16]
if args.mutants:
    validator.build_image(contained(root, selected[0]['path']), image, out / 'docker-build.log')
for row in selected:
    task = contained(root, row['path'])
    result = {'symbol': row['symbol'], 'validation': validator.validate(root, task, out / task.name / 'harbor'), 'mutations': []}
    if args.mutants:
        original = contained(root, row['evidence_path']) / 'mutation'
        folders = sorted(original.glob('mutant-*'))[:args.mutants]
        for folder in folders:
            f, r = validator.docker_suite(task, image, out / task.name / folder.name, folder / 'solution')
            result['mutations'].append({'name':folder.name, 'status':classify(f, r, nodeids(task / 'tests/fail_to_pass.json'), nodeids(task / 'tests/pass_to_pass.json'))})
    results.append(result)
    write_json(out / 'reproduction.json', {'source_run':manifest['run_id'], 'tasks':results})
print('Actual reproduction evidence:', out)
'''


def select(rows, symbols=None):
    if symbols is not None:
        if len(symbols) != 5 or len(set(symbols)) != 5:
            raise IntegrityError('Select exactly five distinct task symbols')
        chosen = [r for r in rows if r['symbol'] in symbols]
    else:
        chosen = list(rows)
    if len(chosen) != 5 or len({r['symbol'] for r in chosen}) != 5:
        raise IntegrityError('Export requires exactly five distinct accepted packages')
    families = [tuple(r['families']) for r in chosen]
    if len(set(families)) != 5:
        raise IntegrityError('Export requires five different feature families')
    return chosen


def copy_tree(source: Path, target: Path, provenance: dict, workspace: Path):
    target.mkdir(parents=True, exist_ok=False)
    for path in files(source):
        exportable(path, source)
        relative = path.relative_to(source).as_posix()
        dest = contained(target, relative)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
        provenance[dest.as_posix()] = {'original_relative_path': path.relative_to(workspace).as_posix(), 'sha256': sha256(path)}


def export_run(root: Path, run_id: str, name: str, symbols=None):
    root = root.resolve()
    run_name(run_id); run_name(name)
    repository.verify(root/'repositories/click')
    manifest, candidates, audit = evidence.audit_run(root, run_id)
    rows = select(manifest['accepted'], symbols)
    target = contained(root, f'submissions/{name}')
    if target.exists():
        raise IntegrityError('Export destination already exists; choose a new name')
    # Preflight all source files before creating the output directory.
    source_manifest = contained(root, f'evidence/factory/{run_id}/dataset_manifest.json')
    exportable(source_manifest, source_manifest.parent)
    for row in rows:
        for source in (contained(root, row['path']), candidates[row['symbol']]):
            for path in files(source):
                exportable(path, source)
    provider_source = source_manifest.parent / 'provider'
    if provider_source.exists():
        for path in files(provider_source):
            exportable(path, provider_source)
    target.mkdir(parents=True, exist_ok=False)
    provenance = {}
    normalized = {k:manifest[k] for k in ('run_id','repository','base_commit','baseline_archive_sha256','provider','model','seed')}
    normalized.update(schema=1, kind='normalized-portable-copy', requested=5, complete=True, accepted=[], source_manifest='evidence/raw/dataset_manifest.json')
    raw = target/'evidence/raw'; raw.mkdir(parents=True)
    shutil.copy2(source_manifest, raw/'dataset_manifest.json')
    provenance[(raw/'dataset_manifest.json').as_posix()] = {'original_relative_path':source_manifest.relative_to(root).as_posix(), 'sha256':sha256(source_manifest)}
    if provider_source.exists():
        copy_tree(provider_source, raw/'provider', provenance, root)
    for row in rows:
        source = contained(root, row['path'])
        candidate = candidates[row['symbol']]
        task_dest = target/'tasks'/source.name
        ev_dest = raw/'candidates'/candidate.name
        copy_tree(source, task_dest, provenance, root)
        copy_tree(candidate, ev_dest, provenance, root)
        record = deepcopy(row)
        record['path'] = task_dest.relative_to(target).as_posix()
        record['evidence_path'] = ev_dest.relative_to(target).as_posix()
        for agent in ('nop','oracle'):
            current = validator_result(source, candidate, agent)
            for key in ('harbor_job','verifier'):
                relative = Path(current[key]).relative_to(candidate)
                record['validation'][agent][key] = (ev_dest/relative).relative_to(target).as_posix()
        normalized['accepted'].append(record)
    write_json(target/'dataset_manifest.json', normalized)
    write_json(target/'evidence/normalized/validation_summary.json', audit)
    write_json(target/'evidence/normalized/provenance.json', {
        'kind':'copy-integrity-map', 'raw_policy':'Raw records and task files are byte-preserved; paths here are relative to the source workspace or bundle.',
        'files':{str(Path(k).relative_to(target)):v for k,v in sorted(provenance.items())}})
    tools = target/'tools/codexiom'; tools.mkdir(parents=True)
    for filename in RUNTIME:
        shutil.copy2(Path(__file__).with_name(filename), tools/filename)
    (target/'verify.py').write_text(VERIFY)
    (target/'reproduce.py').write_text(REPRODUCE)
    (target/'LIMITATIONS.md').write_text(LIMITATIONS)
    (target/'README.md').write_text(f'''# Codexiom portable submission

Exactly five validated tasks from `{run_id}`. Baseline: `{repository.REPOSITORY}`
at `{repository.BASE}`. Runtime provider: {manifest['provider']}; model: {manifest['model']}.

## Verify without executing generated code

Requires Python 3.12+; no third-party dependencies or network access:

```bash
python3 verify.py
```

The verifier checks every file checksum, original-copy hashes, task metadata,
calibration node IDs, raw Harbor job/trial rewards, network evidence and mutation
outcomes. Absolute paths in raw records are never followed.

## Reproduce actual execution

Use an isolated environment with Harbor 0.25.x installed and Docker running.
Builds may access package registries; task execution is isolated from networking.
The output directory must not exist and must be outside this bundle:

```bash
python3 reproduce.py --output ../codexiom-reproduction --mutants 10
```

For a single-task smoke reproduction, add `--task confirm_token` and optionally
use `--mutants 1`. Output consists of new, genuine Harbor and Docker reports;
the exported raw records are retained unchanged. No baseline clone is needed:
each package includes its commit-verified source archive.

See LIMITATIONS.md for novelty caveats, security trust boundaries, non-digest-pinned
build dependencies, bounded mutation coverage and AI development disclosure.
`evidence/raw` is byte-preserved provenance; `dataset_manifest.json` and
`evidence/normalized` are clearly labeled normalized metadata.
''')
    inventory = {p.relative_to(target).as_posix():sha256(p) for p in files(target)}
    write_json(target/'checksums.json', {'algorithm':'sha256', 'files':inventory})
    verify_export(target)
    return target


def validator_result(task, candidate, agent):
    from .validator import _harbor_result
    return _harbor_result(task, candidate/'harbor'/agent, agent)


def verify_export(root: Path):
    if root.is_symlink():
        raise IntegrityError('Export root must not be a symlink')
    root = root.resolve()
    actual = {p.relative_to(root).as_posix():p for p in files(root)}
    check = evidence.read(contained(root,'checksums.json'))
    evidence.require(check.get('algorithm') == 'sha256' and isinstance(check.get('files'),dict), 'Invalid checksum inventory')
    expected = check['files']
    evidence.require(set(actual) == set(expected) | {'checksums.json'}, 'Unexpected or missing export files')
    for name, digest in expected.items():
        path = contained(root,name)
        evidence.require(sha256(path) == digest, 'Export file checksum mismatch: ' + name)
    manifest = evidence.read(contained(root,'dataset_manifest.json'))
    evidence.require(manifest.get('kind') == 'normalized-portable-copy' and manifest.get('schema') == 1, 'Unknown export schema')
    evidence.require(manifest['base_commit'] == repository.BASE and manifest['repository'] == repository.REPOSITORY, 'Wrong export baseline')
    rows = select(manifest['accepted'])
    evidence.require(manifest['complete'] is True and manifest['requested'] == 5, 'Incomplete export')
    raw_manifest = evidence.read(contained(root,manifest['source_manifest']))
    evidence.require(raw_manifest['run_id'] == manifest['run_id'] and raw_manifest['complete'] is True, 'Raw manifest mismatch')
    evidence.require(raw_manifest['baseline_archive_sha256'] == manifest['baseline_archive_sha256'], 'Raw archive hash mismatch')
    original = {r['symbol']:r for r in raw_manifest['accepted']}
    task_paths = [contained(root,r['path']) for r in rows]
    evidence.require(len(set(task_paths)) == 5 and all(p.parent == root/'tasks' for p in task_paths), 'Invalid task locations')
    evidence.require({p.name for p in (root/'tasks').iterdir()} == {p.name for p in task_paths}, 'Export has extra task packages')
    provenance = evidence.read(contained(root,'evidence/normalized/provenance.json'))
    copied_files = {name for name in actual if name.startswith(('tasks/', 'evidence/raw/'))}
    evidence.require(set(provenance['files']) == copied_files, 'Incomplete original-copy inventory')
    for name, record in provenance['files'].items():
        evidence.require(sha256(contained(root,name)) == record['sha256'], 'Original copy hash mismatch')
    reports = []
    for row, task in zip(rows,task_paths):
        evidence.require(row['symbol'] in original and row['sha256'] == original[row['symbol']]['sha256'], 'Task differs from original manifest')
        candidate = contained(root,row['evidence_path'])
        evidence.require(candidate.parent == root/'evidence/raw/candidates', 'Wrong evidence location')
        expected_row = deepcopy(original[row['symbol']])
        expected_row.update(path=row['path'], evidence_path=row['evidence_path'])
        for agent in ('nop', 'oracle'):
            current = validator_result(task, candidate, agent)
            for key in ('harbor_job', 'verifier'):
                expected_row['validation'][agent][key] = Path(current[key]).relative_to(root).as_posix()
        evidence.require(row == expected_row, 'Normalized manifest changed more than portable paths')
        reports.append(evidence.check_task(task,candidate,row,manifest['baseline_archive_sha256'], manifest['run_id']))
        if row.get('generation', {}).get('kind') == 'llm-generated':
            from .provenance import verify as verify_provenance
            reports[-1]['live_provenance'] = verify_provenance(root/'evidence/raw/provider', candidate, task, row)
    return {'verified':True, 'run_id':manifest['run_id'], 'packages':len(rows), 'files_checked':len(expected),
            'harbor_trials':2*len(rows), 'oracle_feature_passes':sum(r['feature_tests'] for r in reports),
            'oracle_regression_passes':sum(r['regression_tests'] for r in reports),
            'raw_evidence_unchanged':True, 'absolute_raw_paths_followed':False}
