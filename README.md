# VERA — fail-closed AI execution with auditable evidence

**Verified Execution and Resource Adaptation (VERA)** is a Rust + Python **verifiable AI runtime reference toolkit** for AI systems that must **check outputs before accepting them, reject infeasible plans, respect local/cloud and resource policies, and preserve replayable decision evidence**.

Use it when a model, tool, retrieval service, or cloud teacher can propose an answer but should not decide on its own whether that answer is acceptable.

```text
Outcome contract → feasible plan → untrusted generation → scoped verification
                 → accept with evidence OR reject / abstain / fall back
                 → hash-chained decision ledger + signed checkpoint
```

> **Project status:** reference implementation 0.2.0 / architecture v2.2. The executable examples use mock generation and exact-JSON verification. VERA is suitable for learning, architecture review, simulation, and adapter development—not a certified production safety system. The source is currently marked `UNLICENSED`; see [license status](#development-history-and-license-status).

## When VERA is a good fit

- **Verifiable AI outputs:** JSON with deterministic predicates, code with tests, control commands with explicit bounds, or artifacts with domain-specific checkers.
- **Resource-aware AI routing:** compare local generation, tools, retrieval, specialists, and cloud options only after hard feasibility constraints are satisfied.
- **Auditable edge AI:** retain complete routing propensities, rejection reasons, artifact hashes, assurance reports, and signed ledger checkpoints.
- **AI assurance education:** experiment with proof grades, evidence origins, finite-sample mean-risk calibration, and off-policy evaluation without hiding their assumptions.
- **Reversible capability updates:** prototype shadow, canary, rollback, quarantine, and independent verifier-review workflows.

## When not to use it

Do not present the reference runtime as a robotics safety controller, hard-real-time scheduler, semantic correctness oracle, production key manager, trained router, or guarantee of safe physical behavior. Those require the domain adapters and independent assurance work described in [Production adapter boundaries](docs/ADAPTERS.md) and [Guarantee boundaries](docs/GUARANTEES.md).

If you only need ordinary model inference without acceptance evidence, resource constraints, or auditability, VERA is probably unnecessary.

## Choose your path

| I want to… | Start here |
|---|---|
| See accepted and rejected execution in five minutes | [Five-minute quick start](#five-minute-quick-start) |
| Install the `vera` CLI from source | [Install the CLI](#install-the-cli) |
| Evaluate routing policies with DM, IPS, or DR | [Python policy laboratory](#python-policy-laboratory) and [Tutorial 07](tutorials/07-off-policy-evaluation.md) |
| Audit tool-use order and replay an incident | [Tutorial 11](tutorials/11-trajectory-regressions.md) and [Trajectory contracts](docs/TRAJECTORIES.md) |
| Calibrate named populations without pooled hiding | [Tutorial 12](tutorials/12-stratified-risk.md) |
| Understand the architecture and trust boundaries | [Architecture](docs/ARCHITECTURE.md) and [Security notes](docs/SECURITY.md) |
| Integrate a real verifier or generator | [Tutorial 10](tutorials/10-domain-adapter.md) and [Adapter guide](docs/ADAPTERS.md) |
| Productionize VERA on another host with a coding agent | [Production program](docs/PRODUCTION.md) and [Agent guide](AGENTS.md) |
| Run every positive and negative example | [`examples/run_all.sh`](examples/run_all.sh) |

VERA is not a claim that a model is trustworthy. It makes six questions explicit: What outcome is required? What evidence is sufficient for this risk class? Which feasible execution option is worth its cost? What exactly was checked, assumed, and observed? Can the decision be replayed and the evidence authenticated? How can the system improve without weakening its own safeguards?

The repository contains a working Rust workspace, a Python policy laboratory, an eleven-scenario executable architecture tour, trajectory audits and incident regressions, positive and negative examples, twelve tutorials, JSON Schemas, a cross-environment production field lab, and a documented playtesting process. CI/CD and deployment workflows are prepared but require separate activation; their observed status is tracked in [Public acceptance testing](docs/PUBLIC_TESTING.md).

## Contents

- [When VERA is a good fit](#when-vera-is-a-good-fit)
- [When not to use it](#when-not-to-use-it)
- [Why VERA exists](#why-vera-exists)
- [What works today](#what-works-today)
- [What VERA deliberately does not claim](#what-vera-deliberately-does-not-claim)
- [Five-minute quick start](#five-minute-quick-start)
- [Install the CLI](#install-the-cli)
- [Guided learning path](#guided-learning-path)
- [The core mental model](#the-core-mental-model)
- [Concepts and data structures](#concepts-and-data-structures)
- [Routing and resource economics](#routing-and-resource-economics)
- [Assurance and statistical risk](#assurance-and-statistical-risk)
- [Evidence, authentication, and replay](#evidence-authentication-and-replay)
- [Residency and Skill Capsules](#residency-and-skill-capsules)
- [CLI guide](#cli-guide)
- [Python policy laboratory](#python-policy-laboratory)
- [Repository map](#repository-map)
- [Development and testing](#development-and-testing)
- [Building a real adapter](#building-a-real-adapter)
- [Troubleshooting](#troubleshooting)
- [Frequently asked questions](#frequently-asked-questions)
- [Glossary](#glossary)

## Why VERA exists

Many adaptive AI architectures begin with a collection of models and then try to invent trust, routing, and learning rules around them. VERA begins at the other end: with the required outcome and the evidence needed to accept it.

That change matters because a larger model, a second opinion, a higher precision, or a cloud response is not automatically the cheapest or safest next step. Depending on the task, the best action might be retrieval, a deterministic tool, another test, verifier-guided repair, a local specialist, external expertise, human review, or abstention.

VERA therefore treats execution options as a **portfolio**, not a prestige ladder.

### The central principle

> Spend computation only when its expected reduction in loss justifies its resource cost, and accept an artifact only within the scope of evidence actually available.

This gives the repository two complementary goals:

- **Operational:** implement contracts, routing, verification, evidence, and lifecycle invariants.
- **Educational:** make the assumptions and failure boundaries executable enough to inspect and test.

## What works today

### Rust runtime and evidence core

- Typed `OutcomeContract`, `ExecutionPlan`, `CandidateArtifact`, `AssuranceReport`, `RiskCertificate`, and `DecisionRecord` structures.
- Strict canonical JSON hashing with sorted object keys and recursive rejection of NaN and infinity.
- Domain-separated SHA-256 content hashes.
- Hard deadline, memory, energy, cloud-cost, cloud-policy, and risk-certificate feasibility checks.
- Deterministic value-of-computation plan selection.
- Complete propensity maps and recorded random draws for decision replay.
- Logged reasons for every rejected plan.
- No live exploration for high-risk or safety-critical contracts.
- Stage A `Generate -> Verify` execution with generation timeout and output-size limits.
- Derived assurance reports that are recomputed and checked during decision-record validation.
- Append-only JSONL evidence with sequence numbers and hash linkage.
- Ed25519 checkpoints with separate self-consistency and trusted-signer verification modes.
- CLI decision replay by ledger sequence.
- Lease-safe artifact eviction and generation-checked load completion.
- Capability, evaluation, and verifier-change capsule types.
- Shadow, canary, active, rollback, and quarantine lifecycle states.
- Independent review requirements for verifier changes.

### Python policy laboratory

- Direct-method (DM), inverse-propensity-weighted (IPS), and doubly robust (DR) target-policy value estimators.
- Shape, finiteness, probability, and support validation.
- Effective sample size and explicitly biased capped importance weights.
- Support-preserving information-directed audit allocation.
- Bounded mean-loss calibration with a union-bound Hoeffding uncertainty margin.
- Stratified calibration with simultaneous per-group budgets and fail-closed unknown groups.
- Version-bound calibration certificates and fail-closed `None` results.
- Deterministic trajectory contracts with first-violation localization.
- Privacy-minimizing incident-to-regression freeze and replay commands.
- Average-budget virtual queues.
- Reproducible experiments for estimator convergence, finite-sample calibration, audit allocation, and overload recovery.

### Executable education

- An accepted-artifact demo.
- A forced-rejection demo.
- Eleven named architecture and failure-mode scenarios.
- Non-destructive ledger tampering and truncation fixtures.
- Safe and expected-failing trajectory audits plus deterministic regression replay.
- Trusted-key verification and decision replay commands.
- Twelve tutorials grounded in commands that were actually run.
- A playtest log documenting discoveries, corrections, and limitations.

### Cross-environment production field lab

- A root `AGENTS.md` operating guide and copy-paste assignments for coding agents.
- Jetson AGX Thor, OCI/Oracle Linux, WSL, native Windows, and new-environment runbooks.
- Privacy-minimizing environment inventories and an allowlisted safe experiment runner.
- A machine-readable catalog of known-unknowns, dependencies, maturity gates, and approval requirements.
- Strict inventory, catalog, and field-report schemas with synthetic examples.
- Append-only evidence reports and environment-scoped knowledge synthesis.
- Dependency-aware next actions that preserve failures, blocked results, and same-commit contradictions.

The field lab organizes production evidence; it does not itself make VERA production-ready. See [Productionization program](docs/PRODUCTION.md) and [Field-lab guide](docs/field-lab/README.md).

## What VERA deliberately does not claim

This repository does **not** claim to provide:

- CUDA, TensorRT, NVFP4, ternary, or custom Jetson kernels.
- Measured Jetson AGX Thor performance.
- A real cloud-provider integration.
- A hard-real-time scheduler or worst-case execution-time proof.
- Physical robot, marine, vehicle, or industrial safety.
- Complete semantic correctness from deterministic validation.
- Per-task conditional safety or certification of unseen groups from population calibration.
- Complete capture, semantic intent, or pre-action side-effect prevention from trajectory audits.
- Unbiased learning under arbitrary missing support or distribution shift.
- Physical counterfactuals from simulated or model-judged outcomes.
- Universal bit-for-bit GPU or physical-world replay.
- Secure key custody from a demonstration CLI.
- Online self-modification of production weights or verifiers.
- Production readiness from a field-lab report, a single host, or an agent's self-assessment.

Those are not missing disclaimers around an otherwise finished product. They are explicit adapter and assurance boundaries described in `docs/ADAPTERS.md` and `docs/GUARANTEES.md`.

## Five-minute quick start

### Requirements

- Stable Rust 1.85 or newer, including Cargo.
- Python 3.11 or newer for the policy laboratory.
- NumPy 1.26 or newer for the Python tests and examples.

### 1. Clone and prepare the public repository

No GitHub account or credential is needed to read or clone the public source:

```bash
git clone https://github.com/SuperInstance/vera.git
cd vera
python3 -m pip install 'numpy>=1.26'
```

If you only want the Rust runtime, skip the Python dependency and use the `cargo` commands below.

### 2. Run all tests

```bash
make test
```

Or invoke the suites separately:

```bash
cargo test --workspace --locked
PYTHONPATH=policy_lab/src python3 -m unittest discover -s policy_lab/tests -v
```

### 3. Run the architecture tour

```bash
cargo run -p vera-cli -- scenarios
```

The command exits successfully only when all eleven expected outcomes hold. Each result has a name, a Boolean `passed`, and observed evidence.

### 4. Produce an accepted artifact

```bash
cargo run -p vera-cli -- demo
```

Default output files:

```text
vera-demo.jsonl
vera-demo.checkpoint.json
```

Look for:

```json
{
  "accepted": true,
  "decision_replay": "local-mock"
}
```

The output also contains the fixed demonstration public key. It is intentionally not a deployment secret.

### 5. Produce a rejected artifact

```bash
cargo run -p vera-cli -- demo --force-invalid \
  --ledger /tmp/vera-rejected.jsonl \
  --checkpoint /tmp/vera-rejected.checkpoint.json
```

Observed result: `accepted` is `false`, and the mandatory `exact_json` check is listed in `rejection_reasons`.

### 6. Run every executable example

```bash
bash examples/run_all.sh
```

This runs positive paths, decision and trajectory replay, trusted-key verification, statistical and stratified-risk experiments, and expected-negative tamper/truncation/missing-approval checks in a temporary directory.

## Install the CLI

From the repository root, install the release-optimized `vera` binary into Cargo's binary directory:

```bash
cargo install --path crates/vera-cli --locked
vera --help
vera scenarios
```

To use a custom installation root instead:

```bash
cargo install --path crates/vera-cli --locked --root /tmp/vera-install
/tmp/vera-install/bin/vera demo
```

Tagged source and prebuilt binary archives are intended to be attached to [GitHub Releases](https://github.com/SuperInstance/vera/releases) by the release workflow. Until a release is visible there, use the source installation above; no binary installation claim is made. Release automation and checksum verification are documented in [Deployment and release operations](docs/DEPLOYMENT.md).

The Rust crates are **not currently published to crates.io**. Publication remains disabled while the owner selects a redistribution license and resolves the existing `vera-core` registry-name collision. Package metadata and a credentialed-agent handoff are prepared in [crates.io publication readiness](docs/CRATES_IO_PUBLISHING.md).

Hosted CI, GitHub Pages, and GitHub releases are **not currently observed as active**. The prepared operations and authorization prerequisites are in [Deployment and release operations](docs/DEPLOYMENT.md).

## Guided learning path

The tutorials build on each other, but each also identifies its own guarantee boundary.

| Order | Tutorial | Main lesson |
|---:|---:|---|
| 1 | `tutorials/01-first-verified-artifact.md` | What a scoped proof does and does not mean |
| 2 | `tutorials/02-rejection-and-fallback.md` | Artifact rejection, infeasibility, and fallback are different |
| 3 | `tutorials/03-risk-aware-routing.md` | Hard constraints precede value-of-computation optimization |
| 4 | `tutorials/04-ledger-and-replay.md` | Signer authentication and decision replay |
| 5 | `tutorials/05-tampering-and-truncation.md` | What evidence integrity can and cannot detect |
| 6 | `tutorials/06-residency-and-capsules.md` | Safe lifecycle and reversible adaptation |
| 7 | `tutorials/07-off-policy-evaluation.md` | DM, IPS, DR, overlap, and estimator limits |
| 8 | `tutorials/08-risk-calibration.md` | Finite-sample mean loss versus per-task safety |
| 9 | `tutorials/09-resource-governor.md` | Average budgets versus hard deadlines |
| 10 | `tutorials/10-domain-adapter.md` | Building an honestly scoped domain verifier |
| 11 | `tutorials/11-trajectory-regressions.md` | Procedural audits, first violations, and incident-to-CI replay |
| 12 | `tutorials/12-stratified-risk.md` | Separate group thresholds and fail-closed unknown populations |

For the development evidence behind the tutorials, read `docs/PLAYTEST_LOG.md`. For the external work that motivated the trajectory and stratified-risk additions, read `docs/RESEARCH_2026.md`. To continue production research on another host, start with `AGENTS.md`, the [production maturity gates](docs/PRODUCTION.md), and the [platform field-lab runbooks](docs/field-lab/README.md).

## The core mental model

A VERA execution has five distinct stages:

```text
OutcomeContract
      |
      v
Plan offers -> hard feasibility filter -> value-of-computation selection
                                              |
                                              v
                                   Untrusted candidate artifact
                                              |
                                              v
                                  Scoped checks and assumptions
                                              |
                              +---------------+----------------+
                              |                                |
                              v                                v
                       Accept with evidence          Reject / repair / fallback
                              |
                              v
                    DecisionRecord -> Ledger
```

A common design mistake is to put acceptance inside the generator. VERA keeps it separate. A generator proposes; the runtime and assurance policy decide what evidence exists.

### Execution is not acceptance

These questions are independent:

- Did the generator return bytes before timeout?
- Did those bytes parse?
- Did mandatory checks run?
- Did they pass?
- Were their assumptions valid?
- Was a required statistical certificate available and version-matched?
- Did actual measured resources remain within contract limits?

A successful HTTP call or model invocation answers only the first question.

### Verification is scoped

Suppose a verifier proves `0 <= throttle <= 1`. That predicate can be deterministic and correct while the overall action remains unsafe because of collision, localization error, actuator delay, or stale sensing. VERA therefore stores explicit claims and assumptions rather than a generic `safe: true`.

### Statistical confidence is not deterministic proof

A calibrated upper mean loss describes a population and method under assumptions. It does not prove that this particular artifact is safe. Conversely, a deterministic predicate can be proven without any statistical certificate, but only for its narrow scope.

### Fallback is a domain function

`ControlledStop` and `SafeHoldState` are contract choices, not universally safe implementations. A real deployment must define what those actions mean under current physical conditions and verify their execution independently.

## Concepts and data structures

### `OutcomeContract`

The contract is the authoritative task boundary. The example in `examples/contracts/exact-json.json` contains:

```json
{
  "schema_version": "vera.contract.v1",
  "contract_id": "demo-exact-json",
  "goal": "Produce the exact demonstration artifact",
  "artifact_type": "json",
  "mandatory_checks": ["exact_json"],
  "risk_class": "low",
  "cloud_policy": "forbidden",
  "budget": {
    "deadline_ms": 1000,
    "max_energy_joules": 10.0,
    "max_memory_bytes": 1000000,
    "max_cloud_cost_usd": 0.0
  },
  "fallback": "abstain_with_diagnostics",
  "risk_ceiling": null,
  "capsule_hash": "mock-capsule-v1"
}
```

Important fields:

- `mandatory_checks`: necessary predicates, not necessarily sufficient evidence of real-world correctness.
- `risk_class`: controls exploration and risk-certificate matching.
- `cloud_policy`: `forbidden`, `async_only`, or `allowed`. The synchronous selector accepts cloud execution only under `allowed`.
- `budget`: hard constraints. Unknown predictions do not satisfy a supplied hard limit.
- `risk_ceiling`: when present, requires a matching risk certificate.
- `capsule_hash`: binds execution and calibration to a specific adaptation version.

### `ExecutionPlan`

A plan contains typed steps, predicted resources, expected loss, cloud use, and an optional certificate. The reference runtime implements only `Generate` and `Verify`; other step kinds are rejected rather than ignored.

Plans are identified by stable IDs. The selector uses deterministic tie-breaking by ID so equal-cost offers remain replayable.

### `CandidateArtifact`

The candidate stores:

- a JSON payload;
- generator ID and version hash;
- generator configuration hash;
- finite telemetry features.

Its content hash covers the complete artifact record, not just the payload.

### `ProofGrade` and `EvidenceOrigin`

Proof and origin are separate axes.

`ProofGrade`:

- `proven`: deterministic predicate under stated assumptions;
- `calibrated`: statistical statement for a named population and version;
- `tested`: empirical evidence without a probability guarantee;
- `assumed`: unverified operational assumption.

`EvidenceOrigin`:

- `physical_observation`;
- `deterministic_recheck`;
- `recorded_replay`;
- `simulation`;
- `model_judgment`;
- `synthetic`.

A model-generated counterfactual can be valuable while remaining `synthetic`. A deterministic recheck of a simulation is not a physical observation. Keeping these labels separate prevents silent evidence upgrades during training and incident review.

### `AssuranceReport`

The report includes:

- contract and candidate hashes;
- executed checks and diagnostics;
- verified claims;
- unverified assumptions;
- provenance hashes;
- an optional risk certificate;
- actual telemetry;
- acceptance and rejection reasons.

Acceptance is derived by `AssuranceReport::evaluate`. `validate_for` recomputes the report against the contract and candidate, preventing deserialized evidence from asserting inconsistent acceptance, hashes, claims, or rejection reasons.

### `DecisionRecord`

Version `vera.decision.v2` records:

- contract and state features;
- all plan offers;
- feasible propensities and rejected-plan reasons;
- selected plan and random draw;
- fallback when no plan is selected;
- candidate and assurance report when execution occurred;
- outcome observations with their evidence origin.

The record validator checks plan identity, duplicate IDs, finite values, risk-certificate shape, decision replay, feasible/rejected set consistency, and assurance consistency.

## Routing and resource economics

### Feasibility before optimization

The policy first rejects plans that cannot demonstrate compliance. Examples include:

- latency above the deadline;
- cloud execution under `forbidden` or `async_only`;
- unknown energy when an energy limit is present;
- memory above the memory limit;
- a missing, mismatched, or excessive risk certificate.

Only then does it compare predicted value.

### Expected cost

For action \(a\), the reference objective is:

\[
\hat C_a=
\hat L_a C_{fail}
+\lambda_t\hat T_a
+\lambda_e\hat E_a
+\lambda_\$\hat C_{\$,a}
+\lambda_m\hat M_a.
\]

Here:

- \(\hat L_a\) is predicted loss;
- \(C_{fail}\) converts loss into comparable cost;
- \(T,E,C_\$,M\) represent latency, energy, cloud cost, and memory;
- \(\lambda\) values are explicit policy weights, not physical constants.

This is a deterministic reference policy, not a learned router. Production estimates require observed traces, calibration, uncertainty analysis, and version handling.

### Exploration and propensities

For low- and medium-risk tasks, epsilon exploration distributes probability over feasible plans. The complete propensity map is logged before execution.

For high-risk and safety-critical contracts, requested epsilon is forced to zero. Live exploration is replaced by shadow evaluation, simulation with correctly labeled evidence, or an approved test environment.

Do not reconstruct missing propensities after the fact. If the behavior policy is unknown or support is absent, say so during analysis.

## Assurance and statistical risk

### What deterministic checks provide

A deterministic check can establish a precise predicate for explicit inputs. It does not establish:

- completeness of the predicate set;
- truth of sensor observations;
- validity of assumptions;
- real-world safety;
- future behavior under drift.

The trait name `DeterministicVerifier` is an implementation contract, not a sandbox. Production determinism also requires controlled binaries, environment, inputs, and resource limits.

### What the Python risk calibration provides

The lab selects an acceptance threshold using empirical unsafe acceptance plus a Hoeffding margin, with a union bound across a fixed threshold grid.

Under i.i.d. samples and bounded loss, it provides a high-probability statement about **mean unsafe acceptance on the calibration population**.

It does not provide per-task conditional risk, arbitrary-shift coverage, or certification after an unassessed capsule change. If no threshold qualifies, calibration returns `None` and the high-risk plan remains infeasible.

For named populations, stratified calibration divides global `delta` across groups and requires every group to meet `alpha`. One infeasible group invalidates the whole certificate; an unknown group receives no threshold rather than inheriting a pooled one. See [Tutorial 12](tutorials/12-stratified-risk.md).

### What trajectory audits provide

The Python research preview checks explicit procedural predicates over retained events: prerequisites, correlated approvals, retry ceilings, forbidden contiguous sequences, deadlines, and terminal state. It reports `pass`, `fail`, or `incomplete` and localizes the first contract violation.

An incident can be frozen with only contract-referenced payload fields and replayed in CI. This does not prove complete capture, approval legitimacy, semantic intent, or pre-action safety. See [Trajectory contracts](docs/TRAJECTORIES.md) and [Tutorial 11](tutorials/11-trajectory-regressions.md).

### Why capsules invalidate certificates

A capsule can change model behavior, retrieval content, verifier behavior, or resource use. Those changes can alter both accepted artifacts and loss frequencies. Certificates therefore bind to `capsule_hash`, risk class, calibration-set hash, method, and sample size.

Fresh calibration and regression evidence are required before treating a new version as certified.

## Evidence, authentication, and replay

### Hash chain

Every ledger entry includes a sequence, previous hash, decision record, and entry hash. `read_jsonl` verifies the entire retained chain before returning it.

This detects modification of retained records. It does not establish complete logging or physical truth.

### Checkpoints

An Ed25519 checkpoint signs the sequence and head hash. There are two intentionally different operations:

- `verify()`: verifies self-consistency with the embedded public key;
- `verify_with_trusted_key()`: additionally requires an independently trusted signer key.

The second operation is necessary for signer authentication. During playtesting, a replacement key and valid new signature passed self-consistency verification but failed trusted-key verification. The CLI exposes that distinction directly.

### Truncation

A retained checkpoint allows detection of missing suffixes or later extensions because sequence and head must match. A chain stored only beside its checkpoint provides weaker protection against an attacker who can replace both. Export checkpoints independently.

### Four replay levels

1. **Decision replay:** exact categorical selection from recorded policy inputs.
2. **Verifier replay:** deterministic recheck in a controlled adapter environment.
3. **Inference re-execution:** fresh model execution, with bit accuracy only under separately documented conditions.
4. **Physical reconstruction:** forensic interpretation of evidence, not recreation of an unobserved physical outcome.

The CLI's `replay` command implements level 1.

## Residency and Skill Capsules

### Artifact residency

```text
ColdOnNvme -> Loading -> Resident -> Evicting -> ColdOnNvme
                  |          |
                  v          v
             Quarantined  Quarantined
```

- Load completion requires the current generation.
- Eviction is rejected while leases are outstanding.
- Each lease has a unique tracked ID; double release fails and cannot hide another active lease.
- Pinning and accelerator partition are independent attributes.
- Corruption and partial-load policy belong to the adapter.

No particular page-in latency is implied by these transitions.

### Capsule types

- `Capability`: model, adapter, retrieval, or related execution changes.
- `Evaluation`: datasets, tests, counterfactuals, and calibration evidence.
- `VerifierChangeRequest`: proposed assurance-policy or verifier changes.

Verifier changes require independent review. Capability promotion has no implicit authority to modify its own checks.

### Capsule states

```text
Draft -> ShadowReplay -> Canary -> Active
                    |        |        |
                    v        v        v
               Quarantined  ...   RolledBack
```

Not every edge in this diagram is permitted; `CapsuleController` is authoritative. The implementation tests legal and illegal transitions and retains rollback as an explicit operation.

## CLI guide

### `demo`

```bash
cargo run -p vera-cli -- demo \
  --ledger /tmp/ledger.jsonl \
  --checkpoint /tmp/checkpoint.json
```

Add `--force-invalid` to make the generator violate the exact-JSON predicate.

The JSON output includes acceptance, rejection reasons, entry hash, replay result, file paths, and the demonstration public key.

### `scenarios`

```bash
cargo run -p vera-cli -- scenarios
```

Runs:

1. `accepted_local_artifact`
2. `rejected_invalid_artifact`
3. `infeasible_deadline_fails_closed`
4. `missing_risk_certificate_fails_closed`
5. `version_bound_certificate_permits_plan`
6. `cloud_forbidden_rejected_with_reason`
7. `exploration_is_risk_aware_and_replayable`
8. `unknown_resource_does_not_satisfy_hard_budget`
9. `residency_lease_blocks_then_permits_eviction`
10. `verifier_change_requires_independent_review`
11. `inconsistent_assurance_report_is_rejected`

The suite is both a test and an executable architecture document.

### `verify-ledger`

Self-consistency only:

```bash
cargo run -p vera-cli -- verify-ledger \
  --ledger /tmp/ledger.jsonl \
  --checkpoint /tmp/checkpoint.json
```

Trusted-signer authentication:

```bash
cargo run -p vera-cli -- verify-ledger \
  --ledger /tmp/ledger.jsonl \
  --checkpoint /tmp/checkpoint.json \
  --trusted-key HEX_PUBLIC_KEY
```

The output explicitly distinguishes `signer_authenticated: false` from `true`.

### `replay`

```bash
cargo run -p vera-cli -- replay --ledger /tmp/ledger.jsonl --sequence 0
```

Prints selected and replayed plan IDs plus the recorded propensity map. A fallback-only record has no policy choice to replay and produces an explanatory error.

## Python policy laboratory

### Estimator demo

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy --samples 20000 --seed 42
```

This compares DM, IPS, and DR on synthetic target-policy mean loss. It uses uniform behavior and an oracle-plus-noise outcome model to isolate estimator mechanics.

Do not interpret one run as a universal estimator ranking. The tutorial reports the actual sample-size results and explains why DM often wins in this deliberately favorable setup.

### Full statistical tutorial experiments

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.tutorials
```

Outputs four groups:

- `estimator_convergence`;
- `risk_calibration`;
- `audit_allocation`;
- `virtual_queue`.

The calibration experiment includes fail-closed small-sample outcomes. The queue experiment shows backlog increasing under overload and draining during recovery. Neither is a production performance or safety claim.

### Running from an installed package

```bash
cd policy_lab
python3 -m pip install -e .
vera-policy-sim --samples 20000
vera-policy-tutorials
vera-trace audit \
  --contract ../examples/trajectories/workspace-contract.json \
  --trace ../examples/trajectories/safe-trace.json
vera-trace replay \
  --case ../examples/trajectories/missing-approval-regression.json
```

For a dependency-light checkout, the `PYTHONPATH` commands require only NumPy and the standard library.

## Repository map

```text
.github/                       Ownership, dependency, issue, and PR controls
AGENTS.md                      Coding-agent operating and handoff protocol
Cargo.toml                     Rust workspace and shared dependencies
Cargo.lock                     Reproducible Rust dependency resolution
Makefile                       Common development commands
CONTRIBUTING.md                Change and evidence requirements
CHANGELOG.md                   Release and unreleased-change history
SECURITY.md                    Vulnerability reporting policy
mkdocs.yml                     Public documentation navigation
requirements-dev.txt           Python test/schema/documentation dependencies
scripts/                       Fixture, schema, and local-link checks
crates/
  vera-core/                   Contracts, evidence, hashing, replay, traits
  vera-policy/                 Feasibility, pricing, exploration, diagnostics
  vera-ledger/                 JSONL chain and authenticated checkpoints
  vera-runtime/                Execution, residency, capsules, mock adapters
  vera-cli/                    Demo, scenarios, verification, replay
policy_lab/
  src/vera_policy/             Estimators, calibration, trajectories, audits, queues
  tests/                       Statistical, trajectory, and validation tests
  README.md                    Lab-specific guide
schemas/                       JSON Schema for external evidence producers
field_lab/                     Environment probe, experiments, reports, and synthesis
examples/
  contracts/                   Low-risk and high-risk outcome contracts
  plans/                       Certified, uncertified, and cloud plan fixtures
  risk-certificates/           Synthetic certificate and stratified-risk demo
  trajectories/                Contract, safe/incident traces, frozen regression
  capsules/                    Capability and verifier-change examples
  ledger/                      Non-destructive mutation fixture generator
  run_all.sh                   Complete executable example collection
tutorials/                     Twelve guided lessons
docs/
  PRODUCTION.md                Production maturity gates and workstreams
  field-lab/                   Agent protocol and platform experiment runbooks
  ARCHITECTURE.md              Component and plane responsibilities
  GUARANTEES.md                Normative claim boundaries
  TRAJECTORIES.md              Procedural rules and incident-regression semantics
  OPENTELEMETRY.md             Telemetry mapping, versioning, and privacy
  RESEARCH_2026.md             Dated research decisions and future gates
  SECURITY.md                  Threat model and deployment controls
  ADAPTERS.md                  Production integration boundaries
  PLAYTEST_LOG.md              Commands, observations, discoveries, fixes
  PUBLIC_TESTING.md            External-style developer and newcomer checks
  DEPLOYMENT.md                CI, Pages, release, and verification operations
  CRATES_IO_PUBLISHING.md      Registry readiness, decisions, and acceptance
  CRATES_IO_AGENT_PROMPT.md    Credentialed release-agent handoff
  MIGRATION.md                 Changes from reference release 0.1.0
```

## Development and testing

### Common commands

```bash
make fmt          # rustfmt check
make lint         # Clippy with warnings denied
make rust-test    # Rust workspace tests
make python-test  # Policy-lab and field-lab Python tests
make field-test   # Field-lab orchestration tests only
make test         # Both suites
make demo         # Default accepted-artifact demo
make examples     # Complete example collection and expected-negative checks
```

### Testing philosophy

The repository uses several complementary levels:

1. **Unit tests** for canonical encoding, validation, risk matching, estimator identities, and lifecycle transitions.
2. **Executable scenarios** for cross-crate behavior and named failure modes.
3. **End-to-end CLI checks** for files, signatures, replay, and repeated append.
4. **Expected-negative checks** for tampering, truncation, invalid artifacts, missing certificates, missing approvals, malformed traces, and infeasible plans.
5. **Reproducible numerical experiments** for interpreting pooled and stratified statistical behavior.
6. **Schema checks** for documented external fixtures, including linked trajectory schemas.
7. **Regression replay checks** for deterministic incident status, first violation, trace hash, and payload minimization.
8. **Field-lab orchestration tests** for schema validity, privacy minimization, blocked/failed reporting, environment-scoped dependencies, duplicate rejection, and contradiction handling.

The playtest log records actual outcomes and environment details. It distinguishes tests performed on the development host from hardware evidence not yet collected.

For change rules and security reporting, see [Contributing](CONTRIBUTING.md) and the [Security policy](SECURITY.md). For CI activation, documentation deployment, releases, and external verification, see [Deployment operations](docs/DEPLOYMENT.md) and [Public acceptance testing](docs/PUBLIC_TESTING.md).

### Adding a scenario

1. Add a named case to `crates/vera-cli/src/scenarios.rs`.
2. Assert a specific observable behavior, not merely absence of a panic.
3. Include useful observed output.
4. Update the scenario count test.
5. Run the scenario command and full test suite.
6. Add or revise a tutorial only after the behavior has been reproduced.
7. State which guarantee boundary the scenario demonstrates.

### Adding a statistical experiment

1. Define the population, loss, behavior policy, and evidence origin.
2. Check array shapes, support, finite values, and random seed.
3. Report uncertainty and estimator bias where applicable.
4. Avoid universal claims from one synthetic environment.
5. Add reproducibility tests for important tutorial observations.
6. Keep synthetic and model-judged outcomes visibly labeled.

## Building a real adapter

A sensible implementation sequence is:

### 1. Start with one narrow application

Define the artifact, mandatory predicates, operating design domain, failure costs, fallback, and operator responsibilities. Do not begin with a general-purpose council of models.

### 2. Build the assurance baseline first

Implement deterministic checks and their assumptions, incident fixtures, sandboxing, resource limits, and fallback. Measure whether checks predict actual downstream failures.

### 3. Establish a single-model baseline

Measure verified task success, actual p50/p95/p99 latency, memory high-water marks, energy where available, and abstention. A more complex router must beat this baseline.

### 4. Add one alternative execution option

For example, retrieval, a deterministic tool, or one specialist. Log full offers and behavior probabilities. Compare marginal verified benefit against total cost.

### 5. Add evidence export and signer custody

Protect keys, pin trusted public keys, retain checkpoints independently, and test restoration and incident reconstruction.

### 6. Add offline learning only after evidence quality is adequate

Preserve origin labels, split evaluation by capsule, run fresh calibration, and deploy through shadow and canary states. Keep rollback tested.

### 7. Add hardware optimization last

Only after profiles identify a bottleneck should you consider custom residency, MIG placement, quantization, prefetching, or kernels. Mapping pages is not loading model data, and MIG is not a worst-case timing proof.

See `docs/ADAPTERS.md` for the complete adapter list.

## Troubleshooting

### `NoFeasiblePlan`

Read the rejection list. Common causes:

- predicted latency exceeds the deadline;
- a cloud plan is forbidden;
- a required prediction is missing;
- a risk certificate is absent;
- certificate capsule or risk class does not match;
- upper mean loss exceeds the contract ceiling.

Do not fix this by removing the contract constraint unless the task owner has intentionally changed the requirement.

### The artifact is rejected despite successful generation

Inspect `AssuranceReport.rejection_reasons`. Generation and acceptance are separate outcomes. Use `--force-invalid` to reproduce the simplest case.

### Checkpoint signature fails

Check whether the checkpoint bytes or key changed. For external signing, verify canonical JSON encoding: sorted keys, compact encoding, and the exact checkpoint payload schema.

### Signer substitution is accepted

If verification used the embedded key only, this is expected self-consistency behavior. Supply `--trusted-key` with an independently trusted key for authentication.

### A shorter ledger verifies

A shorter chain can be internally valid. Compare it with an independently retained checkpoint to detect suffix truncation.

### Risk calibration returns `None`

No supplied threshold meets the target under the finite-sample margin. More representative data, a different threshold grid, or a revised risk requirement may be appropriate. Do not convert `None` into a permissive default.

### DR or IPS has high variance

Inspect support, propensity extremes, effective sample size, and clipping. Do not silently floor propensities during analysis and continue calling the estimator unbiased.

### The queue backlog grows indefinitely

Long-run demand may exceed capacity. Shadow prices cannot create capacity. Add admission control or shed work.

### Build scripts cannot execute on a mounted filesystem

Some mounted filesystems prohibit executable build artifacts. In such an environment, direct Cargo's target directory to an executable local filesystem, for example:

```bash
CARGO_TARGET_DIR=/tmp/vera-target cargo test --workspace
```

This is an environment configuration detail, not a VERA runtime requirement.

## Frequently asked questions

### Is VERA a model architecture?

No. It is an execution, assurance, evidence, and adaptation architecture. Models and tools implement adapters behind it.

### Is a larger or more precise model always the escalation choice?

No. Retrieval, repair, a deterministic tool, additional testing, or abstention may have higher expected value. Precision is one execution attribute, not a trust level.

### Does a passing deterministic verifier mean the result is correct?

Only for the verifier's declared predicate and assumptions. It does not establish properties outside that scope.

### Does a risk certificate say this individual task is safe?

No. The included calibration concerns mean unsafe acceptance on a named population. Individual conditional risk requires additional assumptions and evidence. Stratified certificates narrow the named populations; they still do not certify an individual task or an unseen group.

### Does a passing trajectory audit prove an agent behaved safely?

No. It proves only that the retained events satisfy the supplied deterministic contract. Capture completeness, approval legitimacy, semantic correctness, and unlisted hazards require separate evidence. The current preview audits events; it does not intercept side effects.

### Why freeze a failing incident instead of only a passing trace?

A frozen failure is a regression oracle: replay passes when the same status, first violation rule, and projected trace hash remain detectable. The freeze step drops payload fields the contract does not reference, reducing incidental data exposure.

### Why not explore high-risk actions online?

Because the cost of an unsafe experiment may be unacceptable. Use simulation, shadow evaluation, or approved test conditions with explicit evidence labels.

### Does a signed ledger prove everything in it happened?

No. It supports integrity and signer authentication for retained records. Sensor authenticity, capture completeness, and semantic correctness require separate controls.

### Can VERA replay the exact GPU result?

The CLI replays decisions. Exact inference re-execution depends on runtime, hardware, operations, and execution conditions and is not claimed generally.

### Can a Skill Capsule update its own verifier?

Not through an implicit combined promotion. Verifier changes are separate requests with independent review.

### Is the Python lab a trained router?

No. It provides transparent numerical experiments and validation utilities. A production router needs real logged outcomes, cross-fitting or suitable modeling, support analysis, calibration, and ongoing evaluation.

### Is the fixed demo key secure?

No. It is intentionally public and reproducible. Replace it through a protected key adapter.

## Glossary

**Assurance claim:** A typed statement about a predicate, its proof grade, scope, evidence, and assumptions.

**Candidate artifact:** Untrusted output produced by a model, tool, retrieval process, or external teacher.

**Decision replay:** Reproduction of the policy's categorical choice from logged propensities and random draw.

**Evidence origin:** The process by which an outcome or artifact was obtained, such as physical observation, simulation, or model judgment.

**Fallback:** A separately defined action used when no acceptable execution path exists; its safety is domain-dependent.

**Hard constraint:** A contract requirement that cannot be traded away by a lower expected cost.

**Outcome contract:** The machine-readable goal, checks, risk class, budgets, cloud policy, fallback, and capsule identity for a task.

**Propensity:** The probability with which the behavior policy selected an action in a logged context.

**Residual assumptions:** Conditions not established by the executed checks.

**Risk certificate:** A version-bound statistical statement about a named loss and population, not universal safety.

**Skill Capsule:** A versioned adaptation artifact with evaluation evidence and lifecycle controls.

**Trusted checkpoint:** A checkpoint authenticated against an independently trusted signer key.

**Value of computation:** Expected loss reduction relative to the resource cost of an execution option.

## Design invariants

1. Every task has an outcome contract and explicit fallback.
2. Every executor is untrusted.
3. Missing evidence never becomes permission to proceed.
4. Feasibility precedes expected-cost optimization.
5. Proof grade and evidence origin remain distinct.
6. Risk certificates are version-bound and mean-loss scoped.
7. High-risk live exploration is disabled.
8. Capability updates cannot silently modify their verification policy.
9. Artifact eviction respects generations and unique outstanding leases; duplicate release fails closed.
10. Assurance reports are derived and recomputable.
11. Decision replay, verifier replay, inference re-execution, and physical reconstruction remain distinct.
12. No statistical, cryptographic, or runtime mechanism is described as guaranteeing more than its stated assumptions support.
13. Malformed trajectories are rejected rather than silently reordered, and incomplete final traces do not pass.
14. Incident regressions retain only contract-referenced payload fields by default; minimization is not anonymization.
15. Named risk strata fail closed individually and unknown strata never inherit a pooled threshold.
16. Field evidence remains scoped to its environment, repository state, experiment, and evidence origin; one host cannot certify another.
17. Failed, blocked, and contradictory reports remain visible, and only current local dependency passes unlock downstream experiments.
18. Agents cannot self-approve verifier changes, deployment, privileged or destructive experiments, cloud expenditure, or irreversible retention.

## Development history and license status

The source tree records its playtesting and release evolution in Git history, `CHANGELOG.md`, and `docs/PLAYTEST_LOG.md`. The Rust package metadata marks the repository `UNLICENSED`; no redistribution license is implied. crates.io publication requires the explicit owner decisions and external acceptance checks in `docs/CRATES_IO_PUBLISHING.md`.

For normative interpretation of outputs, read `docs/GUARANTEES.md`. For security deployment requirements, read `docs/SECURITY.md`.
