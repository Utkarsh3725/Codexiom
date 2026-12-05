#!/bin/bash
# Same test runner for baseline calibration and Harbor verification.
set -euo pipefail
out="${1:-/logs/verifier}"
mkdir -p "$out"
rm -f "$out/feature.json" "$out/regression.json" "$out/reward.txt" "$out/result.json"
export PYTHONPATH=/tests:/app/src
cd /app
set +e
CODEXIOM_REPORT="$out/feature.json" python -m pytest -p nodeid_report -p no:cacheprovider --rootdir=/tests -q /tests/test_feature.py --junitxml="$out/feature.xml" > "$out/feature.log" 2>&1
f=$?
CODEXIOM_REPORT="$out/regression.json" python -m pytest -p nodeid_report -p no:cacheprovider -q tests --junitxml="$out/regression.xml" > "$out/regression.log" 2>&1
r=$?
set -e
printf 'Feature exit=%s; regression exit=%s\n' "$f" "$r"
tail -n 3 "$out/feature.log"
tail -n 3 "$out/regression.log"
[[ "$f" -le 1 && "$r" -le 1 ]]
