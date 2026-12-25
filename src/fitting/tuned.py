"""Separate gradient boosting sensitivity check with explicit validation weights."""
import inspect
import json
import time
from datetime import datetime, timezone

import numpy as np
import psutil
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_tweedie_deviance
from sklearn.pipeline import make_pipeline

from . import cohort as pricing
from .cohort import COLS, positive

GRID = (15, 31)
FIXED = dict(max_iter=600, learning_rate=.05, l2_regularization=1., min_samples_leaf=40,
             max_bins=255, early_stopping=True, scoring='loss', n_iter_no_change=75, tol=1e-7)
MIN_FREE = 1024**3


def now():
    return datetime.now(timezone.utc).isoformat()


def memory():
    p = psutil.Process()
    m = p.memory_info()
    return {'available_bytes': int(psutil.virtual_memory().available),
            'rss_bytes': int(m.rss), 'peak_rss_bytes': int(getattr(m, 'peak_wset', m.rss))}


def wait_memory():
    while psutil.virtual_memory().available < MIN_FREE:
        print(json.dumps({'status': 'waiting_memory', 'utc': now(), **memory()}), flush=True)
        time.sleep(30)


def validate_api():
    required = {'X_val', 'y_val', 'sample_weight_val'}
    if not required <= set(inspect.signature(HistGradientBoostingRegressor.fit).parameters):
        raise RuntimeError('Explicit external-validation HGB API unavailable')
    if not callable(getattr(HistGradientBoostingRegressor, 'staged_predict', None)):
        raise RuntimeError('Public staged_predict API unavailable')


def component_rows(d, component):
    if component == 'frequency':
        return d, d.frequency.to_numpy(float), d.Exposure.to_numpy(float), 1
    part = d.loc[d.ClaimNb > 0]
    return part, (part.ClaimAmount / part.ClaimNb).to_numpy(float), part.ClaimNb.to_numpy(float), 2


def fit_component(train, tune, component, seed, *, memory_guard=True):
    """Only train/tune objects may enter: explicit external tune weights, no internal split."""
    tr, y, w, power = component_rows(train, component)
    tu, yt, wt, _ = component_rows(tune, component)
    scale = float(np.average(y, weights=w)) if power == 2 else 1.
    initial = float(np.average(y/scale, weights=w))
    prep = pricing.preprocessor(tree=True)
    x = prep.fit_transform(tr[COLS])
    xv = prep.transform(tu[COLS])
    best = None
    logs = []
    for leaves in GRID:
        if memory_guard:
            wait_memory()
        start = time.perf_counter()
        estimator = HistGradientBoostingRegressor(loss='poisson' if power == 1 else 'gamma',
                     max_leaf_nodes=leaves, random_state=seed, **FIXED)
        estimator.fit(x, y / scale, sample_weight=w,
                      X_val=xv, y_val=yt / scale, sample_weight_val=wt)
        best_iteration = int(np.argmax(estimator.validation_score_))
        prediction = positive(prefix_predict(estimator, xv, best_iteration, initial) * scale)
        score = float(mean_tweedie_deviance(yt, prediction, power=power, sample_weight=wt))
        if not np.isfinite(score) or not np.isfinite(estimator.validation_score_).all():
            raise RuntimeError('Nonfinite tuning score')
        logs.append({'component': component, 'max_leaf_nodes': leaves, 'iterations': int(estimator.n_iter_),
            'best_iteration': best_iteration,
            'tune_deviance': score, 'scale': scale, 'seconds': time.perf_counter() - start,
            'validation_scores': estimator.validation_score_.tolist(),
            'retained_iteration': 'best tune score via public staged_predict; earliest tie', **memory()})
        candidate = (score, leaves, estimator, best_iteration)
        if best is None or candidate[:2] < best[:2]:
            best = candidate
    return {'pipeline': make_pipeline(prep, best[2]), 'scale': scale,
            'best_iteration': best[3], 'initial_mean_scaled': initial}, logs


def prefix_predict(estimator, x, best_iteration, initial_mean_scaled):
    if best_iteration < 0 or best_iteration > estimator.n_iter_:
        raise ValueError('Selected HGB iteration outside fitted range')
    if best_iteration == 0:
        return np.full(len(x), initial_mean_scaled)
    for iteration, prediction in enumerate(estimator.staged_predict(x), 1):
        if iteration == best_iteration:
            return positive(prediction)
    raise RuntimeError('Public staged_predict ended before the selected iteration')


def component_predict(model, d, batch_size=25000):
    result = np.empty(len(d), float)
    for start in range(0, len(d), batch_size):
        stop = min(start + batch_size, len(d))
        prep, estimator = model['pipeline'][0], model['pipeline'][1]
        x = prep.transform(d.iloc[start:stop][COLS])
        result[start:stop] = prefix_predict(estimator, x, model['best_iteration'],
                                           model['initial_mean_scaled']) * model['scale']
    return positive(result)
