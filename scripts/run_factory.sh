#!/bin/bash
# Run without reinstalling Harbor or modifying Anaconda base.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
[[ -x "$root/.venv/bin/python" ]] || { echo 'Activate or restore the project .venv first'; exit 2; }
export PYTHONPATH="$root/src${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "$root/.venv/bin/python" -m codexiom "$@"
