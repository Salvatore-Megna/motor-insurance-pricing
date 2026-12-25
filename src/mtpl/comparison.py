"""Paired comparisons on the 50 overlapping test sets using the standard library."""

import csv
from dataclasses import dataclass
from math import atan, cos, isfinite, pi, sin, sqrt
from pathlib import Path
from statistics import mean, stdev


DATA = Path(__file__).resolve().parents[2] / "data" / "paired.csv"
COLUMNS = (
    "test", "poisson", "boosting", "catboost", "ebm",
    "ebm_lower_abs_balance", "ebm_lower_group_error", "ebm_lower_radius_per_year",
)
# The identifiers on the left retain the names used throughout the study.
CONTRASTS = {
    "catboost_mean_vs_linear_mean": ("catboost", "poisson"),
    "catboost_mean_vs_boosting_mean": ("catboost", "boosting"),
    "ebm_mean_vs_linear_mean": ("ebm", "poisson"),
    "ebm_mean_vs_boosting_mean": ("ebm", "boosting"),
}
T_CRITICAL_49 = 2.009575234489209  # 97.5th percentile for 49 degrees of freedom


@dataclass(frozen=True)
class Pair:
    test: int
    deviance: dict[str, float]
    lower_abs_balance: bool
    lower_group_error: bool
    lower_radius_per_year: bool


def read_pairs(path: Path = DATA) -> list[Pair]:
    """Read one row per split. All three flags compare EBM with baseline boosting."""
    pairs = []
    with path.open(encoding="ascii", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if tuple(next(rows, ())) != COLUMNS:
            raise ValueError("Unexpected columns in the paired comparison")
        for test, row in enumerate(rows, 1):
            if len(row) != len(COLUMNS) or row[0] != str(test):
                raise ValueError(f"Expected a single ordered row for test {test}")
            values = dict(zip(COLUMNS[1:5], map(float, row[1:5]), strict=True))
            if any(not isfinite(d) or d <= 0 for d in values.values()):
                raise ValueError(f"Invalid deviance in test {test}")
            if any(x not in {"0", "1"} for x in row[5:]):
                raise ValueError(f"Invalid comparison flag in test {test}")
            pairs.append(Pair(test, values, *(x == "1" for x in row[5:])))
    if len(pairs) != 50:
        raise ValueError("The study uses exactly 50 test sets")
    return pairs


def t49_upper_tail(t: float) -> float:
    """One-sided Student probability for the fixed 49 degrees of freedom.

    Substituting x = 7 tan(theta) gives an integral of cos(theta)^48.
    Integration by parts evaluates it with just the Python standard library.
    This routine is specific to the four observed contrasts, away from extreme tails.
    """
    theta = atan(t / 7)
    integral, normaliser = theta, pi / 2
    for exponent in range(2, 49, 2):
        integral = (
            sin(theta) * cos(theta) ** (exponent - 1) + (exponent - 1) * integral
        ) / exponent
        normaliser *= (exponent - 1) / exponent
    return (1 - integral / normaliser) / 2


def holm(p_values: list[float]) -> list[float]:
    """Step-down adjustment, returned in the original contrast order."""
    adjusted = [0.0] * len(p_values)
    running = 0.0
    for rank, i in enumerate(sorted(range(len(p_values)), key=p_values.__getitem__)):
        running = max(running, (len(p_values) - rank) * p_values[i])
        adjusted[i] = min(1.0, running)
    return adjusted


def compare(pairs: list[Pair], challenger: str, reference: str) -> dict:
    gains = []
    for row in pairs:
        base = row.deviance[reference]
        gains.append(100 * (base - row.deviance[challenger]) / base)
    centre = mean(gains)
    # Approximate Nadeau–Bengio variance correction for repeated holdout.
    se = stdev(gains) * sqrt(1 / len(gains) + 0.20 / 0.60)
    if not se:
        raise ValueError("The paired t statistic requires variation across splits")
    half = T_CRITICAL_49 * se
    result = {
        "lower_deviance": sum(x > 0 for x in gains),
        "mean_deviance_reduction_pct": centre,
        "adjusted_ci95_pct": [centre - half, centre + half],
        "one_sided_p": t49_upper_tail(centre / se),
    }
    # The binary outcomes concern this comparison only. Count intersections
    # within each test set rather than multiplying marginal success rates.
    if (challenger, reference) == ("ebm", "boosting"):
        joint = [
            row for row, gain in zip(pairs, gains, strict=True)
            if gain > 0 and row.lower_abs_balance and row.lower_group_error
        ]
        result["also_lower_both_portfolio_errors"] = len(joint)
        result["also_lower_total_radius_per_policy_year"] = sum(
            row.lower_radius_per_year for row in joint
        )
    return result


def summary(pairs: list[Pair]) -> dict:
    """Two challengers against two references under common mean severity."""
    if [row.test for row in pairs] != list(range(1, 51)):
        raise ValueError("Expected tests 1 to 50 in order")
    results = {name: compare(pairs, *models) for name, models in CONTRASTS.items()}
    adjusted = holm([row["one_sided_p"] for row in results.values()])
    for result, p in zip(results.values(), adjusted, strict=True):
        result["holm_one_sided_p"] = p
    return results


def report() -> dict:
    return summary(read_pairs())
