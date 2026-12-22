# VERA production field lab

## Purpose

The field lab lets coding agents on different systems improve VERA through **comparable, append-only evidence**. It supplies:

- a privacy-minimizing environment probe;
- an allowlisted safe experiment runner;
- a machine-readable catalog of known-unknowns and dependencies;
- strict inventory, catalog, and report schemas;
- a synthesizer that preserves failures and recommends uncovered work;
- platform runbooks and a reusable handoff protocol.

It does not deploy VERA, approve its own changes, or convert a host-level pass into a production claim.

## Copy-paste assignment

Give the next coding agent this prompt after choosing its environment:

```text
Work in the VERA repository. Read AGENTS.md, docs/PRODUCTION.md,
and docs/field-lab/README.md before changing anything. Then follow the runbook
for this host: [JETSON_THOR.md / ORACLE_OCI.md / WSL.md / WINDOWS.md].

Use environment label [lowercase-non-sensitive-label] and platform
[jetson-thor / oracle-oci / wsl / windows / generic].

First run the safe baseline and preserve every failed or blocked result. Then
synthesize the append-only reports and choose ONE uncovered experiment. State
its hypothesis, required evidence, stopping conditions, and approval needs
before implementation. Make the smallest testable change, attack it with
negative cases, rerun affected baselines, and leave a handoff containing exact
commits, report paths, limitations, and the next experiment.

Do not merge, deploy, spend money, create privileged cloud policy, change power
or thermal limits, interrupt power, connect actuators, or handle production
secrets without explicit owner approval. Never claim production readiness.
```

## Data flow

```text
Environment probe + public commit
              |
              v
Allowlisted safe baselines ----> blocked / fail / error reports
              |                              |
              v                              |
Append-only field reports <------------------+
              |
              v
Environment-scoped coverage + contradiction detection
              |
              v
Next uncovered experiment -> small adapter/fixture -> independent review
```

Raw logs stay in `field_lab/runs/`; sanitized reports intended for handoff go in `field_lab/reports/`; generated coverage goes in `field_lab/knowledge/`. Only the middle directory is intended for version-controlled evidence.

## Safe baseline

Install only the documented development dependencies when needed:

```bash
python3 -m pip install -r requirements-dev.txt
```

List the catalog without running anything:

```bash
python3 field_lab/run.py --list
```

Collect an inventory without reading cloud metadata or environment-variable values:

```bash
python3 field_lab/probe.py \
  --environment dev-linux-01 \
  --output field_lab/runs/dev-linux-01-inventory.json
```

Run safe automatic experiments for a host:

```bash
python3 field_lab/run.py \
  --environment dev-linux-01 \
  --platform generic \
  --all-safe
```

On native Windows use `py -3` and `--platform windows`. Bash-dependent examples will be reported blocked when Bash is unavailable. That is useful evidence, not a passing result.

The runner returns zero only when selected automatic experiments pass. Blocked and failed results still produce reports. Command stdout and stderr are hashed in the report and retained only in the local run directory.

## Choose and run an experiment

Read `field_lab/experiment_catalog.json` or the [experiment guide](EXPERIMENTS.md). Each entry defines:

- the question and optional hypothesis;
- maturity gate and risk class;
- supported platforms and dependencies;
- whether the runner may execute it automatically;
- whether owner approval is required;
- expected evidence, success criteria, and limitations;
- follow-up experiments after pass or failure.

Catalog commands are not executable configuration. The runner uses a hardcoded allowlist, so editing a JSON description cannot inject a shell command. New automatic runners require reviewed Python code and tests.

## Submit evidence

1. Inspect the generated `report.json` and local logs for sensitive paths or content.
2. Validate the report against `schemas/field-report.schema.json`.
3. Copy only the sanitized report, not raw logs, into:

```text
field_lab/reports/ENVIRONMENT-LABEL/REPORT-ID.json
```

4. Never overwrite an earlier report. A correction is a new report.
5. Keep `synthetic`, `simulation`, `model_judgment`, `recorded_replay`, `deterministic_recheck`, and `physical_observation` distinct.
6. Include negative and blocked outcomes. Do not submit only successes.

Run:

```bash
python3 scripts/validate_examples.py
python3 field_lab/synthesize.py
```

Review:

```text
field_lab/knowledge/knowledge.json
field_lab/knowledge/NEXT_ACTIONS.md
```

The synthesizer detects same-commit pass/fail conflicts, prioritizes failed and blocked work, and unlocks dependencies only within the same environment. It does not decide that a result is true merely because it is latest or because several agents repeated it.

## Manual experiments

Manual does not mean optional evidence. Follow the catalog entry and produce the same `vera.field-report.v1` structure. Use the existing trajectory and ledger fixtures where possible. For a new adapter, begin with a fake side effect and disposable storage.

Manual reports must include:

- the exact experiment ID and catalog version;
- the declared environment platform, inventory, and commit—reuse a label only for the same platform and configuration;
- commands actually run, with output hashes;
- status and evidence origin;
- scoped observations and claims;
- limitations and next actions.

For manual measurements that cannot be represented by the automatic runner, record raw-measurement hashes in `observations` and retain the raw files securely outside the public report. Do not invent a command record for an action that was not run.

## Platform runbooks

- [Jetson AGX Thor](JETSON_THOR.md): aarch64 baseline, resource counters, thermal behavior, residency truth, disposable power-loss research.
- [Oracle Cloud Infrastructure](ORACLE_OCI.md): x86_64/aarch64 baseline, signer custody, independent checkpoint retention, restoration, network faults.
- [WSL](WSL.md): VM resource scope, filesystem differences, suspend/resume clocks, GPU visibility.
- [Native Windows](WINDOWS.md): MSVC path, PowerShell, file/path semantics, key custody, process isolation.
- [New environment](NEW_ENVIRONMENT.md): replicate the program without copying platform assumptions.

## Promotion rule

Field reports support review; they do not authorize promotion. Moving from experiment to controlled production requires the gates in [the production program](../PRODUCTION.md), an independent reviewer for verifier/risk-policy changes, and explicit owner approval for deployment.
