# VERA policy lab

This package contains small, inspectable numerical experiments for VERA. It is a research and teaching harness, not a trained production router.

## Estimator mechanics

```bash
PYTHONPATH=src python -m vera_policy --samples 20000 --seed 42
```

The synthetic environment has known behavior propensities, full overlap, bounded binary loss, and an oracle-plus-noise outcome model. It reports direct-method, inverse-propensity-weighted, and doubly-robust estimates of **target-policy population mean loss**.

The output is not a regret bound, a per-task risk estimate, or evidence that physical counterfactuals are observable.

## Reproduced tutorial experiments

```bash
PYTHONPATH=src python -m vera_policy.tutorials
```

This runs four groups:

1. DM/IPS/DR error at several sample sizes.
2. Mean-loss calibration at several finite sample sizes, including fail-closed outcomes.
3. Information-directed auditing with retained stratified support and capped weights.
4. Virtual-queue backlog during overload and recovery.

The corresponding explanations are in `../tutorials/07-off-policy-evaluation.md`, `../tutorials/08-risk-calibration.md`, and `../tutorials/09-resource-governor.md`.

## Tests

From the repository root:

```bash
PYTHONPATH=policy_lab/src python3 -m unittest discover -s policy_lab/tests -v
```

The tests check estimator identities and validation, support rejection, certificate binding, fail-closed calibration, audit caps, queue recovery, and the reproduced tutorial outputs.

## Interpreting results

- A lower error in one synthetic run is not a universal estimator ranking.
- A certificate is bound to one capsule, calibration set, loss, and population.
- `None` from calibration means no offered threshold meets the requirement.
- Capped importance weights reduce variance at the cost of bias.
- A virtual queue is an average-budget mechanism, not a deadline scheduler.
