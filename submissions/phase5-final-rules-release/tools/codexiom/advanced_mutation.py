"""Deterministic single-site AST mutations of newly introduced public APIs.

This module never imports or executes generated code. Source outside the new
symbol is retained byte-for-byte. Equivalence hints are conservative review
annotations, never evidence of detection or reasons to inflate a score.
"""
from __future__ import annotations
import ast
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
import hashlib
from pathlib import Path

OPERATORS = ('boundary', 'comparison', 'boolean', 'return-value', 'validation-bypass',
             'exception', 'default-value', 'output-order', 'state-omission', 'negate-condition')


@dataclass
class Mutant:
    name: str
    operator: str
    path: str
    symbol: str
    line: int
    description: str
    changes: dict[str, str]
    equivalence_hint: str | None = None


class Replace(ast.NodeTransformer):
    def __init__(self, target, replacement):
        self.target, self.replacement = target, replacement

    def generic_visit(self, node):
        if node is self.target:
            return ast.copy_location(self.replacement, node)
        return super().generic_visit(node)


def sites(root: ast.AST):
    nodes = list(ast.walk(root))
    def emit(operator, node, replacement, description, hint=None):
        return (operator, nodes.index(node), replacement, description, hint)
    for node in nodes:
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            boundary = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt}
            comparison = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.Gt,
                          ast.LtE: ast.GtE, ast.Gt: ast.Lt, ast.GtE: ast.LtE,
                          ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
            for operator, mapping in [('boundary', boundary), ('comparison', comparison)]:
                if type(node.ops[0]) in mapping:
                    new = deepcopy(node)
                    new.ops = [mapping[type(node.ops[0])]()]
                    yield emit(operator, node, new, f'{type(node.ops[0]).__name__} -> {type(new.ops[0]).__name__}')
        if isinstance(node, ast.BoolOp):
            new = deepcopy(node)
            new.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
            yield emit('boolean', node, new, f'{type(node.op).__name__} -> {type(new.op).__name__}')
        if isinstance(node, ast.Return):
            value = node.value
            replacement = (not value.value) if isinstance(value, ast.Constant) and isinstance(value.value, bool) else False if value is None or isinstance(value, ast.Constant) and value.value is None else None
            yield emit('return-value', node, ast.Return(value=ast.Constant(replacement)), 'replace returned value')
        if isinstance(node, ast.If):
            new = deepcopy(node)
            new.test = ast.UnaryOp(op=ast.Not(), operand=new.test)
            yield emit('negate-condition', node, new, 'negate condition')
            if not node.orelse and any(isinstance(stmt, ast.Raise) for stmt in node.body):
                new = deepcopy(node)
                new.test = ast.Constant(False)
                yield emit('validation-bypass', node, new, 'disable raising guard')
        if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and isinstance(node.exc.func, ast.Name):
            if node.exc.func.id in {'ValueError', 'TypeError', 'AssertionError', 'UsageError'}:
                new = deepcopy(node)
                new.exc.func = ast.Name(id='RuntimeError', ctx=ast.Load())
                yield emit('exception', node, new, f'{node.exc.func.id} -> RuntimeError')
        if isinstance(node, ast.ExceptHandler) and node.type is not None:
            new = deepcopy(node)
            if ast.unparse(node.type) != 'Exception':
                new.type = ast.Name(id='Exception', ctx=ast.Load())
                yield emit('exception', node, new, 'broaden caught exceptions to Exception')
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults = [*node.args.defaults, *(x for x in node.args.kw_defaults if x is not None)]
            for default in defaults:
                if not isinstance(default, ast.Constant):
                    continue
                value = default.value
                if isinstance(value, bool):
                    changed = not value
                elif isinstance(value, int):
                    changed = value + 1
                elif isinstance(value, str):
                    changed = {'exact': 'subsequence', 'subsequence': 'exact', 'output': 'stderr'}.get(value, value + '!')
                else:
                    continue
                yield emit('default-value', default, ast.Constant(changed), 'change declared default')
        if isinstance(node, ast.For):
            new = deepcopy(node)
            new.iter = ast.Call(func=ast.Name(id='reversed', ctx=ast.Load()), args=[ast.Call(
                func=ast.Name(id='list', ctx=ast.Load()), args=[new.iter], keywords=[])], keywords=[])
            hint = None
            if (isinstance(node.target, ast.Name) and isinstance(node.iter, ast.Call)
                    and isinstance(node.iter.func, ast.Name) and node.iter.func.id == 'range'
                    and not any(isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id == node.target.id
                                for stmt in [*node.body, *node.orelse] for n in ast.walk(stmt))):
                hint = 'Reverses a range whose iteration value is unused; same body repetition count. Potential equivalence, not proved.'
            yield emit('output-order', node, new, 'reverse iteration order', hint)
        if isinstance(node, ast.AugAssign):
            yield emit('state-omission', node, ast.Pass(), 'omit augmented state update')


def alternatives(repo: Path, changes: dict[str, str], symbols: list[str], limit: int):
    if limit <= 0:
        return
    pools = defaultdict(list)
    seen = set()
    for path, source in sorted(changes.items()):
        old = ast.parse((repo / path).read_text())
        existing = {n.name for n in old.body if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))}
        for definition in ast.parse(source).body:
            if not isinstance(definition, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) or definition.name not in symbols or definition.name in existing:
                continue
            lines = source.splitlines(keepends=True)
            start_line = min([definition.lineno, *(d.lineno for d in definition.decorator_list)])
            for operator, index, replacement, description, hint in sites(definition):
                new = deepcopy(definition)
                target = list(ast.walk(new))[index]
                new = Replace(target, deepcopy(replacement)).visit(new)
                new = ast.fix_missing_locations(new)
                normalized = ast.dump(new, include_attributes=False)
                key = (path, normalized)
                if key in seen:
                    continue
                seen.add(key)
                code = ast.unparse(new) + '\n'
                mutated = ''.join(lines[:start_line-1]) + code + ''.join(lines[definition.end_lineno:])
                ast.parse(mutated)
                digest = hashlib.sha256(normalized.encode()).hexdigest()[:10]
                line = getattr(list(ast.walk(definition))[index], 'lineno', definition.lineno)
                pools[operator].append(Mutant(f'{operator}-{definition.name}-L{line}-{digest}', operator,
                    path, definition.name, line, description, {**changes, path: mutated}, hint))
    # Cover operator classes before taking a second site of any class.
    count = 0
    while any(pools.values()):
        for operator in OPERATORS:
            if pools[operator]:
                yield pools[operator].pop(0)
                count += 1
                if count >= limit:
                    return
