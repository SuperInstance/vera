"""Synthetic estimator-mechanics demonstration, not a safety validation."""

from __future__ import annotations

import argparse
import json

import numpy as np

from .bandit import direct_method, doubly_robust, inverse_propensity_weighting


def run_simulation(samples: int = 20_000, seed: int = 42) -> dict:
    if samples < 100:
        raise ValueError("use at least 100 samples")
    rng = np.random.default_rng(seed)
    features = np.column_stack(
        [
            rng.uniform(0, 1, samples),
            rng.uniform(0, 1, samples),
            rng.uniform(0, 0.5, samples),
            np.ones(samples),
        ]
    )
    weights = np.array(
        [
            [1.8, 1.2, 0.8, -2.2],
            [0.8, 0.6, 0.4, -1.7],
            [0.2, 0.2, 0.1, -1.2],
        ]
    )
    logits = features @ weights.T
    true_loss = 1.0 / (1.0 + np.exp(-logits))
    n_actions = true_loss.shape[1]

    # Uniform behavior gives known overlap. In production, sparse or zero
    # support must be handled explicitly rather than hidden by clipping.
    behavior = np.full_like(true_loss, 1.0 / n_actions)
    draws = rng.uniform(0, 1, samples)
    actions = (draws[:, None] > behavior.cumsum(axis=1)).sum(axis=1)
    observed_loss = rng.binomial(1, true_loss[np.arange(samples), actions]).astype(float)

    costs = np.array([0.0, 0.1, 0.5])
    best = np.argmin(true_loss + costs, axis=1)
    target = np.eye(n_actions)[best]
    true_value = float(np.mean(np.sum(target * true_loss, axis=1)))

    # An oracle-plus-noise outcome model isolates estimator mechanics. It is
    # deliberately not presented as a trained or cross-fitted production model.
    q_hat = np.clip(true_loss + rng.normal(0, 0.04, true_loss.shape), 0, 1)
    dm = direct_method(q_hat, target)
    ips = inverse_propensity_weighting(
        observed_loss, actions, behavior, target, q_shape=true_loss.shape
    )
    dr = doubly_robust(q_hat, observed_loss, actions, behavior, target)
    return {
        "samples": samples,
        "seed": seed,
        "true_target_mean_loss": true_value,
        "estimates": {
            "direct_method": dm,
            "inverse_propensity_weighting": ips,
            "doubly_robust": dr,
        },
        "absolute_error": {
            "direct_method": abs(dm - true_value),
            "inverse_propensity_weighting": abs(ips - true_value),
            "doubly_robust": abs(dr - true_value),
        },
        "scope": (
            "Synthetic population-value estimation with known uniform behavior "
            "propensities and an oracle-plus-noise outcome model. No per-task "
            "safety, physical counterfactual, or non-stationary guarantee."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=20_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(json.dumps(run_simulation(args.samples, args.seed), indent=2))


if __name__ == "__main__":
    main()
