"""Property tests on synthetic inputs, independent of the study's cell data."""

from fractions import Fraction
from math import exp
import unittest

from src.fitting.gamma import GammaMetric, GammaObjective
from src.mtpl.minimax import certificate, dot, fixed_report_interval, observation


class RenewalBounds(unittest.TestCase):
    def test_constant_rates_leave_no_composition_risk(self):
        exposures = tuple(map(Fraction, range(1, 13)))
        rates = (Fraction(-3),) * 12
        for plan in ("A", "B", "C", "D", "E"):
            result = certificate(exposures, rates, Fraction(1, 10), plan)
            self.assertEqual(result.radius, 0)

    def test_more_information_cannot_widen_the_central_interval(self):
        e = tuple(map(Fraction, range(1, 13)))
        r = tuple(map(Fraction, (7, -4, 3, 5, 1, 1, -3, 2, 8, 0, 3, 3)))
        rho = Fraction(1, 10)
        centre = dot(e, r)
        radii = {}
        for plan in ("A", "B", "C", "D", "E"):
            with self.subTest(plan=plan):
                bound = certificate(e, r, rho, plan)
                radii[plan] = bound.radius
                self.assertEqual(bound.radius, dot(r, bound.shift))
                self.assertFalse(any(observation(bound.shift, plan)))
                self.assertTrue(all(abs(x) <= rho * w for x, w in zip(bound.shift, e)))
                limits = fixed_report_interval(e, r, rho, plan, observation(e, plan))
                self.assertEqual(limits, (centre - bound.radius, centre + bound.radius))
        for refinement in ("B", "C"):
            self.assertLessEqual(radii[refinement], radii["A"])
            self.assertLessEqual(radii["D"], radii[refinement])
        self.assertEqual(radii["E"], 0)

    def test_infeasible_renewal_report_is_rejected(self):
        e = (Fraction(1),) * 12
        wrong_total = tuple(v * 2 for v in observation(e, "B"))
        with self.assertRaises(ValueError):
            fixed_report_interval(e, e, Fraction(1, 10), "B", wrong_total)


class GammaLoss(unittest.TestCase):
    def test_catboost_negative_derivatives(self):
        eta, y, w = 0.4, 1.8, 2.3
        first, second = GammaObjective().calc_ders_range([eta], [y], [w])[0]

        def loss(z):
            return w * (z + y * exp(-z))

        h = 1e-4
        self.assertAlmostEqual(first, (loss(eta - h) - loss(eta + h)) / (2 * h))
        finite_difference = (2 * loss(eta) - loss(eta + h) - loss(eta - h)) / h**2
        self.assertAlmostEqual(second, finite_difference, places=5)

    def test_metric_is_zero_for_a_perfect_prediction(self):
        eta = 0.4
        metric = GammaMetric()
        total, weight = metric.evaluate([[eta]], [exp(eta)], [2.3])
        self.assertAlmostEqual(metric.get_final_error(total, weight), 0)


if __name__ == "__main__":
    unittest.main()
