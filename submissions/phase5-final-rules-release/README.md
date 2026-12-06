# Codexiom portable submission

Exactly five validated tasks from `phase5-final-rules`. Baseline: `https://github.com/pallets/click`
at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Runtime provider: rules; model: None.

## Verify without executing generated code

Requires Python 3.12+; no third-party dependencies or network access:

```bash
python3 verify.py
```

The verifier checks every file checksum, original-copy hashes, task metadata,
calibration node IDs, raw Harbor job/trial rewards, network evidence and mutation
outcomes. Absolute paths in raw records are never followed.

## Reproduce actual execution

Use an isolated environment with Harbor 0.25.x installed and Docker running.
Builds may access package registries; task execution is isolated from networking.
The output directory must not exist and must be outside this bundle:

```bash
python3 reproduce.py --output ../codexiom-reproduction --mutants 10
```

For a single-task smoke reproduction, add `--task confirm_token` and optionally
use `--mutants 1`. Output consists of new, genuine Harbor and Docker reports;
the exported raw records are retained unchanged. No baseline clone is needed:
each package includes its commit-verified source archive.

See LIMITATIONS.md for novelty caveats, security trust boundaries, non-digest-pinned
build dependencies, bounded mutation coverage and AI development disclosure.
`evidence/raw` is byte-preserved provenance; `dataset_manifest.json` and
`evidence/normalized` are clearly labeled normalized metadata.
