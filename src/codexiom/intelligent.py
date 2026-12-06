"""Open-ended, additive feature generation with independently authored tests.

No family registry constrains proposals. The implementation grammar is bounded
to new definitions in existing modules; arbitrary generated patch execution is
never performed on the host. Existing upstream definitions cannot be edited.
"""
from __future__ import annotations
import ast
import json
from pathlib import Path
import re
from .builder import write_json
from .llm import GenerationError
from . import repository, selection

MODULES = {'core', 'types', 'utils', 'formatting', 'termui', 'testing', 'shell_completion', 'decorators'}
SAFE_IMPORTS = {'click', 'pytest', 'typing', 'collections', 're', 'math', 'io', 'dataclasses', 'enum',
                'functools', 'itertools', 'contextlib', 'textwrap', 'unicodedata', 'decimal', 'uuid', 'datetime', 'difflib', 'string'}
SPEC_FIELDS = ('title', 'category', 'problem_statement', 'existing_functionality_analysis', 'public_api',
               'expected_behavior', 'compatibility_considerations', 'novelty_justification', 'difficulty')
SPEC_LISTS = ('symbols', 'modules', 'requirements', 'boundary_conditions', 'error_behavior', 'examples')
SPEC_SCHEMA = {'type': 'object', 'properties': {**{k: {'type': 'string'} for k in SPEC_FIELDS},
               **{k: {'type': 'array', 'items': {'type': 'string'}} for k in SPEC_LISTS}},
               'required': [*SPEC_FIELDS, *SPEC_LISTS], 'additionalProperties': False}
SPEC_SCHEMA['properties']['requirements'].update(minItems=6, maxItems=12)
SPEC_SCHEMA['properties']['modules'].update(minItems=1, maxItems=2)
SPEC_SCHEMA['properties']['difficulty']['enum'] = ['easy', 'medium', 'hard']
SPEC_SCHEMA['properties']['public_api']['pattern'] = '^[^\\n\\r]+$'
for _field in SPEC_LISTS:
    SPEC_SCHEMA['properties'][_field].setdefault('minItems', 1)
TEST_SCHEMA = {'type': 'object', 'properties': {'tests': {'type': 'string'}}, 'required': ['tests'], 'additionalProperties': False}
CODE_SCHEMA = {'type': 'object', 'properties': {'definitions': {'type': 'array', 'items': {
    'type': 'object', 'properties': {'path': {'type': 'string'}, 'source': {'type': 'string'}},
    'required': ['path', 'source'], 'additionalProperties': False}}}, 'required': ['definitions'], 'additionalProperties': False}
SPEC_ROLE = '''Propose ONE small but meaningful opt-in new Click feature, not a bug fix.
Do not propose command abbreviation, aliases, record echo, list formatting, token
confirmation, line assertions, simple parameter type wrappers, or features already
implemented/documented in the inventory. Prefer a new policy with real command
integration, such as relationships between parameter sources or command execution.
You may propose any new public function or subclass, in one or two existing modules.
Do not add dependencies. All new behavior must be opt-in and feasible in <100 lines.
Do not propose logging, file paths, file I/O, timing, environment access or external
side effects. Prefer pure validation of the existing parsed Context parameters.
Return exactly a JSON object with: title, category, problem_statement,
existing_functionality_analysis, public_api (exact Python signatures and exports),
symbols (list of new public names), modules (list of src/click/...py paths excluding
__init__.py), requirements (6-10 precise observable statements), expected_behavior,
boundary_conditions (list), error_behavior (list), compatibility_considerations,
difficulty (easy|medium|hard), novelty_justification, examples (list).
Define all defaults, validation types, ordering, return values and error behavior
unambiguously. Specify whether CLI help bypasses validation and what ordinary
Click behavior remains. public_api must be ONE LINE containing ONLY signatures
and argument shape descriptions, for example: "NewPolicyCommand(*args, rules=(),
**kwargs), exported from click and click.core; rules is a sequence of ...".
Never include a class body, method body, loops or calls to super(). Do not write
reference code or tests.'''
TEST_ROLE = '''Independently author black-box pytest tests from this frozen public
contract. You never see the reference implementation. Return {"tests": "Python source"}.
Use 10-18 tests covering positive, negative, boundary, invalid input, defaults,
compatibility and real CliRunner integration. Every test must fail on the original
Click baseline for the missing API: resolve NEW names lazily inside each test,
never import new names at module level or in parametrization arguments. Use public
behavior, not implementation details. Tests may import click, pytest and safe
stdlib. No mocks of the new feature, no subprocess/network/host environment/file
access. Do not alter upstream tests. Assert only what the frozen contract says.
Do not use test return values or conditional skips to hide failures.
The tests string MUST contain raw Python, never Markdown fences. For Click CLI
fixtures, every callback parameter needs a matching @click.option or
@click.argument declaration. Every CLI token must match a declared parameter.
For optional values use options with explicit defaults. Defaults are not
explicit command-line input. Do not invent exact diagnostic strings unless the
contract mandates them. Ensure error tests cannot pass merely because ordinary
Click rejects an invalid fixture. Keep the suite compact and runnable.'''
REVIEW_ROLE = '''You are reviewing an initial proposal BEFORE its public contract
is frozen. Return a complete corrected specification in the same JSON schema.
Resolve every ambiguity: exact argument shapes and defaults; numeric bounds;
which values count; validation timing and exception classes; callback timing;
return values and help behavior. Requirements must describe observable behavior,
not require an internal implementation strategy. If a mapping or tuple is used,
define what EVERY key and element means and give concrete examples with outcomes.
Unknown parameter names, empty collections and invalid types need exact rules.
Keep the API small and feasible in <100 lines. Ordinary Click --help must exit
successfully before command execution policies run. A new policy is not inherently
impossible with existing callbacks: acknowledge composition and avoid novelty hype.
Do not include reference code or tests. The public_api field is a SINGLE-LINE
STRING containing only signatures/export locations and prose argument shapes.
Do not include class definitions or method implementations. Explicitly check
that every collection's elements have a defined meaning and count semantics.
For any parameter-source policy, specify exactly which ParameterSource values
count, whether a repeated option counts once, the rule for missing/unknown
names, the allowed integer bounds, and when validation occurs. Examples using
Click commands must declare every callback parameter with option or argument
decorators. Avoid ambiguous phrases such as "provided by the user" without an
explicit source definition. Prefer a small pure helper over an elaborate command
subclass when both meet the opportunity brief.'''
IMPLEMENT_ROLE = '''Implement the frozen Click feature contract without seeing
the independent tests. Return {"definitions": [{"path": "src/click/core.py",
"source": "complete new Python definitions"}]} for one or two allowed modules.
These sources are appended to their existing modules; NEVER repeat or replace an
existing definition. New public exports to click are added automatically (except
click.testing APIs). Include necessary safe imports in source. You may use module
globals shown in context. New methods may override inherited methods in an opt-in
subclass. Do not change ordinary Click classes or monkeypatch anything. No file,
network, environment, process, dynamic-code or grading operations. Implement all
validation and default behavior exactly as specified. Keep existing semantics.
Source fields must contain raw Python, never Markdown fences.
Define every proposed public symbol, and no unrelated public symbols. In core.py
use the existing Command, Context, ParameterSource and UsageError globals rather
than importing them from click (which creates import cycles). Do not shadow
existing module globals with imports. Do not include future imports.'''


def validate_spec(spec):
    strings = ('title', 'category', 'problem_statement', 'existing_functionality_analysis', 'public_api',
               'expected_behavior', 'compatibility_considerations', 'novelty_justification', 'difficulty')
    lists = ('symbols', 'modules', 'requirements', 'boundary_conditions', 'error_behavior', 'examples')
    for field in strings:
        if not isinstance(spec.get(field), str) or not spec[field].strip():
            raise GenerationError('invalid-output', 'Missing string field ' + field)
    for field in lists:
        if not isinstance(spec.get(field), list) or not spec[field] or any(not isinstance(x, str) or not x.strip() for x in spec[field]):
            raise GenerationError('invalid-output', 'Missing list field ' + field)
    if spec['difficulty'] not in {'easy', 'medium', 'hard'}:
        raise GenerationError('invalid-output', 'difficulty must be easy, medium or hard')
    if not 6 <= len(spec['requirements']) <= 12:
        raise GenerationError('invalid-output', f"requirements must contain 6-12 statements, got {len(spec['requirements'])}")
    if 'super(' in spec['public_api'] or re.search(r'\n\s+(?:for |if |return |self\.)', spec['public_api']):
        raise GenerationError('invalid-output', 'public_api must contain signatures and argument descriptions only, no executable implementation bodies')
    if not 1 <= len(spec['modules']) <= 2 or len(set(spec['modules'])) != len(spec['modules']):
        raise GenerationError('invalid-output', 'Require one or two distinct implementation modules')
    if any(p not in {f'src/click/{m}.py' for m in MODULES} for p in spec['modules']):
        raise GenerationError('invalid-output', 'Unapproved source path')
    if len(set(spec['symbols'])) != len(spec['symbols']) or any(not re.fullmatch('[A-Za-z][A-Za-z0-9_]*', s) for s in spec['symbols']):
        raise GenerationError('invalid-output', 'Invalid public symbol')


def safe_source(source, *, tests=False):
    if not isinstance(source, str) or not source.strip() or len(source) > 30000:
        raise GenerationError('invalid-output', 'Missing or excessive Python source')
    try:
        tree = ast.parse(source)
    except SyntaxError:
        raise GenerationError('invalid-output', 'Generated Python has a syntax error') from None
    lazy_public_lookups = {id(n.func) for n in ast.walk(tree) if tests and isinstance(n, ast.Call)
                          and isinstance(n.func, ast.Name) and n.func.id == 'getattr' and len(n.args) == 2
                          and isinstance(n.args[0], ast.Name) and n.args[0].id == 'click'
                          and isinstance(n.args[1], ast.Constant) and isinstance(n.args[1].value, str)
                          and re.fullmatch('[A-Za-z][A-Za-z0-9_]*', n.args[1].value)}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or '']
            if isinstance(node, ast.ImportFrom) and node.level:
                if tests or node.level != 1 or node.module not in MODULES | {'exceptions', '_utils'}:
                    raise GenerationError('security', 'Unapproved relative import')
            elif any(n.split('.')[0] not in SAFE_IMPORTS for n in names):
                raise GenerationError('security', 'Unapproved import')
            if any(a.name == '*' for a in node.names):
                raise GenerationError('security', 'Wildcard imports are prohibited')
            if any(a.name in {'os', 'sys', 'subprocess', 'open', 'skip', 'xfail', 'exit', 'import_module'} or a.name.startswith('_') for a in node.names):
                raise GenerationError('security', 'Unapproved imported name')
        if isinstance(node, ast.Name) and node.id in {'eval', 'exec', 'compile', 'open', '__import__', 'globals', 'locals', 'vars', 'breakpoint', 'input', 'getattr', 'setattr', 'delattr'}:
            if id(node) not in lazy_public_lookups:
                raise GenerationError('security', 'Dynamic execution or host access is prohibited')
        if isinstance(node, ast.Attribute) and (node.attr in {'os', 'sys', 'system', 'popen', 'environ', 'getenv', 'read_text', 'write_text', 'read_bytes', 'write_bytes', 'open', 'open_file', 'launch', 'edit', 'eval', 'exec', 'skip', 'xfail'} or node.attr.startswith('__') and node.attr not in {'__init__', '__call__'}):
            raise GenerationError('security', 'Unapproved attribute operation')
    if tests and not any(isinstance(n, ast.FunctionDef) and n.name.startswith('test_') for n in tree.body):
        raise GenerationError('invalid-output', 'No test functions')
    return tree


def bindings(tree):
    result = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            result[node.name] = ('definition',)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                result[alias.asname or alias.name.split('.')[0]] = (type(node).__name__, getattr(node, 'module', ''), getattr(node, 'level', 0), alias.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                for name in ast.walk(target):
                    if isinstance(name, ast.Name):
                        result[name.id] = ('assignment',)
    return result


def context(repo, inventory, modules=None):
    # Compact real source and signatures fit a local 8k context. No secret files.
    selected = modules or [f'src/click/{m}.py' for m in sorted(MODULES)]
    result = {}
    for item in inventory['modules']:
        if item['path'] not in selected:
            continue
        result[item['path']] = [{k: (v[:8] if k == 'methods' else v) for k, v in s.items() if k in {'name', 'signature', 'bases', 'methods'}} for s in item['symbols'][:22]]
    if modules:
        for path in modules:
            source = (repo / path).read_text()
            tree = ast.parse(source)
            snippets = []
            for node in tree.body:
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    snippets.append(ast.get_source_segment(source, node))
                if isinstance(node, ast.ClassDef) and node.name in {'Context', 'Command', 'ParameterSource'}:
                    if node.name == 'ParameterSource':
                        snippets.append(ast.get_source_segment(source, node))
                    else:
                        for method in node.body:
                            if isinstance(method, ast.FunctionDef) and method.name in {'invoke', 'get_parameter_source', 'make_context'} and not (node.name == 'Context' and method.name == 'invoke'):
                                lines = source.splitlines()
                                start = method.body[0]
                                if isinstance(start, ast.Expr) and isinstance(start.value, ast.Constant) and isinstance(start.value.value, str):
                                    snippets.append('\n'.join(lines[method.lineno-1:start.lineno-1] + lines[start.end_lineno:method.end_lineno]))
                                else:
                                    snippets.append(ast.get_source_segment(source, method))
            result[path] = {'api': result.get(path, []), 'source_excerpts': '\n\n'.join(snippets)[:7000]}
    return result


def skeleton(spec, client, seed):
    return {'symbol': spec['symbols'][0], 'symbols': spec['symbols'], 'title': spec['title'],
            'families': [spec['category']], 'specification': spec, 'provider': client.mode,
            'model': client.model, 'seed': seed, 'modules': spec['modules'], 'category': spec['category'],
            'complexity': {'easy': 1, 'medium': 2, 'hard': 3}[spec['difficulty']], 'changes': {}}


def implement(client, repo, spec, snippets, feedback=None):
    def validate(obj):
        definitions = obj.get('definitions')
        if not isinstance(definitions, list) or not 1 <= len(definitions) <= 2:
            raise GenerationError('invalid-output', 'Expected definitions list')
        paths, found = set(), set()
        for row in definitions:
            if not isinstance(row, dict) or row.get('path') not in spec['modules'] or row['path'] in paths:
                raise GenerationError('invalid-output', 'Unapproved or duplicate definition path')
            paths.add(row['path'])
            tree = safe_source(row.get('source'))
            old = ast.parse((repo / row['path']).read_text())
            old_bindings = bindings(old)
            for name, binding in bindings(tree).items():
                if name in old_bindings and old_bindings[name] != binding:
                    raise GenerationError('security', 'Generated code shadows an existing module binding: ' + name)
            occupied = {n.name for n in old.body if isinstance(n, (ast.ClassDef, ast.FunctionDef))}
            for node in tree.body:
                if not isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.Import, ast.ImportFrom)):
                    raise GenerationError('security', 'Only imports and new definitions may be appended')
                if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                    if node.name in occupied or node.name not in spec['symbols']:
                        raise GenerationError('security', 'Unexpected or existing top-level definition')
                    found.add(node.name)
        if paths != set(spec['modules']) or found != set(spec['symbols']):
            raise GenerationError('invalid-output', 'Definitions do not cover the declared modules and public symbols')
    payload = {'contract': spec, 'baseline': snippets}
    if feedback:
        payload['baseline'] = {p: {'api': value.get('api', [])} for p, value in snippets.items() if isinstance(value, dict)}
        payload['repair_feedback'] = feedback
    obj = client.ask(IMPLEMENT_ROLE, payload, validate=validate, schema=CODE_SCHEMA)
    changes, exports = {}, []
    for row in obj['definitions']:
        path, source = row['path'], row['source']
        changes[path] = (repo / path).read_text().rstrip() + '\n\n\n' + source.rstrip() + '\n'
        if path != 'src/click/testing.py':
            for node in ast.parse(source).body:
                if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                    exports.append(f'from .{Path(path).stem} import {node.name} as {node.name}')
    if exports:
        changes['src/click/__init__.py'] = (repo / 'src/click/__init__.py').read_text().rstrip() + '\n' + '\n'.join(exports) + '\n'
    return changes


def generate(client, repo, inventory, directory, prior, seed, policy, *, opportunity=None, difficulty=None):
    spec = client.ask(SPEC_ROLE, {'baseline': repository.BASE, 'capabilities': context(repo, inventory),
        'documented_overlap': (repo / 'docs/extending-click.md').read_text()[2500:6500],
        'previous_candidates': [{'symbols': p.get('symbols'), 'requirements': p.get('specification', {}).get('requirements'), 'rejection': p.get('rejection')} for p in prior[-8:]], 'opportunity_guidance': opportunity, 'requested_difficulty': difficulty}, validate=validate_spec, schema=SPEC_SCHEMA)
    write_json(directory / 'initial_proposal.json', spec)
    spec = client.ask(REVIEW_ROLE, {'initial_proposal': spec, 'baseline': context(repo, inventory, spec['modules']),
                                  'human_opportunity_guidance': opportunity, 'requested_difficulty': difficulty}, validate=validate_spec, schema=SPEC_SCHEMA)
    write_json(directory / 'contract.json', spec)
    if difficulty is not None and spec['difficulty'] != difficulty:
        raise GenerationError('invalid-output', 'Reviewed proposal does not match requested difficulty')
    candidate = skeleton(spec, client, seed)
    report = selection.assess(repo, candidate, prior, policy)
    write_json(directory / 'proposal_selection.json', report)
    if not report['selection']['accepted']:
        raise GenerationError('novelty', '; '.join(report['selection']['reasons']))
    if repository.novelty(repo, spec['symbols'])['matches']:
        raise GenerationError('novelty', 'Proposed public symbol already exists')
    snippets = context(repo, inventory, spec['modules'])
    test_obj = client.ask(TEST_ROLE, {'frozen_contract': spec, 'baseline': snippets},
                          validate=lambda obj: safe_source(obj.get('tests'), tests=True), schema=TEST_SCHEMA)
    candidate['tests'] = test_obj['tests']
    (directory / 'independent_tests.py').write_text(candidate['tests'])
    candidate['changes'] = implement(client, repo, spec, snippets)
    candidate['instruction'] = '# ' + spec['title'] + '\n\n' + spec['problem_statement'] + '\n\nPublic API: ' + spec['public_api'] + '\n\n' + '\n'.join('- ' + r for r in spec['requirements']) + '\n\nBoundary conditions:\n' + '\n'.join('- ' + r for r in spec['boundary_conditions']) + '\n\nErrors:\n' + '\n'.join('- ' + r for r in spec['error_behavior']) + '\n\n' + spec['compatibility_considerations'] + '\n\nModify Click source only. Do not modify tests or grading. No new dependencies, network or credentials.\n'
    candidate['generation'] = {'kind': 'llm-generated', 'identity': client.identity,
                               'contract_frozen': True, 'tests_independent_of_reference': True,
                               'human_opportunity_guidance': opportunity,
                               'provider_requests_at_generation': client.calls}
    return candidate
