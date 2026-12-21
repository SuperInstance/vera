# Tutorial 02: Rejection, infeasibility, and fallback

## Goal

Learn the difference between three outcomes that are often incorrectly collapsed into “failure”:

1. A plan executes, but its artifact fails verification.
2. No plan satisfies the contract, so selection fails closed.
3. A domain fallback performs a separate safe action.

## Reject an invalid artifact

```bash
cargo run -p vera-cli -- demo --force-invalid \
  --ledger /tmp/vera-rejected.jsonl \
  --checkpoint /tmp/vera-rejected.checkpoint.json
```

Observed result:

```json
{
  "accepted": false,
  "rejection_reasons": ["failed mandatory check: exact_json"]
}
```

The mock generator emitted `value: 0` instead of `value: 42`. Selection succeeded and generation completed; only the artifact was rejected. The rejected decision is still useful evidence and remains ledger-compatible.

## Exercise hard-constraint rejection

```bash
cargo run -p vera-cli -- scenarios
```

Inspect these named scenarios:

- `infeasible_deadline_fails_closed`: predicted latency is 1,001 ms against a 1,000 ms deadline.
- `missing_risk_certificate_fails_closed`: a high-risk contract requires a certificate, but the plan has none.
- `unknown_resource_does_not_satisfy_hard_budget`: energy is unknown even though the contract imposes an energy ceiling.

The selector returns `PolicyError::NoFeasiblePlan`. It does not silently choose the “least bad” action.

## Why fallback is separate

A contract can request:

- `controlled_stop`;
- `safe_hold_state`;
- `abstain_with_diagnostics`;
- reversion to a previously verified artifact.

The reference repository records and models these choices. It does **not** implement a marine stop, industrial hold, or robot motion controller. Whether a fallback is safe depends on current physical state; an old verified artifact may be invalid under new conditions.

A production controller should treat the fallback as a separately verified execution path with its own timing and resource envelope.

## Suggested experiment

Edit `crates/vera-cli/src/scenarios.rs` so `too_slow.predicted.latency_ms` is exactly 1,000. The plan should become feasible. This demonstrates that the reference comparison is inclusive at the budget boundary.

Then set `max_memory_bytes` below the plan's predicted memory and observe rejection. Restore the file with `git restore` after the exercise.

## Key lesson

**Missing evidence, a failed check, and an infeasible plan are different events.** Preserve that distinction in logs and operator interfaces.
