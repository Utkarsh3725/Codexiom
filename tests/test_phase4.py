"""Phase 4 QA and rejection tests. Synthetic reports are unit fixtures only."""
import ast
import copy
import json
from pathlib import Path
import pytest
from codexiom import advanced_mutation, behavioral, features, repository, semantic, validator
from codexiom.integrity import IntegrityError, contained, exportable, files, nodeids, run_name
from codexiom.network_guard import valid_report
from codexiom.builder import patch_text

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / 'repositories/click'


@pytest.fixture(scope='module')
def candidates():
    return [features.candidate(s, REPO, 42+i) for i,s in enumerate(features.discover(repository.analyze(REPO), 42)[:5])]


@pytest.mark.parametrize('operator', advanced_mutation.OPERATORS)
def test_all_operators_have_applicable_sites(candidates, operator):
    emitted = [m for c in candidates for m in advanced_mutation.alternatives(REPO, c['changes'], c['symbols'], 50)]
    assert any(m.operator == operator for m in emitted)


def test_mutations_are_single_site_scoped_and_deterministic(candidates):
    for c in candidates:
        a = list(advanced_mutation.alternatives(REPO, c['changes'], c['symbols'], 10))
        b = list(advanced_mutation.alternatives(REPO, c['changes'], c['symbols'], 10))
        assert a == b and len(a) == 10
        assert len({m.name for m in a}) == len(a)
        assert len({m.operator for m in a[:8]}) >= 7
        for m in a:
            assert patch_text(REPO, m.changes) != patch_text(REPO, c['changes'])
            source = ast.parse(m.changes[m.path])
            old = ast.parse((REPO / m.path).read_text())
            source.body = [n for n in source.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef)) or n.name != m.symbol]
            assert ast.dump(source, include_attributes=False) == ast.dump(old, include_attributes=False)
            assert sum(m.changes[k] != c['changes'][k] for k in c['changes']) == 1
    assert list(advanced_mutation.alternatives(REPO, {}, [], 0)) == []


def test_existing_symbols_never_mutated():
    source = (REPO / 'src/click/utils.py').read_text()
    assert list(advanced_mutation.alternatives(REPO, {'src/click/utils.py': source}, ['echo'], 10)) == []


def test_potential_equivalence_requires_specific_structural_hint(candidates):
    candidate = next(c for c in candidates if c['symbol'] == 'confirm_token')
    hints = [m for m in advanced_mutation.alternatives(REPO, candidate['changes'], candidate['symbols'], 50) if m.equivalence_hint]
    assert hints and all(m.operator == 'output-order' for m in hints)
    assert all('unused' in m.equivalence_hint for m in hints)


def test_exception_handler_mutation():
    tree = ast.parse('def sample():\n    try:\n        action()\n    except ValueError:\n        return False\n').body[0]
    assert any(site[0] == 'exception' and isinstance(site[2], ast.ExceptHandler) for site in advanced_mutation.sites(tree))


def test_semantic_reports_document_recipe_overlap(candidates):
    corpus = semantic.corpus(REPO)
    assert any(a['id'].endswith('AliasedGroup.get_command') for a in corpus[0])
    for candidate in candidates:
        report = semantic.assess(REPO, candidate, corpus)
        assert report == semantic.assess(REPO, candidate, corpus)
        assert report['comparisons'] and report['limitations']
        assert report['review']['related_api_evidence']
        for comparison in report['comparisons']:
            assert comparison['nearest_apis'] and comparison['nearest_documentation']
            assert all(0 <= a['review_rank_score'] <= 1 for a in comparison['nearest_apis'])
        if candidate['symbol'] == 'PrefixGroup':
            assert report['review']['overlap_level'] == 'high'
            assert any('AliasedGroup' in a['id'] for a in report['review']['related_api_evidence'])


def test_renaming_does_not_hide_structural_overlap():
    a, b = ast.parse('def first(x):\n    return x + 1').body[0], ast.parse('def second(y):\n    return y + 2').body[0]
    assert semantic.shape_similarity(semantic.shape(a), semantic.shape(b)) == 1
    assert semantic.parameters(a)[0] != semantic.parameters(b)[0]


def test_behavioral_review_anchors_actual_tests(candidates):
    for c in candidates:
        report = behavioral.audit(c)
        assert not report['private_attribute_accesses']
        assert not any(r['status'] == 'review-gap' for r in report['dimensions'])
        assert len(report['dimensions']) == 8
        assert report['assertions'] >= 10


@pytest.mark.parametrize('value', ['../outside', '/absolute', 'x/../y', 'x//y', '.', 'x\\y', ''])
def test_path_traversal_rejected(tmp_path, value):
    with pytest.raises(IntegrityError):
        contained(tmp_path, value)


def test_symlink_parent_and_artifact_rejected(tmp_path):
    (tmp_path/'link').symlink_to(tmp_path/'missing', target_is_directory=True)
    with pytest.raises(IntegrityError):
        contained(tmp_path, 'link/file')
    with pytest.raises(IntegrityError):
        list(files(tmp_path))


@pytest.mark.parametrize('data', [[], ['a','a'], [1], {}, ['']])
def test_invalid_nodeids_rejected(tmp_path, data):
    p = tmp_path/'ids.json'; p.write_text(json.dumps(data))
    with pytest.raises(IntegrityError): nodeids(p)


def test_secret_export_fails_without_disclosing_value(tmp_path):
    p=tmp_path/'log.txt'; secret='sk-'+'x'*48; p.write_text(secret)
    with pytest.raises(IntegrityError) as exc: exportable(p,tmp_path)
    assert secret not in str(exc.value)
    p=tmp_path/'.env'; p.write_text('harmless')
    with pytest.raises(IntegrityError): exportable(p,tmp_path)


def test_malformed_network_reports_fail_closed():
    good={'schema':2,'interfaces':['lo'],'interface_flags':{'lo':9},'ipv4_route_interfaces':[],'ipv6_route_interfaces':['lo']}
    assert valid_report(good)
    for override in [{'ipv4_route_interfaces':None}, {'interface_flags':{'lo':True}}, {'interfaces':['lo','lo']}, {'interface_flags':{'lo':8}}, {'ipv6_route_interfaces':['eth0']}]:
        assert not valid_report({**good,**override})
    assert not valid_report(None)


def test_unknown_validation_phase_rejected():
    with pytest.raises(validator.ValidationError, match='Unknown'):
        validator.assert_reports({}, {}, phase='anything')


def test_export_selection_requires_five_distinct_families():
    from codexiom.exporter import select
    rows=[{'symbol':str(i),'families':[str(i)]} for i in range(6)]
    assert len(select(rows, ['0','1','2','3','4'])) == 5
    for symbols in [['0']*5,['0','1','2','3','absent'],['0','1']]:
        with pytest.raises(IntegrityError): select(rows,symbols)
    with pytest.raises(IntegrityError): select(rows)
    rows[1]['families']=rows[0]['families']
    with pytest.raises(IntegrityError): select(rows[:5])


@pytest.mark.parametrize('case', ['bool-exit','missing-errors','list-outcomes','empty-id'])
def test_malformed_reports_rejected(case):
    f={'exit_code':0,'collection_errors':[],'outcomes':{'a':'pass','b':'pass','c':'pass'}}
    r={'exit_code':0,'collection_errors':[],'outcomes':{'r':'pass'}}
    if case=='bool-exit': f['exit_code']=False
    elif case=='missing-errors': del f['collection_errors']
    elif case=='list-outcomes': f['outcomes']=['a']
    else: f['outcomes']['']='pass'
    with pytest.raises(validator.ValidationError): validator.assert_reports(f,r,phase='oracle')


def test_harbor_rejects_empty_regression_manifest_and_boolean_reward(tmp_path):
    # Existing synthetic fixture remains unchanged; test malformed extensions.
    from test_factory import synthetic_job
    task,out=synthetic_job(tmp_path)
    (task/'tests/pass_to_pass.json').write_text('[]')
    with pytest.raises(IntegrityError): validator._harbor_result(task,out,'oracle')
    (task/'tests/pass_to_pass.json').write_text('["r"]')
    path=next(out.glob('*/*/verifier/result.json'))
    data=json.loads(path.read_text());data['reward']=True;path.write_text(json.dumps(data))
    with pytest.raises(validator.ValidationError): validator._harbor_result(task,out,'oracle')


def test_export_checksum_traversal_and_missing_inventory(tmp_path):
    from codexiom.exporter import verify_export
    (tmp_path/'checksums.json').write_text(json.dumps({'algorithm':'sha256','files':{'../outside':'x'}}))
    with pytest.raises(IntegrityError): verify_export(tmp_path)


def test_docker_suite_refuses_existing_evidence_directory(tmp_path, monkeypatch):
    def forbidden(*args,**kwargs): raise AssertionError('must reject before Docker execution')
    monkeypatch.setattr(validator,'run_command',forbidden)
    with pytest.raises(FileExistsError): validator.docker_suite(tmp_path,'image',tmp_path)


def test_markdown_empty_directive_does_not_hide_recipe():
    source='```{currentmodule} click\n```\n\n```python\nclass Recipe:\n    pass\n```\n'
    blocks=list(semantic.fenced_blocks(source))
    assert len(blocks)==2 and blocks[0][1]==''
    assert 'class Recipe' in blocks[1][1]


@pytest.mark.parametrize('change', ['file','missing','extra','symlink','manifest','checksums-path'])
def test_portable_bundle_rejects_tampering(tmp_path, change):
    import shutil
    from codexiom.exporter import verify_export
    source=ROOT/'submissions/phase4-submission-release'
    if not source.is_dir(): pytest.skip('actual portable artifact not present')
    bundle=tmp_path/'bundle';shutil.copytree(source,bundle)
    if change=='file': (bundle/'README.md').write_text('changed')
    elif change=='missing': (bundle/'README.md').unlink()
    elif change=='extra': (bundle/'unrelated.txt').write_text('extra')
    elif change=='symlink':
        (bundle/'README.md').unlink();(bundle/'README.md').symlink_to(source/'README.md')
    elif change=='manifest':
        path=bundle/'dataset_manifest.json';data=json.loads(path.read_text());data['accepted'][0]['path']='../outside';path.write_text(json.dumps(data))
        # Even recomputing the checksum cannot authorize a traversal path.
        from codexiom.integrity import sha256
        check=bundle/'checksums.json';inventory=json.loads(check.read_text());inventory['files']['dataset_manifest.json']=sha256(path);check.write_text(json.dumps(inventory))
    else:
        check=bundle/'checksums.json';inventory=json.loads(check.read_text());inventory['files']['../outside']='a'*64;check.write_text(json.dumps(inventory))
    with pytest.raises(IntegrityError): verify_export(bundle)


def test_portable_verifier_runs_isolated_after_relocation(tmp_path):
    import shutil,subprocess,sys
    source=ROOT/'submissions/phase4-submission-release'
    if not source.is_dir(): pytest.skip('actual portable artifact not present')
    bundle=tmp_path/'moved';shutil.copytree(source,bundle)
    completed=subprocess.run([sys.executable,'-I',str(bundle/'verify.py')],cwd=tmp_path,capture_output=True,text=True,check=True)
    report=json.loads(completed.stdout)
    assert report['verified'] and report['packages']==5 and report['harbor_trials']==10
    assert not report['absolute_raw_paths_followed']
    assert not list(bundle.rglob('__pycache__'))


def test_cross_run_trial_provenance_is_rejected(tmp_path):
    import shutil
    from codexiom import evidence
    source=ROOT/'evidence/factory/phase4-harbor-42'
    if not source.is_dir(): pytest.skip('actual Phase 4 evidence not present')
    manifest=evidence.read(source/'dataset_manifest.json');row=manifest['accepted'][0]
    candidate=source/'candidates/candidate-01'
    changed=tmp_path/'candidate';shutil.copytree(candidate,changed)
    trial=next((changed/'harbor/nop').glob('*/*/result.json'))
    data=evidence.read(trial)
    data['task_id']['path']=data['task_id']['path'].replace('/phase4-harbor-42/','/another-run/')
    trial.write_text(json.dumps(data))
    with pytest.raises(IntegrityError,match='another generation run'):
        evidence.check_task(ROOT/row['path'],changed,row,manifest['baseline_archive_sha256'],'phase4-harbor-42')


def test_decorated_new_definition_is_not_duplicated():
    path='src/click/utils.py'
    source=(REPO/path).read_text()+'\n@decorator\ndef NewFeature(value=1):\n    if value < 1:\n        return False\n    return True\n'
    probes=list(advanced_mutation.alternatives(REPO,{path:source},['NewFeature'],3))
    assert len(probes)==3
    for probe in probes:
        assert probe.changes[path].count('@decorator')==1
        ast.parse(probe.changes[path])
