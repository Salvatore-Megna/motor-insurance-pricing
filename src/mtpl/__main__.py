"""Print the study's aggregate comparisons as JSON."""

import json

from .comparison import report
from .portfolio import portfolio_report


def main() -> None:
    print(json.dumps({"portfolio": portfolio_report(), "globally_calibrated_comparisons": report()}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
