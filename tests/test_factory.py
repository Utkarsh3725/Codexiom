"""Factory unit checks. Synthetic validator inputs below are test fixtures only."""
from __future__ import annotations
import ast
import json
from pathlib import Path
import subprocess
import pytest
from codexiom import repository, rules, cases, pipeline, validator
from codexiom.builder import patch_text, write_json
from codexiom.mutation import alternatives

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / "repositories/click"


def test_repository_driven_generation():
    if not REPO.is_dir():
        pytest.skip("starter repository not present")
    repository.verify(REPO)
    context = repository.analyze(REPO)
    assert {"STRING", "INT", "FLOAT"} <= set(context["type_converters"])
    specs = rules.discover(context, 42)
    assert len(specs) > 5
    assert specs == rules.discover(context, 42)
    assert len({s.families[0] for s in specs[:5]}) == 5
    for i, spec in enumerate(specs):
        candidate = pipeline.offline_candidate(spec, REPO, 42+i)
        ast.parse(candidate["tests"])
        patch = patch_text(REPO, candidate["changes"])
        subprocess.run(["git", "-C", str(REPO), "apply", "--check", "-"], input=patch, text=True, check=True)
        assert not repository.novelty(REPO, candidate["symbols"])["matches"]
    repository.verify(REPO)


def test_case_oracle_examples():
    spec = rules.Spec("IntMultiple", ("multiple",), "INT", "int")
    assert cases.oracle(spec, "-12", {"divisor": 3}) == -12
    with pytest.raises(cases.Rejected):
        cases.oracle(spec, "13", {"divisor": 3})
    spec = rules.Spec("TextCanonical", ("canonical",), "STRING", "str")
    assert cases.oracle(spec, "  ＡＢＣ  ", {"form": "NFKC", "strip": True, "casefold": True}) == "abc"
    spec = rules.Spec("DelimitedInt", ("split_int",), "STRING", "tuple[int, ...]")
    assert cases.oracle(spec, " 1 :: -2 ", {"separator": "::"}) == (1, -2)
    with pytest.raises(cases.Rejected):
        cases.oracle(spec, "1,01", {"unique": True})


def test_rejects_duplicate_rule_family():
    previous = [{"symbols": ["DelimitedText"], "families": ["collection"]}]
    with pytest.raises(ValueError, match="Duplicate rule family"):
        pipeline.check_diversity({"symbols": ["DelimitedInt"], "families": ["collection"], "provider": "rules"}, previous, 5)


def raw(outcomes, exit_code=0, errors=None):
    return {"outcomes": outcomes, "exit_code": exit_code, "collection_errors": errors or []}


def test_validation_rejects_collection_failure_and_regression_failure():
    with pytest.raises(validator.ValidationError):
        validator.assert_reports(raw({"a": "fail", "b": "fail", "c": "fail"}, 1, ["bad"]), raw({"r": "pass"}), phase="nop")
    with pytest.raises(validator.ValidationError):
        validator.assert_reports(raw({"a": "fail", "b": "fail", "c": "fail"}, 1), raw({"r": "fail"}, 1), phase="nop")
    with pytest.raises(validator.ValidationError):
        validator.assert_reports(raw({"a": "pass", "b": "fail", "c": "fail"}, 1), raw({"r": "pass"}), phase="nop")
    assert validator.assert_reports(raw({"a": "pass", "b": "pass", "c": "pass"}), raw({"r": "pass", "s": "skip"}), phase="oracle") == (["a", "b", "c"], ["r"])


def synthetic_job(tmp_path, isolated=True, reward=1.0):
    task = tmp_path / "task"
    (task / "tests").mkdir(parents=True)
    write_json(task / "tests/fail_to_pass.json", ["a", "b", "c"])
    write_json(task / "tests/pass_to_pass.json", ["r"])
    out = tmp_path / "jobs"
    job = out / "job-01"
    verifier = job / "trial-01/verifier"
    verifier.mkdir(parents=True)
    write_json(job / "result.json", {"n_total_trials": 1, "stats": {"n_completed_trials": 1, "n_errored_trials": 0, "evals": {"oracle": {"reward_stats": {"reward": {str(reward): ["trial"]}}}}}})
    write_json(verifier / "result.json", {"reward": reward, "feature_total": 3, "feature_passed": 3, "regression_required": 1, "regression_failed": []})
    write_json(verifier / "feature.json", raw({"a": "pass", "b": "pass", "c": "pass"}))
    write_json(verifier / "regression.json", raw({"r": "pass"}))
    write_json(verifier / "network.json", {
        "schema": 2,
        "isolated": isolated,
        "interfaces": ["lo"] if isolated else ["lo", "eth0"],
        "interface_flags": {"lo": 9} if isolated else {"lo": 9, "eth0": 1},
        "ipv4_route_interfaces": [] if isolated else ["eth0"],
        "ipv6_route_interfaces": ["lo"]
    })
    (verifier / "reward.txt").write_text(str(reward))
    return task, out


def test_harbor_evidence_gate(tmp_path):
    task, out = synthetic_job(tmp_path)
    assert validator._harbor_result(task, out, "oracle")["reward"] == 1.0
    report = next(out.glob("*/*/verifier/network.json"))
    write_json(report, {
        "schema": 2,
        "isolated": False,
        "interfaces": ["lo", "eth0"],
        "interface_flags": {"lo": 9, "eth0": 1},
        "ipv4_route_interfaces": ["eth0"],
        "ipv6_route_interfaces": ["lo"]
    })
    with pytest.raises(validator.ValidationError, match="network isolation"):
        validator._harbor_result(task, out, "oracle")


def test_harbor_evidence_rejects_reward_disagreement(tmp_path):
    task, out = synthetic_job(tmp_path, reward=0.5)
    with pytest.raises(validator.ValidationError, match="reward"):
        validator._harbor_result(task, out, "oracle")


def test_mutations_are_scoped_and_parseable():
    if not REPO.is_dir():
        pytest.skip("starter repository not present")
    spec = rules.Spec("IntMultiple", ("multiple",), "INT", "int")
    candidate = pipeline.offline_candidate(spec, REPO, 42)
    mutants = list(alternatives(REPO, candidate["changes"], [spec.symbol], 2))
    assert mutants
    for name, change in mutants:
        assert set(change) == set(candidate["changes"])
        patch = patch_text(REPO, change)
        assert patch != patch_text(REPO, candidate["changes"])
        subprocess.run(["git", "-C", str(REPO), "apply", "--check", "-"], input=patch, text=True, check=True)
