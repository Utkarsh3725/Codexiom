"""Calibrate real node-ID manifests and run Harbor NOP and Oracle jobs.

Untrusted candidate source is not imported or executed on the host. Direct
calibration uses Docker --network none; Harbor uses the fixture's Compose
network isolation plus an in-container guard. Logs and genuine rewards are
required before a candidate is accepted.
"""
from __future__ import annotations
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import time
from .builder import write_json, checksum
from .network_guard import valid_report
from .integrity import nodeids


class ValidationError(RuntimeError):
    pass


def read_json(path: Path):
    return json.loads(path.read_text())


def run_command(args: list[str], log: Path, timeout: int = 1800) -> None:
    log.parent.mkdir(parents=True, exist_ok=True)
    try:
        with log.open("w") as out:
            out.write("Command: " + " ".join(args) + "\n\n")
            out.flush()
            result = subprocess.run(args, stdout=out, stderr=subprocess.STDOUT, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValidationError(f"Execution failed ({type(exc).__name__}); inspect {log}") from exc
    if result.returncode != 0:
        raise ValidationError(f"Command exited {result.returncode}; inspect {log}")


def harbor_executable(root: Path) -> str:
    local = root / ".venv/bin/harbor"
    return str(local) if local.is_file() else "harbor"


def build_image(task: Path, image: str, log: Path) -> None:
    run_command(["docker", "build", "-t", image, str(task / "environment")], log)


def docker_suite(task: Path, image: str, out: Path, solution: Path | None = None) -> tuple[dict, dict]:
    out.mkdir(parents=True, exist_ok=False)
    if any("," in str(p) for p in (task, out, solution) if p is not None):
        raise ValidationError("Comma in Docker bind path is unsupported")
    cmd = ["docker", "run", "--rm", "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--memory", "2g", "--cpus", "2", "--pids-limit", "256",
           "--mount", f"type=bind,source={task / 'tests'},target=/tests,readonly",
           "--mount", f"type=bind,source={out},target=/evidence"]
    if solution is not None:
        cmd += ["--mount", f"type=bind,source={solution},target=/solution,readonly"]
    script = "python /tests/network_guard.py /evidence/network.json && "
    if solution is not None:
        script += "bash /solution/solve.sh && "
    script += "bash /tests/run_suite.sh /evidence"
    run_command(cmd + [image, "bash", "-c", script], out / "docker.log", timeout=1200)
    network = read_json(out / "network.json")
    if network.get("isolated") is not True or not valid_report(network):
        raise ValidationError("Docker network isolation could not be confirmed")
    return read_json(out / "feature.json"), read_json(out / "regression.json")


def assert_reports(feature: dict, regression: dict, *, phase: str) -> tuple[list[str], list[str]]:
    if phase not in {"nop", "oracle"}:
        raise ValidationError("Unknown validation phase")
    for name, report in [("feature", feature), ("regression", regression)]:
        if (not isinstance(report, dict) or report.get("collection_errors") != []
                or type(report.get("exit_code")) is not int or report["exit_code"] not in (0, 1)
                or not isinstance(report.get("outcomes"), dict) or not report["outcomes"]
                or not all(isinstance(i, str) and i for i in report["outcomes"])):
            raise ValidationError(f"{phase}: invalid {name} run or collection failure")
    f = feature["outcomes"]
    r = regression["outcomes"]
    want = "fail" if phase == "nop" else "pass"
    want_exit = 1 if phase == "nop" else 0
    if len(f) < 3 or set(f.values()) != {want} or feature["exit_code"] != want_exit:
        raise ValidationError(f"{phase}: expected every feature test to {want}; got {dict(Counter(f.values()))}")
    if regression["exit_code"] != 0 or not set(r.values()) <= {"pass", "skip", "xfail"}:
        raise ValidationError(f"{phase}: upstream regression suite did not pass")
    passed = sorted(i for i,v in r.items() if v == "pass")
    if not passed:
        raise ValidationError(f"{phase}: no passing regression IDs")
    return sorted(f), passed


def calibrate(task: Path, image: str, out: Path) -> dict:
    # The accepted baseline manifest is derived from actual execution, not from
    # assumptions about parametrized node IDs on macOS or Linux.
    feature, regression = docker_suite(task, image, out)
    fids, rids = assert_reports(feature, regression, phase="nop")
    write_json(task / "tests/fail_to_pass.json", fids)
    write_json(task / "tests/pass_to_pass.json", rids)
    return {"feature_total": len(fids), "regression_required": len(rids), "baseline_counts": dict(Counter(regression["outcomes"].values()))}


def require_regression_baseline(task: Path, baseline_manifest: Path) -> None:
    """New selection modes may add IDs, but never drop the verified baseline."""
    required = nodeids(baseline_manifest)
    actual = nodeids(task / 'tests/pass_to_pass.json')
    if not required <= actual:
        raise ValidationError('Calibrated suite dropped required pinned-baseline regression tests')


def _harbor_result(task: Path, out: Path, agent: str) -> dict:
    # Each run uses a new output directory, so old evidence cannot be mistaken
    # for this candidate's result.
    job_results = [p for p in out.glob("*/result.json") if p.is_file()]
    if len(job_results) != 1:
        raise ValidationError(f"{agent}: expected exactly one Harbor job result in {out}")
    job_path = job_results[0]
    job = read_json(job_path)
    stats = job.get("stats", {})
    if (type(job.get("n_total_trials")) is not int or type(stats.get("n_completed_trials")) is not int
            or type(stats.get("n_errored_trials")) is not int or job["n_total_trials"] != 1
            or stats["n_completed_trials"] != 1 or stats["n_errored_trials"] != 0):
        raise ValidationError(f"{agent}: Harbor trial did not finish cleanly")
    trial_reports = list(job_path.parent.glob("*/verifier/result.json"))
    if len(trial_reports) != 1:
        raise ValidationError(f"{agent}: missing or ambiguous verifier report")
    verifier = trial_reports[0].parent
    result = read_json(verifier / "result.json")
    feature = read_json(verifier / "feature.json")
    regression = read_json(verifier / "regression.json")
    network = read_json(verifier / "network.json")
    if network.get("isolated") is not True or not valid_report(network):
        raise ValidationError(f"{agent}: network isolation unverified")
    fids, rids = assert_reports(feature, regression, phase=agent)
    expected_fids = sorted(nodeids(task / "tests/fail_to_pass.json"))
    expected_rids = nodeids(task / "tests/pass_to_pass.json")
    if fids != expected_fids or not expected_rids <= set(rids):
        raise ValidationError(f"{agent}: actual test IDs differ from calibrated manifests")
    expected = 0.0 if agent == "nop" else 1.0
    rewards = [float(key) for evaluation in stats.get("evals", {}).values() for key, trials in evaluation.get("reward_stats", {}).get("reward", {}).items() for _ in trials]
    if (rewards != [expected] or float((verifier / "reward.txt").read_text()) != expected
            or type(result.get("reward")) not in (int, float) or result["reward"] != expected
            or result.get("regression_failed") != []):
        raise ValidationError(f"{agent}: incorrect or inconsistent reward evidence")
    if result.get("feature_total") != len(fids) or result.get("feature_passed") != (len(fids) if agent == "oracle" else 0) or result.get("regression_required") != len(expected_rids):
        raise ValidationError(f"{agent}: verifier counts disagree with raw test reports")
    return {"reward": expected, "feature_total": len(fids), "feature_passed": result["feature_passed"],
            "regression_required": len(expected_rids), "regression_outcomes": dict(Counter(regression["outcomes"].values())),
            "network": network, "harbor_job": str(job_path), "verifier": str(trial_reports[0])}


def validate(root: Path, task: Path, out: Path) -> dict:
    started = time.monotonic()
    out.mkdir(parents=True, exist_ok=False)
    results = {}
    for agent in ("nop", "oracle"):
        agent_out = out / agent
        agent_out.mkdir()
        cmd = [harbor_executable(root), "run", "-p", str(task), "-a", agent, "-k", "1", "-n", "1", "-o", str(agent_out), "--no-delete", "-y"]
        print(f"  Harbor {agent} ...", flush=True)
        run_command(cmd, out / f"{agent}.log", timeout=1800)
        try:
            results[agent] = _harbor_result(task, agent_out, agent)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ValidationError(f"{agent}: incomplete or invalid Harbor evidence: {type(exc).__name__}") from exc
        print(f"  {agent}: {results[agent]['reward']} ({results[agent]['feature_passed']}/{results[agent]['feature_total']} feature tests)", flush=True)
    summary = {"accepted": True, "sha256": checksum(task), "duration_sec": round(time.monotonic()-started, 2), **results}
    write_json(out / "summary.json", summary)
    return summary
