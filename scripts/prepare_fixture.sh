#!/bin/bash
# Recalibrate manifests on the actual Linux image, not the macOS test run.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
task="$root/fixtures/integration-truncate-middle"
out="$root/evidence/fixture_linux_baseline"
base=cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
[[ "$(git -C repositories/click rev-parse HEAD)" == "$base" ]]
[[ -z "$(git -C repositories/click status --porcelain --untracked-files=no)" ]]
# Rebuild the archive from the actual commit (never from working tree files).
git -C repositories/click archive --format=tar --prefix=click/ "$base" > "$task/environment/click-baseline.tar"
mkdir -p "$out"
docker build -t codexiom-fixture:baseline "$task/environment"
docker run --rm --network none --mount "type=bind,source=$task/tests,target=/tests,readonly" --mount "type=bind,source=$out,target=/evidence" codexiom-fixture:baseline bash /tests/run_suite.sh /evidence
"$root/.venv/bin/python" - "$task/tests" "$out" <<'PY'
import json, sys
from pathlib import Path
p, out = map(Path, sys.argv[1:])
f = json.loads((out/'feature.json').read_text())
r = json.loads((out/'regression.json').read_text())
assert f['exit_code'] == 1 and not f['collection_errors']
assert len(f['outcomes']) == 14 and set(f['outcomes'].values()) == {'fail'}, 'Expected all 14 feature tests to fail on baseline'
assert r['exit_code'] == 0 and not r['collection_errors'], 'Baseline regression suite failed'
assert all(v in ('pass', 'skip', 'xfail') for v in r['outcomes'].values())
for name, ids in [('fail_to_pass', sorted(f['outcomes'])), ('pass_to_pass', sorted(i for i,v in r['outcomes'].items() if v=='pass'))]:
    assert ids
    (p/(name+'.json')).write_text(json.dumps(ids, indent=2)+'\n')
    print(f'{name}: {len(ids)} actual pytest node IDs')
PY
