# Migration from reference 0.1.0 to 0.2.0

## Summary

Release 0.2.0 expands executable playtesting, signer authentication, assurance validation, diagnostics, examples, and tutorials. It also introduces a deliberate decision-record schema change.

## Decision records

`DecisionRecord.schema_version` is now `vera.decision.v2`.

`PolicyChoice` adds:

```rust
pub rejected_plans: BTreeMap<String, String>
```

The field records offers rejected before selection and their reasons. Version 1 records did not contain this field and are not accepted as version 2 records.

To preserve an old ledger, retain the 0.1.0 reader and original checkpoints, validate the old evidence with that release, and perform a separately reviewed export. This release does not silently rehash or claim automatic migration of historical evidence.

## Assurance validation

`DecisionRecord::validate` now requires an assurance report to have its candidate and calls `AssuranceReport::validate_for`. The report is recomputed against its contract, candidate, checks, provenance, certificate, and telemetry.

Applications that constructed reports field-by-field should use `AssuranceReport::evaluate` instead.

## Checkpoint verification

Existing method:

```rust
checkpoint.verify()?
```

This now has explicitly documented **self-consistency-only** semantics.

For signer authentication, use:

```rust
checkpoint.verify_with_trusted_key(&trusted_key)?
```

or the CLI:

```bash
vera verify-ledger --ledger ledger.jsonl --checkpoint checkpoint.json --trusted-key HEX_KEY
```

No checkpoint payload format change was required.

## CLI

New or extended commands:

- `demo --force-invalid` produces a rejected artifact.
- `scenarios` runs eleven named architecture/failure cases.
- `verify-ledger --trusted-key` authenticates the signer.
- `replay --ledger --sequence` reproduces a policy choice.

`demo` now also prints rejection reasons and the demonstration public key.

## Policy behavior

The core feasibility and pricing behavior is unchanged, but rejected offers now remain visible in `PolicyChoice`. Decision-record validation additionally checks that feasible and rejected sets are consistent with the offers.

## Version metadata

Rust crates and `vera-policy-lab` are version 0.2.0. The educational architecture is labeled VERA v2.2.

## Documentation

The expanded README, ten tutorials, example collection, and playtest log are part of the release. Start with `examples/run_all.sh` to exercise new behavior after upgrading.

## Unreleased residency-state hardening

`ArtifactResidency` now stores unique active lease IDs rather than only a count, and `ArtifactLease` adds `lease_id`. Existing code that only acquires, releases, and inspects leases retains its general flow. Code constructing an `ArtifactLease` field-by-field must supply the ID issued by `acquire_lease`; fabricated IDs are rejected.

The serialized residency representation changes. Older snapshots containing only a lease count do not silently deserialize into the new state. Reconcile outstanding work and rehydrate artifact residency through explicit adapter logic rather than treating missing lease IDs as zero outstanding leases. This fail-closed migration is intentional: double-releasing a cloned lease must not authorize eviction while another lease remains active.
