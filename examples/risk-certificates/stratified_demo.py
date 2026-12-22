"""Synthetic demonstration of separate and pooled mean-risk calibration."""

import json

import numpy as np

from vera_policy.risk import (
    calibrate_acceptance_threshold,
    calibrate_stratified_acceptance_thresholds,
)


PARAMETERS = {
    "alpha": 0.1,
    "delta": 0.1,
    "capsule_hash": "synthetic-capsule-v1",
    "calibration_set_hash": "synthetic-calibration-v1",
    "risk_class": "high",
}


def main() -> None:
    predicted = np.array([0.0] * 1000 + [0.9] * 1000)
    unsafe = np.array([0.0] * 1000 + [1.0] * 1000)
    strata = np.array(["routine"] * 1000 + ["external_write"] * 1000)
    certificate = calibrate_stratified_acceptance_thresholds(
        predicted,
        unsafe,
        strata,
        np.array([0.0, 0.5, 1.0]),
        **PARAMETERS,
    )
    assert certificate is not None

    # With only a permissive threshold on offer, the large safe group can hide
    # the unsafe minority in pooled calibration. Stratification must fail.
    pooled_predicted = np.zeros(10_100)
    pooled_unsafe = np.array([0.0] * 10_000 + [1.0] * 100)
    pooled_strata = np.array(["routine"] * 10_000 + ["rare_but_unsafe"] * 100)
    pooled = calibrate_acceptance_threshold(
        pooled_predicted,
        pooled_unsafe,
        np.array([1.0]),
        **PARAMETERS,
    )
    stratified = calibrate_stratified_acceptance_thresholds(
        pooled_predicted,
        pooled_unsafe,
        pooled_strata,
        np.array([1.0]),
        **PARAMETERS,
    )
    assert pooled is not None
    assert stratified is None

    print(json.dumps({
        "evidence_origin": "synthetic",
        "loss": "mean_unsafe_acceptance_on_each_named_calibration_population",
        "thresholds": {
            name: certificate.threshold_for(name)
            for name in ("routine", "external_write", "unseen_group")
        },
        "per_group_delta": {
            name: item.delta
            for name, item in certificate.certificates.items()
        },
        "pooled_minority_example": {
            "pooled_certified": pooled is not None,
            "pooled_upper_mean_loss": pooled.upper_mean_loss,
            "stratified_certified": stratified is not None,
        },
        "note": "Synthetic mechanics only; unseen groups and shifted populations are not certified.",
    }, indent=2))


if __name__ == "__main__":
    main()
