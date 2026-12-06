"""Codexiom CLI; no web server or frontend is required."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from . import repository, pipeline, validator
from .builder import write_json


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="codexiom", description="Repository-aware Harbor task factory")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Codexiom workspace root")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="Check local tools and the pinned baseline")
    sub.add_parser("analyze", help="Write the repository AST inventory")
    gen = sub.add_parser("generate", help="Generate and actually validate tasks")
    gen.add_argument("--count", type=int, default=5)
    gen.add_argument("--seed", type=int, default=42)
    gen.add_argument("--provider", choices=["rules", "ollama", "openai"], default="rules")
    gen.add_argument("--model")
    gen.add_argument("--grammar", choices=["types", "multi-module"], default="types", help="Finite rules grammar; types preserves Phase 2 generation")
    gen.add_argument("--max-candidates", type=int, default=15)
    gen.add_argument("--run-id")
    gen.add_argument("--draft-only", action="store_true", help="Build unvalidated draft packages only; no accepted tasks")
    gen.add_argument("--mutants", type=int, default=0, help="Optional number of semantic mutants per accepted task")
    gen.add_argument("--mutation-mode", choices=["legacy", "advanced"], default="legacy")
    val = sub.add_parser("validate", help="Rerun actual Harbor validation for a calibrated task")
    val.add_argument("task", type=Path)
    rep = sub.add_parser("report", help="Display a run's manifest summary")
    rep.add_argument("--run-id")
    audit = sub.add_parser("audit", help="Verify raw evidence without executing generated code")
    audit.add_argument("--run-id", help="Omit to audit all completed runs and distinguish repeated executions")
    export = sub.add_parser("export", help="Export exactly five validated packages and portable evidence")
    export.add_argument("--run-id", required=True)
    export.add_argument("--name", required=True, help="New directory name under submissions/")
    export.add_argument("--symbols", nargs=5, help="Exactly five accepted symbols; defaults to all five in the run")
    verify_export = sub.add_parser("verify-export", help="Verify a relocated submission bundle offline")
    verify_export.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    repo = root / "repositories/click"
    try:
        if args.command == "audit":
            from .evidence import audit_run, history
            result = audit_run(root, args.run_id)[2] if args.run_id else history(root)
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "export":
            from .exporter import export_run
            print(export_run(root, args.run_id, args.name, args.symbols))
            return 0
        if args.command == "verify-export":
            from .exporter import verify_export as verify_bundle
            print(json.dumps(verify_bundle(args.path), indent=2))
            return 0
        if args.command == "doctor":
            repository.verify(repo)
            print(f"Python: {sys.version.split()[0]}\nBaseline: {repository.BASE}\nStarter source: tracked files clean")
            for command in (["git", "--version"], ["docker", "--version"], ["docker", "info", "--format", "{{.ServerVersion}}"], [validator.harbor_executable(root), "--version"]):
                result = subprocess.check_output(command, text=True).strip()
                print(result)
                if command[0].endswith("harbor") and not result.startswith("0.25."):
                    raise ValueError("Harbor must be 0.25.x")
            print("Rule provider: no API credentials needed. Live provider: separately configured, not tested here.")
            return 0
        if args.command == "analyze":
            repository.verify(repo)
            result = repository.analyze(repo)
            out = root / "evidence/repository_analysis.json"
            write_json(out, result)
            print(f"Analyzed {len(result['modules'])} modules, {sum(len(m['symbols']) for m in result['modules'])} public definitions, {len(result['test_files'])} test files")
            print(f"Discovered converters: {', '.join(result['type_converters'])}\nInventory: {out}")
            return 0
        if args.command == "generate":
            if not 1 <= args.count <= 25 or not 1 <= args.max_candidates <= 100 or not 0 <= args.mutants <= 50:
                raise ValueError("Use count 1-25, max-candidates 1-100 and mutants 0-50")
            manifest, out = pipeline.generate(root, count=args.count, seed=args.seed, provider=args.provider, model=args.model,
                max_candidates=args.max_candidates, draft_only=args.draft_only, run_id=args.run_id, mutants=args.mutants, grammar=args.grammar, mutation_mode=args.mutation_mode)
            print(f"\nAccepted: {len(manifest['accepted'])}/{args.count}; rejected: {len(manifest['rejected'])}; drafts: {len(manifest['drafts'])}")
            print(f"Report: {out / 'validation_summary.md'}\nManifest: {out / 'dataset_manifest.json'}")
            return 0 if manifest["complete"] or manifest["draft_complete"] else 1
        if args.command == "validate":
            task = args.task.resolve()
            result = validator.validate(root, task, root / "evidence/revalidation" / pipeline.timestamp())
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "report":
            folder = root / "evidence/factory"
            if args.run_id:
                path = folder / args.run_id / "validation_summary.md"
            else:
                paths = sorted(folder.glob("*/validation_summary.md"), key=lambda p:p.stat().st_mtime)
                if not paths:
                    raise ValueError("No factory runs found")
                path = paths[-1]
            print(path.read_text())
            return 0
    except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 2
