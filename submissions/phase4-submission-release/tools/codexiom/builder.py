"""Build self-contained Harbor 0.25.x task packages from generated artifacts."""
from __future__ import annotations
import ast
import difflib
import hashlib
import json
import re
import shutil
from pathlib import Path
from .repository import BASE

FIXTURE = Path("fixtures/integration-truncate-middle")


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def slug(text: str) -> str:
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", text)
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:80] or "task"


def patch_text(repo: Path, changes: dict[str, str]) -> str:
    chunks = []
    for name, modified in sorted(changes.items()):
        if not re.fullmatch(r"src/click/[A-Za-z_][A-Za-z_0-9]*\.py", name):
            raise ValueError(f"Unapproved source path: {name}")
        path = repo / name
        if not path.is_file() or path.is_symlink():
            raise ValueError("Only existing Click source files are permitted")
        if not isinstance(modified, str) or not modified.endswith("\n"):
            raise ValueError("Generated source must be text ending with a newline")
        original = path.read_text()
        ast.parse(modified)
        if original == modified:
            continue
        diff = "".join(difflib.unified_diff(original.splitlines(keepends=True), modified.splitlines(keepends=True), fromfile=f"a/{name}", tofile=f"b/{name}"))
        chunks.append(f"diff --git a/{name} b/{name}\n" + diff)
    if not chunks:
        raise ValueError("Reference patch is empty")
    patch = "".join(chunks)
    if len(patch) > 120000:
        raise ValueError("Reference patch exceeds scoped feature budget")
    return patch


def package(root: Path, repo: Path, candidate: dict, directory: Path, archive_file: Path) -> Path:
    fixture = root / FIXTURE
    directory.mkdir(parents=True, exist_ok=False)
    for name in ("tests", "solution", "environment"):
        (directory / name).mkdir()
    for name in ("Dockerfile", "docker-compose.yaml"):
        shutil.copy2(fixture / "environment" / name, directory / "environment" / name)
    # Harden only newly generated packages; preserve historical fixture/evidence.
    (directory / "environment/docker-compose.yaml").write_text(
        "services:\n  main:\n    network_mode: none\n    cap_drop: [ALL]\n"
        "    security_opt: [no-new-privileges:true]\n    pids_limit: 256\n")
    shutil.copy2(archive_file, directory / "environment/click-baseline.tar")
    shutil.copy2(fixture / "solution/solve.sh", directory / "solution/solve.sh")
    for name in ("compute_reward.py", "nodeid_report.py", "run_suite.sh"):
        shutil.copy2(fixture / "tests" / name, directory / "tests" / name)
    # Keep the validated Harbor metadata/schema and local Compose compatibility
    # workaround; enforce the actual no-network state inside the verifier.
    toml = (fixture / "task.toml").read_text().replace("fixture = true", "fixture = false")
    toml = toml.replace('fixture = false', 'fixture = false\ngenerator = ' + json.dumps(candidate["provider"]) + '\nfeature = ' + json.dumps(candidate["symbol"]))
    (directory / "task.toml").write_text(toml)
    (directory / "instruction.md").write_text(candidate["instruction"].rstrip() + "\n")
    ast.parse(candidate["tests"])
    (directory / "tests/test_feature.py").write_text(candidate["tests"].rstrip() + "\n")
    (directory / "solution/reference.patch").write_text(patch_text(repo, candidate["changes"]))
    for name in ("fail_to_pass.json", "pass_to_pass.json"):
        write_json(directory / "tests" / name, [])
    shutil.copy2(Path(__file__).with_name("network_guard.py"), directory / "tests/network_guard.py")
    (directory / "tests/test.sh").write_text('''#!/bin/bash\nset -euo pipefail\nmkdir -p /logs/verifier\npython /tests/network_guard.py /logs/verifier/network.json\nbash /tests/run_suite.sh /logs/verifier\npython /tests/compute_reward.py /tests /logs/verifier\n''')
    for path in directory.rglob("*.sh"):
        path.chmod(0o755)
    return directory


def checksum(directory: Path) -> str:
    h = hashlib.sha256()
    for path in sorted(directory.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and not path.name.endswith(".pyc"):
            h.update(path.relative_to(directory).as_posix().encode() + b"\0")
            h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()
