"""Regression tests for the deterministic mixed-grammar fallback."""
from pathlib import Path
import ast
from codexiom import features, pipeline, repository, rules, selection, semantic

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / 'repositories/click'


def test_mixed_candidates_deterministic_and_diverse():
    context = repository.analyze(REPO)
    specs = pipeline.mixed_specs(context, 42)
    assert specs == pipeline.mixed_specs(context, 42)
    assert len({s.family.key for s in specs[:5]}) == 5
    assert isinstance(specs[5], rules.Spec)
    accepted = []
    corpus = semantic.corpus(REPO)
    for i, spec in enumerate(specs):
        candidate = pipeline.mixed_candidate(spec, REPO, 42+i)
        if len(accepted) == 5:
            break
        assessment = selection.assess(REPO, candidate, accepted, inventory=corpus)
        if not assessment['selection']['accepted']:
            continue
        pipeline.check_diversity(candidate, accepted, 5)
        ast.parse(candidate['tests'])
        accepted.append(candidate)
    assert len(accepted) == 5
    assert len({m for c in accepted for m in c['modules']}) == 5
    assert 'PrefixGroup' not in {c['symbol'] for c in accepted}
    assert all(c['provider'] == 'rules' for c in accepted)
