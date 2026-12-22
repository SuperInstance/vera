# VERA architecture

## Purpose

VERA selects an execution plan for an outcome contract, executes untrusted generators, evaluates scoped evidence, and records enough provenance to audit or replay the decision. Models, tools, retrieval, cloud teachers, and human review are execution options rather than intrinsic trust tiers.

## Flow

```text
OutcomeContract
      |
      v
Plan offers + predictions ----> hard-constraint filter
      |                              |
      |                              +-- no feasible plan -> fallback
      v
Value-of-computation selection
      |
      v
Untrusted Generate -> scoped Verify -> AssuranceReport
      |
      +-- accepted artifact
      +-- rejected artifact -> repair/escalate/fallback in a higher-level controller
      |
      v
DecisionRecord -> hash-chained Ledger -> independently retained Checkpoint
```

The Stage A runtime intentionally supports only `Generate` and `Verify`. Other typed steps are schema extensions and are rejected until an adapter implements them.

## Planes

### Contract and policy plane

`OutcomeContract` defines mandatory checks, risk class, resource budgets, cloud policy, capsule identity, and fallback. `vera-policy` removes plans that cannot demonstrate feasibility. Unknown resource predictions do not satisfy hard budgets.

The current objective is predicted loss plus weighted latency, energy, cloud cost, and memory. Weights are explicit configuration, not physical constants.

### Execution plane

`vera-runtime` resolves generators and verifiers by stable identifiers, enforces generation deadline and output-size limits, computes artifact hashes, and derives an assurance report. Unsupported steps fail instead of disappearing from execution.

### Evidence plane

`vera-ledger` stores complete decision records in a sequence-numbered hash chain. Signed checkpoints allow an independent verifier to detect retained-history modification, extension, or truncation relative to that checkpoint.

The Python research preview adds a complementary trajectory-audit path:

```text
ordered adapter events + trajectory contract
                    |
                    v
       deterministic audit -> pass / fail / incomplete
                    |
                    +-> first violating rule and event
                    |
                    v
 contract-referenced payload projection -> frozen CI regression
```

This layer checks procedural predicates across events rather than artifact predicates alone. It does not establish capture completeness, intercept tool side effects, or authenticate the trace. See `TRAJECTORIES.md` and `OPENTELEMETRY.md`.

### Adaptation plane

Capsules have explicit types and states:

```text
Draft -> ShadowReplay -> Canary -> Active -> RolledBack
                     \-> Quarantined
```

A `VerifierChangeRequest` requires a reviewer distinct from its author. A capability capsule contains no authority to change verification policy.

## Residency

Artifact lifecycle is separate from pinning and accelerator partition:

```text
ColdOnNvme -> Loading -> Resident -> Evicting -> ColdOnNvme
                  \        |
                   \       +-> Quarantined
                    +-> Quarantined
```

Loads carry a generation number. Leases prevent eviction during use. This is a correctness model, not an NVMe latency model.

## Replay levels

1. **Decision replay:** categorical selection from the ordered propensity map and recorded random draw.
2. **Verifier replay:** deterministic recheck under an explicitly controlled adapter environment.
3. **Inference re-execution:** outside Stage A; fresh GPU execution must not be called bit-exact without runtime-specific evidence.
4. **Physical reconstruction:** forensic interpretation, not recreation of an unexecuted physical counterfactual.

Trajectory-regression replay is a deterministic contract recheck over frozen projected events. It compares audit status, first violation rule, and trace hash; it is neither decision replay nor re-execution of the original model and tools.

## Domain integration

The included exact-JSON verifier demonstrates scoped proof only. A marine, robotics, code, or industrial deployment must supply its own operational design domain, predicates, assumptions, safety controller, test evidence, and incident process. See `ADAPTERS.md`.
