# Tutorial 03: Risk-aware value-of-computation routing

## Goal

Understand how VERA compares execution plans without treating model size or precision as a trust hierarchy.

## The objective

The reference selector minimizes:

\[
\hat L_a C_{fail}+\lambda_t\hat T_a+\lambda_e\hat E_a+\lambda_\$\hat C_a+\lambda_m\hat M_a
\]

after removing plans that violate hard constraints. The estimates are predictions. Deadline, cloud, memory, energy, and risk-certificate checks are separate feasibility decisions.

## Fixtures

- `examples/contracts/high-risk-certified.json`
- `examples/plans/certified-local.json`
- `examples/plans/uncertified-local.json`
- `examples/plans/cloud-specialist.json`
- `examples/risk-certificates/synthetic-demo.json`

The certified fixture carries `upper_mean_loss: 0.05` against a contract ceiling of `0.1`, and its capsule and risk class match. The certificate is explicitly marked as documentation evidence, not field calibration.

## Run the routing scenarios

```bash
cargo run -p vera-cli -- scenarios
```

Relevant observations:

- `version_bound_certificate_permits_plan` selects and accepts `certified_local`.
- `missing_risk_certificate_fails_closed` rejects the uncertified alternative.
- `cloud_forbidden_rejected_with_reason` selects the local plan even though the cloud offer has lower predicted loss.
- `unknown_resource_does_not_satisfy_hard_budget` rejects unknown energy under a hard energy budget.

Rejected-plan reasons are retained in `PolicyChoice.rejected_plans` for audit and diagnosis.

## Exploration and propensities

For low-risk tasks, epsilon can distribute probability across feasible plans. The complete map is logged:

```text
plan A -> 0.5
plan B -> 0.5
```

The `exploration_is_risk_aware_and_replayable` scenario uses a draw of `0.9` and selects B. For a high-risk contract, the same requested epsilon is forced to zero; the best deterministic plan receives probability 1.0.

This is intentional: live high-risk experimentation is not a safe default. Use shadow evaluation or an approved test environment.

## Off-policy warning

A logged propensity is useful only if it describes the actual behavior policy and candidate set. Never invent a propensity after execution. Zero-support regions cannot be repaired by assigning an arbitrary floor during analysis; that changes the estimand and hides missing information.

## Exercise

Change the cloud offer to `cloud_policy: allowed`, give it a feasible deadline and certificate where required, and compare expected costs. Execution still requires a real cloud adapter; the Stage A runtime deliberately rejects `CloudTeacher` steps.

Next: `04-ledger-and-replay.md`.
