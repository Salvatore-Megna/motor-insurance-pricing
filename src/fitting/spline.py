"""Fixed linear B-spline design and a damped Newton solver for the actuarial benchmark."""
import numpy as np
import scipy.sparse as sp

from . import metrics as M

KNOTS = {
    'DrivAge': [18, 25, 40, 60, 75, 100],
    'VehAge': [0, 1, 5, 10, 20, 100],
    'BonusMalus': [50, 70, 90, 100, 130, 230],
    'Density': np.log1p([0, 50, 250, 1000, 5000, 30000]).tolist(),
}
CATS = ['VehPower', 'Area', 'VehBrand', 'VehGas', 'Region']


def design(d, levels):
    n = len(d)
    mats = [sp.csr_matrix(np.ones((n, 1)))]
    rows = np.arange(n)
    for key, knots in KNOTS.items():
        a = np.asarray(knots)
        v = d[key].to_numpy(float)
        v = np.log1p(v) if key == 'Density' else v
        j = np.clip(np.searchsorted(a[1:-1], v, side='left'), 0, len(a) - 2)
        t = np.clip((v - a[j]) / (a[j + 1] - a[j]), 0, 1)
        # Use the first knot as the reference to avoid a redundant intercept.
        nz = j > 0
        m = sp.coo_matrix((np.r_[1 - t[nz], t], (np.r_[rows[nz], rows], np.r_[j[nz] - 1, j])), shape=(n, len(a) - 1)).tocsr()
        m.eliminate_zeros()
        mats.append(m)
    for c in CATS:
        lev = levels[c]
        mapping = {x: i - 1 for i, x in enumerate(lev)}
        idx = d[c].map(mapping)
        if idx.isna().any():
            raise ValueError(f'Unknown factor level {c}')
        j = idx.to_numpy(int)
        nz = j >= 0
        mats.append(sp.coo_matrix((np.ones(nz.sum()), (rows[nz], j[nz])), shape=(n, len(lev) - 1)).tocsr())
    X = sp.hstack(mats, format='csr')
    mask = d.BonusMalus.to_numpy() >= 100
    band = M.cells(d) // 2
    inter = sp.coo_matrix((np.ones(mask.sum()), (rows[mask], band[mask])), shape=(n, 6)).tocsr()
    return (X, sp.hstack([X, inter], format='csr'))


def fit(X, idx, w, num, power, ridge=0.0005, tol=5e-07):
    w = np.asarray(w, float)
    num = np.asarray(num, float)
    ix = np.asarray(idx)[w > 0]
    num = num[w > 0]
    w = w[w > 0]
    scale = num.sum() / w.sum()
    y = num / w / scale
    w = w / w.sum()
    A = X[ix]
    b = np.zeros(A.shape[1])
    # Exclude the intercept from the ridge penalty.
    pen = np.r_[0, np.full(len(b) - 1, ridge)]
    if scale <= 0 or (power == 2 and (y <= 0).any()):
        raise ValueError('Invalid target')

    def calc(b, deriv=False):
        eta = A @ b
        if np.max(np.abs(eta)) > 30:
            return (np.inf, None, None)
        if power == 1:
            mu = np.exp(eta)
            l = mu - y * eta
            g = mu - y
            h = mu
        elif power == 2:
            a = y * np.exp(-eta)
            l = eta + a
            g = 1 - a
            h = a
        elif power == 1.5:
            mu = np.exp(eta / 2)
            a = y / mu
            l = 2 * (mu + a)
            g = mu - a
            h = 0.5 * (mu + a)
        else:
            raise ValueError('power')
        obj = float(w @ l + 0.5 * np.dot(pen * b, b))
        if not deriv:
            return (obj, None, None)
        grad = np.asarray(A.T @ (w * g)) + pen * b
        H = (A.T @ A.multiply((w * h)[:, None])).toarray()
        H[np.diag_indices_from(H)] += pen
        return (obj, grad, H)
    for it in range(25):
        obj, g, H = calc(b, True)
        if np.max(np.abs(g)) < tol:
            break
        step = np.linalg.solve(H, g)
        descent = g @ step
        a = 1.0
        while a >= 1 / 65536:
            t = b - a * step
            if calc(t)[0] <= obj - 0.0001 * a * descent + 1e-14:
                b = t
                break
            a *= 0.5
        else:
            raise RuntimeError('R10 Newton line search failed')
    obj, g, _ = calc(b, True)
    gradient = float(np.max(np.abs(g)))
    if gradient >= tol:
        raise RuntimeError('R10 Newton did not converge')
    return (scale * np.exp(X @ b), {'iterations': it, 'gradient_inf': gradient, 'objective': obj, 'features': len(b)})
