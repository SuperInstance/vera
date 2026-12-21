import unittest

import numpy as np

from vera_policy.audit import bounded_audit_propensities, capped_importance_weights
from vera_policy.governor import VirtualQueue
from vera_policy.simulate import run_simulation


class RuntimeMathTests(unittest.TestCase):
    def test_virtual_queue_is_bounded_below_by_zero(self):
        queue = VirtualQueue(budget_per_slot=2.0)
        queue.update(5.0)
        self.assertEqual(queue.backlog, 3.0)
        queue.update(0.0)
        self.assertEqual(queue.backlog, 1.0)
        queue.update(0.0)
        self.assertEqual(queue.backlog, 0.0)

    def test_audit_mixture_preserves_support_and_caps_weights(self):
        probabilities = bounded_audit_propensities(
            np.array([100.0, 1.0, 1.0, 1.0]),
            np.array(["rare", "common", "common", "common"]),
        )
        self.assertAlmostEqual(float(probabilities.sum()), 1.0)
        self.assertTrue(np.all(probabilities > 0))
        weights = capped_importance_weights(np.array([0.5, 0.001]), cap=20.0)
        np.testing.assert_array_equal(weights, np.array([2.0, 20.0]))

    def test_simulation_reports_population_estimates(self):
        result = run_simulation(samples=5000, seed=7)
        self.assertIn("doubly_robust", result["estimates"])
        self.assertLess(result["absolute_error"]["doubly_robust"], 0.03)
        self.assertIn("No per-task", result["scope"])


if __name__ == "__main__":
    unittest.main()
