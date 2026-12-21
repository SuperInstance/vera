import unittest

from vera_policy.tutorials import run_all


class ReproducedTutorialTests(unittest.TestCase):
    def test_documented_experiments_remain_reproducible(self):
        results = run_all()
        self.assertEqual(len(results["estimator_convergence"]), 4)
        calibration = results["risk_calibration"]
        self.assertIsNone(calibration[0]["certificate"])
        self.assertIsNone(calibration[1]["certificate"])
        self.assertIsNotNone(calibration[2]["certificate"])
        self.assertIsNotNone(calibration[3]["certificate"])
        self.assertEqual(
            results["virtual_queue"]["overload_backlog"], [3.0, 6.0, 9.0, 12.0]
        )
        self.assertTrue(
            all(p > 0 for p in results["audit_allocation"]["propensities"])
        )


if __name__ == "__main__":
    unittest.main()
