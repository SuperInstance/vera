# Playtest and documentation process

## Purpose

This log records how the executable examples and tutorials were derived. Documentation was based on reproduced behavior rather than desired behavior. Negative checks were considered successful only when the tool rejected the expected invalid condition.

## Environment

- Architecture: x86_64 Linux development host.
- Rust used during extended validation: stable 1.100.1.
- Python: 3.12.12.
- NumPy: 2.2.5.
- No Jetson AGX Thor, CUDA runtime, robot, cloud provider, or physical sensor was used.

All performance, hardware, physical-safety, and cloud behaviors remain outside these tests.

## Baseline validation

The initial reference implementation was exercised through unit tests and a CLI demo. The first complete baseline run passed 12 Rust tests and 8 Python tests. An exact-JSON artifact was accepted, decision replay returned `local-mock`, and a signed checkpoint matched the ledger head.

An important implementation defect was found during baseline development: ordinary JSON serialization converted nested NaN and infinity values to `null`. A formatter-only correction did not intercept that behavior. Canonicalization was rebuilt around a typed intermediate representation that rejects non-finite floats recursively before JSON encoding. Tests now cover nested non-finite values.

## Exploratory runtime tests

| Experiment | Procedure | Observed result |
|---|---|---|
| Accepted execution | Run the default demo | Exact artifact accepted; scoped claim emitted |
| Repeated append | Run the demo twice against the same files | Two valid entries; checkpoint sequence 2 |
| Decision replay | Replay sequence 0 | Replayed and selected IDs both `local-mock` |
| Invalid artifact | Run with `--force-invalid` after adding the option | `accepted: false`; mandatory `exact_json` failure recorded |
| Deadline infeasibility | Offer 1,001 ms against 1,000 ms | `NoFeasiblePlan` |
| Missing risk certificate | Require a certificate on a high-risk plan without one | `NoFeasiblePlan` |
| Matching certificate | Bind synthetic certificate to active capsule and risk class | Plan feasible; artifact accepted |
| Cloud prohibition | Offer lower-predicted-loss cloud plan under `forbidden` | Local plan selected; cloud rejection reason logged |
| Risk-aware exploration | Use epsilon 1 and draw 0.9 | Low risk selects B; high risk deterministically selects A |
| Unknown hard-budget resource | Remove energy prediction under an energy ceiling | Plan rejected |
| Residency lease | Attempt eviction with an outstanding lease | Rejected; eviction succeeds after release |
| Verifier self-review | Author attempts to approve verifier change | Independent-review error |
| Forged assurance consistency | Modify report contract hash | Report validation rejects it |

The eleven named cross-component cases are available through:

```bash
cargo run -p vera-cli -- scenarios
```

Observed result: 11 of 11 passed.

## Tampering and truncation tests

### Modification

A script changed the first record's contract goal without changing its recorded hash. Verification rejected the resulting ledger.

### Suffix truncation

A two-entry ledger was reduced to one entry while retaining the original checkpoint. Verification rejected it because checkpoint sequence and head no longer matched.

### Key substitution discovery

An exploratory test replaced the checkpoint public key and generated a valid signature with the replacement key. The first external signing attempt failed because it used struct declaration order rather than VERA's canonical sorted-key JSON. After correcting the external canonicalization:

- embedded-key self-consistency verification accepted the replacement signature;
- this demonstrated that self-consistency did not authenticate the signer;
- trusted-key pinning was added;
- the substituted signer then failed trusted-key verification as expected.

This discovery is now both a Rust regression test and a CLI tutorial.

## Statistical playtests

### Estimator mechanics

Command:

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.tutorials
```

Observed absolute error with seed 42:

| Samples | DM | IPS | DR |
|---:|---:|---:|---:|
| 1,000 | 0.000917 | 0.022155 | 0.018983 |
| 5,000 | 0.000160 | 0.013100 | 0.002648 |
| 20,000 | 0.000076 | 0.004861 | 0.006781 |
| 50,000 | 0.000095 | 0.007138 | 0.006087 |

Interpretation: the direct model was favored by the deliberately oracle-plus-noise setup. The results were not used to claim universal estimator superiority or monotonic convergence.

### Finite-sample calibration

Using independent synthetic outcomes with expected unsafe rate 0.02, `alpha = 0.05`, and `delta = 0.05`:

| Samples | Outcome |
|---:|---|
| 20 | Fail closed |
| 200 | Fail closed |
| 2,000 | Certificate, threshold 0.8, upper bound about 0.0487 |
| 10,000 | Certificate, threshold 1.0, upper bound about 0.0396 |

The examples preserve the small-sample refusals rather than tuning them away.

### Audit allocation

For scores `[100, 1, 1, 1]` and one rare plus three common states, the observed mixture assigned approximately:

```text
0.829612, 0.056796, 0.056796, 0.056796
```

All states retained support. Weight caps were demonstrated and documented as bias-introducing.

### Virtual queue

With service budget 2 and overload arrivals 5:

```text
Overload: 3, 6, 9, 12
Recovery with zero arrivals: 10, 8, 6, 4, 2
```

This behavior motivated a tutorial on admission control and the difference between average-budget recovery and hard deadlines.

## Improvements made after playtesting

- Added trusted-signer verification distinct from embedded-key self-consistency.
- Added `PolicyChoice.rejected_plans` with deterministic reasons.
- Upgraded decision records to `vera.decision.v2`.
- Added assurance-report recomputation during decision-record validation.
- Added stricter feasible/rejected set and candidate/report consistency checks.
- Added forced-invalid, scenario, replay, and trusted-key CLI paths.
- Added eleven cross-component scenarios.
- Added non-destructive tamper/truncate fixtures and an all-examples script.
- Added reproducible statistical tutorial experiments and regression tests.
- Added tested plan, contract, capsule, and certificate fixtures.
- Expanded operator, security, migration, and educational documentation.

## Native-informed residency and release hardening

An adversarial lease review found that the original count-only residency model could not distinguish two clones of one lease from two independent leases. Releasing the same clone twice could therefore decrement the count for another outstanding lease. The model now issues unique lease IDs, tracks the active set, rejects duplicate/foreign/stale releases, and keeps eviction blocked until every issued ID has been released. A regression test holds two leases, double-releases the first, verifies that one lease remains, and confirms that eviction stays blocked until the second is released.

The refined local tree passed formatting, strict Clippy, 18 Rust tests, 9 Python tests, all 11 scenarios, all executable examples and expected-negative checks, schema validation, statistical tutorials, locked source installation, and the installed-binary scenario run. Local Markdown validation covered 26 documents. After documentation staging moved from the mounted workspace to a fresh local temporary directory, three consecutive strict builds passed and produced 27 HTML pages.

Registry diagnostics deliberately stopped short of publication. Package file-list inspection passed for all five crates. The dependency-free core package assembled with 12 files, but dependent package assembly stopped because `vera-core = "^0.2.0"` resolved only to the unrelated registry project's `0.3.0`. This confirmed that path builds and package-list inspection are not substitutes for ordered registry dry runs. License, package names, publication enablement, and permanent publication remain separate owner-authorized decisions.

## Trajectory and stratified-risk research preview — 2026-12-23

The runtime-assurance additions were exercised on x86_64 Linux with Rust 1.85.0, Python 3.12.12, NumPy 2.2.5, jsonschema 4.25.1, and MkDocs 1.6.1. No production agent, cloud exporter, physical system, or learned anomaly detector was used.

The trajectory playtests covered a safe complete trace, missing and mismatched correlated approvals, verification before acceptance, retry ceilings, contiguous forbidden sequences, warnings, malformed order, duplicate IDs, deadlines, activity after terminal, empty and non-terminal prefixes, tampered expectations, and nested payload projection. The safe audit passed. The missing-approval audit exited 1 at `incident-2` with `approval-before-external-write`; freezing omitted the synthetic prompt, dummy credential, and unrelated tool output; replay reproduced the expected failure and projected trace hash.

The statistical playtests constructed separate routine and external-write groups, which received thresholds 1.0 and 0.5 with 0.05 allocated to each group. A second synthetic example containing 10,000 safe rows and 100 unsafe minority rows passed pooled calibration at upper mean loss 0.02057757012443514 but correctly returned no stratified certificate. Unknown groups returned no threshold. These are executable mechanics tests, not field calibration results.

Review corrected several concrete issues before acceptance: an invalid test fixture that accidentally violated event ordering, deadline localization now identifies the first crossing event, empty live prefixes remain incomplete, scalar/multidimensional calibration inputs are rejected, and parent/child projection overlaps fail rather than retaining excess payload.

Final validation passed formatting, strict Clippy, 18 Rust tests, 24 Python tests, all 11 scenarios, all executable examples and expected-negative checks, nine schema/document pairs, local links in 31 Markdown documents, and a strict documentation build producing 32 HTML pages.

## Production field-lab program — 2026-12-23

The productionization scaffold was exercised on x86_64 Linux with Rust 1.100.1, Python 3.12.12, NumPy 2.2.5, jsonschema 4.25.1, and MkDocs 1.6.1. No Jetson, OCI tenancy, WSL instance, native Windows host, physical actuator, production credential, or cloud resource was used. The platform runbooks are therefore experiment assignments, not observed compatibility or production claims.

The catalog contains 28 experiments, of which seven safe automatic baselines were run through the public `field_lab/run.py` entry point. Inventory, locked Rust tests, Python tests, scenarios, all examples, schema validation, local links, and strict documentation each produced a schema-valid passing report. A separate native-Windows applicability check produced a blocked Bash-example report without executing a command. Synthesis over all seven reports preserved environment scope and recommended four generic adapter experiments plus four new-platform baselines, with no Jetson/OCI/WSL/Windows-specific experiment unlocked by the generic host.

Adversarial orchestration tests caught and corrected direct-script import failure, historical dependency passes unlocking downstream work after a newer failure, and generic results leaking into platform-specific recommendations. The final implementation also rejects duplicate report IDs, ambiguous environment-label platform changes, missing dependencies, and unsupported platform execution while retaining fail/blocked evidence. Privacy tests verify that selected environment-variable values are not collected.

Final integrated validation passed formatting, strict Clippy, 18 Rust tests, 24 policy-lab Python tests, 13 field-lab tests, all 11 scenarios, all executable examples and expected-negative checks, 12 schema/document pairs, local links in 42 Markdown documents, and a strict documentation build producing 40 HTML pages. `git diff --check` passed. These results establish the field-lab mechanics on one development host only; every platform-specific production question remains open until its corresponding field evidence exists.

## Final verification method

The release process runs formatting, strict Clippy, all Rust and Python tests, all scenarios, repeated demo append, trusted-key verification, replay, forced rejection, expected-negative ledger and trajectory checks, schema/example parsing, package-content inspection, dependency-free package assembly, strict documentation builds, and archive integrity verification.

## Documentation rule

A tutorial may describe a behavior as observed only if it was run successfully or an expected rejection was reproduced. Unimplemented production integrations remain adapter boundaries. Hardware metrics are not inferred from host tests.
