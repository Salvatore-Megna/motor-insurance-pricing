"""Twelve-cell aggregation, concentration, calibration and the selection gate."""
import numpy as np


def cells(d):
    return np.searchsorted([21, 25, 40, 60, 75], d.DrivAge.to_numpy(), side='left') * 2 + (d.BonusMalus.to_numpy() >= 100)


def groups(d, pred, group, n):
    e = d.Exposure.to_numpy(float)
    y = d.ClaimAmount.to_numpy(float)
    p = e * np.asarray(pred, float)
    return {
        k: np.bincount(group, weights=v, minlength=n).tolist()
        for k, v in [('O', y), ('P', p), ('E', e), ('N', np.ones(len(d)))]
    }


def concentration_gini(loss, exposure, pred):
    # Aggregate tied scores before computing Lorenz trapezoids.
    o = np.argsort(pred, kind='stable')
    p = np.asarray(pred)[o]
    e = np.asarray(exposure)[o]
    y = np.asarray(loss)[o]
    starts = np.r_[0, np.flatnonzero(p[1:] != p[:-1]) + 1]
    w = np.add.reduceat(e, starts)
    v = np.add.reduceat(y, starts)
    if v.sum() <= 0:
        raise ValueError('No observed loss for Gini')
    w = w / w.sum()
    v = v / v.sum()
    return float(1 - np.sum(w * (2 * np.cumsum(v) - v)))


def deviance_rows(y, m):
    y = np.asarray(y, float)
    m = np.asarray(m, float)
    if np.any(~np.isfinite(m) | (m <= 0)) or np.any(y < 0):
        raise ValueError('Invalid predictions/outcome')
    return 4 * (np.sqrt(m) + y / np.sqrt(m) - 2 * np.sqrt(y))


def evaluate(d, pred, cuts):
    e = d.Exposure.to_numpy(float)
    o = d.ClaimAmount.to_numpy(float)
    pred = np.asarray(pred, float)
    p = e * pred
    O = o.sum()
    P = p.sum()
    E = e.sum()
    if O <= 0:
        raise ValueError('No recorded loss in evaluation split')
    a = groups(d, pred, cells(d), 12)
    b = groups(d, pred, np.searchsorted(cuts, pred, side='left'), 10)
    err = lambda t: float(np.abs(np.asarray(t['O']) - t['P']).sum() / O)
    return {
        'deviance': float(np.dot(e, deviance_rows(o / e, pred)) / E),
        'gini': concentration_gini(o, e, pred),
        'ae': float(O / P),
        'bias': float(P / O - 1),
        'observed_rate': float(O / E),
        'predicted_rate': float(P / E),
        'group_error': err(a),
        'risk_error': err(b),
        'cells': a,
        'risk': b,
    }


def cutpoints(pred):
    return np.quantile(pred, np.arange(1, 10) / 10)


def fit_calibration(cal, pred, prior=2000, bounds=(0.95, 1.15), global_factor=None):
    e = cal.Exposure.to_numpy()
    o = cal.ClaimAmount.to_numpy()
    p = np.asarray(pred) * e
    g = float(o.sum() / p.sum()) if global_factor is None else float(global_factor)
    if not np.isfinite(g) or g <= 0:
        raise ValueError('Invalid global scale')
    t = groups(cal, pred, cells(cal), 12)
    O, P, E = map(np.asarray, (t['O'], t['P'], t['E']))
    # Fixed credibility prior in policy-years. The additive smoothing is in euros.
    f = np.clip(1 + E / (E + prior) * ((O + 1) / (g * P + 1) - 1), *bounds)
    return {
        'global': g,
        'f': f.tolist(),
        'calibration_totals': t,
        'prior_exposure_years': prior,
        'bounds': list(bounds),
    }


def apply(d, pred, cal, variant):
    if variant == 'raw':
        return np.asarray(pred)
    if variant == 'global':
        return np.asarray(pred) * cal['global']
    if variant == 'credibility':
        return np.asarray(pred) * cal['global'] * np.asarray(cal['f'])[cells(d)]
    raise ValueError('Unknown calibration')


def select_model(rows, variant='global'):
    """Historical joint gate, now comparing only identical calibration variants."""
    if any(r['role'] != 'select' for r in rows):
        raise ValueError('Only selection rows may choose a model')
    candidates = [r for r in rows if r['variant'] == variant]
    base = next(r for r in candidates if r['model'] == 'linear_mean')
    eligible = [r for r in candidates if
        r['deviance'] <= .99 * base['deviance'] and
        abs(r['bias']) <= abs(base['bias']) + .02 and
        r['group_error'] <= base['group_error'] + .02 and
        r['gini'] >= base['gini'] - .01]
    chosen = min(eligible, key=lambda r: (r['deviance'], r['model'])) if eligible else base
    return {'model': chosen['model'], 'variant': variant,
            'select_deviance': chosen['deviance'], 'baseline_deviance': base['deviance'],
            'eligible': [r['model'] for r in eligible]}
