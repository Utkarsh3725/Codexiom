"""Fail-closed local path, manifest and artifact checks (no code execution)."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat


class IntegrityError(ValueError):
    pass


def run_name(value: str) -> str:
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value):
        raise IntegrityError('Invalid run/export name')
    return value


def contained(root: Path, relative: str) -> Path:
    """Reject traversal and every symlink component, including dangling links."""
    if not isinstance(relative, str) or '\\' in relative or '\x00' in relative:
        raise IntegrityError('Invalid relative path')
    parts = relative.split('/')
    if not relative or PurePosixPath(relative).is_absolute() or any(p in {'', '.', '..'} for p in parts):
        raise IntegrityError('Path must be a normalized relative path')
    root = root.resolve()
    target = root
    for part in parts:
        target = target / part
        if target.is_symlink():
            raise IntegrityError('Symlink paths are forbidden')
    if not target.resolve().is_relative_to(root):
        raise IntegrityError('Path escapes its root')
    return target


def files(root: Path):
    if root.is_symlink() or not root.is_dir():
        raise IntegrityError('Artifact root must be a real directory')
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise IntegrityError('Artifact contains a symlink')
        mode = path.stat().st_mode
        if stat.S_ISREG(mode):
            yield path
        elif not stat.S_ISDIR(mode):
            raise IntegrityError('Artifact contains a non-regular file')


def nodeids(path: Path) -> set[str]:
    data = json.loads(path.read_text())
    if (not isinstance(data, list) or not data or any(not isinstance(i, str) or not i for i in data)
            or len(data) != len(set(data))):
        raise IntegrityError('Invalid or duplicate node-ID manifest')
    return set(data)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


SECRET_PATTERNS = (
    re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    re.compile(rb'AKIA[0-9A-Z]{16}'),
    re.compile(rb'sk-(?:proj-)?[A-Za-z0-9_-]{40,}'),
    re.compile(rb'(?i)(?:api[_-]?key|access[_-]?token|password|authorization)["\s]*[:=]["\s]*(?:Bearer\s+)?[A-Za-z0-9_./+\-]{32,}'),
    re.compile(rb'https?://[^\s/:]+:[^\s/@]+@'),
)
EXCLUDED = {'.venv', '.baseline-venv', '.git', '.aws', '.ssh', '__pycache__', '.pytest_cache', 'worktrees', 'node_modules'}


def exportable(path: Path, root: Path):
    relative = path.relative_to(root)
    if any(p in EXCLUDED or p == '.env' or p.startswith('.env.') or p.endswith(('.pyc', '.pyo')) for p in relative.parts):
        raise IntegrityError('Excluded artifact in export input')
    # The baseline tar is separately verified against the pinned archive hash.
    if path.suffix != '.tar' and any(pattern.search(path.read_bytes()) for pattern in SECRET_PATTERNS):
        raise IntegrityError(f'Possible credential in artifact {relative.as_posix()}; refusing export without printing its value')
