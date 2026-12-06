# Phase 5 architecture

## Compatibility and generation modes

The existing `generate --provider rules --grammar types` and `--grammar
multi-module` paths retain their finite seeded grammar. They are not LLM
generation. Existing datasets, evidence and the Phase 4 release are immutable.

`--intelligent` enables evidence-based selection. With `--provider ollama` it
uses native Ollama structured JSON generation. `--provider hybrid` requests a
live feature first, followed by ranked diverse rule families excluding the
documented PrefixGroup overlap. Task manifests retain each task's actual
provider; the dataset is hybrid, not five LLM-generated tasks.

OpenAI and Anthropic adapters require explicit model selection, an appropriate
credential and `--allow-paid`. No external requests were authorized for this
phase. Their synthetic unit tests are not live validation. The previous
OpenAI-compatible transport remains available for legacy configurations, with
an added explicit paid-request guard.

## Open-ended pipeline

The live path reads the pinned AST inventory and relevant source excerpts. It
requests a structured proposal with problem, existing functionality, public API,
requirements, expected/boundary/error behavior, compatibility, difficulty,
examples and novelty justification. An additional model review resolves
contract ambiguity before freezing it. Human opportunity guidance, when used,
is part of the recorded request; it must not be confused with autonomous
discovery.

No existing rule family constrains the live public symbols or behavior. Scope
is deliberately bounded: one or two existing Click implementation modules,
new top-level functions/classes, safe imports and automatic public exports.
Existing definitions cannot be rewritten. Cross-module source specifications
are supported, but a schema/unit test alone is not a demonstrated cross-module
Harbor task.

The test author receives only the frozen contract and baseline context. The
initial reference author independently receives that contract and baseline,
without the generated tests. Both outputs undergo AST/scope checks. Generated
code is never imported on the host. A public API may be composed from Click
primitives without being semantically original.

## Semantic selection

`selection.py` extends Phase 4 comparisons with upstream test functions,
proposal-time contract/API/documentation ranking, configurable overlap and
dataset-duplicate thresholds, explicit reasons and deterministic candidate
ranking. `PrefixGroup` and renamed unique-prefix command contracts are rejected
against the AliasedGroup recipe. Rejection permits bounded alternative
proposals. Source references, signatures, hashes, scores and thresholds remain
in reports.

Scores are heuristic review signals, not novelty probabilities. Lexical
comparison can miss synonyms, AST shape ignores data flow, and the corpus does
not cover third-party extensions or live upstream. Unknown families still need
human contract and test review; their behavioral reports explicitly record
unmapped coverage dimensions.

## Provider lifecycle and budgets

`llm.py` implements explicit model identity, native JSON-schema requests,
strict JSON parsing, output-size limits, timeouts, bounded malformed-output
retries and a total request budget. Native local requests include configurable
context/output budgets and seed/temperature. Installed-model lookup never
pulls models. A conflicting loaded model is refused; the chosen model is
unloaded and checked before Docker execution.

Provenance records request/response content, the installed full digest,
response hash, provider timings/token counts where available, wall duration
and validation status. Credentials and authorization headers are excluded or
redacted. Official remote endpoints and loopback local endpoints are enforced;
redirects and environment proxies are disabled in the native adapter.

## Validation and repair

Existing Docker calibration derives actual feature/regression node IDs. A new
live reference receives an isolated Oracle preflight before Harbor. Only
behavioral implementation failures are automatically repairable; contract and
test source are frozen. The repair author receives structured failures and
pytest diagnostics. No generated or upstream tests are weakened. Every
attempt's patch, reports and test hash are retained. Bounded exhaustion or
infrastructure/collection/regression failure produces rejection, not acceptance.

Final acceptance still requires genuine Harbor NOP 0.0, Oracle 1.0, all required
regressions and network evidence. Mutation testing reuses Phase 4's scoped
operators and honest killed/survived/invalid classifications. It remains a
separate recorded quality measure, not a fabricated perfect-score gate.

## Portable evidence

The exporter additionally copies redacted run-level provider records and binds
the accepted contract, frozen independent tests and final reference additions
to recorded valid responses. Portable verification performs the same checks
without running generated code or following historical absolute paths.
Provenance is unsigned local evidence, not independent provider attestation.
The existing integrity inventory, raw-copy mapping, Harbor/reward checks,
mutation verification and exactly-five package requirement remain intact.
