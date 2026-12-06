"""Bounded semantic mutation of newly introduced functions/classes.

This optional gate measures feature-test sensitivity. No syntax/collection
failure is counted as a killed mutant. Mutations run in the same isolated
Docker image and never modify the accepted solution.
"""
from __future__ import annotations
import ast
import json
from pathlib import Path
import shutil
from .builder import patch_text, write_json
from .validator import docker_suite


class NegateIf(ast.NodeTransformer):
    def __init__(self, target_line: int):
        self.target_line = target_line
        self.changed = False

    def visit_If(self, node):
        self.generic_visit(node)
        if not self.changed and node.lineno == self.target_line:
            node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
            self.changed = True
        return node


def alternatives(repo: Path, changes: dict[str, str], symbols: list[str], limit: int):
    if limit <= 0:
        return
    count = 0
    for path, source in sorted(changes.items()):
        tree = ast.parse(source)
        for node in tree.body:
            if not isinstance(node, (ast.ClassDef, ast.FunctionDef)) or node.name not in symbols:
                continue
            # Only mutate the newly introduced API, not existing baseline code.
            old = ast.parse((repo / path).read_text())
            if any(isinstance(x, (ast.ClassDef, ast.FunctionDef)) and x.name == node.name for x in old.body):
                continue
            targets = [x for x in ast.walk(node) if isinstance(x, ast.If)]
            # Prefer behavior guards over constructor validation where possible.
            targets.sort(key=lambda x: x.lineno, reverse=True)
            for target in targets:
                lines = source.splitlines(keepends=True)
                module = ast.parse("".join(lines[node.lineno-1:node.end_lineno]))
                transform = NegateIf(target.lineno - node.lineno + 1)
                module = transform.visit(module)
                if not transform.changed:
                    continue
                replacement = ast.unparse(ast.fix_missing_locations(module)) + "\n"
                mutated = "".join(lines[:node.lineno-1]) + replacement + "".join(lines[node.end_lineno:])
                ast.parse(mutated)
                yield f"negate-if-{node.name}-L{target.lineno}", {**changes, path: mutated}
                count += 1
                if count >= limit:
                    return


def classify(feature: dict, regression: dict, feature_ids: set[str], regression_ids: set[str]) -> str:
    """Only count executable mutations against the complete calibrated suites."""
    f, r = feature.get("outcomes", {}), regression.get("outcomes", {})
    if (not feature_ids or set(f) != feature_ids or not regression_ids
            or not regression_ids <= {key for key, value in r.items() if value == "pass"}
            or feature.get("collection_errors") != [] or regression.get("collection_errors") != []
            or type(feature.get("exit_code")) is not int or type(regression.get("exit_code")) is not int
            or not set(f.values()) <= {"pass", "fail"}
            or feature.get("exit_code") != (1 if "fail" in f.values() else 0)
            or regression.get("exit_code") != 0
            or not set(r.values()) <= {"pass", "skip", "xfail"}):
        return "invalid"
    return "killed" if "fail" in f.values() else "survived"


def evaluate(repo: Path, task: Path, image: str, changes: dict, symbols: list[str], out: Path, limit: int, mode: str = "legacy") -> dict:
    if mode not in {"legacy", "advanced"}:
        raise ValueError("Unknown mutation mode")
    out.mkdir(parents=True, exist_ok=False)
    feature_ids = set(json.loads((task / "tests/fail_to_pass.json").read_text()))
    regression_ids = set(json.loads((task / "tests/pass_to_pass.json").read_text()))
    records = []
    if mode == "advanced":
        from .advanced_mutation import alternatives as advanced
        probes = [(m.name, m.changes, {"operator": m.operator, "path": m.path, "symbol": m.symbol,
                   "line": m.line, "description": m.description, "equivalence_hint": m.equivalence_hint})
                  for m in advanced(repo, changes, symbols, limit)]
    else:
        probes = [(name, mutant, {}) for name, mutant in alternatives(repo, changes, symbols, limit)]
    for index, (name, mutant, metadata) in enumerate(probes, 1):
        folder = out / f"mutant-{index:02d}"
        solution = folder / "solution"
        solution.mkdir(parents=True)
        shutil.copy2(task / "solution/solve.sh", solution / "solve.sh")
        (solution / "reference.patch").write_text(patch_text(repo, mutant))
        try:
            feature, regression = docker_suite(task, image, folder / "run", solution)
            f = feature.get("outcomes", {})
            status = classify(feature, regression, feature_ids, regression_ids)
            assessment = "potentially_equivalent" if status == "survived" and metadata.get("equivalence_hint") else status
            records.append({"name": name, "status": status, "assessment": assessment, **metadata,
                            "feature_failed": sum(v == "fail" for v in f.values()),
                            "failed_nodeids": sorted(k for k, v in f.items() if v == "fail")})
        except Exception as exc:
            records.append({"name": name, "status": "invalid", "assessment": "invalid", **metadata, "reason": str(exc)})
    killed = sum(r["status"] == "killed" for r in records)
    survived = sum(r["status"] == "survived" for r in records)
    result = {"mode": mode, "attempted": len(records), "killed": killed, "survived": survived, "invalid": len(records)-killed-survived,
              "potentially_equivalent": sum(r.get("assessment") == "potentially_equivalent" for r in records),
              "score": killed/(killed+survived) if killed+survived else None, "records": records,
              "limitation": "Bounded single-site mutations. Potential equivalence is a review hint within survivors, not proof; all survivors remain in the score denominator. No invalid mutants count as kills."}
    write_json(out / "mutation_summary.json", result)
    return result
