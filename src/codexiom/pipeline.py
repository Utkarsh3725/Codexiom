"""End-to-end automated task generation, validation and reporting."""
from __future__ import annotations
import dataclasses
from datetime import datetime, timezone
import json
import random
import re
import shutil
import time
from pathlib import Path
from . import repository, rules, cases, features
from .builder import package, slug, write_json, checksum
from .providers import ModelProvider, ProviderError, live_candidate
from . import validator
from . import semantic, behavioral
from .integrity import contained


def timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def offline_candidate(spec: rules.Spec, repo: Path, seed: int) -> dict:
    examples = cases.sample(spec, seed)
    return {"symbol": spec.symbol, "symbols": [spec.symbol], "title": f"Add {spec.symbol} public parameter type",
            "families": list(spec.families), "specification": {**dataclasses.asdict(spec), "requirements": spec.requirements,
                "examples": examples, "novelty_reason": "New opt-in public type composed from existing Click conversion contracts."},
            "instruction": rules.instruction(spec, examples), "tests": cases.render_tests(spec, examples),
            "changes": rules.reference(spec, repo), "provider": "rules", "model": None, "seed": seed}


def mixed_specs(context: dict, seed: int) -> list:
    """Interleave existing grammars without changing either legacy order.

    Try one variant per multi-module family before parameter-type candidates;
    the intelligent selection gate rejects known overlap (including PrefixGroup).
    """
    primary, alternatives, seen = [], [], set()
    for spec in features.discover(context, seed):
        (alternatives if spec.family.key in seen else primary).append(spec)
        seen.add(spec.family.key)
    return primary + rules.discover(context, seed) + alternatives


def mixed_candidate(spec, repo: Path, seed: int) -> dict:
    if isinstance(spec, features.FeatureSpec):
        return features.candidate(spec, repo, seed)
    candidate = offline_candidate(spec, repo, seed)
    return {**candidate, 'modules': ['src/click/types.py'],
            'category': 'parameter-conversion', 'complexity': min(3, len(spec.keys))}


def spec_record(candidate: dict) -> dict:
    record = {k: candidate[k] for k in ("symbol", "symbols", "title", "families", "specification", "provider", "model", "seed")}
    record.update({k: candidate[k] for k in ("modules", "category", "complexity", "generation") if k in candidate})
    return record


def check_diversity(candidate: dict, accepted: list[dict], count: int) -> None:
    symbols = set(candidate["symbols"])
    for prior in accepted:
        if symbols & set(prior["symbols"]):
            raise ValueError("Duplicate public API")
        if count <= 5 and candidate["provider"] == "rules" and set(candidate["families"]) & set(prior["families"]):
            raise ValueError("Duplicate rule family in the five-task dataset")
        if count <= 5 and candidate.get("modules") and prior.get("modules"):
            if set(candidate["modules"]) & set(prior["modules"]):
                raise ValueError("Duplicate target module in the multi-module dataset")
            if candidate.get("category") == prior.get("category"):
                raise ValueError("Duplicate behavioral category in the multi-module dataset")
        if candidate["provider"] != "rules":
            a = set(re.findall(r"\w+", json.dumps(candidate["specification"].get("requirements", [])).lower()))
            b = set(re.findall(r"\w+", json.dumps(prior["specification"].get("requirements", [])).lower()))
            if a and b and len(a & b) / len(a | b) >= 0.75:
                raise ValueError("Feature requirements too similar to an accepted task")


def report_markdown(manifest: dict) -> str:
    text = ["# Codexiom factory run", "", f"- Run: `{manifest['run_id']}`", f"- Repository: `{repository.REPOSITORY}`",
            f"- Baseline: `{repository.BASE}`", f"- Strategy: `{manifest['provider']}`", f"- Seed: {manifest['seed']}",
            f"- Requested: {manifest['requested']}", f"- Validated and accepted: **{len(manifest['accepted'])}**", f"- Rejected: {len(manifest['rejected'])}", f"- Unvalidated drafts: {len(manifest['drafts'])}", "",
            "| Task | Rule / category | NOP | Oracle | Feature tests | Passing regressions |", "|---|---|---:|---:|---:|---:|"]
    for row in manifest["accepted"]:
        v = row["validation"]
        text.append(f"| {row['symbol']} | {', '.join(row['families'])} | {v['nop']['reward']} | {v['oracle']['reward']} | {v['oracle']['feature_passed']}/{v['oracle']['feature_total']} | {v['oracle']['regression_required']} |")
    if manifest["rejected"]:
        text += ["", "## Rejected candidates", ""] + [f"- {row['candidate']}: {row['reason']}" for row in manifest["rejected"]]
    text += ["", "## Limitations", "", "The upstream default suite excludes stress tests. Exact-symbol novelty checks do not prove semantic novelty. Multi-module specifications include baseline overlap reviews. Rule mode uses finite feature grammars; it is not a live LLM. Live mode requires authorized model access. Each accepted row must have genuine Harbor and verifier evidence. Drafts are not accepted tasks.", ""]
    return "\n".join(text)


def generate(root: Path, *, count: int, seed: int, provider: str, model: str | None, max_candidates: int, draft_only: bool, run_id: str | None, mutants: int = 0, grammar: str = "types", mutation_mode: str = "legacy", intelligent: bool = False, budget=None, policy=None, allow_paid=False, opportunity=None, difficulty=None) -> tuple[dict, Path]:
    started = time.monotonic()
    hybrid = provider == 'hybrid'
    if hybrid:
        intelligent = True
    if provider in {'openai', 'anthropic'} and not allow_paid:
        raise ProviderError('External requests require explicit --allow-paid authorization')
    if mutation_mode not in {"legacy", "advanced"}:
        raise ValueError("Unknown mutation mode")
    if grammar not in {"types", "multi-module", "mixed"}:
        raise ValueError("Unknown rule grammar")
    if grammar == 'mixed':
        if provider != 'rules':
            raise ValueError("Mixed grammar is deterministic rules only")
        intelligent = True
    if provider != "rules" and grammar != "types" and not intelligent:
        raise ValueError("--grammar applies only to the rules provider")
    root = root.resolve()
    repo = root / "repositories/click"
    repository.verify(repo)
    context = repository.analyze(repo)
    run_id = run_id or timestamp()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", run_id):
        raise ValueError("Invalid run ID")
    evidence = contained(root, f"evidence/factory/{run_id}")
    staging = contained(root, f"worktrees/factory/{run_id}")
    output = contained(root, f"generated_tasks/{run_id}")
    for path in (evidence, staging, output):
        if path.exists():
            raise ValueError(f"Run path already exists: {path}; choose a new run ID")
    engine = None if provider == "rules" or intelligent else ModelProvider(provider, model, allow_paid=allow_paid)
    evidence.mkdir(parents=True)
    staging.mkdir(parents=True)
    if intelligent and provider != 'rules':
        from .llm import Client
        engine = Client('ollama' if hybrid else provider, model, evidence / 'provider', budget, allow_paid=allow_paid)
    if not draft_only:
        output.mkdir(parents=True)
    archive = staging / "click-baseline.tar"
    archive_hash = repository.archive(repo, archive)
    write_json(evidence / "repository_analysis.json", context)
    manifest = {"run_id": run_id, "repository": repository.REPOSITORY, "base_commit": repository.BASE,
                "baseline_archive_sha256": archive_hash, "provider": provider, "model": engine.model if engine else None,
                "seed": seed, "grammar": grammar, "mutation_mode": mutation_mode, "requested": count, "accepted": [], "rejected": [], "drafts": [], "complete": False}
    manifest['intelligent_selection'] = intelligent
    def save():
        manifest['performance'] = {'wall_seconds': round(time.monotonic() - started, 3),
                                   'provider_requests': getattr(engine, 'calls', 0)}
        write_json(evidence / "dataset_manifest.json", manifest)
        (evidence / "validation_summary.md").write_text(report_markdown(manifest))
    save()
    discover = {"types": rules.discover, "multi-module": features.discover, "mixed": mixed_specs}[grammar]
    rule_specs = discover(context, seed) if engine is None else []
    hybrid_specs = [s for s in features.discover(context, seed) if s.family.key != 'prefix-command'] if hybrid else []
    if hybrid:
        from .selection import assess as assess_selection
        ranked = [(s, assess_selection(repo, features.candidate(s, repo, seed), policy=policy)) for s in hybrid_specs]
        ranked.sort(key=lambda pair: (not pair[1]['selection']['accepted'], -pair[1]['selection']['novelty_rank'], pair[0].symbol))
        # One policy variant per family before considering alternatives.
        primary, alternatives, seen = [], [], set()
        for spec, assessment in ranked:
            (alternatives if spec.family.key in seen else primary).append(spec)
            seen.add(spec.family.key)
        hybrid_specs = primary + alternatives
        write_json(evidence / 'candidate_ranking.json', [r for _, r in ranked])
    hybrid_position = 0
    limit = min(max_candidates, len(rule_specs)) if engine is None else max_candidates
    image = "codexiom-factory:" + archive_hash[:16]
    built = False
    semantic_inventory = semantic.corpus(repo)
    prior_specs = []
    for index in range(limit):
        if len(manifest["accepted"] if not draft_only else manifest["drafts"]) >= count:
            break
        label = f"candidate-{index+1:02d}"
        candidate_dir = evidence / "candidates" / label
        candidate_dir.mkdir(parents=True)
        try:
            live_this_candidate = bool(engine) and (not hybrid or not any(r.get('generation', {}).get('kind') == 'llm-generated' for r in manifest['accepted'] + manifest['drafts']))
            if intelligent and live_this_candidate:
                from .intelligent import generate as generate_live
                try:
                    candidate = generate_live(engine, repo, context, candidate_dir, prior_specs, seed + index, policy, opportunity=opportunity, difficulty=difficulty)
                finally:
                    engine.unload()
            elif hybrid:
                if hybrid_position >= len(hybrid_specs):
                    break
                candidate = features.candidate(hybrid_specs[hybrid_position], repo, seed + index)
                hybrid_position += 1
            elif engine:
                candidate = live_candidate(engine, repo, context, seed, index, prior_specs)
            else:
                emit = {"types": offline_candidate, "multi-module": features.candidate, "mixed": mixed_candidate}[grammar]
                candidate = emit(rule_specs[index], repo, seed + index)
            record = spec_record(candidate)
            prior_specs.append(record)
            write_json(candidate_dir / "specification.json", record)
            label = candidate["symbol"]
            check_diversity(candidate, manifest["accepted"] if not draft_only else manifest["drafts"], count)
            novel = repository.novelty(repo, candidate["symbols"])
            write_json(candidate_dir / "novelty.json", novel)
            if novel["matches"]:
                raise ValueError("Public symbol already present in baseline or local upstream main")
            if intelligent:
                from .selection import assess
                assessment = assess(repo, candidate, manifest['accepted'] + manifest['drafts'], policy, semantic_inventory)
                write_json(candidate_dir / 'semantic_novelty.json', assessment)
                if not assessment['selection']['accepted']:
                    raise ValueError('Novelty rejection: ' + '; '.join(assessment['selection']['reasons']))
            else:
                write_json(candidate_dir / "semantic_novelty.json", semantic.assess(repo, candidate, semantic_inventory))
            write_json(candidate_dir / "behavioral_quality.json", behavioral.audit(candidate))
            task = staging / f"{index+1:02d}-{slug(label)}"
            package(root, repo, candidate, task, archive)
            print(f"[{index+1}/{limit}] {label}: {', '.join(candidate['families'])}", flush=True)
            if draft_only:
                record.update({"status": "draft-unvalidated", "path": str(task.relative_to(root)), "novelty": novel})
                manifest["drafts"].append(record)
                save()
                continue
            if not built:
                print("  Building reusable baseline Docker image ...", flush=True)
                validator.build_image(task, image, evidence / "docker_build.log")
                built = True
            calibration = validator.calibrate(task, image, candidate_dir / "calibration")
            if intelligent:
                validator.require_regression_baseline(task, root / 'fixtures/integration-truncate-middle/tests/pass_to_pass.json')
            write_json(candidate_dir / "calibration_summary.json", calibration)
            if intelligent and live_this_candidate:
                from .repair import preflight
                candidate, task = preflight(engine, root, repo, context, candidate, task, archive, image, candidate_dir)
                # A repaired implementation must independently satisfy novelty too.
                assessment = assess(repo, candidate, manifest['accepted'], policy, semantic_inventory)
                write_json(candidate_dir / 'semantic_novelty.json', assessment)
                if not assessment['selection']['accepted']:
                    raise ValueError('Repaired candidate rejected by novelty policy')
            write_json(candidate_dir / "behavioral_quality.json", behavioral.audit(candidate,
                json.loads((task / "tests/fail_to_pass.json").read_text()),
                json.loads((task / "tests/pass_to_pass.json").read_text())))
            # Validate at the final package path, so Harbor evidence references
            # the same public location the judges can reproduce.
            final_path = output / slug(label)
            if final_path.exists():
                raise ValueError("Task folder name collision")
            shutil.move(str(task), str(final_path))
            try:
                validation = validator.validate(root, final_path, candidate_dir / "harbor")
            except Exception:
                shutil.move(str(final_path), str(task))
                raise
            # Optional mutation checks are separate from acceptance.
            record.update({"status": "accepted", "path": str(final_path.relative_to(root)), "novelty": novel,
                           "validation": validation, "calibration": calibration, "sha256": checksum(final_path)})
            manifest["accepted"].append(record)
            if mutants:
                try:
                    from .mutation import evaluate
                    record["mutation"] = evaluate(repo, final_path, image, candidate["changes"], candidate["symbols"], candidate_dir / "mutation", mutants, mode=mutation_mode)
                    if intelligent:
                        mutation = record['mutation']
                        write_json(candidate_dir / 'mutation_feedback.json', {
                            'category': 'mutation-survivor' if mutation.get('survived') else 'invalid-mutants' if mutation.get('invalid') else 'tested-mutants-killed',
                            'survivors': [r for r in mutation.get('records', []) if r['status'] == 'survived'],
                            'invalid': mutation.get('invalid', 0),
                            'disposition': 'Preserve every result. Surviving mutants require contract-based review; no automatic test weakening or equivalence claim.'})
                except Exception as exc:
                    record["mutation"] = {"status": "not-completed", "reason": str(exc)}
            print(f"  ACCEPTED: {len(manifest['accepted'])}/{count}", flush=True)
        except KeyboardInterrupt:
            manifest['terminal_reason'] = 'Operator interrupted this factory run; existing evidence retained.'
            write_json(candidate_dir / 'interruption.json', {'status': 'interrupted', 'candidate': label})
            save()
            raise
        except (ValueError, RuntimeError, OSError, SyntaxError, KeyError, TypeError) as exc:
            reason = str(exc)
            rejection = {"candidate": label, "reason": reason, "evidence": str(candidate_dir.relative_to(root))}
            if intelligent:
                from .repair import classify
                rejection['failure_class'] = classify(error=exc)
            manifest["rejected"].append(rejection)
            write_json(candidate_dir / "rejection.json", manifest["rejected"][-1])
            if (candidate_dir / 'contract.json').exists() and not any(p.get('specification') == json.loads((candidate_dir / 'contract.json').read_text()) for p in prior_specs):
                prior_specs.append({'specification': json.loads((candidate_dir / 'contract.json').read_text()), 'rejection': reason})
            print(f"  REJECTED: {reason}", flush=True)
            # Access and infrastructure failures are not resolved by proposing
            # another feature. Preserve evidence rather than exhausting quota.
            if (isinstance(exc, ProviderError) and getattr(exc, 'category', '') not in {'invalid-output', 'novelty', 'security'}) or (isinstance(exc, validator.ValidationError) and not built):
                manifest['terminal_reason'] = reason
                save()
                break
        save()
    manifest["complete"] = not draft_only and len(manifest["accepted"]) == count
    manifest["draft_complete"] = draft_only and len(manifest["drafts"]) == count
    if intelligent:
        manifest.setdefault('terminal_reason', 'Requested task count completed' if manifest['complete'] or manifest['draft_complete'] else 'Candidate budget exhausted; see preserved rejection evidence')
    save()
    repository.verify(repo)
    return manifest, evidence
