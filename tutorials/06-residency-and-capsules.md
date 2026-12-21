# Tutorial 06: Residency and reversible Skill Capsules

## Goal

Exercise two lifecycle models that prevent common adaptation and memory-management errors.

## Artifact residency

```bash
cargo run -p vera-cli -- scenarios
```

The `residency_lease_blocks_then_permits_eviction` scenario performs:

```text
ColdOnNvme -> Loading -> Resident
                         |
                         +-- acquire lease
                         +-- eviction attempt: rejected
                         +-- release lease
                         v
                       Evicting -> ColdOnNvme
```

### Why generation and leases matter

- A generation prevents a stale asynchronous load completion from being accepted after state changed.
- A lease prevents memory from being unmapped while work still references it.
- `pinned` and `partition_id` are attributes, not lifecycle states.
- `Quarantined` separates a corrupt or failed artifact from normal cold storage.

These are correctness rules, not measurements of NVMe or Jetson latency.

## Capsule lifecycle

The `verifier_change_requires_independent_review` scenario performs:

```text
Draft -> ShadowReplay
author self-review -> rejected
independent review -> Canary -> Active
```

A `VerifierChangeRequest` is deliberately different from a `Capability` capsule. Otherwise, a learning system could improve its apparent score by weakening the checks used to grade it.

## Fixture

Inspect `examples/capsules/verifier-change-v1.json`. Its evaluation evidence has origin `deterministic_recheck`. The example capability capsule instead uses `simulation`, keeping those evidence origins visible.

## Promotion checklist for a real deployment

1. Verify artifact hashes and signatures.
2. Confirm author and reviewer identities.
3. Freeze the evaluation policy.
4. Run old and new regression suites.
5. Reject synthetic labels presented as physical observations.
6. Recalibrate statistical acceptance for the new version.
7. Run shadow and canary stages with resource limits.
8. Retain a working previous version and test rollback.
9. Monitor post-promotion incidents and tail latency.
10. Quarantine rather than silently continuing after failed invariants.

## Exercise

Attempt to call `approve_canary("author")` in the scenario after independent approval and inspect the lifecycle. Add a test proving that a `Draft` capsule cannot jump directly to `Active`.

## Key lesson

Adaptation is not only a weight update. It is a versioned change to capability, evaluation, resource use, and assurance—and each part needs its own evidence.
