"""Reproducible outputs used by the repository's statistical tutorials."""

from __future__ import annotations

import json

import numpy as np

from .audit import bounded_audit_propensities, capped_importance_weights
from .governor import VirtualQueue
from .risk import calibrate_acceptance_threshold
from .simulate import run_simulation


def run_all() -> dict:
    convergence = []
    for samples in (1_000, 5_000, 20_000, 50_000):
        result = run_simulation(samples=samples, seed=42)
        convergence.append(
            {
                "samples": samples,
                "absolute_error": result["absolute_error"],
            }
        )

    calibration = []
    rng = np.random.default_rng(9)
    for samples in (20, 200, 2_000, 10_000):
        predicted = rng.uniform(0, 1, samples)
        # Expected 2% unsafe outcomes; each sample size gets a fresh finite set.
        unsafe = rng.binomial(1, 0.02, samples).astype(float)
        certificate = calibrate_acceptance_threshold(
            predicted,
            unsafe,
            np.linspace(0, 1, 11),
            alpha=0.05,
            delta=0.05,
            capsule_hash=f"capsule-{samples}",
            calibration_set_hash=f"calibration-{samples}",
            risk_class="high",
        )
        calibration.append(
            {
                "samples": samples,
                "certificate": None if certificate is None else certificate.to_dict(),
            }
        )

    probabilities = bounded_audit_propensities(
        np.array([100.0, 1.0, 1.0, 1.0]),
        np.array(["rare", "common", "common", "common"]),
    )
    audit = {
        "propensities": probabilities.tolist(),
        "capped_weights_for_first_two": capped_importance_weights(
            probabilities[:2], cap=20.0
        ).tolist(),
        "note": "Non-zero base support remains; capped weights are biased by design.",
    }

    queue = VirtualQueue(budget_per_slot=2.0)
    overload = [queue.update(5.0) for _ in range(4)]
    recovery = [queue.update(0.0) for _ in range(5)]
    governor = {
        "overload_backlog": overload,
        "recovery_backlog": recovery,
        "note": "Backlog recovery is not a hard-deadline or thermal-safety guarantee.",
    }
    return {
        "estimator_convergence": convergence,
        "risk_calibration": calibration,
        "audit_allocation": audit,
        "virtual_queue": governor,
    }


def main() -> None:
    print(json.dumps(run_all(), indent=2))


if __name__ == "__main__":
    main()
