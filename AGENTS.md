# VERA coding-agent operating guide

You are improving a **verifiable execution and evidence reference toolkit**, not declaring an agent trustworthy and not deploying a generic autonomous safety system. VERA's productionization depends on narrow domain adapters, measured evidence, independent review, and explicit rollout gates.

## Start here

1. Read [the production program](docs/PRODUCTION.md).
2. Read [the field-lab guide](docs/field-lab/README.md).
3. Select the runbook for your host:

| Host | Runbook |
|---|---|
| NVIDIA Jetson AGX Thor | [Jetson Thor](docs/field-lab/JETSON_THOR.md) |
| Oracle Cloud Infrastructure / Oracle Linux | [OCI](docs/field-lab/ORACLE_OCI.md) |
| Windows Subsystem for Linux | [WSL](docs/field-lab/WSL.md) |
| Native Windows | [Windows](docs/field-lab/WINDOWS.md) |
| Anything else | [New-environment template](docs/field-lab/NEW_ENVIRONMENT.md) |

Do not begin by designing a large architecture, installing every dependency, connecting a robot, creating cloud resources, or changing safety limits. Begin with the smallest reproducible evidence gap.

## First 30 minutes

From the repository root, using `py -3` instead of `python3` where appropriate:

```bash
python3 field_lab/run.py --list
python3 field_lab/probe.py --environment YOUR-NON-SENSITIVE-LABEL --output field_lab/runs/initial-inventory.json
python3 field_lab/run.py --environment YOUR-NON-SENSITIVE-LABEL --platform generic --all-safe
python3 field_lab/synthesize.py
```

Use the correct `--platform` value from your runbook. On native Windows, Bash-dependent examples must remain `blocked` until a native runner exists; do not silently skip them and call the result a pass.

The runner stores raw logs and generated reports under `field_lab/runs/`, which is local-only. Inspect failures before changing code. Copy only sanitized, schema-valid reports into `field_lab/reports/ENVIRONMENT-LABEL/` when preparing a handoff.

## Agent loop

1. **Orient:** record the commit, dirty state, host facts, and chosen known-unknown.
2. **Baseline:** run the safe checks; preserve blocked, failed, and timed-out outcomes.
3. **Choose one question:** use `field_lab/knowledge/NEXT_ACTIONS.md` and the experiment catalog. Do not work on five unrelated gates at once.
4. **Write the hypothesis and stop conditions first:** include what result would refute the hypothesis.
5. **Get approval when required:** external services, costs, privileged isolation, thermal soak, power interruption, physical devices, deployment, and irreversible retention are not implied permissions.
6. **Make the smallest change:** prefer a fake tool, synthetic fixture, or disposable adapter before touching production integrations.
7. **Attack the change:** test malformed input, timeout, replay, bypass, missing evidence, stale versions, duplicate execution, and restart where relevant.
8. **Rerun affected baselines:** include expected-negative results and actual observations, not only code.
9. **Synthesize:** retain conflicts and generate the next-action graph. Never erase a failed report.
10. **Hand off:** leave a branch or patch with tests, sanitized field reports, updated documentation, unresolved questions, and the next smallest experiment.

## Non-negotiable controls

- Missing, malformed, stale, sampled, or incomplete evidence never becomes permission to proceed.
- Do not silently reorder trajectories, relax a verifier, widen a threshold grid until it passes, floor propensities, or convert calibration `None` into a default threshold.
- Unknown risk groups receive no pooled threshold. Synthetic outcomes remain labeled `synthetic`.
- A passing trajectory audit does not prove complete capture, semantic safety, or pre-action enforcement.
- A signature verifies retained evidence under a key; it does not prove physical truth or capture completeness.
- The fixed CLI signing key is demonstration-only. Never commit production private keys, cloud credentials, access tokens, prompts, sensitive traces, or raw host metadata.
- Capability changes cannot approve their own verifier or risk-policy changes. Promotion requires independent review.
- Do not merge, deploy, publish crates, alter branch protection, change cloud policy, lock retention rules, or operate physical equipment without explicit owner authorization.
- Do not select a license for the owner. The repository remains `UNLICENSED` until the owner decides otherwise.

## Definition of a useful contribution

A useful contribution does at least one of these:

- turns an assumption into a reproducible measurement;
- converts a failure into a deterministic regression;
- implements a narrow adapter with explicit trust and evidence boundaries;
- makes a previously manual safe experiment cross-platform and executable;
- resolves a same-commit contradiction;
- improves the next agent's ability to reproduce or refute a result.

A large document without new executable evidence is not a production milestone.

## Required handoff

Include:

```text
Environment label and runbook:
Repository commit and exact source diff:
Experiment ID and hypothesis:
Commands and observed statuses:
Evidence added (report paths, tests, fixture hashes):
Negative and blocked results:
Security/privacy review:
What this does NOT establish:
Next recommended experiment and its dependencies:
Approval required for the next step:
```

Do not claim “production ready.” Name the maturity gate advanced and the evidence still missing.
