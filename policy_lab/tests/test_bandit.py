import unittest

import numpy as np

from vera_policy.bandit import (
    direct_method,
    doubly_robust,
    effective_sample_size,
    inverse_propensity_weighting,
)


class BanditEstimatorTests(unittest.TestCase):
    def setUp(self):
        self.q = np.array([[0.1, 0.8], [0.2, 0.7], [0.3, 0.6], [0.4, 0.5]])
        self.target = np.tile(np.array([[1.0, 0.0]]), (4, 1))
        self.behavior = np.full((4, 2), 0.5)
        self.actions = np.array([0, 1, 0, 1])
        self.losses = np.array([0.0, 1.0, 1.0, 0.0])

    def test_dr_equals_direct_value_with_perfect_outcome_model(self):
        expected = direct_method(self.q, self.target)
        actual = doubly_robust(
            self.q, self.losses, self.actions, self.behavior, self.target
        )
        # Corrections are zero only where outcomes equal predictions; construct
        # a second exact case instead of assuming stochastic residuals vanish.
        exact_losses = self.q[np.arange(4), self.actions]
        self.assertAlmostEqual(
            doubly_robust(
                self.q, exact_losses, self.actions, self.behavior, self.target
            ),
            expected,
        )
        self.assertTrue(np.isfinite(actual))

    def test_ips_rejects_zero_logged_support(self):
        behavior = self.behavior.copy()
        behavior[0, 0] = 0.0
        behavior[0, 1] = 1.0
        with self.assertRaises(ValueError):
            inverse_propensity_weighting(
                self.losses,
                self.actions,
                behavior,
                self.target,
                q_shape=self.q.shape,
            )

    def test_effective_sample_size(self):
        self.assertAlmostEqual(effective_sample_size(np.ones(10)), 10.0)


if __name__ == "__main__":
    unittest.main()
