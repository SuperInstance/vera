# vera-runtime

VERA's reference execution runtime with explicit generator/verifier registration, scoped acceptance, artifact residency leases, and reversible Skill Capsule lifecycle controls.

The mock executor and deterministic JSON verifier are educational adapters. Artifact leases use unique IDs so duplicate release cannot hide another active lease. The crate is not a realtime scheduler, hardware controller, sandbox, or production resource governor.

See the [architecture](https://github.com/SuperInstance/vera/blob/main/docs/ARCHITECTURE.md) and [residency and capsule tutorial](https://github.com/SuperInstance/vera/blob/main/tutorials/06-residency-and-capsules.md).

The source is currently marked `UNLICENSED`, and publication is disabled pending owner decisions.
