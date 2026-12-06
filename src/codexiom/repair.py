"""Bounded reference-only repair against a frozen contract and frozen tests."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from . import validator, intelligent
from .builder import package, write_json
from .llm import GenerationError


def classify(feature=None, regression=None, *, error=None):
    if error is not None:
        text = str(error).lower()
        if isinstance(error, SyntaxError):
            return 'syntax'
        if isinstance(error, GenerationError):
            return error.category
        if 'patch' in text and ('apply' in text or 'failed' in text):
            return 'patch-application'
        if 'novelty' in text or 'duplicate' in text or 'already present' in text:
            return 'novelty'
        if 'collection' in text:
            return 'test-collection'
        return 'infrastructure'
    if feature.get('collection_errors') or regression.get('collection_errors'):
        return 'test-collection'
    if regression.get('exit_code') != 0:
        return 'regression'
    if feature.get('exit_code') != 0:
        return 'behavioral'
    return 'passed'


def preflight(client, root, repo, inventory, candidate, task, archive, image, directory):
    frozen = hashlib.sha256(candidate['tests'].encode()).hexdigest()
    history = []
    for attempt in range(client.budget.repairs + 1):
        out = directory / 'attempts' / f'attempt-{attempt:02d}'
        patch_copy = directory / 'attempt_patches' / f'attempt-{attempt:02d}.patch'
        patch_copy.parent.mkdir(parents=True, exist_ok=True)
        patch_copy.write_bytes((task / 'solution/reference.patch').read_bytes())
        try:
            feature, regression = validator.docker_suite(task, image, out, task / 'solution')
            (out / 'reference.patch').write_bytes((task / 'solution/reference.patch').read_bytes())
            status = classify(feature, regression)
            history.append({'attempt': attempt, 'status': status, 'tests_sha256': frozen,
                            'patch_sha256': hashlib.sha256((task / 'solution/reference.patch').read_bytes()).hexdigest(),
                            'task_path': str(task.relative_to(root))})
            write_json(directory / 'repair_history.json', history)
            if status == 'passed':
                validator.assert_reports(feature, regression, phase='oracle')
                return candidate, task
            if status != 'behavioral' or attempt == client.budget.repairs:
                raise GenerationError(status, 'Preflight failed; frozen tests retained. See repair history.')
            feedback = {'failure_class': status, 'failed_tests': [k for k, v in feature['outcomes'].items() if v != 'pass'],
                        'policy': 'Frozen independent tests cannot be modified. Follow the public contract; reject disagreement rather than weakening it.',
                        'previous_definitions': {p: s[len((repo / p).read_text().rstrip()):] for p, s in candidate['changes'].items() if p != 'src/click/__init__.py'},
                        'pytest_output': (out / 'feature.log').read_text()[-6000:] if (out / 'feature.log').exists() else ''}
            try:
                changes = intelligent.implement(client, repo, candidate['specification'],
                    intelligent.context(repo, inventory, candidate['specification']['modules']), feedback)
            finally:
                client.unload()
            candidate = {**candidate, 'changes': changes}
            if hashlib.sha256(candidate['tests'].encode()).hexdigest() != frozen:
                raise GenerationError('security', 'Frozen tests changed during repair')
            new_task = task.parent / (task.name + f'-repair-{attempt+1}')
            package(root, repo, candidate, new_task, archive)
            for name in ('fail_to_pass.json', 'pass_to_pass.json'):
                (new_task / 'tests' / name).write_bytes((task / 'tests' / name).read_bytes())
            task = new_task
        except Exception as exc:
            if not history or history[-1]['attempt'] != attempt:
                status = classify(error=exc)
                if (out / 'feature.json').is_file() and (out / 'regression.json').is_file():
                    try:
                        status = classify(json.loads((out / 'feature.json').read_text()), json.loads((out / 'regression.json').read_text()))
                    except (ValueError, TypeError, AttributeError):
                        pass
                elif (out / 'docker.log').is_file():
                    log = (out / 'docker.log').read_text()
                    if 'patch failed' in log or 'patch does not apply' in log:
                        status = 'patch-application'
                history.append({'attempt': attempt, 'status': status, 'tests_sha256': frozen})
            history[-1]['terminal_error'] = str(exc)
            write_json(directory / 'repair_history.json', history)
            raise
    raise AssertionError('bounded repair loop')
