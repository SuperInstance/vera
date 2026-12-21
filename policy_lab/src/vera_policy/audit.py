"""Support-preserving audit allocation helpers."""

from __future__ import annotations

import numpy as np

Array = np.ndarray


def bounded_audit_propensities(
    information_scores: Array,
    strata: Array,
    *,
    information_fraction: float = 0.7,
    probability_floor: float = 1e-4,
) -> Array:
    """Mix stratified support with information-directed auditing.

    A non-zero base allocation preserves opportunities to observe regions far
    from the current decision boundary. This is an allocation heuristic, not a
    claim of optimal information gain.
    """
    scores = np.asarray(information_scores, dtype=float)
    strata = np.asarray(strata)
    if scores.ndim != 1 or strata.shape != scores.shape:
        raise ValueError("scores and strata must be equal-length vectors")
    if not np.all(np.isfinite(scores)) or np.any(scores < 0) or scores.sum() == 0:
        raise ValueError("scores must be finite, non-negative, and not all zero")
    if not (0 <= information_fraction <= 1) or not (0 < probability_floor < 1):
        raise ValueError("invalid mixture or probability floor")

    n = len(scores)
    _, labels = np.unique(strata, return_inverse=True)
    n_strata = labels.max() + 1
    base = np.zeros(n, dtype=float)
    for label in range(n_strata):
        members = labels == label
        base[members] = 1.0 / (n_strata * members.sum())
    information = scores / scores.sum()
    probabilities = (1.0 - information_fraction) * base + information_fraction * information
    probabilities = np.maximum(probabilities, probability_floor)
    return probabilities / probabilities.sum()


def capped_importance_weights(selected_propensities: Array, cap: float) -> Array:
    """Return capped weights; users must report the resulting clipping bias."""
    propensities = np.asarray(selected_propensities, dtype=float)
    if cap <= 1 or np.any(propensities <= 0) or not np.all(np.isfinite(propensities)):
        raise ValueError("invalid propensities or cap")
    return np.minimum(1.0 / propensities, cap)
