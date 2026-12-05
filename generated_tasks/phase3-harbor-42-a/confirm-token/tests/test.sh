#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
python /tests/network_guard.py /logs/verifier/network.json
bash /tests/run_suite.sh /logs/verifier
python /tests/compute_reward.py /tests /logs/verifier
