import unittest

import numpy as np

from vera_policy.risk import calibrate_acceptance_threshold


class RiskCalibrationTests(unittest.TestCase):
    def test_certificate_is_version_bound(self):
        certificate = calibrate_acceptance_threshold(
            predicted_failure=np.linspace(0, 1, 1000),
            unsafe_outcome=np.zeros(1000),
            thresholds=np.linspace(0, 1, 11),
            alpha=0.1,
            delta=0.05,
            capsule_hash="capsule-a",
            calibration_set_hash="calibration-a",
            risk_class="high",
        )
        self.assertIsNotNone(certificate)
        self.assertTrue(certificate.applies_to("capsule-a", "high"))
        self.assertFalse(certificate.applies_to("capsule-b", "high"))
        self.assertIn("mean", certificate.loss_definition)

    def test_no_feasible_threshold_fails_closed(self):
        certificate = calibrate_acceptance_threshold(
            predicted_failure=np.zeros(100),
            unsafe_outcome=np.ones(100),
            thresholds=np.array([0.0, 0.5, 1.0]),
            alpha=0.01,
            delta=0.05,
            capsule_hash="capsule-a",
            calibration_set_hash="calibration-a",
            risk_class="safety_critical",
        )
        self.assertIsNone(certificate)


if __name__ == "__main__":
    unittest.main()
