"""Regression and input checks for the four repeated-holdout comparisons."""

import csv
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.mtpl.comparison import (
    DATA, T_CRITICAL_49, holm, read_pairs, summary, t49_upper_tail,
)


class PairedResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = read_pairs()
        cls.results = summary(cls.pairs)

    def test_release_snapshot(self):
        self.assertEqual(
            sha256(DATA.read_bytes()).hexdigest(),
            "9e5d5952c5696ebbb78eca0cd2abb45ccd144980b4f786465045be2a62f60607",
        )
        self.assertEqual([row.test for row in self.pairs], list(range(1, 51)))

    def test_estimates_and_uncertainty(self):
        # Split count, mean reduction, interval bounds and Holm-adjusted p.
        expected = {
            "catboost_mean_vs_linear_mean": (49, 1.4658181611, 0.1707657296, 2.7608705926, 0.0410197386),
            "catboost_mean_vs_boosting_mean": (28, 0.1491699607, -0.3337951361, 0.6321350575, 0.2688423165),
            "ebm_mean_vs_linear_mean": (50, 1.7437423603, 0.3083322080, 3.1791525127, 0.0365910197),
            "ebm_mean_vs_boosting_mean": (41, 0.4315750914, -0.2150060468, 1.0781562295, 0.1859955342),
        }
        self.assertEqual(set(expected), set(self.results))
        for key, (wins, centre, lo, hi, adjusted_p) in expected.items():
            with self.subTest(contrast=key):
                row = self.results[key]
                self.assertEqual(row["lower_deviance"], wins)
                self.assertAlmostEqual(row["mean_deviance_reduction_pct"], centre, places=8)
                self.assertAlmostEqual(row["adjusted_ci95_pct"][0], lo, places=8)
                self.assertAlmostEqual(row["adjusted_ci95_pct"][1], hi, places=8)
                self.assertAlmostEqual(row["holm_one_sided_p"], adjusted_p, places=8)

    def test_joint_improvements_are_nested(self):
        with DATA.open(encoding="ascii", newline="") as stream:
            rows = list(csv.DictReader(stream))
        better = {r["test"] for r in rows if float(r["ebm"]) < float(r["boosting"])}
        for count, fields in [
            (41, ()),
            (13, ("ebm_lower_abs_balance", "ebm_lower_group_error")),
            (9, ("ebm_lower_radius_per_year",)),
        ]:
            better &= {r["test"] for r in rows if all(r[x] == "1" for x in fields)}
            self.assertEqual(len(better), count)
        joint = self.results["ebm_mean_vs_boosting_mean"]
        self.assertEqual(joint["also_lower_both_portfolio_errors"], 13)
        self.assertEqual(joint["also_lower_total_radius_per_policy_year"], 9)
        for key, result in self.results.items():
            if key != "ebm_mean_vs_boosting_mean":
                self.assertNotIn("also_lower_both_portfolio_errors", result)
                self.assertNotIn("also_lower_total_radius_per_policy_year", result)

    def test_student_probability_and_step_down_order(self):
        self.assertAlmostEqual(t49_upper_tail(T_CRITICAL_49), 0.025)
        self.assertAlmostEqual(t49_upper_tail(-T_CRITICAL_49), 0.975)
        self.assertEqual(t49_upper_tail(0), 0.5)
        self.assertEqual(holm([0.11, 0.01, 0.12]), [0.22, 0.03, 0.22])

    def test_reader_rejects_misaligned_rows_and_invalid_values(self):
        with DATA.open(encoding="ascii", newline="") as stream:
            rows = list(csv.reader(stream))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "changed.csv"

            def reject(changed):
                with path.open("w", encoding="ascii", newline="") as stream:
                    csv.writer(stream).writerows(changed)
                with self.assertRaises(ValueError):
                    read_pairs(path)

            reject(rows[:-1])
            reject([*rows[:2], rows[1], *rows[3:]])
            reject([r + ["extra"] for r in rows])
            for col, value in [(1, "nan"), (2, "inf"), (3, "-1"), (4, "0"), (5, "2"), (6, ""), (7, "0.5")]:
                with self.subTest(column=col, value=value):
                    changed = [r[:] for r in rows]
                    changed[1][col] = value
                    reject(changed)


if __name__ == "__main__":
    unittest.main()
