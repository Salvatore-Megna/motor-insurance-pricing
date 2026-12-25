"""Optional local replay of a single French split. No download or model serialisation."""

import argparse
import json
from pathlib import Path

from .design import CALIBRATIONS, MODELS, SEEDS


def replay(directory: Path, test: int) -> dict:
    """Expose the development and evaluation stages without persisting individual data."""
    from threadpoolctl import threadpool_limits

    from . import cohort, metrics, predictors, tuned

    seed = SEEDS[test - 1]
    threads = 6 if test in (3, 4) else 3
    data, levels = cohort.prepare(directory)
    masks = cohort.partition(data, seed)
    train = data.iloc[masks["train"]]
    tune = data.iloc[masks["tune"]]
    calibration = data.iloc[masks["cal"]]
    selection = data.iloc[masks["select"]]

    with threadpool_limits(limits=threads):
        frequency, severity, direct, _ = predictors.fit_baselines(train, levels)
        frequency.update(predictors.fit_new(train, tune, "frequency", seed, threads)[0])
        severity.update(predictors.fit_new(train, tune, "severity", seed, threads)[0])
        pooled = float(train.ClaimAmount.sum() / train.ClaimNb.sum())
        bundle = {
            "frequency": frequency,
            "severity": severity,
            "tweedie": direct,
            "mean": pooled,
            "premium": float(train.ClaimAmount.sum() / train.Exposure.sum()),
        }

        # Eleven configurations compete in the main selection sample.
        levels_cal = {
            name: metrics.fit_calibration(calibration, rates)
            for name, rates in predictors.predict(bundle, calibration)[0].items()
        }
        cuts = {
            name: metrics.cutpoints(metrics.apply(train, rates, levels_cal[name], "global"))
            for name, rates in predictors.predict(bundle, train)[0].items()
        }
        rows = []
        for name, rates in predictors.predict(bundle, selection)[0].items():
            calibrated = metrics.apply(selection, rates, levels_cal[name], "global")
            scores = metrics.evaluate(selection, calibrated, cuts[name])
            rows.append({
                "role": "select", "variant": "global", "model": name, **scores,
            })
        choice = metrics.select_model(rows)["model"]

    # The tuned boosting sensitivity study never enters the main 11-way decision.
    with threadpool_limits(limits=1):
        tuned.validate_api()
        model, _ = tuned.fit_component(train, tune, "frequency", seed)
        levels_cal["hgb_tuned_mean"] = metrics.fit_calibration(
            calibration, tuned.component_predict(model, calibration) * pooled
        )

    # Only now access the held-out policies. Return summary metrics, never policy scores.
    holdout = data.iloc[masks["test"]]
    with threadpool_limits(limits=1):
        annual = predictors.predict(bundle, holdout)[0]
        annual["hgb_tuned_mean"] = tuned.component_predict(model, holdout) * pooled
        result = []
        exposure = holdout.Exposure.to_numpy()
        actual = holdout.ClaimAmount.to_numpy()
        for name in MODELS:
            for variant in CALIBRATIONS:
                rates = metrics.apply(holdout, annual[name], levels_cal[name], variant)
                deviance = exposure @ metrics.deviance_rows(actual / exposure, rates) / exposure.sum()
                result.append({
                    "model": name, "calibration": variant, "deviance": float(deviance),
                    "portfolio_error_pct": float(100 * (exposure @ rates / actual.sum() - 1)),
                })

    return {
        "test": test, "seed": seed, "main_selection_global": choice,
        "pooled_claim_severity_eur": pooled, "test_metrics": result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Local directory with four pinned RDA files")
    parser.add_argument("--test", type=int, required=True, choices=range(1, 51), metavar="1..50")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Use a Python interpreter with assertions enabled")
    print(json.dumps(replay(args.directory, args.test), allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
