"""Frequency and severity estimators. Only fitting and tuning samples enter here."""
import time
import warnings

import numpy as np
from catboost import CatBoostRegressor, Pool
from interpret.glassbox import ExplainableBoostingRegressor
from scipy import sparse
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import GammaRegressor, PoissonRegressor, TweedieRegressor
from sklearn.metrics import mean_tweedie_deviance
from sklearn.pipeline import make_pipeline

from . import cohort as pricing
from . import spline as P
from .cohort import COLS, positive
from .gamma import GammaMetric, GammaObjective


class Predictor:

    def __init__(self, model, scale=1.0, kind='ordinary'):
        self.model, self.scale, self.kind = (model, scale, kind)

    def predict(self, x):
        if self.kind == 'cat_gamma':
            return positive(np.exp(self.model.predict(x, prediction_type='RawFormulaVal')) * self.scale)
        return positive(self.model.predict(x) * self.scale)


class LinearPredictor:

    def __init__(self, train, levels):
        x, _ = P.design(train, levels)
        n, m = x.shape
        extended = sparse.vstack([x, sparse.eye(m)], format='csr')
        out, self.diagnostics = P.fit(extended, np.arange(n), train.Exposure.to_numpy(), train.ClaimNb.to_numpy(), 1)
        self.scale = float(train.ClaimNb.sum() / train.Exposure.sum())
        self.coef = np.log(out[n:] / self.scale)
        self.levels = levels
        assert np.max(np.abs(out[:n] - self.scale * np.exp(x @ self.coef))) < 1e-10

    def predict_frame(self, d):
        return positive(self.scale * np.exp(P.design(d, self.levels)[0] @ self.coef))


def target(d, component):
    if component == 'frequency':
        return (d, d.frequency.to_numpy(float), d.Exposure.to_numpy(float), 1)
    p = d[d.ClaimNb > 0]
    return (p, (p.ClaimAmount / p.ClaimNb).to_numpy(float), p.ClaimNb.to_numpy(float), 2)


def fit_new(train, tune, component, seed, threads=2, family=None, cols=None, cats=None):
    """All choices below are made exclusively on tune; training receives train only.
    EBM internal early stopping uses an internal 15% split of train. Its external
    tune data selects interaction complexity. No cal/select/test data enter fits.
    """
    cols = COLS if cols is None else cols
    cats = pricing.CAT if cats is None else cats
    tr, y, w, power = target(train, component)
    tu, yt, wt, _ = target(tune, component)
    x = tr[cols]
    xt = tu[cols]
    scale = float(np.average(y, weights=w)) if power == 2 else 1.0
    fitted = {}
    log = []
    if family in (None, 'catboost'):
        candidates = []
        for depth in (4, 6):
            start = time.perf_counter()
            m = CatBoostRegressor(
                loss_function='Poisson' if power == 1 else GammaObjective(),
                eval_metric='Poisson' if power == 1 else GammaMetric(),
                iterations=1000,
                depth=depth,
                learning_rate=0.05,
                l2_leaf_reg=5,
                random_seed=seed,
                thread_count=threads,
                allow_writing_files=False,
                verbose=False,
                leaf_estimation_method='Newton',
                leaf_estimation_iterations=1,
                bootstrap_type='Bayesian',
                bagging_temperature=1,
                boosting_type='Plain',
                one_hot_max_size=2,
            )
            m.fit(
                Pool(x, y / scale, weight=w, cat_features=cats),
                eval_set=Pool(xt, yt / scale, weight=wt, cat_features=cats),
                early_stopping_rounds=75,
                use_best_model=True,
            )
            wrapped = Predictor(m, scale, 'cat_gamma' if power == 2 else 'ordinary')
            score = float(mean_tweedie_deviance(yt, wrapped.predict(xt), power=power, sample_weight=wt))
            info = {
                'family': 'catboost',
                'component': component,
                'depth': depth,
                'iterations': int(m.tree_count_),
                'tune_deviance': score,
                'seconds': time.perf_counter() - start,
                'scale': scale,
            }
            log.append(info)
            candidates.append((score, depth, wrapped))
        fitted['catboost'] = min(candidates, key=lambda a: (a[0], a[1]))[2]
    if family in (None, 'ebm'):
        candidates = []
        for interactions in (0, 10):
            start = time.perf_counter()
            m = ExplainableBoostingRegressor(
                feature_names=cols,
                feature_types=['nominal' if c in cats else 'continuous' for c in cols],
                objective='poisson_deviance' if power == 1 else 'gamma_deviance',
                interactions=interactions,
                max_bins=256,
                max_interaction_bins=32,
                outer_bags=4,
                inner_bags=0,
                validation_size=0.15,
                learning_rate=0.03,
                max_rounds=3000,
                early_stopping_rounds=75,
                early_stopping_tolerance=1e-05,
                min_samples_leaf=40,
                reg_lambda=1,
                greedy_ratio=10,
                smoothing_rounds=200,
                interaction_smoothing_rounds=50,
                n_jobs=threads,
                random_state=seed,
            )
            m.fit(x, y / scale, sample_weight=w)
            wrapped = Predictor(m, scale)
            score = float(mean_tweedie_deviance(yt, wrapped.predict(xt), power=power, sample_weight=wt))
            log.append(
                {
                    'family': 'ebm',
                    'component': component,
                    'interactions': interactions,
                    'iterations': np.asarray(m.best_iteration_).tolist(),
                    'tune_deviance': score,
                    'seconds': time.perf_counter() - start,
                    'scale': scale,
                },
            )
            candidates.append((score, interactions, wrapped))
        fitted['ebm'] = min(candidates, key=lambda a: (a[0], a[1]))[2]
    return (fitted, log)


def fit_baselines(train, levels):
    start = time.perf_counter()
    frequency = {'linear': LinearPredictor(train, levels)}
    severity = {}
    for component in ('frequency', 'severity'):
        d, y, w, power = target(train, component)
        cls = PoissonRegressor if power == 1 else GammaRegressor
        reg = cls(alpha=0.001 if power == 1 else 0.01, max_iter=1000)
        glm = make_pipeline(pricing.preprocessor(), reg)
        with warnings.catch_warnings():
            warnings.simplefilter('error', ConvergenceWarning)
            glm.fit(d[COLS], y, **{type(reg).__name__.lower() + '__sample_weight': w})
        if reg.n_iter_ >= reg.max_iter:
            raise RuntimeError('GLM convergence failure')
        hgb = make_pipeline(
            pricing.preprocessor(tree=True),
            HistGradientBoostingRegressor(
                loss='poisson' if power == 1 else 'gamma',
                max_iter=120,
                max_leaf_nodes=15,
                min_samples_leaf=40,
                l2_regularization=1,
                early_stopping=False,
                random_state=42,
            ),
        )
        hgb.fit(d[COLS], y, histgradientboostingregressor__sample_weight=w)
        collection = frequency if power == 1 else severity
        collection['poisson' if power == 1 else 'gamma'] = Predictor(glm)
        collection['boosting'] = Predictor(hgb)
    tw = make_pipeline(
        pricing.preprocessor(),
        TweedieRegressor(power=1.5, link='log', alpha=0.01, max_iter=1000),
    )
    with warnings.catch_warnings():
        warnings.simplefilter('error', ConvergenceWarning)
        tw.fit(train[COLS], train.pure_premium, tweedieregressor__sample_weight=train.Exposure)
    return (frequency, severity, Predictor(tw), {'baseline_seconds': time.perf_counter() - start})


def predict(bundle, d):
    x = d[COLS]
    f = {k: m.predict_frame(d) if k == 'linear' else m.predict(x) for k, m in bundle['frequency'].items()}
    s = {k: m.predict(x) for k, m in bundle['severity'].items()}
    s['mean'] = np.full(len(d), bundle['mean'])
    pp = {
        'constant': np.full(len(d), bundle['premium']),
        'tweedie': bundle['tweedie'].predict(x),
        'linear_mean': f['linear'] * s['mean'],
        'poisson_mean': f['poisson'] * s['mean'],
        'poisson_gamma': f['poisson'] * s['gamma'],
    }
    for k in ('boosting', 'catboost', 'ebm'):
        pp[k + '_mean'] = f[k] * s['mean']
        pp[k] = f[k] * s[k]
    return (pp, f, s)
