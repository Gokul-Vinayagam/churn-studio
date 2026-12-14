"""Univariate drift diagnostics; no outcome labels => no live accuracy claims."""
import json
import numpy as np
import pandas as pd
from .data import FEATURES, CATEGORIES


def psi(expected, actual):
    expected = np.asarray(expected, dtype=float) + 1e-5
    actual = np.asarray(actual, dtype=float) + 1e-5
    expected /= expected.sum()
    actual /= actual.sum()
    return float(np.sum((actual - expected) * np.log(actual / expected)))


def drift_report(reference, current):
    rows = []
    for col in FEATURES:
        ref, cur = reference[col], current[col]
        if col in CATEGORIES:
            categories = sorted(set(ref.astype(str)) | set(cur.astype(str)))
            a = ref.astype(str).value_counts().reindex(categories, fill_value=0).to_numpy()
            b = cur.astype(str).value_counts().reindex(categories, fill_value=0).to_numpy()
        else:
            ref, cur = pd.to_numeric(ref, errors='coerce'), pd.to_numeric(cur, errors='coerce')
            inner = np.unique(np.nanquantile(ref, np.linspace(0, 1, 11)))[1:-1]
            bins = np.r_[-np.inf, inner, np.inf]
            a = np.r_[np.histogram(ref.dropna(), bins)[0], ref.isna().sum()]
            b = np.r_[np.histogram(cur.dropna(), bins)[0], cur.isna().sum()]
        score = psi(a, b)
        rows.append({'feature': col, 'psi': score, 'status': 'Investigate' if score >= .25 else ('Watch' if score >= .1 else 'Stable'),
                     'reference_missing_rate': float(ref.isna().mean()), 'current_missing_rate': float(cur.isna().mean())})
    return pd.DataFrame(rows).sort_values('psi', ascending=False)


def history_features(history):
    return pd.DataFrame([json.loads(v) for v in history.features_json], columns=FEATURES)
