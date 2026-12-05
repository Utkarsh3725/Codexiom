#!/usr/bin/env python3
"""Read-only audit of actual factory evidence and optional repeated draft bytes.

Run with PYTHONPATH=src .venv/bin/python scripts/audit_phase3.py RUN_ID.
No trial is executed and no measured result is synthesized by this audit.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from codexiom import repository, validator
from codexiom.builder import checksum
from codexiom.network_guard import valid_report
from codexiom.mutation import classify


def audit(root: Path, run_id: str) -> dict:
    directory = root / 'evidence/factory' / run_id
    manifest = json.loads((directory / 'dataset_manifest.json').read_text())
    repository.verify(root / 'repositories/click')
    assert manifest['base_commit'] == repository.BASE
    assert manifest['complete'] and len(manifest['accepted']) == manifest['requested']
    records = []
    mutants = []
    for row in manifest['accepted']:
        task = root / row['path']
        assert checksum(task) == row['sha256'] == row['validation']['sha256']
        for agent in ('nop', 'oracle'):
            job = Path(row['validation'][agent]['harbor_job'])
            checked = validator._harbor_result(task, job.parent.parent, agent)
            assert checked == row['validation'][agent]
        records.append({'symbol': row['symbol'], 'modules': row.get('modules', []),
                        'features': row['validation']['oracle']['feature_passed'],
                        'regressions': row['validation']['oracle']['regression_required']})
    for path in sorted(directory.glob('candidates/*/mutation/mutation_summary.json')):
        summary = json.loads(path.read_text())
        spec = json.loads((path.parent.parent / 'specification.json').read_text())
        row = next(row for row in manifest['accepted'] if row['symbol'] == spec['symbol'])
        assert summary == row['mutation']
        task = root / row['path']
        feature_ids = set(json.loads((task / 'tests/fail_to_pass.json').read_text()))
        regression_ids = set(json.loads((task / 'tests/pass_to_pass.json').read_text()))
        for index, record in enumerate(summary['records'], 1):
            folder = path.parent / f'mutant-{index:02d}' / 'run'
            if record['status'] == 'invalid':
                mutants.append(record['status'])
                continue
            f = json.loads((folder / 'feature.json').read_text())
            r = json.loads((folder / 'regression.json').read_text())
            network = json.loads((folder / 'network.json').read_text())
            assert network['isolated'] and valid_report(network)
            assert not f['collection_errors'] and not r['collection_errors']
            assert f['outcomes'] and set(f['outcomes'].values()) <= {'pass', 'fail'}
            assert r['exit_code'] == 0 and set(r['outcomes'].values()) <= {'pass', 'skip', 'xfail'}
            failed = sum(v == 'fail' for v in f['outcomes'].values())
            assert failed == record['feature_failed']
            assert record['status'] == ('killed' if failed else 'survived')
            assert classify(f, r, feature_ids, regression_ids) == record['status']
            mutants.append(record['status'])
    return {'run_id': run_id, 'accepted': len(records), 'rejected': len(manifest['rejected']),
            'harbor_trials': 2 * len(records), 'oracle_feature_passes': sum(r['features'] for r in records),
            'oracle_regression_passes': sum(r['regressions'] for r in records),
            'mutations': {state: mutants.count(state) for state in ('killed', 'survived', 'invalid')},
            'tasks': records, 'package_hashes_and_raw_harbor_reports_verified': True}


def compare(root: Path, a: str, b: str) -> dict:
    left, right = (root / 'worktrees/factory' / name for name in (a, b))
    # Only package files, not the run-level baseline archive.
    lhs = {p.relative_to(left): p for task in left.iterdir() if task.is_dir() for p in task.rglob('*') if p.is_file()}
    rhs = {p.relative_to(right): p for task in right.iterdir() if task.is_dir() for p in task.rglob('*') if p.is_file()}
    assert lhs and lhs.keys() == rhs.keys()
    assert all(path.read_bytes() == rhs[name].read_bytes() for name, path in lhs.items())
    return {'runs': [a, b], 'identical_package_files': len(lhs), 'total_package_files': len(lhs)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_id')
    parser.add_argument('--repeat', nargs=2, metavar=('DRAFT_A', 'DRAFT_B'))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    result = audit(root, args.run_id)
    if args.repeat:
        result['determinism'] = compare(root, *args.repeat)
    print(json.dumps(result, indent=2))
