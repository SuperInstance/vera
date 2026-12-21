"""VERA policy research utilities.

These functions estimate population quantities under stated assumptions. They
are not per-task safety certificates or substitutes for physical validation.
"""

from .audit import bounded_audit_propensities, capped_importance_weights
from .bandit import (
    direct_method,
    doubly_robust,
    effective_sample_size,
    inverse_propensity_weighting,
)
from .governor import VirtualQueue
from .risk import RiskCertificate, calibrate_acceptance_threshold

__all__ = [
    "RiskCertificate",
    "VirtualQueue",
    "bounded_audit_propensities",
    "calibrate_acceptance_threshold",
    "capped_importance_weights",
    "direct_method",
    "doubly_robust",
    "effective_sample_size",
    "inverse_propensity_weighting",
]
