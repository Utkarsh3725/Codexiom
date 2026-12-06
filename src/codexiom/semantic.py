"""Auditable, offline similarity evidence against the pinned repository.

Scores rank review targets, not semantic novelty probabilities. No generated
code is executed. Public APIs, documented recipes and prose are inspected.
"""
from __future__ import annotations
import ast
from collections import Counter
import hashlib
from pathlib import Path
import re
import textwrap
from .repository import BASE

STOP = {'the', 'and', 'for', 'with', 'this', 'that', 'from', 'are', 'when', 'not', 'none', 'true', 'false', 'self', 'return', 'str', 'click', 'def', 'class'}
REVIEWS = {
    'records': ('moderate', 'Convenience composition of echo and iterable processing; numbering/filtering/count are additional built-in policies.', ['utils.echo', 'termui.echo_via_pager'], ['docs/utils.md']),
    'list-format': ('moderate', 'Existing HelpFormatter and wrap_text already provide indentation and ANSI-aware wrapping. Enumeration and list-specific layout are the added contract.', ['formatting.HelpFormatter', 'formatting.HelpFormatter.write_dl', 'formatting.wrap_text'], ['docs/api.md']),
    'prefix-command': ('high', 'The AliasedGroup recipe already implements unique-prefix resolution and ambiguity errors. Added policies are minimum prefix length, hidden-command exclusion and resilient parsing. Do not market the central behavior as novel.', ['core.Group.get_command', 'core.Group.resolve_command'], ['docs/extending-click.md']),
    'token-confirm': ('moderate', 'prompt and confirm already cover input and confirmation. Predetermined-token matching with a finite attempt budget is an incremental opt-in contract, not authentication.', ['termui.prompt', 'termui.confirm'], ['docs/prompts.md']),
    'output-assertion': ('moderate', 'Result already decodes and normalizes captured streams; documentation demonstrates output assertions. Normalization plus ordered-subsequence assertion is a reusable convenience.', ['testing.Result', 'testing.CliRunner.invoke'], ['docs/testing.md']),
}


def tokens(text):
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text).lower().replace('_', ' ')
    return {s for s in re.findall(r'[a-z]{3,}', text) if s not in STOP}


def similarity(a, b):
    return round(len(a & b) / len(a | b), 4) if a or b else 0.0


def shape(node):
    return Counter(type(n).__name__ for n in ast.walk(node)
                   if not isinstance(n, (ast.Load, ast.Store, ast.Constant, ast.Name, ast.arg)))


def shape_similarity(a, b):
    keys = a.keys() | b.keys()
    return round(sum(min(a[k], b[k]) for k in keys) / max(1, sum(max(a[k], b[k]) for k in keys)), 4)


def parameters(node):
    if isinstance(node, ast.ClassDef):
        node = next((n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == '__init__'), None)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return set(), ''
    args = node.args
    names = {a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs] if a.arg not in {'self', 'cls'}}
    return names, ast.unparse(args)


def definitions(tree, prefix=''):
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and (not n.name.startswith('_') or n.name == '__init__'):
            yield prefix + n.name, n
            if isinstance(n, ast.ClassDef):
                yield from definitions(n, prefix + n.name + '.')


def fenced_blocks(source):
    start, lines = None, []
    for line_number, line in enumerate(source.splitlines(), 1):
        if line.startswith('```'):
            if start is None:
                start, lines = line_number, []
            elif line.strip() == '```':
                yield start, '\n'.join(lines)
                start, lines = None, []
        elif start is not None:
            lines.append(line)


def corpus(repo: Path):
    apis, documents = [], []
    for path in sorted((repo / 'src/click').glob('*.py')):
        source = path.read_text()
        for name, node in definitions(ast.parse(source)):
            names, signature = parameters(node)
            apis.append({'id': path.stem + '.' + name, 'path': path.relative_to(repo).as_posix(),
                         'line': node.lineno, 'signature': signature, 'docstring': ast.get_docstring(node) or '',
                         'sha256': hashlib.sha256(source.encode()).hexdigest(),
                         '_node': node, '_parameters': names, '_shape': shape(node)})
    for path in sorted((repo / 'docs').rglob('*.md')):
        source = path.read_text()
        # Section-level comparisons retain an inspectable reference and excerpt.
        matches = list(re.finditer(r'^#{1,6} .+$', source, re.M))
        bounds = [0] + [m.start() for m in matches if m.start()] + [len(source)]
        for a, b in zip(bounds, bounds[1:]):
            content = source[a:b]
            documents.append({'path': path.relative_to(repo).as_posix(), 'line': source[:a].count('\n') + 1,
                              'heading': content.splitlines()[0] if content else '', 'text': content,
                              'sha256': hashlib.sha256(source.encode()).hexdigest()})
        for block_line, code in fenced_blocks(source):
            start = re.search(r'^(\s*)(?:class |def )', code, re.M)
            if not start:
                continue
            try:
                tree = ast.parse(textwrap.dedent(code[start.start():]))
            except (SyntaxError, IndentationError):
                continue
            for name, node in definitions(tree):
                names, signature = parameters(node)
                apis.append({'id': 'recipe:' + path.name + ':' + name, 'path': path.relative_to(repo).as_posix(),
                             'line': block_line, 'signature': signature,
                             'docstring': ast.get_docstring(node) or '', 'sha256': hashlib.sha256(source.encode()).hexdigest(),
                             '_node': node, '_parameters': names, '_shape': shape(node)})
    return apis, documents


def assess(repo: Path, candidate: dict, inventory=None):
    apis, documents = inventory or corpus(repo)
    introduced = []
    requirements = '\n'.join(candidate['specification'].get('requirements', []))
    for path, source in sorted(candidate['changes'].items()):
        for name, node in definitions(ast.parse(source)):
            if name.split('.')[0] in candidate['symbols']:
                introduced.append((path, name, node))
    reports = []
    for path, name, node in introduced:
        params, signature = parameters(node)
        contract = tokens(requirements + ' ' + (ast.get_docstring(node) or ''))
        calls = {ast.unparse(n.func) for n in ast.walk(node) if isinstance(n, ast.Call)}
        ranked = []
        for api in apis:
            api_calls = {ast.unparse(n.func) for n in ast.walk(api['_node']) if isinstance(n, ast.Call)}
            scores = {'ast_shape': shape_similarity(shape(node), api['_shape']),
                      'parameter_names': similarity(params, api['_parameters']),
                      'docstring_contract': similarity(contract, tokens(api['docstring'] + ' ' + api['id'])),
                      'calls': similarity(calls, api_calls)}
            weighted = round(.25*scores['ast_shape'] + .25*scores['parameter_names'] + .3*scores['docstring_contract'] + .2*scores['calls'], 4)
            ranked.append({**{k:v for k,v in api.items() if not k.startswith('_')},
                           'scores': scores, 'review_rank_score': weighted})
        ranked.sort(key=lambda r: (-r['review_rank_score'], r['path'], r['line'], r['id']))
        docs = [{**{k:v for k,v in d.items() if k != 'text'}, 'lexical_contract_similarity': similarity(contract, tokens(d['text'])),
                 'excerpt': d['text'][:1600]} for d in documents]
        docs.sort(key=lambda d: (-d['lexical_contract_similarity'], d['path'], d['line']))
        reports.append({'symbol': name, 'path': path, 'signature': signature,
                        'ast_sha256': hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest(),
                        'public_dependencies': sorted(calls), 'nearest_apis': ranked[:5], 'nearest_documentation': docs[:3]})
    family = candidate['families'][0]
    level, finding, related, doc_paths = REVIEWS.get(family, ('unassessed', 'No curated behavioral review for this family; inspect ranked evidence.', [], []))
    anchors = [{k:v for k,v in api.items() if not k.startswith('_')} for api in apis if api['id'] in related or family == 'prefix-command' and api['id'].startswith('recipe:extending-click.md:AliasedGroup')]
    return {'schema': 1, 'baseline': BASE, 'symbol': candidate['symbol'], 'family': family,
            'review': {'overlap_level': level, 'finding': finding, 'related_api_evidence': anchors,
                       'documentation_paths': doc_paths, 'contract': candidate['specification'].get('requirements', [])},
            'comparisons': reports, 'corpus': {'definitions': len(apis), 'documentation_sections': len(documents)},
            'method': 'Weighted review ranking: 25% AST node-kind multiset, 25% parameter-name Jaccard, 30% contract/docstring token Jaccard, 20% call-name Jaccard. Documentation uses token Jaccard. Curated behavioral findings are separate from numeric rankings.',
            'limitations': ['Heuristics do not prove semantic novelty or equivalence.', 'AST shape ignores data flow; lexical scores can miss synonyms and rank unrelated APIs.',
                           'Documentation recipes are parsed best-effort without execution.', 'Pinned repository only; third-party extensions and live upstream are outside this assessment.']}
