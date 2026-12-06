"""Read-only inspection and archive of the pinned upstream Git tree."""
from __future__ import annotations
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

BASE = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
REPOSITORY = "https://github.com/pallets/click"
RELEASE = "8.5.1"


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def verify(repo: Path) -> None:
    if git(repo, "rev-parse", "HEAD") != BASE:
        raise ValueError(f"Starter repository is not at the required commit {BASE}")
    if git(repo, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Tracked starter files are modified. Use a clean baseline clone.")
    remote = git(repo, "remote", "get-url", "origin").removesuffix(".git")
    if remote not in (REPOSITORY, "git@github.com:pallets/click", "ssh://git@github.com/pallets/click"):
        raise ValueError("Unexpected starter repository remote")


def archive(repo: Path, path: Path) -> str:
    verify(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as out:
        subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", "--prefix=click/", BASE], stdout=out, check=True)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze(repo: Path) -> dict:
    modules = []
    for path in sorted((repo / "src/click").glob("*.py")):
        tree = ast.parse(path.read_text())
        symbols = []
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                symbol = {"name": node.name, "kind": type(node).__name__, "line": node.lineno,
                          "doc": (ast.get_docstring(node) or "")[:350]}
                if isinstance(node, ast.ClassDef):
                    symbol["bases"] = [ast.unparse(b) for b in node.bases]
                    symbol["methods"] = [f"{n.name}({ast.unparse(n.args)})" for n in node.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
                else:
                    symbol["signature"] = ast.unparse(node.args)
                symbols.append(symbol)
        modules.append({"path": path.relative_to(repo).as_posix(), "symbols": symbols})
    types_tree = ast.parse((repo / "src/click/types.py").read_text())
    constants = [n.target.id for n in types_tree.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)]
    return {"repository": REPOSITORY, "base_commit": BASE, "release": RELEASE, "modules": modules,
            "type_converters": [x for x in ("STRING", "INT", "FLOAT", "BOOL", "UUID") if x in constants],
            "test_files": [p.relative_to(repo).as_posix() for p in sorted((repo / "tests").rglob("test_*.py"))]}


def novelty(repo: Path, names: list[str]) -> dict:
    """Check the pinned tree and locally available upstream main. Semantic novelty is not proved."""
    refs = [BASE]
    try:
        git(repo, "rev-parse", "--verify", "origin/main")
        refs.append("origin/main")
    except subprocess.CalledProcessError:
        pass
    hits = {}
    for name in names:
        if not re.fullmatch(r"[A-Za-z_]\w*", name):
            raise ValueError(f"Invalid public symbol {name!r}")
        for ref in refs:
            p = subprocess.run(["git", "-C", str(repo), "grep", "-n", "-w", "-e", name, ref, "--", "src/click", "docs"], capture_output=True, text=True)
            if p.returncode == 0:
                hits[f"{ref}:{name}"] = p.stdout.splitlines()[:4]
            elif p.returncode != 1:
                raise RuntimeError("git grep novelty check failed")
    return {"checked_refs": refs, "symbols": names, "matches": hits,
            "limitation": "Exact-symbol search, not a proof of semantic novelty or a live upstream fetch."}
