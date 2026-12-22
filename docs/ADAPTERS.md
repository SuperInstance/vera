# Production adapter boundaries

The following interfaces require real implementations and validation before VERA can leave the reference environment.

## Domain assurance adapter

Implement `DeterministicVerifier` with versioned predicates, assumptions, evidence hashes, and resource limits. Use a hermetic execution environment where bit-for-bit verifier replay is required. A domain safety case must determine mandatory checks and fallback behavior.

## Generator adapter

Implement `CandidateGenerator` for local runtimes or remote teachers. Preserve model and configuration hashes, bound output bytes, enforce cancellation, and treat all output as untrusted. Do not label a cloud response verified before local evaluation.

## Jetson telemetry adapter

Supply measured cold/warm load curves, effective bandwidth, memory high-water marks, energy, temperature, and partition placement. Preserve the distinction between mapping pages and loading bytes. Hard budgets require conservative predictions and admission control; instantaneous telemetry is not a worst-case guarantee.

## Residency adapter

Map `ArtifactResidency` transitions to actual runtime operations. Honor generations and leases, handle partial loads and corruption, and make eviction atomic with respect to in-flight work. MIG partition identity is an attribute, not a lifecycle state.

## Cloud adapter

Implement contract-aware authorization, redaction, timeouts, retries with idempotency, bounded payloads, schema validation, usage accounting, and disconnected fallback. Model identifiers, endpoints, prices, and cache behavior are configuration—not architectural invariants.

## Key and checkpoint adapter

Replace the CLI's fixed demonstration key. Provide protected key custody, rotation, revocation, and independently retained checkpoints. Decide how monotonic sequence state is protected against rollback.

## Real-time safety adapter

Provide an independent reflex/safety controller with bounded execution, preallocated resources, overload behavior, and a domain-specific schedulability argument. The asynchronous Rust runtime and virtual queues are not substitutes for this adapter.

## Learning adapter

Keep training offline. Preserve evidence origins and capsule versions in datasets, use held-out evaluation and fresh calibration, deploy through shadow/canary states, and retain immediate rollback. Do not train directly on unreviewed cloud judgments presented as physical truth.

## Trajectory enforcement adapter

Define a versioned event vocabulary, authoritative sequence source, timestamp semantics, correlation identifiers, capture-completeness evidence, and action-path interception where prevention is required. The Python auditor can evaluate a prefix or retained trace, but a production side-effect guard must evaluate before the action and have an independently tested fail-closed path. Treat first contract violation as triage evidence until its relationship to safe rollback is validated.

## Telemetry and calibration adapter

Pin OpenTelemetry instrumentation and GenAI convention versions, test golden spans, disable content capture by default, and mark sampled traces incomplete for final audits. For stratified calibration, define groups before outcome inspection, preserve group labels and sample sizes, recalibrate after assessed shift, and fail closed for unknown groups. See `OPENTELEMETRY.md` and `GUARANTEES.md`.
