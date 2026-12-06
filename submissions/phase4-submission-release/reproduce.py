#!/usr/bin/env python3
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
