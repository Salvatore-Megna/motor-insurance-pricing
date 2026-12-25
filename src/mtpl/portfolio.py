"""Portfolio statistics from signed forecast errors and renewal classifications."""
import csv
from math import isfinite
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parents[2] / "data"


def read_rows(name):
    with (DATA / name).open(encoding="ascii", newline="") as stream:
        return list(csv.DictReader(stream))


def portfolio_report():
    rows = read_rows("renewals.csv")
    if len(rows) != 50:
        raise ValueError("Expected 50 test sets")
    errors = {}
    uncertain, residual = [], []
    for expected, row in enumerate(rows, 1):
        test = int(row["test"])
        balance = float(row["balance_pct"])
        a, b = int(row["sign_total"]), int(row["sign_age"])
        if test != expected or not isfinite(balance) or {a, b} - {-1, 0, 1}:
            raise ValueError("Invalid renewal summary")
        # A feasible allocation with the observed age margins also preserves the total.
        if (a and a != b) or (b and b * balance <= 0):
            raise ValueError("Inconsistent sign at observed exposure")
        errors[test] = abs(balance)
        if not a:
            uncertain.append(test)
        if not b:
            residual.append(test)
    return {
        "closest_to_zero": min(errors, key=errors.get),
        "median_abs_pct": median(errors.values()),
        "determinate_with_total": len(rows) - len(uncertain),
        "determinate_with_age": len(rows) - len(residual),
        "resolved_by_age": sorted(set(uncertain) - set(residual)),
        "still_uncertain": residual,
    }


def interval(example, plan, limit=10):
    """Scale published portfolio endpoints, in euros, from a 10% exposure cap."""
    if not 0 <= limit <= 10 or plan not in ("total", "age"):
        raise ValueError("Invalid exposure limit or information set")
    centre = int(example["net_eur"])
    ends = [int(example[plan + suffix]) for suffix in ("_min", "_max")]
    if not ends[0] <= centre <= ends[1]:
        raise ValueError("The original balance must be feasible")
    return tuple(centre + (value - centre) * limit / 10 for value in ends)
