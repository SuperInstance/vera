# Tutorial 07: DM, IPS, and doubly-robust policy evaluation

## Goal

Estimate the population mean loss of a target routing policy from logged actions without pretending that unobserved physical counterfactuals are available.

## Run the basic experiment

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy --samples 20000 --seed 42
```

The environment has three actions, known uniform behavior probabilities, binary failure loss, and a deterministic target policy. It reports direct method (DM), inverse propensity weighting (IPS), and doubly robust (DR) estimates.

## The estimator

For target policy \(\pi\), behavior propensity \(e\), observed loss \(L\), and outcome model \(\hat Q\):

\[
\hat V_{DR}=\frac1N\sum_i\left[
\sum_a\pi(a\mid X_i)\hat Q(X_i,a)
+\frac{\pi(A_i\mid X_i)}{e(A_i\mid X_i)}
(L_i-\hat Q(X_i,A_i))
\right].
\]

The first term is the direct-model estimate. The second corrects it using the observed chosen action.

## Reproduce the convergence study

```bash
PYTHONPATH=policy_lab/src python3 -m vera_policy.tutorials
```

Observed absolute errors with seed 42, rounded to six decimals:

| Samples | DM | IPS | DR |
|---:|---:|---:|---:|
| 1,000 | 0.000917 | 0.022155 | 0.018983 |
| 5,000 | 0.000160 | 0.013100 | 0.002648 |
| 20,000 | 0.000076 | 0.004861 | 0.006781 |
| 50,000 | 0.000095 | 0.007138 | 0.006087 |

### Important interpretation

DM is smallest in most of these runs because the experiment deliberately gives it an oracle-plus-noise outcome model. This is not evidence that DM is generally superior. DR does not dominate every finite sample, and Monte Carlo error need not decrease monotonically for a single seed.

The experiment isolates estimator mechanics; it does not train or cross-fit a production outcome model.

## Support and weighting

The audit tutorial mixes information-directed scores with stratified base support. In the worked example, the rare high-score state receives probability about 0.8296, while each common state retains about 0.0568.

Capping weights limits variance but introduces bias. Report caps and effective sample size rather than calling the result unbiased.

## What the estimator cannot solve

- No logged support for an action in a context.
- Unknown or incorrectly reconstructed behavior probabilities.
- Adaptive multi-step traces analyzed with a single-step formula.
- Physical actions never executed in the real world.
- Non-stationary outcomes after a capsule update.
- Synthetic or model-judged outcomes mislabeled as physical truth.

## Exercise

Change behavior from uniform to highly skewed probabilities while preserving positive support. Compare IPS variance and effective sample size. Then introduce zero support for a logged action and observe validation failure; do not repair it by silently assigning a new propensity.

Next: `08-risk-calibration.md`.
