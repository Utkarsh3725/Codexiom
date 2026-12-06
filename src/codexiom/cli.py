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
    probe = sub.add_parser("provider-check", help="Inspect and optionally probe an explicitly selected provider")
    probe.add_argument("--provider", choices=["ollama", "openai", "anthropic"], default="ollama")
    probe.add_argument("--model", required=True)
    probe.add_argument("--run-id", required=True)
    probe.add_argument("--infer", action="store_true")
    probe.add_argument("--allow-paid", action="store_true")
    gen = sub.add_parser("generate", help="Generate and actually validate tasks")
    gen.add_argument("--count", type=int, default=5)
    gen.add_argument("--seed", type=int, default=42)
    gen.add_argument("--provider", choices=["rules", "ollama", "openai", "anthropic", "hybrid"], default="rules")
    gen.add_argument("--model")
    gen.add_argument("--grammar", choices=["types", "multi-module", "mixed"], default="types", help="Finite rules grammar; mixed combines modules and enables novelty selection")
    gen.add_argument("--max-candidates", type=int, default=15)
    gen.add_argument("--run-id")
    gen.add_argument("--draft-only", action="store_true", help="Build unvalidated draft packages only; no accepted tasks")
    gen.add_argument("--mutants", type=int, default=0, help="Optional number of semantic mutants per accepted task")
    gen.add_argument("--mutation-mode", choices=["legacy", "advanced"], default="legacy")
    gen.add_argument('--intelligent', action='store_true', help='Enable evidence-based selection and open-ended native provider generation')
    gen.add_argument('--context', type=int, default=8192)
    gen.add_argument('--output-tokens', type=int, default=4096)
    gen.add_argument('--request-budget', type=int, default=16)
    gen.add_argument('--request-timeout', type=int, default=600)
    gen.add_argument('--retries', type=int, default=1)
    gen.add_argument('--repairs', type=int, default=2)
    gen.add_argument('--overlap-threshold', type=float, default=0.72)
    gen.add_argument('--duplicate-threshold', type=float, default=0.72)
    gen.add_argument('--allow-paid', action='store_true')
    gen.add_argument('--opportunity', help='Optional human proposal guidance, recorded in provider provenance')
    gen.add_argument('--difficulty', choices=['easy', 'medium', 'hard'], help='Requested difficulty for live proposals; existing rule complexity is unchanged')
    val = sub.add_parser("validate", help="Rerun actual Harbor validation for a calibrated task")
    val.add_argument("task", type=Path)
    rep = sub.add_parser("report", help="Display a run's manifest summary")
    rep.add_argument("--run-id")
    perf = sub.add_parser('performance', help='Summarize actual recorded generation timings')
    perf.add_argument('--run-id', required=True)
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
        if args.command == 'performance':
            from .performance import summarize
            from .integrity import contained, run_name
            run_name(args.run_id)
            print(json.dumps(summarize(contained(root, 'evidence/factory/' + args.run_id)), indent=2))
            return 0
        if args.command == "provider-check":
            from .llm import Client, Budget
            from .integrity import contained
            import re
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", args.run_id):
                raise ValueError("Invalid probe run ID")
            client = Client(args.provider, args.model, contained(root, "evidence/providers/" + args.run_id),
                            Budget(context=4096, output_tokens=512), allow_paid=args.allow_paid)
            try:
                print(json.dumps(client.available(), indent=2))
                if args.infer:
                    print(json.dumps(client.ask('Return {"available": true, "description": "one short sentence"}',
                                                {"question": "What is a public behavioral contract for a Python library?"}), indent=2))
            finally:
                client.unload()
            return 0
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
            from .llm import Budget
            from .selection import Policy
            if not 1 <= args.count <= 25 or not 1 <= args.max_candidates <= 100 or not 0 <= args.mutants <= 50:
                raise ValueError("Use count 1-25, max-candidates 1-100 and mutants 0-50")
            manifest, out = pipeline.generate(root, count=args.count, seed=args.seed, provider=args.provider, model=args.model,
                max_candidates=args.max_candidates, draft_only=args.draft_only, run_id=args.run_id, mutants=args.mutants, grammar=args.grammar, mutation_mode=args.mutation_mode,
                intelligent=args.intelligent or args.provider in {'hybrid', 'anthropic'},
                budget=Budget(args.request_timeout, args.request_budget, args.retries, args.context, args.output_tokens, args.repairs),
                policy=Policy(args.overlap_threshold, args.duplicate_threshold), allow_paid=args.allow_paid, opportunity=args.opportunity, difficulty=args.difficulty)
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
