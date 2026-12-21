"""Bounded mean-loss calibration with explicit population assumptions."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

Array = np.ndarray


@dataclass(frozen=True)
class RiskCertificate:
    method: str
    loss_definition: str
    upper_mean_loss: float
    alpha: float
    delta: float
    threshold: float
    capsule_hash: str
    calibration_set_hash: str
    risk_class: str
    sample_size: int

    def applies_to(self, capsule_hash: str, risk_class: str) -> bool:
        return self.capsule_hash == capsule_hash and self.risk_class == risk_class

    def to_dict(self) -> dict:
        return asdict(self)


def calibrate_acceptance_threshold(
    predicted_failure: Array,
    unsafe_outcome: Array,
    thresholds: Array,
    *,
    alpha: float,
    delta: float,
    capsule_hash: str,
    calibration_set_hash: str,
    risk_class: str,
) -> RiskCertificate | None:
    """Select an acceptance threshold using a simultaneous Hoeffding UCB.

    Acceptance is `predicted_failure <= threshold`. The loss is unsafe
    acceptance on the calibration distribution. A union bound over the supplied
    threshold grid accounts for selection. Under i.i.d. calibration samples,
    this gives a high-probability bound on **mean unsafe-acceptance rate**.
    It is not conditional per-task risk and is invalid after an unassessed
    capsule or population change. `None` means fail closed.
    """
    predicted = np.asarray(predicted_failure, dtype=float)
    unsafe = np.asarray(unsafe_outcome, dtype=float)
    grid = np.asarray(thresholds, dtype=float)
    n = predicted.shape[0]
    if unsafe.shape != (n,) or grid.ndim != 1 or len(grid) == 0:
        raise ValueError("invalid calibration array shapes")
    if n == 0 or not (0 < alpha <= 1) or not (0 < delta < 1):
        raise ValueError("invalid sample size or confidence parameters")
    if (
        not np.all(np.isfinite(predicted))
        or not np.all(np.isfinite(grid))
        or not np.all((0 <= unsafe) & (unsafe <= 1))
    ):
        raise ValueError("invalid predictions, thresholds, or bounded outcomes")
    if not capsule_hash or not calibration_set_hash:
        raise ValueError("calibration and capsule identities are required")

    # Sorting gives deterministic tie behavior. Unsafe acceptance is monotone
    # non-decreasing as the acceptance threshold becomes more permissive.
    grid = np.unique(grid)
    per_threshold_delta = delta / len(grid)
    margin = np.sqrt(np.log(1.0 / per_threshold_delta) / (2.0 * n))
    best: RiskCertificate | None = None
    for threshold in grid:
        accepted = predicted <= threshold
        losses = accepted * unsafe
        upper = min(1.0, float(losses.mean() + margin))
        if upper <= alpha:
            best = RiskCertificate(
                method="iid_bounded_mean_loss_hoeffding_union_bound_v1",
                loss_definition="mean_unsafe_acceptance_on_calibration_population",
                upper_mean_loss=upper,
                alpha=float(alpha),
                delta=float(delta),
                threshold=float(threshold),
                capsule_hash=capsule_hash,
                calibration_set_hash=calibration_set_hash,
                risk_class=risk_class,
                sample_size=n,
            )
    return best
