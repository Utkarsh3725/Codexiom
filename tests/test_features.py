"""Phase 3 architecture checks; real feature execution lives in Docker evidence."""
from __future__ import annotations
import ast
import copy
from pathlib import Path
import subprocess
import pytest
from codexiom import features, feature_cases, feature_solutions, pipeline, repository
from codexiom.builder import patch_text, package, checksum
from codexiom.mutation import alternatives

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / 'repositories/click'


@pytest.fixture(scope='module')
def context():
    repository.verify(REPO)
    return repository.analyze(REPO)


def test_inventory_supports_all_families(context):
    assert len(features.FAMILIES) == 5
    assert {f.module for f in features.FAMILIES} == {'utils', 'core', 'formatting', 'termui', 'testing'}
    for family in features.FAMILIES:
        assert features.supported(family, context)
        assert family.overlap and len(family.requirements) >= 4


@pytest.mark.parametrize('family', features.FAMILIES, ids=lambda f: f.key)
def test_capability_checks_reject_missing_contract(context, family):
    broken = copy.deepcopy(context)
    module = next(m for m in broken['modules'] if m['path'] == f'src/click/{family.module}.py')
    capability = family.capabilities[0]
    module['symbols'] = [s for s in module['symbols'] if s['name'] != capability.symbol]
    assert not features.supported(family, broken)
    assert not features.supported(family, {'modules': []})
    module['symbols'].append({'name': family.symbol})
    assert not features.supported(family, broken)


@pytest.mark.parametrize('family', [f for f in features.FAMILIES if any(c.methods for c in f.capabilities)], ids=lambda f: f.key)
def test_capability_checks_methods(context, family):
    broken = copy.deepcopy(context)
    module = next(m for m in broken['modules'] if m['path'] == f'src/click/{family.module}.py')
    contract = next(c for c in family.capabilities if c.methods)
    symbol = next(s for s in module['symbols'] if s['name'] == contract.symbol)
    symbol['methods'] = []
    assert not features.supported(family, broken)


@pytest.mark.parametrize('seed', [0, 1, 42, 101, -3])
def test_deterministic_diverse_ranking(context, seed):
    specs = features.discover(context, seed)
    assert specs == features.discover(context, seed)
    assert len(specs) == 10
    assert len({s.family.key for s in specs[:5]}) == 5
    assert len({s.family.module for s in specs[:5]}) == 5
    assert len({s.family.category for s in specs[:5]}) == 5
    assert {s.family.complexity for s in specs[:5]} == {1, 2, 3}
    # Complexity coverage is preferred when module and category gains tie.
    assert len({s.family.complexity for s in specs[:3]}) == 3


def test_seed_affects_variants_and_artifacts(context):
    one, two = features.discover(context, 42), features.discover(context, 7)
    assert one != two
    assert {s for s in one} == {s for s in two}
    assert any(features.candidate(s, REPO, 42)['tests'] != features.candidate(s, REPO, 7)['tests'] for s in one)


def test_all_variants_emit_valid_scoped_patches(context):
    for spec in features.discover(context, 42):
        candidate = features.candidate(spec, REPO, 42)
        assert candidate == features.candidate(spec, REPO, 42)
        ast.parse(candidate['tests'])
        assert candidate['specification']['policy'] == spec.config
        assert set(candidate['changes']) <= {f'src/click/{spec.family.module}.py', 'src/click/__init__.py'}
        patch = patch_text(REPO, candidate['changes'])
        subprocess.run(['git', '-C', str(REPO), 'apply', '--check', '-'], input=patch, text=True, check=True)
        assert not repository.novelty(REPO, candidate['symbols'])['matches']
    repository.verify(REPO)


def test_tests_do_not_depend_on_solution_emitter(context, monkeypatch):
    def forbidden(*args):
        raise AssertionError('test emitter accessed reference code')
    for key in feature_solutions.EMITTERS:
        monkeypatch.setitem(feature_solutions.EMITTERS, key, forbidden)
    for spec in features.discover(context, 42):
        assert 'def test_' in feature_cases.render(spec, 42)


def test_each_policy_changes_contract_solution_and_tests(context):
    specs = features.discover(context, 42)
    for family in features.FAMILIES:
        variants = [s for s in specs if s.family == family]
        a, b = [features.candidate(s, REPO, 42) for s in variants]
        for field in ('specification', 'instruction', 'tests', 'changes'):
            assert a[field] != b[field]


def test_repeat_package_bytes(context, tmp_path):
    archive = tmp_path / 'baseline.tar'
    repository.archive(REPO, archive)
    for spec in features.discover(context, 42)[:5]:
        candidate = features.candidate(spec, REPO, 42)
        left, right = tmp_path / (spec.symbol + '-a'), tmp_path / (spec.symbol + '-b')
        package(ROOT, REPO, candidate, left, archive)
        package(ROOT, REPO, candidate, right, archive)
        assert checksum(left) == checksum(right)


def test_diversity_gate_metadata():
    candidate = {'symbols': ['New'], 'families': ['family'], 'provider': 'rules',
                 'modules': ['src/click/core.py'], 'category': 'resolution'}
    prior = {'symbols': ['Old'], 'families': ['other'], 'modules': ['src/click/core.py'], 'category': 'different'}
    with pytest.raises(ValueError, match='Duplicate target module'):
        pipeline.check_diversity(candidate, [prior], 5)
    prior.update(modules=['src/click/utils.py'], category='resolution')
    with pytest.raises(ValueError, match='Duplicate behavioral category'):
        pipeline.check_diversity(candidate, [prior], 5)
    prior['category'] = 'different'
    pipeline.check_diversity(candidate, [prior], 5)
    record = {**candidate, 'symbol': 'New', 'title': 'New feature', 'specification': {},
              'model': None, 'seed': 42, 'complexity': 3}
    assert pipeline.spec_record(record)['complexity'] == 3


@pytest.mark.parametrize('family', features.FAMILIES, ids=lambda f: f.key)
def test_mutations_cover_each_family_and_preserve_baseline(context, family):
    spec = next(s for s in features.discover(context, 42) if s.family == family)
    candidate = features.candidate(spec, REPO, 42)
    variants = list(alternatives(REPO, candidate['changes'], [spec.symbol], 2))
    assert len(variants) == 2
    assert len({name for name, _ in variants}) == 2
    path = f'src/click/{family.module}.py'
    old = ast.dump(ast.parse((REPO / path).read_text()), include_attributes=False)
    for name, changes in variants:
        assert changes != candidate['changes']
        tree = ast.parse(changes[path])
        tree.body = [n for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef)) or n.name != spec.symbol]
        assert ast.dump(tree, include_attributes=False) == old
        subprocess.run(['git', '-C', str(REPO), 'apply', '--check', '-'], input=patch_text(REPO, changes), text=True, check=True)


def test_existing_runs_cannot_be_overwritten():
    with pytest.raises(ValueError, match='already exists'):
        pipeline.generate(ROOT, count=5, seed=42, provider='rules', model=None,
                          max_candidates=15, draft_only=True, run_id='20261205T203905467864Z')


def test_mutation_requires_complete_calibrated_manifests():
    from codexiom.mutation import classify
    f = {'outcomes': {'a': 'fail', 'b': 'pass'}, 'exit_code': 1, 'collection_errors': []}
    r = {'outcomes': {'r': 'pass', 's': 'skip'}, 'exit_code': 0, 'collection_errors': []}
    assert classify(f, r, {'a', 'b'}, {'r'}) == 'killed'
    assert classify(f, r, {'a', 'b', 'missing'}, {'r'}) == 'invalid'
    assert classify(f, r, {'a', 'b'}, {'r', 'missing'}) == 'invalid'
    assert classify({**f, 'exit_code': 2}, r, {'a', 'b'}, {'r'}) == 'invalid'
    assert classify({**f, 'collection_errors': ['bad']}, r, {'a', 'b'}, {'r'}) == 'invalid'
    assert classify(f, {**r, 'outcomes': {'r': 'fail'}, 'exit_code': 1}, {'a', 'b'}, {'r'}) == 'invalid'
    passing = {**f, 'outcomes': {'a': 'pass', 'b': 'pass'}, 'exit_code': 0}
    assert classify(passing, r, {'a', 'b'}, {'r'}) == 'survived'
    assert list(alternatives(REPO, {}, [], 0)) == []
