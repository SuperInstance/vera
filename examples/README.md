# Executable examples

Every example in this directory was exercised during development. Run the complete collection from the repository root:

```bash
bash examples/run_all.sh
```

The script uses a temporary directory and removes it on exit. Expected negative checks—tampered and truncated ledgers—must fail verification for the script to succeed.

## Fixtures

| Fixture | Purpose |
|---|---|
| `contracts/exact-json.json` | Low-risk, local-only exact-artifact contract |
| `contracts/high-risk-certified.json` | High-risk contract requiring a matching risk certificate |
| `plans/certified-local.json` | Local plan carrying a synthetic certificate fixture |
| `plans/uncertified-local.json` | Same kind of plan without statistical certification |
| `plans/cloud-specialist.json` | Cloud execution shape; the Stage A runtime intentionally rejects execution |
| `risk-certificates/synthetic-demo.json` | Teaching fixture, not field evidence |
| `capsules/capability-v1.json` | Capability capsule with simulated evaluation evidence |
| `capsules/verifier-change-v1.json` | Verifier change requiring independent review |
| `ledger/mutate_ledger.py` | Non-destructive tamper and truncation fixtures |

## Individual commands

```bash
# All architecture and failure-mode scenarios
cargo run -p vera-cli -- scenarios

# Accepted and rejected artifacts
cargo run -p vera-cli -- demo
cargo run -p vera-cli -- demo --force-invalid

# Synthetic estimator mechanics
PYTHONPATH=policy_lab/src python3 -m vera_policy --samples 20000

# Calibration, auditing, convergence, and virtual queues
PYTHONPATH=policy_lab/src python3 -m vera_policy.tutorials
```

The `demo` command writes files in the current directory by default. Use `--ledger` and `--checkpoint` to choose another location.

## What the examples do not prove

The mock generator, exact-JSON verifier, synthetic certificate, and statistical environments demonstrate mechanics. They do not establish domain correctness, physical safety, model quality, cloud security, or Jetson performance. Tutorials explain those boundaries alongside each command.
