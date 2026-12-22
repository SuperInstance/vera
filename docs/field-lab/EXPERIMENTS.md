# Experiment design and known-unknowns

## Why experiments instead of a feature checklist

Production readiness is not the number of adapters or documents. It is the set of critical claims that remain untested. Each field-lab experiment begins with a question whose answer could be **no**, records the environment and source state, and preserves inconvenient outcomes.

The machine-readable source of truth is `field_lab/experiment_catalog.json`. This guide explains how to use and extend it.

## Result meanings

| Status | Meaning | May unlock dependent work? |
|---|---|---|
| `pass` | Every declared success criterion was observed in this environment and repository state | Yes, only locally and within scope |
| `fail` | An executed check contradicted a criterion | No; reproduce and diagnose first |
| `blocked` | A dependency or platform capability was unavailable | No; do not relabel as skipped success |
| `error` | The experiment itself failed, including timeout | No; repair the harness or record the operational defect |
| `inconclusive` | Evidence was insufficient or ambiguous | No; collect the missing evidence |

A failure is valuable when it is reproducible and becomes a regression. A blocked native-Windows Bash example is more honest than a silently reduced example suite.

## Cross-platform question map

| Known-unknown | First experiment | Production gate |
|---|---|---|
| Does the public source reproduce here? | `environment.inventory`, `build.rust-tests`, `build.python-tests` | Reproducible host |
| Can denied actions be stopped before a side effect? | `adapter.pre-action-gate` | Adapter pilot |
| What happens to evidence on interruption or competing writes? | `ledger.crash-consistency`, `ledger.concurrent-writers` | Adapter pilot |
| Can signer trust survive substitution, rotation, and revocation? | `keys.trusted-signer` | Adapter pilot |
| Can incomplete capture masquerade as a final pass? | `telemetry.capture-completeness` | Adapter pilot |
| What invalidates old calibration after shift? | `risk.shift-response` | Controlled production |
| Are resource measurements real and correctly scoped? | Platform resource experiments | Adapter pilot |
| Can independent evidence be restored after failure? | Platform retention and restore experiments | Controlled production |
| Can improvement occur without self-approval? | Independent review plus capsule-specific reruns | Continuous evidence |

## Platform additions

### Jetson Thor

- `jetson.resource-telemetry` establishes what tegrastats, hwmon, OS counters, and workload markers actually measure.
- `jetson.residency-truth` compares software residency states with measured allocation and page behavior.
- `jetson.thermal-soak` measures sustained behavior under owner-approved stopping conditions.
- `jetson.power-interruption` is destructive research on disposable storage only; process-kill results are not power-loss results.

### Oracle Cloud Infrastructure

- `oci.kms-signer` addresses algorithm versioning, least privilege, rotation, revocation, and the difference between key custody and signer trust.
- `oci.checkpoint-retention` tests independent checkpoint storage and restoration without casually locking irreversible retention rules.
- `oci.network-partition` tests unavailable trust and evidence services, retry safety, and duplicate-side-effect prevention.

### WSL

- `wsl.filesystem-semantics` compares Linux-home and Windows-mounted storage rather than assuming POSIX equivalence.
- `wsl.suspend-clock` examines suspend, resume, VM shutdown, and stale timing.
- `wsl.gpu-telemetry` identifies what GPU counters omit from the Windows host and WSL VM.

### Native Windows

- `windows.native-build` establishes an MSVC/PowerShell path and preserves blocked Bash checks.
- `windows.path-semantics` attacks case, CRLF, long-path, and symlink assumptions.
- `windows.file-locking` examines sharing, replacement, flushing, and readers.
- `windows.key-custody` separates secret protection from trusted-signer authentication.
- `windows.process-isolation` tests a fake process tree before claiming a Windows sandbox.

## Manual experiment protocol

1. Copy the experiment ID and catalog version into the working notes.
2. Write the hypothesis and a result that would refute it.
3. Identify every external side effect, cost, privilege, and stopping condition.
4. Obtain owner approval when `owner_approval_required` is true.
5. Use fake tools, synthetic inputs, disposable storage, and least privilege.
6. Record baseline behavior before the change and behavior after the smallest change.
7. Include malformed, missing, stale, duplicate, replayed, and timed-out evidence where relevant.
8. Record actual commands and hash outputs. Do not reconstruct commands from memory later.
9. Emit a schema-valid field report and preserve all failures.
10. Run the synthesizer and choose the next dependency-aware action.

A manual measurement may add structured values under `observations`. Include units, sample counts, duration, sensor scope, and aggregation method. A percentile without its sample population and duration is not reproducible evidence.

## Adding an experiment

Add a catalog entry only when the question is not already represented. Use a unique stable ID, explicit dependencies, supported platforms, evidence requirements, limitations, and follow-ups. Do not encode shell commands in JSON.

For a new automatic experiment:

1. Implement a narrow runner in `field_lab/run.py`; do not add `shell=True` or arbitrary command execution.
2. Add dependency detection so unsupported hosts produce `blocked` reports.
3. Require `risk: safe` and `owner_approval_required: false` for automatic execution.
4. Add tests for pass, fail, blocked, and timeout behavior where practical.
5. Add schema and example validation.
6. Update the relevant platform runbook with observed—not imagined—behavior.

## Report authenticity and privacy

The current report format provides integrity hashes, not independent report-signer authentication. Before treating cross-organization reports as trusted evidence, add versioned report signing, reviewer identity, source provenance, and privacy review.

Hashes do not anonymize content. Do not submit raw prompts, cloud metadata, host identifiers, private paths, credentials, production traces, or private keys. Keep sensitive raw measurements under appropriate access control and submit only the minimum useful derived evidence.
