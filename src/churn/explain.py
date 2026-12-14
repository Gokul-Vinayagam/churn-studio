"""Permutation SHAP of the deployed model's churn probability, including calibration.

Categories are represented by reversible codes for masking. Derived features are
recomputed through the pipeline. This is an interventional, associative explanation;
masked combinations can be unrealistic when inputs are dependent.
"""
import numpy as np
import pandas as pd
import shap
from .data import FEATURES, CATEGORIES, validate

class Explainer:
    def __init__(self, predictor):
        self.predictor = predictor
        background = pd.read_csv(predictor.directory / 'background.csv')
        # CSV can infer binary categorical fields as integers.
        encoded = self.encode(background)
        self.explainer = shap.Explainer(self.probability, shap.maskers.Independent(encoded, max_samples=40),
            algorithm='permutation', feature_names=FEATURES, seed=42)

    def encode(self, frame):
        out = frame[FEATURES].copy()
        for col, choices in CATEGORIES.items():
            out[col] = out[col].astype(str).map({v: i for i, v in enumerate(choices)})
        return out.astype(float).to_numpy()

    def decode(self, values):
        out = pd.DataFrame(values, columns=FEATURES)
        for col, choices in CATEGORIES.items():
            out[col] = out[col].round().astype(int).map(dict(enumerate(choices)))
        return out

    def probability(self, values):
        return self.predictor.model.predict_proba(self.decode(values))[:, 1]

    def explain(self, frame, permutations=3):
        clean, _ = validate(frame[FEATURES])
        values = self.encode(clean)
        return self.explainer(values, max_evals=(2 * len(FEATURES) + 1) * permutations, silent=True)


def global_importance(predictor):
    with np.load(predictor.directory / 'global_shap.npz', allow_pickle=False) as saved:
        if 'model_version' not in saved or str(saved['model_version']) != predictor.version:
            raise RuntimeError('Global SHAP report does not match the loaded model; run python -m churn.explain.')
        values = saved['values']
        if values.ndim != 2 or values.shape[1] != len(FEATURES):
            raise RuntimeError('Global SHAP report has an invalid feature shape.')
        return pd.DataFrame({'feature':FEATURES, 'mean_abs_shap':np.abs(values).mean(axis=0)}).sort_values('mean_abs_shap', ascending=False)


def build_global():
    from .predict import Predictor
    predictor = Predictor()
    frame = pd.read_csv(predictor.directory / 'explain_sample.csv')
    for col in CATEGORIES:
        frame[col] = frame[col].astype(str)
    result = Explainer(predictor).explain(frame)
    np.savez_compressed(predictor.directory / 'global_shap.npz', values=result.values, base_values=result.base_values, model_version=np.array(predictor.version))
    pd.DataFrame({'feature': FEATURES, 'mean_abs_shap': np.abs(result.values).mean(axis=0)}).sort_values('mean_abs_shap', ascending=False).to_csv(predictor.directory.parent / 'reports/global_importance.csv', index=False)
    print('SHAP global report:', result.values.shape)

if __name__ == '__main__':
    build_global()
