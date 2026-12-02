import unittest

import numpy as np
from scipy.stats import norm

from risk_platform.backtesting import coverage_statistics
from risk_platform.models import ewma_gaussian, gaussian, historical, tail_weights


class RiskModelTests(unittest.TestCase):
    def test_empirical_var_and_fractional_es_by_hand(self):
        # Worst 25% of 10 equally likely observations = 2.5 observations.
        losses = np.arange(10, dtype=float)
        result = historical(losses, .75)
        self.assertEqual(result.var, 7.)
        self.assertAlmostEqual(result.es, (9 + 8 + .5 * 7) / 2.5)

    def test_exact_integer_tail_mass(self):
        losses = np.arange(100, dtype=float)
        result = historical(losses, .99)
        self.assertEqual(result.var, 98.)
        self.assertAlmostEqual(result.es, 99.)

    def test_tied_boundary_shared_equally(self):
        weights = tail_weights([10, 5, 5, 1], .625)
        np.testing.assert_allclose(weights, [2/3, 1/6, 1/6, 0])

    def test_tail_smaller_than_one_observation(self):
        self.assertAlmostEqual(historical([1, 2, 3], .99).es, 3.)
        self.assertAlmostEqual(tail_weights([1, 2], 1 - 1e-15).sum(), 1.)

    def test_all_gains_remain_negative_losses(self):
        result = historical([-4, -3, -2, -1], .75)
        self.assertEqual(result.var, -2)
        self.assertEqual(result.es, -1)

    def test_gaussian_matches_hand_formula(self):
        losses = np.array([-.02, 0, .02])
        result = gaussian(losses, .95)
        self.assertAlmostEqual(result.var, .02 * norm.ppf(.95))
        self.assertAlmostEqual(result.es, .02 * norm.pdf(norm.ppf(.95)) / .05)

    def test_ewma_weights_recency(self):
        recent = ewma_gaussian([0] * 19 + [.1], .99, .8)
        old = ewma_gaussian([.1] + [0] * 19, .99, .8)
        self.assertGreater(recent.var, old.var)

    def test_positive_homogeneity_and_es_order(self):
        losses = np.random.default_rng(7).normal(0, .02, 252)
        for model in [historical, gaussian, ewma_gaussian]:
            with self.subTest(model=model.__name__):
                original, scaled = model(losses), model(losses * 3)
                self.assertGreaterEqual(original.es, original.var)
                self.assertAlmostEqual(scaled.var, 3 * original.var)
                self.assertAlmostEqual(scaled.es, 3 * original.es)

    def test_zero_volatility(self):
        for model in [historical, gaussian, ewma_gaussian]:
            self.assertEqual(model(np.zeros(20)).var, 0)
            self.assertEqual(model(np.zeros(20)).es, 0)

    def test_invalid_inputs_rejected(self):
        for losses, confidence in [([1, np.nan], .99), ([1, 2], 1), ([1, 2], 0), ([1], .99)]:
            with self.subTest(losses=losses, confidence=confidence), self.assertRaises(ValueError):
                historical(losses, confidence)


class CoverageTests(unittest.TestCase):
    def test_kupiec_zero_breaches_boundary(self):
        result = coverage_statistics([0] * 100, .99)
        self.assertAlmostEqual(result["kupiec_lr"], -2 * 100 * np.log(.99))
        self.assertIsNone(result["independence_p"])

    def test_kupiec_all_breaches_boundary(self):
        result = coverage_statistics([1] * 100, .99)
        self.assertAlmostEqual(result["kupiec_lr"], -2 * 100 * np.log(.01))
        self.assertLess(result["exact_coverage_p"], .05)

    def test_cluster_diagnostic_detects_clustering(self):
        hits = [0] * 100 + [1] * 30 + [0] * 100
        result = coverage_statistics(hits, .9)
        self.assertLess(result["independence_p"], .001)
        self.assertEqual(result["transitions"], [[198, 1], [1, 29]])

    def test_exact_coverage_nominal_rate(self):
        result = coverage_statistics([1] * 10 + [0] * 990, .99)
        self.assertAlmostEqual(result["exact_coverage_p"], 1.)
        self.assertAlmostEqual(result["kupiec_lr"], 0.)

    def test_invalid_breach_sequence(self):
        for hits in [[], [0, 2], [np.nan]]:
            with self.assertRaises(ValueError):
                coverage_statistics(hits, .99)


if __name__ == "__main__":
    unittest.main()
