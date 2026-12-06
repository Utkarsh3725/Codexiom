# Technical limitations and disclosure

Runtime generation uses a finite deterministic rules grammar, not a live LLM.
Development assistance: Codex (GPT-6), plus the prior Claude Code/ChatGPT work
attributed in the source project. No paid API is required to verify this bundle.

The five packages are opt-in features against pallets/click at
cf19179e8e2fd54c601378cec9e0d21bb12b6fb1. Similarity reports are heuristic review
evidence, not proof of semantic novelty. In particular, PrefixGroup overlaps
with Click's documented AliasedGroup recipe. Other families compose existing
Click primitives into additional policies. No live upstream or ecosystem-wide
novelty claim is made.

Mutation testing is bounded and single-site. Potential equivalence is a review
hint within survivors; all survivors remain in the mutation score denominator.
Invalid/infrastructure executions never count as detections. Stress tests are
excluded by the upstream default configuration. Base image tags and the build
backend dependency range are not fully digest-pinned. Building images may need
network/package registries; generated test execution has no network dependency.

Checksums detect changes relative to this bundle, not malicious coordinated
replacement of both artifacts and checksums. They are not digital signatures.
Reports are produced inside test containers and are not cryptographic attestation
against adversarial generated Python. Static import checks are not a sandbox.
Docker, local tools and the host are trusted; live model generation remains
unverified. No Docker socket, credentials, privileged mode or host networking is
mounted/passed to generated execution. Only task-specific evidence mounts write
to the host. The baseline clone is never modified.

`evidence/raw/` contains byte-preserved historical records, including original
absolute host paths and timestamps. Those strings are provenance only, never
followed by portable verification. `dataset_manifest.json` and
`evidence/normalized/` are explicitly normalized copies using bundle-relative
paths. Original repository evidence was not edited. Caches, virtual environments,
worktrees, credentials and unrelated repository files are excluded.
