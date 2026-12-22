import unittest

import numpy as np

from vera_policy.risk import (
    calibrate_acceptance_threshold,
    calibrate_stratified_acceptance_thresholds,
)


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

    def test_non_vector_predictions_are_rejected(self):
        for predicted in (np.array(0.0), np.zeros((2, 2))):
            with self.subTest(shape=predicted.shape):
                with self.assertRaisesRegex(ValueError, "array shapes"):
                    calibrate_acceptance_threshold(
                        predicted_failure=predicted,
                        unsafe_outcome=np.zeros(predicted.shape),
                        thresholds=np.array([0.0]),
                        alpha=0.1,
                        delta=0.05,
                        capsule_hash="capsule-a",
                        calibration_set_hash="calibration-a",
                        risk_class="high",
                    )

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


class StratifiedRiskCalibrationTests(unittest.TestCase):
    @staticmethod
    def kwargs():
        return {
            "alpha": 0.1,
            "delta": 0.1,
            "capsule_hash": "capsule-a",
            "calibration_set_hash": "calibration-a",
            "risk_class": "high",
        }

    def test_groups_receive_separate_thresholds_and_delta_allocations(self):
        predicted = np.array([0.0] * 1000 + [0.9] * 1000)
        unsafe = np.array([0.0] * 1000 + [1.0] * 1000)
        strata = np.array(["routine"] * 1000 + ["external_write"] * 1000)
        certificate = calibrate_stratified_acceptance_thresholds(
            predicted,
            unsafe,
            strata,
            np.array([0.0, 0.5, 1.0]),
            **self.kwargs(),
        )
        self.assertIsNotNone(certificate)
        self.assertEqual(certificate.group_count, 2)
        self.assertEqual(certificate.threshold_for("routine"), 1.0)
        self.assertEqual(certificate.threshold_for("external_write"), 0.5)
        self.assertIsNone(certificate.threshold_for("unseen_group"))
        self.assertTrue(certificate.applies_to("capsule-a", "high"))
        self.assertFalse(certificate.applies_to("capsule-b", "high"))
        self.assertEqual(
            {item.delta for item in certificate.certificates.values()},
            {0.05},
        )

    def test_one_infeasible_group_invalidates_the_whole_certificate(self):
        predicted = np.array([0.0] * 10000 + [0.0] * 100)
        unsafe = np.array([0.0] * 10000 + [1.0] * 100)
        strata = np.array(["routine"] * 10000 + ["rare_but_unsafe"] * 100)
        pooled = calibrate_acceptance_threshold(
            predicted,
            unsafe,
            np.array([1.0]),
            **self.kwargs(),
        )
        self.assertIsNotNone(pooled)  # The large safe group hides the unsafe minority.
        stratified = calibrate_stratified_acceptance_thresholds(
            predicted,
            unsafe,
            strata,
            np.array([1.0]),
            **self.kwargs(),
        )
        self.assertIsNone(stratified)

    def test_invalid_strata_shapes_and_labels_are_rejected(self):
        base = {
            "predicted_failure": np.zeros(4),
            "unsafe_outcome": np.zeros(4),
            "thresholds": np.array([0.0]),
            **self.kwargs(),
        }
        with self.assertRaisesRegex(ValueError, "equal-length vectors"):
            calibrate_stratified_acceptance_thresholds(strata=np.array(["a"] * 3), **base)
        with self.assertRaisesRegex(ValueError, "non-empty string stratum"):
            calibrate_stratified_acceptance_thresholds(
                strata=np.array(["a", "b", "", "a"]), **base
            )
        with self.assertRaisesRegex(ValueError, "non-empty string stratum"):
            calibrate_stratified_acceptance_thresholds(
                strata=np.array([0, 1, 0, 1]), **base
            )


if __name__ == "__main__":
    unittest.main()
