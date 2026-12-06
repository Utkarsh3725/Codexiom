"""Read-only evidence verification; paths are derived locally, never followed
from historical absolute-path strings. No generated task code is executed.
"""
from __future__ import annotations
from collections import Counter
import json
from pathlib import Path
import tomllib
from . import repository, validator
from .builder import checksum
from .integrity import IntegrityError, contained, files, nodeids, run_name, sha256
from .mutation import classify
from .network_guard import valid_report


def require(condition, message):
    if not condition:
        raise IntegrityError(message)


def read(path):
    return json.loads(path.read_text())


def network(path):
    report = read(path)
    require(report.get('isolated') is True and valid_report(report), 'Network isolation evidence invalid')


def check_task(task: Path, candidate: Path, row: dict, archive_hash: str, source_run_id: str):
    # Enumerating rejects symlinks before any reports or metadata are consumed.
    list(files(task)); list(files(candidate))
    require(checksum(task) == row['sha256'] == row['validation']['sha256'], 'Package checksum mismatch')
    require(sha256(task/'environment/click-baseline.tar') == archive_hash, 'Baseline archive checksum mismatch')
    metadata = tomllib.loads((task/'task.toml').read_text())['metadata']
    require(metadata['base_commit'] == repository.BASE and metadata['repository'] == repository.REPOSITORY, 'Wrong task baseline identity')
    require(metadata.get('generator') == row['provider'] and metadata.get('feature') == row['symbol'], 'Task generation attribution mismatch')
    fids, rids = nodeids(task/'tests/fail_to_pass.json'), nodeids(task/'tests/pass_to_pass.json')
    calibration = candidate/'calibration'
    network(calibration/'network.json')
    cf, cr = validator.assert_reports(read(calibration/'feature.json'), read(calibration/'regression.json'), phase='nop')
    require(set(cf) == fids and set(cr) == rids, 'Calibration manifests disagree')
    trials = {}
    for agent in ('nop', 'oracle'):
        result = validator._harbor_result(task, candidate/'harbor'/agent, agent)
        for key in ('reward', 'feature_total', 'feature_passed', 'regression_required', 'regression_outcomes', 'network'):
            require(result[key] == row['validation'][agent][key], 'Recorded validation summary disagrees with raw evidence')
        job = Path(result['harbor_job'])
        config = read(job.parent/'config.json')
        # Harbor excludes default-valued config fields (Oracle is its default).
        # Independently require the explicit expanded trial identities below.
        require(config.get('agents', [{'name': 'oracle'}]) == [{'name': agent}] and config['environment']['type'] == 'docker', 'Wrong Harbor agent/environment')
        trial_dir = Path(result['verifier']).parent.parent
        trial = read(trial_dir/'result.json')
        require(trial.get('exception_info') is None, 'Harbor trial exception')
        require(trial['agent_info']['name'] == agent and trial['config']['agent']['name'] == agent, 'Trial agent identity mismatch')
        require(trial['verifier_result']['rewards']['reward'] == result['reward'], 'Trial reward mismatch')
        require(trial['task_name'] == task.name and trial['trial_name'] == trial_dir.name, 'Trial task identity mismatch')
        expected_suffix = ('generated_tasks', source_run_id, task.name)
        # Compare provenance strings only; never resolve historical host paths.
        source_paths = [trial['task_id']['path'], trial['config']['task']['path']]
        require(len(config['tasks']) == 1, 'Ambiguous job task configuration')
        source_paths.append(config['tasks'][0]['path'])
        require(all(tuple(str(p).replace('\\', '/').split('/')[-3:]) == expected_suffix for p in source_paths),
                'Trial evidence belongs to another generation run')
        trials[agent] = {k:v for k,v in result.items() if k not in {'harbor_job','verifier'}}
    mutation = row.get('mutation')
    counts = Counter()
    operators = Counter()
    if mutation:
        stored = read(candidate/'mutation/mutation_summary.json')
        require(stored == mutation, 'Mutation summary differs from manifest')
        records = stored['records']
        require(len(records) == stored['attempted'], 'Mutation attempt count mismatch')
        for i, record in enumerate(records, 1):
            folder = candidate/'mutation'/f'mutant-{i:02d}'
            require((folder/'solution/reference.patch').is_file(), 'Missing mutant patch')
            status = record['status']
            require(status in {'killed', 'survived', 'invalid'}, 'Unknown mutation status')
            if status != 'invalid':
                network(folder/'run/network.json')
                feature = read(folder/'run/feature.json')
                regression = read(folder/'run/regression.json')
                require(classify(feature, regression, fids, rids) == status, 'Mutation classification mismatch')
                failed = sorted(k for k,v in feature['outcomes'].items() if v == 'fail')
                require(len(failed) == record['feature_failed'], 'Mutation failure count mismatch')
                if 'failed_nodeids' in record:
                    require(failed == record['failed_nodeids'], 'Mutation failure IDs mismatch')
            if record.get('assessment') == 'potentially_equivalent':
                require(status == 'survived' and record.get('equivalence_hint'), 'Unsupported equivalence claim')
                counts['potentially_equivalent'] += 1
            counts[status] += 1
            operators[record.get('operator', 'negate-condition')] += 1
        for key in ('killed', 'survived', 'invalid'):
            require(counts[key] == stored[key], 'Mutation aggregate mismatch')
        denominator = counts['killed'] + counts['survived']
        require(stored['score'] == (counts['killed']/denominator if denominator else None), 'Mutation score mismatch')
        if 'potentially_equivalent' in stored:
            require(counts['potentially_equivalent'] == stored['potentially_equivalent'], 'Equivalence count mismatch')
    return {'symbol': row['symbol'], 'sha256': row['sha256'], 'feature_tests': len(fids),
            'regression_tests': len(rids), 'trials': trials, 'mutations': dict(counts), 'operators': dict(operators)}


def audit_run(root: Path, run_id: str, complete=True):
    run_name(run_id)
    directory = contained(root, f'evidence/factory/{run_id}')
    list(files(directory))
    manifest = read(directory/'dataset_manifest.json')
    require(manifest['run_id'] == run_id, 'Run identity mismatch')
    require(manifest['base_commit'] == repository.BASE and manifest['repository'] == repository.REPOSITORY, 'Wrong repository identity')
    if complete:
        require(manifest['complete'] and len(manifest['accepted']) == manifest['requested'], 'Run is incomplete')
    specs = {}
    for folder in sorted((directory/'candidates').iterdir()):
        p = folder/'specification.json'
        if p.is_file() and (folder/'harbor/summary.json').is_file():
            symbol = read(p)['symbol']
            require(symbol not in specs, 'Ambiguous accepted candidate evidence')
            specs[symbol] = folder
    checked = []
    seen = set()
    for row in manifest['accepted']:
        require(row['symbol'] not in seen, 'Duplicate accepted symbol')
        seen.add(row['symbol'])
        task = contained(root, row['path'])
        require(task.parent == contained(root, f'generated_tasks/{run_id}'), 'Task belongs to another run')
        require(row.get('status') == 'accepted' and row['validation']['accepted'] is True, 'Not accepted')
        require(row['symbol'] in specs, 'Missing candidate evidence')
        checked.append(check_task(task, specs[row['symbol']], row, manifest['baseline_archive_sha256'], run_id))
        if row.get('generation', {}).get('kind') == 'llm-generated':
            from .provenance import verify as verify_provenance
            checked[-1]['live_provenance'] = verify_provenance(directory/'provider', specs[row['symbol']], task, row)
    return manifest, specs, {'run_id': run_id, 'accepted': len(checked), 'harbor_trials': 2*len(checked),
        'oracle_feature_passes': sum(r['feature_tests'] for r in checked),
        'oracle_regression_passes': sum(r['regression_tests'] for r in checked),
        'mutation_executions': dict(sum((Counter(r['mutations']) for r in checked), Counter())), 'tasks': checked}


def history(root: Path, run_ids=None):
    chosen = run_ids if run_ids is not None else [p.parent.name for p in sorted((root/'evidence/factory').glob('*/dataset_manifest.json')) if read(p).get('complete')]
    packages, patches, symbols, tests, cases, regressions, mutants = (set() for _ in range(7))
    runs = []
    for run_id in chosen:
        manifest, specs, report = audit_run(root, run_id)
        runs.append({k:v for k,v in report.items() if k != 'tasks'})
        for row in manifest['accepted']:
            task = contained(root, row['path'])
            packages.add(row['sha256']); symbols.add(row['symbol'])
            patches.add(sha256(task/'solution/reference.patch'))
            th = sha256(task/'tests/test_feature.py'); tests.add(th)
            cases.update((th, i) for i in nodeids(task/'tests/fail_to_pass.json'))
            regressions.update(nodeids(task/'tests/pass_to_pass.json'))
            for p in (specs[row['symbol']]/'mutation').glob('mutant-*/solution/reference.patch'):
                mutants.add(sha256(p))
    return {'scope': 'Selected complete runs only; excludes fixture, drafts and incomplete runs.', 'runs': runs,
            'executions': {k:sum(r[k] for r in runs) for k in ('accepted','harbor_trials','oracle_feature_passes','oracle_regression_passes')},
            'mutation_executions': dict(sum((Counter(r['mutation_executions']) for r in runs), Counter())),
            'distinct': {'package_hashes':len(packages), 'reference_patch_hashes':len(patches), 'api_symbols':sorted(symbols),
                         'test_source_hashes':len(tests), 'test_source_and_nodeid_pairs':len(cases),
                         'regression_nodeids':len(regressions), 'mutant_patch_hashes':len(mutants)},
            'identity_limitations': 'Hashes measure byte identity, not semantic uniqueness. A test identity is its test-source SHA-256 plus actual node ID; bare IDs collide across packages.'}
