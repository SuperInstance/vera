# Tutorial 12: Stratified mean-risk certificates

## Goal

Calibrate separate acceptance thresholds for named populations and fail closed when pooled performance would hide an unsafe minority.

This tutorial extends Tutorial 08. It changes the population structure, not the loss definition or the underlying Hoeffding method.

## Run the synthetic demonstration

```bash
PYTHONPATH=policy_lab/src python3 examples/risk-certificates/stratified_demo.py
```

Observed key results:

```json
{
  "thresholds": {
    "routine": 1.0,
    "external_write": 0.5,
    "unseen_group": null
  },
  "per_group_delta": {
    "external_write": 0.05,
    "routine": 0.05
  },
  "pooled_minority_example": {
    "pooled_certified": true,
    "pooled_upper_mean_loss": 0.02057757012443514,
    "stratified_certified": false
  }
}
```

The first example contains 1,000 synthetic rows in each of two groups. The `routine` group has no unsafe outcomes and receives the most permissive offered threshold. The `external_write` group has predicted failure 0.9 and unsafe outcome 1, so only thresholds below 0.9 avoid those acceptances; 0.5 is the most permissive feasible offered value.

`unseen_group` returns `null`: there is no pooled fallback threshold.

## Why the pooled example fails differently

The second constructed example has 10,000 safe routine rows and 100 unsafe rows in a small group. Only threshold 1.0 is offered, so accepting everything is the only available policy.

Pooled calibration certifies upper mean unsafe acceptance of approximately 0.0206 under `alpha = 0.1`. The small unsafe group disappears into the large safe population. Stratified calibration returns no certificate because that group cannot meet the same target.

This is a synthetic counterexample to pooled interpretation, not field evidence or a universal ranking of calibration methods.

## Method and guarantee

For \(G\) named groups, the implementation assigns:

\[
\delta_g = \delta/G.
\]

The existing calibrator then divides each \(\delta_g\) across the fixed threshold grid. A union bound therefore accounts for both threshold selection and all groups.

Under i.i.d. samples and bounded loss within each named calibration population, with probability at least \(1-\delta\), every selected group threshold has true mean unsafe acceptance no greater than its reported upper bound, and each upper bound is at most \(\alpha\). Cross-group independence is not required for this union bound.

If any group has no feasible threshold, the entire result is `None`. Do not discard that group and continue with the others.

The certificate still does **not** provide:

- per-task conditional risk;
- a threshold for an unseen group;
- coverage after arbitrary distribution shift;
- correctness of unsafe-outcome labels;
- validity for a changed capsule or operating domain;
- deterministic proof that an artifact or trajectory is safe.

## Use the result without a pooled fallback

```python
from vera_policy.risk import calibrate_stratified_acceptance_thresholds

certificate = calibrate_stratified_acceptance_thresholds(
    predicted_failure,
    unsafe_outcome,
    strata,
    thresholds,
    alpha=0.1,
    delta=0.1,
    capsule_hash="capsule-v3",
    calibration_set_hash="calibration-v7",
    risk_class="high",
)
if certificate is None or not certificate.applies_to("capsule-v3", "high"):
    raise RuntimeError("no applicable certificate; use the reviewed fallback")
threshold = certificate.threshold_for(current_group)
if threshold is None:
    raise RuntimeError("unknown stratum; do not inherit a pooled threshold")
```

Choose strata from operationally meaningful populations before looking at test outcomes. Document sample sizes, utility loss from stricter thresholds, and groups too small to certify. Intersectional groups can become sparse quickly; pooling them requires a new reviewed calibration design, not a silent fallback.

## Exercises

1. Reduce one group to 20 rows and observe the larger uncertainty margin.
2. Add a third group. Confirm that each group's `delta` becomes `delta / 3`.
3. Make only one group infeasible. Confirm that the whole certificate is `None`.
4. Compare utility across groups: the strictest group may require more abstention even when all groups satisfy the same risk target.
5. Change `capsule_hash` at deployment. `applies_to` must reject the old certificate.

For the research motivation and distinctions from role-stratified conformal risk control, see `../docs/RESEARCH_2026.md`. For normative interpretation, see `../docs/GUARANTEES.md`.
