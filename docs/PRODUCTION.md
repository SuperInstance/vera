# Productionization program

## Objective

Move VERA from a reference toolkit to a **narrow, independently reviewed production control and evidence plane** without allowing the productionization process itself to weaken acceptance, privacy, key custody, or rollback controls.

There is no universal “full production VERA.” A production claim must name:

- the application and operating design domain;
- the artifact or action being controlled;
- mandatory deterministic checks and residual assumptions;
- the complete-mediation boundary;
- evidence capture, retention, and signer trust;
- resource and failure measurements;
- named calibration populations and shift response;
- deployment, fallback, rollback, and incident responsibilities.

A Jetson inference server, an OCI checkpoint service, a WSL developer adapter, and a native Windows coding agent can share the core contracts while requiring different production evidence.

## Current starting point

The repository currently provides a tested Rust reference runtime, Python policy laboratory, trajectory audit preview, incident regression replay, bounded mean-risk calibration, stratified calibration, mock adapters, and extensive educational fixtures. It does **not** yet provide production sandboxing, real cloud or hardware adapters, complete side-effect mediation, production key custody, or certified physical safety.

The immediate goal is therefore not a production label. It is a distributed experimental system that converts known-unknowns into reproducible evidence and small reviewed adapters.

## Maturity gates

| Gate | Required outcome | Minimum evidence | Explicit non-claim |
|---|---|---|---|
| G0 — Reference behavior | Existing examples and tests reproduce | Public commit, clean baseline, negative fixtures | No production capability inferred |
| G1 — Reproducible host | One named environment builds and runs without hidden local patches | Inventory, locked tests, schemas, docs, platform limitations | One host does not certify another |
| G2 — Adapter pilot | One narrow fake or disposable integration enforces its contract | Pre-action denial tests, capture failures, crash/restart tests, scoped adapter boundary | Fake tools do not prove real complete mediation |
| G3 — Controlled production candidate | Limited real integration has least privilege, trusted keys, measured resources, fallback, and rollback | Threat model, key rotation, restoration, load/fault tests, calibration, incident runbook, independent review | Candidate is not general availability |
| G4 — Controlled production | Small blast-radius deployment with explicit owner approval | Approval record, monitored rollout, abort criteria, independently exported checkpoints, rehearsed rollback | No arbitrary-shift or per-task safety guarantee |
| G5 — Continuous evidence | Changes improve through reviewed evidence loops | Append-only reports, regression corpora, capsule-specific recalibration, independent verifier review, rollback evidence | No unreviewed self-modification |

A later gate cannot be claimed while an earlier required gate is failed, blocked, or untested. A pass is scoped to environment, repository state, capsule, contract, and evidence origin.

## Production workstreams

### 1. Choose the narrow pilot

Select one low-blast-radius application before building general infrastructure. Good first pilots include exact structured output, a coding-agent workspace write behind a recording fake tool, or an offline evidence-verification service. Poor first pilots include physical actuators, autonomous cloud administration, financial transactions, and unsupervised production policy changes.

Define the artifact, mandatory checks, operating design domain, fallback, failure cost, owner, and reviewer. Write down what is explicitly outside scope.

### 2. Establish complete mediation

Generation and tool proposal must remain untrusted. A production adapter must establish that covered side effects cannot bypass the acceptance path. Test direct calls, alternate tool names, retries, concurrent requests, malformed evidence, timeout, crash, replay, and confused-deputy approval binding.

The current trajectory auditor is not this boundary. Build a pre-action gateway with a recording fake tool first, then adapt one real tool under least privilege.

### 3. Make evidence durable and authenticated

Separate four properties:

1. canonical integrity of retained records;
2. trusted-signer authentication;
3. independent checkpoint retention and restoration;
4. capture completeness and source authenticity.

Test interrupted append, partial write, stale checkpoints, competing writers, replacement, truncation, key substitution, rotation, revocation, and restore. Never treat an embedded public key as an independent trust root.

### 4. Replace predictions with measured resources

Start with one workload and measure verified acceptance, abstention, actual p50/p95/p99 latency, memory high-water marks, energy where available, thermal behavior, and downstream failure. Record sensor scope and sampling gaps. Predicted memory, energy, and latency are not measured resources.

Resource optimization comes only after correctness and enforcement baselines. No hard-real-time claim follows from host averages or percentiles.

### 5. Build real evaluation and calibration sets

Preserve evidence origin and capsule version. Separate deterministic rechecks, simulations, model judgments, recorded replay, and physical observations. Evaluate named groups, support, label quality, and shift. Keep failing and unknown groups fail-closed.

A certificate change requires fresh calibration. A verifier change requires independent review. A model-generated policy never deploys automatically.

### 6. Release through reversible stages

Use shadow, canary, active, rollback, and quarantine as operational states with real abort criteria. Protect signing and deployment identities separately. Retain checkpoints independently. Rehearse restore and rollback before rollout. Keep the first production scope small enough to stop safely.

### 7. Learn through append-only evidence

The field lab turns each environment into a source of versioned reports, not a source of unreviewed truth. The synthesizer identifies uncovered experiments and contradictions. Agents propose changes; tests and reviewers decide whether those changes preserve invariants.

## Agent orchestration

Use small independent roles rather than a council sharing one unchecked conclusion:

| Role | Responsibility | Must not do |
|---|---|---|
| Coordinator | Select uncovered experiment, prevent duplicate work, maintain dependency graph | Convert recommendations into deployment approval |
| Environment agent | Run one platform baseline and platform-specific experiments | Generalize its result to other hosts |
| Domain-adapter agent | Implement one narrow verifier or pre-action adapter | Expand operating scope implicitly |
| Adversarial agent | Attempt bypass, replay, timeout, stale evidence, and privacy attacks | Repair the result by deleting negative evidence |
| Independent reviewer | Review verifier, risk-policy, key, and promotion changes | Review its own unexamined implementation |
| Owner/release authority | Approve cost, privilege, physical tests, deployment, and publication | Delegate irreversible approval to an agent |

One agent may hold several roles during early research, but verifier promotion still requires independent review before production use.

## Highest-value known-unknowns

1. Can a covered mock side effect be proven impossible before acceptance, including timeout and bypass cases?
2. What filesystem and interruption behavior actually determines ledger durability?
3. How are trusted keys stored, rotated, revoked, and recovered on each platform?
4. Which telemetry gaps can be detected, and which remain fundamentally unobservable?
5. Which resource counters correspond to the workload rather than the host or VM as a whole?
6. What real evidence invalidates a certificate after capsule or population shift?
7. Can restoration and rollback be demonstrated rather than documented aspirationally?
8. Which results reproduce across architectures, and which expose hidden POSIX, filesystem, clock, or hardware assumptions?

The executable catalog in `field_lab/experiment_catalog.json` decomposes these into environment-specific experiments.

## How to begin

Coding agents start at the repository-root `AGENTS.md`, then use the [field-lab guide](field-lab/README.md). Platform assignments are available for [Jetson Thor](field-lab/JETSON_THOR.md), [OCI](field-lab/ORACLE_OCI.md), [WSL](field-lab/WSL.md), and [native Windows](field-lab/WINDOWS.md).
