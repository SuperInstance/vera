# Tutorial 10: Build a domain verifier adapter

## Goal

Replace the demonstration's exact-JSON predicate with a small, honestly scoped domain check.

## Example: bounded control command

Suppose an artifact must contain a numeric `throttle` in `[0, 1]`. A verifier can prove that bounded predicate without claiming trajectory safety.

```rust
use vera_core::{
    CandidateArtifact, CheckResult, DeterministicVerifier, OutcomeContract,
};

struct ThrottleBounds;

impl DeterministicVerifier for ThrottleBounds {
    fn name(&self) -> &str { "throttle_bounds" }

    fn version_hash(&self) -> &str { "throttle-bounds-v1" }

    fn verify(
        &self,
        _contract: &OutcomeContract,
        candidate: &CandidateArtifact,
    ) -> Result<CheckResult, String> {
        let throttle = candidate.payload["throttle"].as_f64();
        let passed = throttle.is_some_and(|v| v.is_finite() && (0.0..=1.0).contains(&v));
        Ok(CheckResult {
            check_name: self.name().into(),
            passed,
            diagnostics: format!("throttle={throttle:?}"),
            verifier_version_hash: self.version_hash().into(),
            claims: vec![], // Add a scoped AssuranceClaim in production.
            assumptions: vec![],
            actual_latency_ms: 0,
        })
    }
}
```

Register it with `Runtime`, add `throttle_bounds` to `mandatory_checks`, and make the plan's `Verify` step list the same check.

## Required design questions

Before calling the check useful, write down:

1. What exact predicate is proven?
2. What assumptions does it make about units and coordinate frames?
3. What sensor freshness is required?
4. What happens for missing, duplicate, or non-finite values?
5. What remains unverified—collision, dynamics, latency, actuator saturation, localization?
6. Is the verifier implementation deterministic in its actual environment?
7. Who reviews changes to the predicate?
8. Which test and incident evidence supports the operational envelope?

## Test strategy

At minimum include:

- lower and upper boundaries;
- just outside both boundaries;
- missing field;
- wrong type;
- NaN/infinity at the API boundary;
- malformed artifact;
- verifier timeout/resource exhaustion;
- valid artifact with stale assumptions;
- regression fixtures from incidents.

## Integration boundaries

- Use a hermetic sandbox where verifier replay is required.
- Enforce resource limits externally; a trait bound does not enforce them.
- Bind verifier identity and scope into provenance.
- Route verifier modifications through `VerifierChangeRequest` and independent review.
- Keep the physical fallback independent of this software check.

## Exercise

Add `Assumption` records for unit and sensor-freshness requirements, then add an `AssuranceClaim` whose scope is only `0 <= throttle <= 1`. Run all tests and the scenario suite. Confirm that no document describes the bounded throttle as a collision-free trajectory.

## Completion check

You should now be able to explain the difference between generating a candidate, proving a predicate, calibrating mean loss, authenticating evidence, replaying a decision, and establishing a domain safety case.

Next: `11-trajectory-regressions.md`.
