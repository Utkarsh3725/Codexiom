# Pinned baseline

- Repository: https://github.com/pallets/click
- Release: 8.5.1
- Commit: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- License: BSD-3-Clause (upstream `LICENSE.txt` retained in the Git archive)
- Participant macOS default suite: 2,433 passed, 25 skipped, 1 xfailed, 31,000 stress tests deselected, exit 0.
- Participant Linux fixture baseline/Oracle suites: 2,434 passed, 24 skipped, 1 xfailed, no unexpected failures. The Linux fixture was calibrated in Docker using real pytest node IDs.
- The upstream `pyproject.toml` default excludes tests marked `stress`. Those 31,000 stress tests have not been verified; never claim they passed.
- The fixture and all candidates use the same clean Git commit archive. `git get-tar-commit-id` validates the embedded commit inside the Docker build.

The supplied Phase 2 snapshot contains actual Harbor fixture job reports from 2026-12-06 01:30 IST: NOP 0.0 (0/14 feature tests pass) and Oracle 1.0 (14/14 pass), both with no regression failures or trial exceptions. This evidence is for the integration fixture only.
