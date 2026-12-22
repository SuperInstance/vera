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

## Trajectory contracts and incident replay

From the repository root:

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory audit \
  --contract examples/trajectories/workspace-contract.json \
  --trace examples/trajectories/safe-trace.json
PYTHONPATH=policy_lab/src python3 -m vera_policy.trajectory replay \
  --case examples/trajectories/missing-approval-regression.json
```

After installation, use `vera-trace audit`, `vera-trace freeze`, and `vera-trace replay`. Final audits require a terminal event; `--live-prefix` explicitly relaxes only that requirement. A failing audit exits 1. Invalid input exits 2.

Freezing retains only payload paths referenced by the contract. It is data minimization, not anonymization or signer authentication. See `../tutorials/11-trajectory-regressions.md` and `../docs/TRAJECTORIES.md`.

## Stratified risk calibration

`calibrate_stratified_acceptance_thresholds` divides global `delta` across named groups and applies the existing Hoeffding threshold-grid bound within each group. Every group must satisfy `alpha`; one infeasible group returns `None` for the entire certificate. `threshold_for` returns `None` for unknown groups.

Run the synthetic pooled-versus-stratified demonstration:

```bash
PYTHONPATH=policy_lab/src python3 examples/risk-certificates/stratified_demo.py
```

This remains bounded mean-loss calibration for named populations. It does not certify individual tasks, unseen groups, or shifted distributions. See `../tutorials/12-stratified-risk.md`.

## Tests

From the repository root:

```bash
PYTHONPATH=policy_lab/src python3 -m unittest discover -s policy_lab/tests -v
```

The tests check estimator identities and validation, support rejection, certificate binding, pooled-versus-stratified failure behavior, trajectory ordering and correlation, first-violation localization, privacy-minimizing replay, audit caps, queue recovery, and reproduced tutorial outputs.

## Interpreting results

- A lower error in one synthetic run is not a universal estimator ranking.
- A certificate is bound to one capsule, calibration set, loss, and population.
- `None` from calibration means no offered threshold meets the requirement.
- `None` from stratified calibration can mean one group failed even when pooled calibration passed.
- A trajectory `pass` covers only the supplied trace and rules, not complete capture or semantic safety.
- A successful regression replay can reproduce an expected failure; it does not mean the incident trace passed.
- Capped importance weights reduce variance at the cost of bias.
- A virtual queue is an average-budget mechanism, not a deadline scheduler.
