# Phase 5 security and integrity review

## Preserved execution boundary

Generated source and tests are parsed, never imported or executed on the host.
Task construction retains the pinned Git archive and existing source-only diff
scope. Native generation is more restrictive: only new definitions in one or
two approved existing modules, with factory-generated public exports. Existing
module definitions and conflicting global bindings cannot be replaced.

Docker calibration, preflight and mutations use network none, all capabilities
dropped, no-new-privileges, 2 GiB memory, 2 CPUs and a 256 PID limit. Harbor retains
the validated Compose isolation configuration and in-container network guard.
There is no Docker socket, host networking, credential mount or privileged mode.
No unrelated container is stopped or removed. Baseline inspection and archiving
remain read-only; the full HEAD and tracked cleanliness checks are retained.

## Provider boundary

The native Ollama adapter accepts only loopback HTTP endpoints, checks installed
models, never pulls a model and refuses a conflicting loaded model. Remote
adapters use fixed official HTTPS endpoints, require explicit paid-request
authorization and do not treat ChatGPT/Codex subscriptions as API credentials.
Redirects and environment proxies are disabled. Credentials are absent from
request provenance and redacted from recorded content. The legacy remote entry
point also now requires explicit paid-request authorization.

JSON is parsed strictly (duplicate keys and non-finite constants rejected).
Native schemas constrain proposal fields and array sizes. AST checks restrict
imports, dynamic execution, file/environment access, wildcard imports and
introspection. Limited literal `getattr(click, "PublicName")` is permitted in
tests to support lazy missing-API checks. These checks are defense in depth,
not a Python sandbox or a proof of benign code. Model output remains untrusted.

## Acceptance and provenance

All old reward, collection, node-ID, regression, network and raw Harbor gates
remain. Preflight success cannot substitute for Harbor success. Infrastructure
failures and invalid mutants are not detections. Mutation survivors remain in
their denominator, including those reviewed as potentially equivalent.

New run paths and export destinations must not exist. Existing path traversal,
symlink, regular-file, inventory and credential-pattern checks remain. Raw old
evidence is never normalized in place. Provider responses, failed attempts,
patch copies and frozen test hashes are retained in new evidence directories.
Portable verification binds live task artifacts to their recorded responses;
it does not execute them or follow original absolute host paths.

## Remaining boundaries

Containers and local tools are trusted. In-container reports are not
cryptographic attestation against adversarial generated Python. Checksums and
local model-response records are unsigned; coordinated malicious replacement
is outside their integrity guarantee. Pattern-based credential redaction is
not proof that arbitrary text contains no secret.

The historical cached validation image inspected during Phase 5 is
`codexiom-factory@sha256:c361b786c65e9c911718a264d72926d1ea64f3c58eabef6f6b2779fd63089cc4`
on linux/arm64. The original build resolved `python:3.12-slim` to
`sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`.
pytest is pinned to 9.2.0; flit_core remains `>=3.11,<4`, and apt packages are
not version-pinned. These observations do not make a future image build fully
reproducible. Image/dependency changes were deferred to protect the working
submission; task execution remains network-isolated even when builds need
registries. No new mandatory paid dependencies or models were introduced.
