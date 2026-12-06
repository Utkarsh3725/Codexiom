"""Provider fixtures below are mocks; live evidence is stored separately."""
import ast
import dataclasses
import json
from pathlib import Path
import pytest
from codexiom import intelligent, llm, selection, repair, repository, features, pipeline

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / 'repositories/click'


@pytest.mark.parametrize('raw', ['[]', 'null', 'true', '{"a":1,"a":2}', '{"a":NaN}', 'prefix {"a":1}', '{bad'])
def test_strict_json_rejects_ambiguous_output(raw):
    with pytest.raises(llm.GenerationError):
        llm.parse_object(raw)


def test_json_fence_and_redaction(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'an-exact-test-secret')
    assert llm.parse_object('```json\n{"a": 1}\n```') == {'a': 1}
    assert llm.redact({'api_key': 'value', 'text': 'an-exact-test-secret'}) == {'api_key': '[REDACTED]', 'text': '[REDACTED]'}


@pytest.mark.parametrize('kwargs', [{'context': 1024}, {'repairs': -1}, {'requests': 0}, {'retries': 4}, {'output_tokens': 8192}])
def test_invalid_budgets(kwargs):
    with pytest.raises(ValueError):
        llm.Budget(**kwargs)


@pytest.mark.parametrize('provider', ['openai', 'anthropic'])
def test_paid_requests_require_explicit_opt_in(tmp_path, provider, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'mock')
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'mock')
    with pytest.raises(llm.GenerationError, match='authorization'):
        llm.Client(provider, 'mock-model', tmp_path / provider)


@pytest.mark.parametrize('base', ['http://127.0.0.1.evil.test:11434', 'https://remote.test', 'http://user:pass@localhost:11434', 'http://localhost:11434?token=secret'])
def test_endpoint_restrictions(tmp_path, base):
    with pytest.raises(ValueError):
        llm.Client('ollama', 'mock-model', tmp_path / 'requests', base=base)


def client(tmp_path, **kwargs):
    c = llm.Client('ollama', 'mock-model', tmp_path / 'requests', **kwargs)
    c.identity = {'provider': 'ollama', 'model': 'mock-model', 'digest': 'mock-not-live'}
    return c


def test_missing_model_never_downloads(tmp_path, monkeypatch):
    c = client(tmp_path)
    called = []
    def request(path, body=None):
        called.append(path)
        return {'models': []}
    monkeypatch.setattr(c, '_request', request)
    with pytest.raises(llm.GenerationError, match='not installed'):
        c.available()
    assert called == ['/api/tags']


def test_conflicting_loaded_model_refused(tmp_path, monkeypatch):
    c = client(tmp_path)
    monkeypatch.setattr(c, '_request', lambda path, body=None: {'models': [{'name': 'mock-model', 'digest': 'mock'}]} if path == '/api/tags' else {'models': [{'name': 'other-model'}]})
    with pytest.raises(llm.GenerationError, match='Another model'):
        c.available()


def test_invalid_output_bounded_retry_provenance(tmp_path, monkeypatch):
    c = client(tmp_path, budget=llm.Budget(retries=1))
    replies = iter(['[]', '{"answer": 3}'])
    monkeypatch.setattr(c, '_request', lambda path, body: {'message': {'content': next(replies)}, 'done_reason': 'stop', 'eval_duration': 123})
    assert c.ask('Mock role', {'data': 'example'}) == {'answer': 3}
    records = [json.loads(p.read_text()) for p in sorted(c.directory.glob('request-*.json'))]
    assert [r['status'] for r in records] == ['invalid-output', 'valid']
    assert records[1]['response']['eval_duration'] == 123
    assert records[1]['identity']['digest'] == 'mock-not-live'
    assert c.calls == 2


def test_infrastructure_failure_not_retried(tmp_path, monkeypatch):
    c = client(tmp_path)
    def fail(*args):
        raise llm.GenerationError('infrastructure', 'mock timeout')
    monkeypatch.setattr(c, '_request', fail)
    with pytest.raises(llm.GenerationError, match='infrastructure'):
        c.ask('Mock', {})
    assert c.calls == 1


def test_request_budget_is_global(tmp_path, monkeypatch):
    c = client(tmp_path, budget=llm.Budget(requests=1))
    monkeypatch.setattr(c, '_request', lambda *args: {'message': {'content': '{}'}})
    assert c.ask('Mock', {}) == {}
    with pytest.raises(llm.GenerationError, match='budget'):
        c.ask('Mock', {})


@pytest.mark.parametrize('source', ['import os\ndef foo(): pass', 'def foo(): return eval("1")', 'def foo(): return x.__globals__', 'from click import *\ndef foo(): pass', 'from ..core import Command\ndef foo(): pass'])
def test_generated_source_security(source):
    with pytest.raises(llm.GenerationError, match='security'):
        intelligent.safe_source(source)


def spec():
    return dict(title='Mock feature', category='mock-policy', problem_statement='Mock contract',
                existing_functionality_analysis='Mock comparison', public_api='alpha() and beta()',
                symbols=['alpha', 'beta'], modules=['src/click/core.py', 'src/click/formatting.py'],
                requirements=['Requirement ' + str(i) for i in range(6)], expected_behavior='Mock behavior',
                boundary_conditions=['Mock boundary'], error_behavior=['Mock error'],
                compatibility_considerations='Opt-in', difficulty='medium', novelty_justification='Mock', examples=['Mock'])


def test_cross_module_schema_and_exports(tmp_path, monkeypatch):
    s = spec()
    intelligent.validate_spec(s)
    c = client(tmp_path)
    def ask(role, payload, validate=None, schema=None):
        obj = {'definitions': [{'path': s['modules'][0], 'source': 'def alpha():\n    return 1\n'},
                               {'path': s['modules'][1], 'source': 'def beta():\n    from .core import alpha\n    return alpha() + 1\n'}]}
        validate(obj)
        return obj
    monkeypatch.setattr(c, 'ask', ask)
    changes = intelligent.implement(c, REPO, s, {})
    assert set(changes) == {*s['modules'], 'src/click/__init__.py'}
    assert 'from .core import alpha as alpha' in changes['src/click/__init__.py']
    assert 'from .formatting import beta as beta' in changes['src/click/__init__.py']
    for source in changes.values():
        ast.parse(source)
    repository.verify(REPO)


@pytest.mark.parametrize('modules', [['../outside.py'], ['src/click/__init__.py'], ['src/click/core.py'] * 2])
def test_spec_paths(modules):
    s = spec()
    s['modules'] = modules
    with pytest.raises(llm.GenerationError):
        intelligent.validate_spec(s)


def test_prefix_rejected_with_documentation_evidence():
    f = next(s for s in features.discover(repository.analyze(REPO), 42) if s.family.key == 'prefix-command')
    report = selection.assess(REPO, features.candidate(f, REPO, 42))
    assert not report['selection']['accepted']
    assert 'AliasedGroup' in report['selection']['reasons'][0]
    assert report['selection']['nearest_upstream_tests']


def test_semantic_duplicate_and_configurable_thresholds():
    f = next(s for s in features.discover(repository.analyze(REPO), 42) if s.family.key == 'records')
    candidate = features.candidate(f, REPO, 42)
    report = selection.assess(REPO, candidate, [candidate])
    assert not report['selection']['accepted']
    assert report['selection']['duplicate_comparisons'][0]['contract_similarity'] == 1
    strict = selection.assess(REPO, candidate, policy=selection.Policy(overlap=.01))
    assert not strict['selection']['accepted']
    assert selection.rank([report, strict])[0]['symbol'] == candidate['symbol']


@pytest.mark.parametrize('f,r,expected', [
    ({'exit_code': 1}, {'exit_code': 0}, 'behavioral'),
    ({'exit_code': 0}, {'exit_code': 1}, 'regression'),
    ({'collection_errors': ['broken']}, {'exit_code': 0}, 'test-collection'),
    ({'exit_code': 0}, {'exit_code': 0}, 'passed')])
def test_feedback_classification(f, r, expected):
    assert repair.classify(f, r) == expected


def test_bounded_repairs_preserve_tests(tmp_path, monkeypatch):
    c = client(tmp_path, budget=llm.Budget(repairs=0))
    task = tmp_path / 'task'
    (task / 'solution').mkdir(parents=True)
    (task / 'solution/reference.patch').write_text('mock patch')
    def fail(task, image, out, solution):
        out.mkdir(parents=True)
        return {'exit_code': 1, 'outcomes': {'test_feature.py::test_mock': 'fail'}}, {'exit_code': 0}
    monkeypatch.setattr(repair.validator, 'docker_suite', fail)
    candidate = {'tests': 'def test_mock(): assert False'}
    with pytest.raises(llm.GenerationError, match='behavioral'):
        repair.preflight(c, tmp_path, REPO, {}, candidate, task, tmp_path / 'archive', 'mock', tmp_path / 'evidence')
    history = json.loads((tmp_path / 'evidence/repair_history.json').read_text())
    assert len(history) == 1 and history[0]['status'] == 'behavioral'
    assert candidate['tests'] == 'def test_mock(): assert False'
    assert c.calls == 0


def test_original_deterministic_grammar_retained():
    inventory = repository.analyze(REPO)
    first, second = features.discover(inventory, 42), features.discover(inventory, 42)
    assert [dataclasses.asdict(s) for s in first] == [dataclasses.asdict(s) for s in second]
    for a, b in zip(first[:5], second[:5]):
        assert features.candidate(a, REPO, 42) == features.candidate(b, REPO, 42)


@pytest.mark.parametrize('source', ['from click.core import os\ndef foo(): pass', 'import io\ndef foo(): return io.open("secret")', 'from pytest import skip\ndef test_x(): skip()', 'def foo(): return getattr(x, "__globals__")'])
def test_import_and_dynamic_access_bypasses_rejected(source):
    with pytest.raises(llm.GenerationError, match='security'):
        intelligent.safe_source(source)


def test_binding_shadow_rejected(tmp_path, monkeypatch):
    c = client(tmp_path)
    s = spec()
    s.update(symbols=['alpha'], modules=['src/click/core.py'])
    def ask(role, payload, validate=None, schema=None):
        obj = {'definitions': [{'path': s['modules'][0], 'source': 'from click import echo as Command\ndef alpha(): return 1'}]}
        validate(obj)
        return obj
    monkeypatch.setattr(c, 'ask', ask)
    with pytest.raises(llm.GenerationError, match='shadows'):
        intelligent.implement(c, REPO, s, {})


@pytest.mark.parametrize('mode', ['openai', 'anthropic'])
def test_external_adapter_payloads_are_mocks(tmp_path, monkeypatch, mode):
    monkeypatch.setenv('OPENAI_API_KEY', 'mock-credential')
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'mock-credential')
    c = llm.Client(mode, 'mock-model', tmp_path / mode, allow_paid=True)
    c.identity = {'provider': mode, 'model': 'mock-model', 'digest': None}
    requests = []
    def request(path, body):
        requests.append((path, body))
        if mode == 'openai':
            return {'choices': [{'message': {'content': '{"mock":true}'}, 'finish_reason': 'stop'}]}
        return {'content': [{'type': 'text', 'text': '{"mock":true}'}], 'stop_reason': 'end_turn'}
    monkeypatch.setattr(c, '_request', request)
    assert c.ask('Mock', {'data': 'mock-credential'}) == {'mock': True}
    assert requests[0][0] == ('/chat/completions' if mode == 'openai' else '/messages')
    assert 'mock-credential' not in (c.directory / 'request-001.json').read_text()


def test_native_structured_schema_and_resource_options(tmp_path, monkeypatch):
    c = client(tmp_path)
    requests = []
    def request(path, body):
        requests.append(body)
        return {'message': {'content': '{"tests":"def test_x(): assert True"}'}}
    monkeypatch.setattr(c, '_request', request)
    c.ask('Mock', {}, schema=intelligent.TEST_SCHEMA)
    assert requests[0]['format'] == intelligent.TEST_SCHEMA
    assert requests[0]['options']['num_ctx'] == 8192
    assert requests[0]['options']['num_predict'] == 4096


def test_public_lazy_lookup_allowed_but_arbitrary_getattr_rejected():
    intelligent.safe_source('import click\ndef test_api():\n    api = getattr(click, "NewPublicAPI")\n    assert api()', tests=True)
    with pytest.raises(llm.GenerationError):
        intelligent.safe_source('def test_api():\n    assert getattr(other, "secret")', tests=True)


def test_repair_budget_exhaustion_retains_every_patch(tmp_path, monkeypatch):
    import shutil
    c = client(tmp_path, budget=llm.Budget(repairs=2))
    monkeypatch.setattr(c, 'unload', lambda: None)
    task = tmp_path / 'task'
    (task / 'solution').mkdir(parents=True)
    (task / 'tests').mkdir()
    (task / 'solution/reference.patch').write_text('initial mock patch')
    for name in ('fail_to_pass.json', 'pass_to_pass.json'):
        (task / 'tests' / name).write_text('[]')
    attempts, implementations = [], []
    def fail(task, image, out, solution):
        attempts.append(task)
        out.mkdir(parents=True)
        return {'exit_code': 1, 'outcomes': {'test_x': 'fail'}}, {'exit_code': 0}
    def implement(*args):
        implementations.append(True)
        return {}
    def build(root, repo, candidate, dest, archive):
        shutil.copytree(task, dest)
        (dest / 'solution/reference.patch').write_text('mock repair ' + str(len(implementations)))
    monkeypatch.setattr(repair.validator, 'docker_suite', fail)
    monkeypatch.setattr(repair.intelligent, 'implement', implement)
    monkeypatch.setattr(repair.intelligent, 'context', lambda *args: {})
    monkeypatch.setattr(repair, 'package', build)
    candidate = {'tests': 'def test_x(): assert False', 'changes': {}, 'specification': {'modules': []}}
    with pytest.raises(llm.GenerationError, match='behavioral'):
        repair.preflight(c, tmp_path, REPO, {}, candidate, task, tmp_path / 'archive', 'mock', tmp_path / 'evidence')
    history = json.loads((tmp_path / 'evidence/repair_history.json').read_text())
    assert len(history) == len(attempts) == 3 and len(implementations) == 2
    assert len({r['tests_sha256'] for r in history}) == 1
    assert len(list((tmp_path / 'evidence/attempt_patches').glob('*.patch'))) == 3


def test_live_provenance_binds_model_artifacts_without_execution(tmp_path):
    import hashlib
    from codexiom import provenance
    from codexiom.integrity import IntegrityError
    p, c, t = tmp_path / 'provider', tmp_path / 'candidate', tmp_path / 'task'
    for path in (p, c, t / 'tests', t / 'solution'):
        path.mkdir(parents=True)
    identity = {'provider': 'ollama', 'model': 'mock-model', 'digest': 'a' * 64}
    contract = {'requirements': ['mock requirement']}
    tests = 'def test_mock(): assert True\n'
    code = 'def mock_feature():\n    return 1\n'
    patch = 'diff --git a/src/click/core.py b/src/click/core.py\n' + '\n'.join('+' + line for line in code.rstrip().splitlines()) + '\n'
    (p / 'availability.json').write_text(json.dumps(identity))
    (c / 'contract.json').write_text(json.dumps(contract))
    (c / 'independent_tests.py').write_text(tests)
    (t / 'tests/test_feature.py').write_text(tests)
    (t / 'solution/reference.patch').write_text(patch)
    for i, obj in enumerate([contract, {'tests': tests}, {'definitions': [{'path': 'src/click/core.py', 'source': code}]}]):
        content = json.dumps(obj)
        record = {'status': 'valid', 'identity': identity, 'response': {'model': 'mock-model', 'message': {'content': content}},
                  'response_sha256': hashlib.sha256(content.encode()).hexdigest(),
                  'request': {'model': 'mock-model', 'messages': [{'role': 'user', 'content': json.dumps({'frozen_contract': contract, 'baseline': {}})}]}}
        (p / f'request-{i:03d}.json').write_text(json.dumps(record))
    row = {'provider': 'ollama', 'model': 'mock-model', 'specification': contract,
           'generation': {'kind': 'llm-generated', 'identity': identity}}
    assert provenance.verify(p, c, t, row)['checked']
    (t / 'solution/reference.patch').write_text(patch.replace('return 1', 'return 2'))
    with pytest.raises(IntegrityError, match='lack matching'):
        provenance.verify(p, c, t, row)


def test_performance_excludes_missing_token_estimates(tmp_path):
    from codexiom.performance import summarize
    provider = tmp_path / 'provider'
    provider.mkdir()
    (provider / 'request-001.json').write_text(json.dumps({'status': 'invalid-output', 'wall_seconds': 3,
        'response': {'eval_count': 10, 'eval_duration': 2_000_000_000}}))
    (provider / 'request-002.json').write_text(json.dumps({'status': 'interrupted', 'wall_seconds': 1}))
    result = summarize(tmp_path)
    assert result['request_records'] == 2 and result['responses_received'] == 1
    assert result['decode_tokens_per_second'] == 5
    assert result['accepted_task_executions'] == 0
    assert result['recorded_wall_seconds'] == 4


def test_native_proposal_schema_has_count_and_difficulty_constraints():
    properties = intelligent.SPEC_SCHEMA['properties']
    assert properties['requirements']['minItems'] == 6
    assert properties['requirements']['maxItems'] == 12
    assert properties['difficulty']['enum'] == ['easy', 'medium', 'hard']
    s = spec()
    s['public_api'] = 'class Example:\n    def __init__(self):\n        super().__init__()'
    with pytest.raises(llm.GenerationError, match='implementation bodies'):
        intelligent.validate_spec(s)


def test_new_mode_cannot_drop_verified_regressions(tmp_path):
    from codexiom import validator
    tests = tmp_path / 'tests'
    tests.mkdir()
    baseline = tmp_path / 'baseline.json'
    baseline.write_text('["test_a", "test_b"]')
    manifest = tests / 'pass_to_pass.json'
    manifest.write_text('["test_a"]')
    with pytest.raises(validator.ValidationError, match='dropped required'):
        validator.require_regression_baseline(tmp_path, baseline)
    manifest.write_text('["test_a", "test_b", "test_added"]')
    validator.require_regression_baseline(tmp_path, baseline)
