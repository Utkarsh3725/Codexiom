"""Evidence-backed selection policies, not a proof of semantic originality."""
from __future__ import annotations
from dataclasses import dataclass
import ast
import hashlib
from pathlib import Path
from . import semantic


@dataclass(frozen=True)
class Policy:
    overlap: float = 0.72
    duplicate: float = 0.72

    def __post_init__(self):
        if not 0 < self.overlap <= 1 or not 0 < self.duplicate <= 1:
            raise ValueError("Similarity thresholds must be in (0, 1]")


def contract(candidate):
    spec = candidate.get('specification', candidate)
    return '\n'.join(spec.get('requirements', []))


def assess(repo: Path, candidate, prior=(), policy=None, inventory=None):
    policy = policy or Policy()
    inventory = inventory or semantic.corpus(repo)
    report = semantic.assess(repo, candidate, inventory)
    words = semantic.tokens(contract(candidate))
    tests = []
    for path in sorted((repo / 'tests').rglob('test_*.py')):
        source = path.read_text()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
                text = ast.get_source_segment(source, node) or ''
                tests.append({'path': path.relative_to(repo).as_posix(), 'line': node.lineno,
                              'name': node.name, 'score': semantic.similarity(words, semantic.tokens(text)),
                              'sha256': hashlib.sha256(source.encode()).hexdigest()})
    tests.sort(key=lambda x: (-x['score'], x['path'], x['line']))
    matches = [a for comparison in report['comparisons'] for a in comparison['nearest_apis']]
    matches.sort(key=lambda a: (-a['review_rank_score'], a['id']))
    topical = [{'id': a['id'], 'path': a['path'], 'line': a['line'], 'signature': a['signature'],
                'score': semantic.similarity(words, semantic.tokens(a['id'] + ' ' + a['docstring']))} for a in inventory[0]]
    topical.sort(key=lambda a: (-a['score'], a['id']))
    docs = [{'path': d['path'], 'line': d['line'], 'heading': d['heading'], 'sha256': d['sha256'],
             'score': semantic.similarity(words, semantic.tokens(d['text']))} for d in inventory[1]]
    docs.sort(key=lambda d: (-d['score'], d['path'], d['line']))
    overlap = max([a['review_rank_score'] for a in matches] + [a['score'] for a in topical[:1]] + [d['score'] for d in docs[:1]], default=0)
    duplicates = [{'symbol': p.get('symbol', p.get('symbols', ['unknown'])[0]),
                   'contract_similarity': semantic.similarity(words, semantic.tokens(contract(p)))} for p in prior]
    reasons = []
    # Curated rejection has concrete documented behavioral evidence, not just a score.
    requirements = contract(candidate).lower()
    prefix_behavior = ('prefix' in requirements and ('command' in requirements) and
                       ('unique' in requirements or 'unambiguous' in requirements))
    if 'prefix-command' in candidate['families'] or prefix_behavior:
        reasons.append('Central behavior duplicates the AliasedGroup unique-prefix recipe in docs/extending-click.md:83-110; policy additions do not replace that overlap.')
    if overlap >= policy.overlap:
        reasons.append(f"Source/API/documentation overlap {overlap} meets conservative review threshold {policy.overlap}. Inspect ranked anchors; reject pending a materially different contract. This is a heuristic decision.")
    for row in duplicates:
        if row['contract_similarity'] >= policy.duplicate:
            reasons.append(f"Dataset behavioral contract overlaps {row['symbol']} at {row['contract_similarity']} (threshold {policy.duplicate}).")
    report['selection'] = {'accepted': not reasons, 'novelty_rank': round(1 - overlap, 4),
        'maximum_api_overlap': overlap, 'thresholds': {'overlap': policy.overlap, 'duplicate': policy.duplicate},
        'reasons': reasons or ['No configured rejection threshold reached; incremental composition remains possible.'],
        'duplicate_comparisons': duplicates, 'nearest_upstream_tests': tests[:5],
        'contract_api_evidence': topical[:5], 'contract_documentation_evidence': docs[:5],
        'scope': 'Preimplementation checks use behavioral contracts; AST ranking becomes available after implementation.'}
    return report


def rank(reports):
    return sorted(reports, key=lambda r: (not r['selection']['accepted'], -r['selection']['novelty_rank'], r['symbol']))
