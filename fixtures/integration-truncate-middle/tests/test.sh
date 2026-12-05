#!/bin/bash
set -euo pipefail
bash /tests/run_suite.sh /logs/verifier
python /tests/compute_reward.py /tests /logs/verifier
