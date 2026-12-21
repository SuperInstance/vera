"""Off-policy value estimators for logged contextual-bandit data."""

from __future__ import annotations

import numpy as np

Array = np.ndarray


def _validate(
    q_hat: Array,
    losses: Array,
    actions: Array,
    behavior_propensities: Array,
    target_policy: Array,
) -> tuple[Array, Array, Array, Array, Array]:
    q_hat = np.asarray(q_hat, dtype=float)
    losses = np.asarray(losses, dtype=float)
    actions = np.asarray(actions, dtype=int)
    behavior = np.asarray(behavior_propensities, dtype=float)
    target = np.asarray(target_policy, dtype=float)
    n, n_actions = q_hat.shape
    if not np.all(np.isfinite(q_hat)) or not np.all(np.isfinite(losses)):
        raise ValueError("q_hat and losses must be finite")
    if losses.shape != (n,) or actions.shape != (n,):
        raise ValueError("losses and actions must have one entry per context")
    if behavior.shape != (n, n_actions) or target.shape != (n, n_actions):
        raise ValueError("policy matrices must match q_hat shape")
    if np.any(actions < 0) or np.any(actions >= n_actions):
        raise ValueError("logged action is out of range")
    for name, matrix in (("behavior", behavior), ("target", target)):
        if np.any(matrix < 0) or not np.all(np.isfinite(matrix)):
            raise ValueError(f"{name} propensities must be finite and non-negative")
        if not np.allclose(matrix.sum(axis=1), 1.0, atol=1e-9):
            raise ValueError(f"{name} propensities must sum to one per context")
    selected = behavior[np.arange(n), actions]
    if np.any(selected <= 0):
        raise ValueError("logged actions must have positive behavior propensity")
    return q_hat, losses, actions, behavior, target


def direct_method(q_hat: Array, target_policy: Array) -> float:
    """Direct-method estimate; its validity depends on outcome-model quality."""
    q_hat = np.asarray(q_hat, dtype=float)
    target = np.asarray(target_policy, dtype=float)
    if q_hat.shape != target.shape:
        raise ValueError("q_hat and target_policy shapes must match")
    if not np.allclose(target.sum(axis=1), 1.0, atol=1e-9):
        raise ValueError("target policy rows must sum to one")
    return float(np.mean(np.sum(target * q_hat, axis=1)))


def inverse_propensity_weighting(
    losses: Array,
    actions: Array,
    behavior_propensities: Array,
    target_policy: Array,
    q_shape: tuple[int, int] | None = None,
) -> float:
    """IPS estimate of target-policy mean loss under overlap."""
    actions = np.asarray(actions, dtype=int)
    behavior = np.asarray(behavior_propensities, dtype=float)
    target = np.asarray(target_policy, dtype=float)
    losses = np.asarray(losses, dtype=float)
    if q_shape is not None:
        dummy = np.zeros(q_shape)
        _, losses, actions, behavior, target = _validate(
            dummy, losses, actions, behavior, target
        )
    n = losses.shape[0]
    rows = np.arange(n)
    weights = target[rows, actions] / behavior[rows, actions]
    return float(np.mean(weights * losses))


def doubly_robust(
    q_hat: Array,
    losses: Array,
    actions: Array,
    behavior_propensities: Array,
    target_policy: Array,
) -> float:
    """DR estimate of target-policy mean loss.

    Requires known behavior propensities and overlap. Clipping is deliberately
    absent: callers must report any variance-reduction bias separately.
    """
    q_hat, losses, actions, behavior, target = _validate(
        q_hat, losses, actions, behavior_propensities, target_policy
    )
    n = len(actions)
    rows = np.arange(n)
    direct = np.sum(target * q_hat, axis=1)
    correction = target[rows, actions] / behavior[rows, actions] * (
        losses - q_hat[rows, actions]
    )
    return float(np.mean(direct + correction))


def effective_sample_size(weights: Array) -> float:
    weights = np.asarray(weights, dtype=float)
    if weights.ndim != 1 or np.any(weights < 0) or not np.all(np.isfinite(weights)):
        raise ValueError("weights must be a finite non-negative vector")
    total = weights.sum()
    if total == 0:
        return 0.0
    return float(total * total / np.sum(weights * weights))
