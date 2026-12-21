# Tutorial 08: Finite-sample mean-risk calibration

## Goal

Calibrate an acceptance threshold while distinguishing population mean loss from per-task safety.

## Run

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.tutorials
```

The `risk_calibration` section generates independent synthetic unsafe outcomes with expected rate 0.02, then searches a fixed threshold grid. Acceptance means:

```text
predicted_failure <= threshold
```

The calibration loss is unsafe acceptance.

## Observed outcomes

Using seed 9, `alpha = 0.05`, and `delta = 0.05`:

| Samples | Result |
|---:|---|
| 20 | No certificate; fail closed |
| 200 | No certificate; fail closed |
| 2,000 | Certificate at threshold 0.8; upper bound about 0.0487 |
| 10,000 | Certificate at threshold 1.0; upper bound about 0.0396 |

Small samples do not provide enough evidence for this target. That is desirable behavior, not a bug to tune away.

## Method

For each threshold, the lab computes empirical mean unsafe acceptance plus a one-sided Hoeffding margin. A union bound across the fixed threshold grid accounts for selecting among those thresholds.

Under i.i.d. calibration samples and bounded loss, the resulting statement concerns **mean unsafe-acceptance rate on the calibration population**, with high-probability uncertainty control.

It does not establish:

- a conditional failure probability for one incoming task;
- safety under arbitrary distribution shift;
- coverage for a new model or capsule;
- correctness of the unsafe-outcome labels;
- completeness of deterministic verification.

## Version binding

Each certificate contains a calibration-set hash, capsule hash, risk class, method, loss definition, and sample size. `../examples/plans/certified-local.json` demonstrates the matching case. Changing `capsule_hash` makes the policy reject the certificate.

A new capsule starts without a valid new statistical certificate by default. Old evidence may inform review, but it is not silently reused as a guarantee.

## Exercise

1. Increase `delta` toward 0.2 and observe the smaller uncertainty margin. Explain what confidence was traded away.
2. Increase the synthetic unsafe rate from 0.02 to 0.10. More configurations should fail closed.
3. Change only the capsule hash and run the routing scenario. The old certificate must not authorize the new version.

## Production warning

Field calibration needs representative, independently labeled outcomes, versioned data, documented shift boundaries, and ongoing monitoring. The synthetic labels here prove code behavior only.

Next: `09-resource-governor.md`.
