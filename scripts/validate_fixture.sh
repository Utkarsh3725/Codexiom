#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ -f evidence/fixture_linux_baseline/regression.json ]] || { echo 'Run scripts/prepare_fixture.sh first'; exit 2; }
task=fixtures/integration-truncate-middle
harbor="$PWD/.venv/bin/harbor"
for agent in nop oracle; do
  "$harbor" run -p "$task" -a "$agent" -k 1 -n 1 -o "evidence/fixture_harbor/$agent" --no-delete -y
 done
