"""Compute the organizer's reward from structured pytest node-ID reports."""
import json
import sys
from pathlib import Path


def report(path):
    data = json.loads(path.read_text())
    if data["exit_code"] not in (0, 1) or data["collection_errors"]:
        raise ValueError(f"Unusable pytest run: {path}")
    outcomes = data["outcomes"]
    if not outcomes or any(v not in {"pass", "fail", "error", "skip", "xfail", "xpass"} for v in outcomes.values()):
        raise ValueError(f"Empty or incomplete outcomes: {path}")
    return outcomes


def manifest(path):
    ids = json.loads(path.read_text())
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids) or len(ids) != len(set(ids)):
        raise ValueError(f"Invalid manifest: {path}")
    return set(ids)


def main(tests, out):
    reward_file = out / "reward.txt"
    reward_file.unlink(missing_ok=True)
    try:
        f = report(out / "feature.json")
        r = report(out / "regression.json")
        fids = manifest(tests / "fail_to_pass.json")
        rids = manifest(tests / "pass_to_pass.json")
        if fids != f.keys() or not rids <= r.keys():
            raise ValueError("Manifest IDs do not match executed tests; regenerate Linux manifests using the preparation script.")
        if any(v == "error" for v in f.values()):
            raise ValueError("Feature test setup/teardown error")
        failed = sorted({i for i in rids if r[i] != "pass"} | {i for i,v in r.items() if v in {"fail", "error", "xpass"}})
        passed = sum(f[i] == "pass" for i in fids)
        result = {"reward": 0.0 if failed else passed / len(fids), "feature_passed": passed,
                  "feature_total": len(fids), "feature_failed": sum(v == "fail" for v in f.values()),
                  "feature_outcomes": f, "regression_required": len(rids), "regression_failed": failed}
        (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        reward_file.write_text(f"{result['reward']}\n")
        print(json.dumps({k:v for k,v in result.items() if k != "feature_outcomes"}, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"INFRA ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
