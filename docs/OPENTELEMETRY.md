# OpenTelemetry interoperability

## Division of responsibility

OpenTelemetry and compatible backends provide telemetry transport, correlation, storage, and exploration. VERA provides contracts, acceptance evidence, policy decisions, risk semantics, and replayable records. An observed tool call is not automatically an authorized tool call; a completed span is not a passed verifier.

VERA does not currently include a live OTLP exporter. This document is an adapter contract, not a deployment claim.

## Version pinning

The GenAI conventions live in [`open-telemetry/semantic-conventions-genai`](https://github.com/open-telemetry/semantic-conventions-genai). An adapter should:

1. pin exact instrumentation, collector, and semantic-convention versions or commits;
2. record the applicable schema URL on emitted telemetry where supported;
3. keep VERA-owned attributes in the `vera.*` namespace rather than depending on unstable names for evidence semantics;
4. add golden-span tests for required keys, types, and removed legacy keys;
5. review convention changes before upgrades rather than silently following a moving branch.

Do not interpret successful export as proof that a backend preserved every field or that a dashboard query uses the same convention version.

## Suggested VERA-owned attributes

The following names are an integration proposal, not OpenTelemetry standard attributes:

| Attribute | Meaning |
|---|---|
| `vera.contract.id` | Contract identifier |
| `vera.contract.schema_version` | Contract encoding version |
| `vera.contract.hash` | Canonical contract content hash |
| `vera.capsule.hash` | Version bound into execution and calibration |
| `vera.risk.class` | Contract risk class |
| `vera.risk.alpha` | Mean-loss target, when applicable |
| `vera.risk.delta` | Uncertainty allocation, when applicable |
| `vera.risk.upper_mean_loss` | Certified upper mean loss, not per-task risk |
| `vera.assurance.accepted` | Derived acceptance decision |
| `vera.decision.sequence` | Ledger sequence for the decision |
| `vera.ledger.entry_hash` | Retained decision-entry hash |
| `vera.ledger.previous_hash` | Hash-chain link |
| `vera.trajectory.contract_id` | Trajectory contract identifier |
| `vera.trajectory.contract_version` | Trajectory contract version |
| `vera.trajectory.status` | `pass`, `fail`, or `incomplete` |
| `vera.trajectory.first_violation_rule` | First deterministic blocking rule |
| `vera.trajectory.trace_hash` | Hash of the exact audited event projection |
| `vera.trajectory.event_count` | Number of retained audited events |

Hashes, contract IDs, and incident IDs are high-cardinality debugging attributes. Do not use them as metric dimensions. Put only bounded, operationally necessary dimensions on metrics.

## Span mapping

| Operation | Telemetry shape | VERA evidence to attach |
|---|---|---|
| Agent or workflow run | Parent internal span, using the pinned GenAI convention where applicable | Contract/capsule identity and final assurance status |
| Model generation | GenAI client span | Candidate and generator version hashes; no prompt body by default |
| Tool execution | Tool span using the pinned convention | Plan/step identity and correlation hashes; authorization verdict separately |
| Deterministic verification | Internal child span | Predicate IDs, scope, verifier version, pass/fail, assumptions |
| Policy selection | Internal span or event | Selected plan, complete propensities where used, rejected-plan reasons |
| Trajectory audit | Internal span | Audit status, first violation, trace hash, event count |
| Ledger commit/export | Internal span | Sequence, entry hash, previous hash, checkpoint identity |

A VERA adapter may link related spans with the existing trace context, but ledger sequence and content hashes remain necessary evidence fields. Trace IDs are not substitutes for VERA identities.

## Converting telemetry into trajectory events

An OTLP-to-trajectory adapter must construct the strict VERA event model explicitly:

- assign a unique `event_id` and strictly increasing `sequence` from an authoritative ordered source;
- convert timestamps to integer Unix milliseconds without reordering events to hide clock inconsistencies;
- map the operation to a reviewed `kind` vocabulary;
- copy only required fields into a JSON object `payload`;
- record exporter, instrumentation, schema, and adapter versions outside the projected regression when possible;
- represent sampling, export gaps, and parse failures as incomplete evidence.

Never silently sort out-of-order spans, invent missing approval events, or treat a sampled trace as a complete final audit. If completeness cannot be established, the strongest honest result is `incomplete` or an adapter error—not `pass`.

## Privacy defaults

Prompt, response, tool argument, and result bodies can contain secrets or personal data. Keep content capture off unless a separate review enables it. Prefer VERA content hashes and contract-referenced scalar fields over message bodies.

`vera-trace freeze` minimizes payload retention, but it is not anonymization. Review retained IDs, timestamps, hashes, and contract literals before export or publication. Observability sampling must not be used as a privacy control for a separate full-fidelity evidence ledger.

## Minimum adapter tests

1. Golden spans match the pinned semantic-convention and VERA attribute contract.
2. Prompt and response bodies are absent under the default configuration.
3. Out-of-order, duplicate, and missing events are rejected or marked incomplete.
4. A sampled trace cannot produce a passing final trajectory audit.
5. Verification failure and policy rejection remain visible even when the model call itself succeeds.
6. Ledger hashes and trusted-checkpoint verification remain independent of the telemetry backend.
