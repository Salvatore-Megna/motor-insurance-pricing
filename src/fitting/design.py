"""Recorded seed order and policy-level reference configurations."""

SEEDS = (20261212, 20261213, 20261214, *range(270001, 270048))
MODELS = ("boosting_mean", "ebm_mean", "catboost_mean", "linear_mean", "hgb_tuned_mean")
CALIBRATIONS = ("global", "raw", "credibility")
