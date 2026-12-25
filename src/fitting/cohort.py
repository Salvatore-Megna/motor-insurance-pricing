"""Reconstruct the exclusion set first, then reconcile the study population."""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, SplineTransformer, StandardScaler

from .design import SEEDS

SEED = 42
NUM = ['VehAge', 'DrivAge', 'BonusMalus', 'log_Density']
CAT = ['Area', 'VehPower', 'VehBrand', 'VehGas', 'Region']
COLS = NUM + CAT
FREQ_COLUMNS = ['IDpol', 'ClaimNb', 'Exposure', 'Density'] + [c for c in NUM if c != 'log_Density'] + CAT
FEATURES = FREQ_COLUMNS
SOURCE_HASHES = {
    "legacy-freq": "6be2ecdf87fba43a968adab6a1392f0ce9391a560cbb795036219c95d48da7df",
    "legacy-sev": "98276cab72280f3368eeef1f367e044147e559c96ec1cadb0c6bf006362121f1",
    "current-freq": "82c8598513d9fa78226b6c7d271a9940eca4b8083e9e32320a75d377bdfe15a3",
    "current-sev": "78e6e5016ae046603b37e88ff8ad8ca327f5d59f827c1f75d140388de09b14b3"
}
PRIOR_SPLIT_HASHES = {
    "train": "26c0169845c601cd8bd1a687c35547355b45cf38a1ab3099a4fd7a0ce9000c20",
    "validation": "f249e56b02c7341137d3830f7dcaf61d5e3fb4e2aa83f5581d8153cfe19d6e68",
    "test": "bf7632b6202967f37544c4cb8f3e70bd23f8c04e9f594f4c7555ea284f13bd1f"
}
COHORT_HASH = "92a264287b7724ebe6a0d8f5f8467445405baea92a9d0d871b50dfe7b81dd008"


def reconcile(freq, sev):
    """Reconstruct the earlier analysis solely to identify the held-out policies."""
    f, s = (freq[FREQ_COLUMNS].copy(), sev[['IDpol', 'ClaimAmount']].copy())
    for frame in (f, s):
        ids = pd.to_numeric(frame.IDpol, errors='raise')
        if ids.isna().any() or not np.isfinite(ids).all() or (ids % 1 != 0).any():
            raise ValueError('Invalid policy identifiers')
        frame['IDpol'] = ids.astype('int64')
    if f.IDpol.duplicated().any():
        raise ValueError('Policy ID must be unique in frequency data')
    for c in ['ClaimNb', 'Exposure', 'Density', 'VehAge', 'DrivAge', 'BonusMalus']:
        f[c] = pd.to_numeric(f[c], errors='coerce')
    s['ClaimAmount'] = pd.to_numeric(s.ClaimAmount, errors='coerce')
    s['bad'] = ~np.isfinite(s.ClaimAmount) | (s.ClaimAmount <= 0)
    a = s.groupby('IDpol').agg(ClaimAmount=('ClaimAmount', 'sum'), n_sev=('ClaimAmount', 'size'), bad=('bad', 'sum'))
    j = f.merge(a, on='IDpol', how='left', validate='one_to_one')
    j[['ClaimAmount', 'n_sev', 'bad']] = j[['ClaimAmount', 'n_sev', 'bad']].fillna(0)
    valid = np.isfinite(j.Exposure) & (j.Exposure > 0) & np.isfinite(j.ClaimNb) & (j.ClaimNb >= 0) & (j.ClaimNb % 1 == 0)
    consistent = (j.ClaimNb == j.n_sev) & (j.bad == 0)
    keep = valid & consistent
    audit = {
        'frequency_rows': len(f),
        'severity_rows': len(s),
        'unmatched_severity_rows': int((~s.IDpol.isin(f.IDpol)).sum()),
        'invalid_frequency_rows': int((~valid).sum()),
        'count_mismatch_policies': int((j.ClaimNb != j.n_sev).sum()),
        'policies_with_invalid_amounts': int((j.bad > 0).sum()),
        'excluded_policies': int((~keep).sum()),
        'retained_policies': int(keep.sum()),
        'retained_exposure': float(j.loc[keep, 'Exposure'].sum()),
        'excluded_positive_claim_policies': int((~keep & (j.ClaimNb > 0)).sum()),
    }
    d = j.loc[keep].copy().sort_values('IDpol').reset_index(drop=True)
    d['log_Density'] = np.log1p(d.Density.where(d.Density >= 0))
    for c in NUM:
        d[c] = d[c].replace([np.inf, -np.inf], np.nan)
    for c in CAT:
        d[c] = d[c].astype('string').fillna('__missing__').astype(str)
    d['frequency'] = d.ClaimNb / d.Exposure
    d['pure_premium'] = d.ClaimAmount / d.Exposure
    return (d, audit)


def split_data(d):
    train, other = train_test_split(d, test_size=0.4, random_state=SEED, stratify=d.ClaimNb.gt(0))
    val, test = train_test_split(other, test_size=0.5, random_state=SEED, stratify=other.ClaimNb.gt(0))
    return (train, val, test)


def preprocessor(tree=False):
    numeric = make_pipeline(SimpleImputer(strategy='median'), StandardScaler()) if tree else make_pipeline(
        SimpleImputer(strategy='median'),
        StandardScaler(),
        SplineTransformer(n_knots=5, degree=2, include_bias=False),
    )
    return ColumnTransformer([
        ('numeric', numeric, NUM),
        ('categorical', OneHotEncoder(handle_unknown='ignore', sparse_output=not tree), CAT),
    ], sparse_threshold=0 if tree else 0.8)


def idhash(ids):
    return hashlib.sha256(np.sort(np.asarray(ids, dtype='<u8')).tobytes()).hexdigest()


def assemble(freq, sev):
    f = freq[FEATURES].copy()
    s = sev[['IDpol', 'ClaimAmount']].copy()
    for d in (f, s):
        x = pd.to_numeric(d.IDpol, errors='raise').to_numpy(float)
        if not np.isfinite(x).all() or (x % 1 != 0).any() or (x < 0).any():
            raise ValueError('Invalid policy ID')
        d['IDpol'] = x.astype('int64')
    if f.IDpol.duplicated().any():
        raise ValueError('Duplicate policy ID')
    for c in ['ClaimNb', 'Exposure', 'Density', 'VehAge', 'DrivAge', 'BonusMalus']:
        f[c] = pd.to_numeric(f[c].astype(str) if isinstance(f[c].dtype, pd.CategoricalDtype) else f[c], errors='raise').astype(float)
    s.ClaimAmount = pd.to_numeric(s.ClaimAmount, errors='raise').astype(float)
    if not np.isfinite(s.ClaimAmount).all() or (s.ClaimAmount <= 0).any():
        raise ValueError('Invalid recorded amount')
    if (not np.isfinite(f[['ClaimNb', 'Exposure', 'Density', 'VehAge', 'DrivAge', 'BonusMalus']]).all().all()
            or (f.Exposure <= 0).any() or (f.ClaimNb < 0).any()
            or (f.ClaimNb % 1 != 0).any() or (f.Density < 0).any()):
        raise ValueError('Invalid frequency records')
    levels = {}
    category_schema = {}
    for c in CAT:
        f[c], levels[c], category_schema[c] = categorical_column(f[c], c)
    orphan = s.loc[~s.IDpol.isin(f.IDpol)].copy()
    matched = s.loc[s.IDpol.isin(f.IDpol)].copy()
    a = matched.groupby('IDpol', sort=False).ClaimAmount.agg(['size', 'sum']).rename(columns={'size': 'RecordedNb', 'sum': 'ClaimAmount'})
    d = f.rename(columns={'ClaimNb': 'ReportedNb'}).merge(a, left_on='IDpol', right_index=True, how='left', validate='one_to_one', sort=False)
    d[['RecordedNb', 'ClaimAmount']] = d[['RecordedNb', 'ClaimAmount']].fillna(0)
    d.RecordedNb = d.RecordedNb.astype('int64')
    d.ReportedNb = d.ReportedNb.astype('int64')
    d['log_Density'] = np.log1p(d.Density)
    d['OriginalExposure'] = d.Exposure
    d = d.sort_values('IDpol').reset_index(drop=True)
    d.columns = pd.Index([str(c) for c in d.columns], dtype=object)
    matched.columns = pd.Index([str(c) for c in matched.columns], dtype=object)
    if not d.columns.is_unique or not matched.columns.is_unique:
        raise ValueError('Duplicate columns after header normalization')
    return (d, matched, levels, {
        'category_schema': category_schema,
        'raw_severity_rows': len(s),
        'raw_severity_sum': float(s.ClaimAmount.sum()),
        'orphans': {
            'rows': len(orphan),
            'policies': int(orphan.IDpol.nunique()),
            'amount': float(orphan.ClaimAmount.sum()),
        },
    })


def mix(ids, seed):
    # Unsigned overflow intentionally reproduces the original partition map.
    x = np.asarray(ids, dtype=np.uint32) ^ np.uint32(seed)
    x = (x ^ x >> np.uint32(16)) * np.uint32(2146121005)
    x = (x ^ x >> np.uint32(15)) * np.uint32(2221713035)
    return (x ^ x >> np.uint32(16)).astype(np.float64) / 4294967296.0


def categorical_column(series, name):
    """Preserve actual R factor order; accept genuine character columns as labels.

    Legacy releases may encode the same variable with a different R storage class.
    No coercion of unknown/missing labels and no change of the parity tolerances.
    Character vectors use deterministic lexicographic order.
    """
    if series.isna().any():
        raise ValueError(f'Missing {name}')
    if isinstance(series.dtype, pd.CategoricalDtype):
        labels = [str(x) for x in series.cat.categories]
        values = series.astype(str)
        representation = 'R_factor'
    elif name == 'VehPower':
        n = pd.to_numeric(series, errors='raise').to_numpy(float)
        if not np.isfinite(n).all() or (n % 1 != 0).any() or (n < 4).any() or (n > 15).any():
            raise ValueError('Invalid numeric VehPower')
        labels = [str(i) for i in range(4, 16)]
        values = pd.Series(n.astype(int).astype(str), index=series.index)
        representation = 'numeric_VehPower'
    else:
        raw = series.to_numpy()
        if not all((isinstance(x, str) and x.strip() for x in raw)):
            raise ValueError(f'Unexpected non-character {name}; inspect original schema')
        values = series.astype(str)
        labels = sorted(set(values))
        representation = 'R_character'
    if not labels or len(set(labels)) != len(labels) or len(labels) > 256 or (not values.isin(labels).all()):
        raise ValueError(f'Invalid category schema for {name}')
    if name == 'VehGas' and (not set(labels).issubset({'Diesel', 'Regular'})):
        raise ValueError('Unexpected VehGas label; inspect original schema')
    return (values, labels, {'dtype': str(series.dtype), 'representation': representation, 'levels': labels})


def positive(pred):
    pred = np.asarray(pred, dtype=float)
    if np.any(~np.isfinite(pred)) or np.any(pred <= 0):
        raise ValueError('Predictions must be finite and strictly positive')
    return pred


def partition(data, seed):
    if seed not in SEEDS:
        raise ValueError('Unregistered seed')
    u = mix(data.IDpol, seed)
    v = mix(data.IDpol, seed ^ 0x5EED)
    role = np.where(u < .6, 'train', np.where(u >= .8, 'test',
            np.where(v < .4, 'tune', np.where(v < .7, 'cal', 'select'))))
    parts = {k: np.flatnonzero(role == k) for k in ('train','tune','cal','select','test')}
    if len(np.unique(np.concatenate(list(parts.values())))) != len(data):
        raise AssertionError('Overlap or omitted rows')
    return parts


def load_frame(directory: Path, label: str, kind: str) -> pd.DataFrame:
    """Parse only the specific CASdatasets releases used for the study."""
    import rdata

    key = f"{label}-{kind}"
    path = directory / f"{key}.rda"
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_HASHES[key]:
        raise ValueError(f"{path.name} does not match the recorded release")
    objects = rdata.read_rda(path)
    name = f"freMTPL2{kind}"
    if set(objects) != {name} or not isinstance(objects[name], pd.DataFrame):
        raise ValueError(f"Unexpected R object in {path.name}")
    return objects[name].reset_index(drop=True)


def prepare(directory: Path):
    def pair(label):
        return (load_frame(directory, label, name) for name in ("freq", "sev"))

    previous, _ = reconcile(*pair("legacy"))
    roles = split_data(previous)
    for name, frame in zip(("train", "validation", "test"), roles, strict=True):
        if idhash(frame.IDpol) != PRIOR_SPLIT_HASHES[name]:
            raise ValueError(f"Unexpected membership of the earlier {name} sample")
    excluded = set(roles[-1].IDpol)
    del previous, roles
    merged, _, levels, meta = assemble(*pair("current"))
    if meta["orphans"]["rows"] or not merged.RecordedNb.equals(merged.ReportedNb):
        raise ValueError("Check counts and claim matching before fitting")
    study = merged.loc[~merged.IDpol.isin(excluded) & merged.RecordedNb.le(5)].copy()
    study = study.reset_index(drop=True)
    study["Exposure"] = np.minimum(study.OriginalExposure, 1)
    study["ClaimNb"] = study.RecordedNb
    study["frequency"] = study.ClaimNb / study.Exposure
    study["pure_premium"] = study.ClaimAmount / study.Exposure
    if len(study) != 544206 or idhash(study.IDpol) != COHORT_HASH:
        raise ValueError("The study cohort differs from the original sample")
    return study, levels
