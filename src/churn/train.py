"""Reproducible three-model training. Test labels are used only after selection."""
import hashlib
import json
import logging
import os
import platform
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
    confusion_matrix, f1_score, fbeta_score, precision_recall_curve, precision_score,
    recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from xgboost import XGBClassifier
from .config import ROOT, DATA, MODELS, REPORTS
from .data import FEATURES, load_dataset
from .features import make_pipeline

log = logging.getLogger(__name__)

def json_write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False, default=lambda x: x.item() if isinstance(x, np.generic) else str(x)))


def split_data(df, seed=42, test_fraction=.2, validation_fraction_of_remaining=.25):
    train_val, test = train_test_split(df, test_size=test_fraction, random_state=seed, stratify=df.Churn)
    train, val = train_test_split(train_val, test_size=validation_fraction_of_remaining, random_state=seed, stratify=train_val.Churn)
    return train, val, test


def specifications(y, quick=False):
    ratio = float((y == 0).sum() / (y == 1).sum())
    return {
        'Logistic Regression': (LogisticRegression(max_iter=2000, random_state=42),
            {'model__C': [.1, 1, 10], 'model__class_weight': [None, 'balanced']}),
        'Random Forest': (RandomForestClassifier(n_estimators=40 if quick else 200, n_jobs=2, random_state=42),
            {'model__max_depth': [6, 12], 'model__min_samples_leaf': [3, 10], 'model__class_weight': ['balanced']}),
        'XGBoost': (XGBClassifier(n_estimators=40 if quick else 200, n_jobs=2, tree_method='hist', eval_metric='logloss', random_state=42),
            {'model__max_depth': [2, 4], 'model__learning_rate': [.03, .08], 'model__scale_pos_weight': [1, ratio]}),
    }


def choose_threshold(y, p):
    thresholds = np.linspace(.05, .85, 161)
    scores = [fbeta_score(y, p >= t, beta=2, zero_division=0) for t in thresholds]
    return float(thresholds[int(np.argmax(scores))])


def evaluate(y, p, threshold):
    pred = p >= threshold
    fpr, tpr, _ = roc_curve(y, p)
    prec, rec, _ = precision_recall_curve(y, p)
    observed, predicted = calibration_curve(y, p, n_bins=10, strategy='quantile')
    return {'metrics': {'accuracy': accuracy_score(y, pred), 'precision': precision_score(y, pred, zero_division=0),
        'recall': recall_score(y, pred), 'f1': f1_score(y, pred), 'f2': fbeta_score(y, pred, beta=2),
        'roc_auc': roc_auc_score(y, p), 'pr_auc': average_precision_score(y, p), 'brier': brier_score_loss(y, p)},
        'threshold': threshold, 'confusion_matrix': confusion_matrix(y, pred, labels=[0, 1]).tolist(),
        'roc': {'fpr': fpr.tolist(), 'tpr': tpr.tolist()},
        'pr': {'precision': prec.tolist(), 'recall': rec.tolist()},
        'calibration': {'observed': observed.tolist(), 'predicted': predicted.tolist()}}


def train(output=MODELS, reports=REPORTS, data=DATA, quick=False, tracking=True):
    output, reports = Path(output), Path(reports)
    output.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((ROOT / 'configs/training.json').read_text())
    df, quality = load_dataset(data)
    train_df, val_df, test_df = split_data(df, cfg['seed'], cfg['test_fraction'], cfg['validation_fraction_of_remaining'])
    X, y = train_df[FEATURES], (train_df.Churn == 'Yes').astype(int)
    Xv, yv = val_df[FEATURES], (val_df.Churn == 'Yes').astype(int)
    cv = StratifiedKFold(n_splits=cfg['cv_folds'], shuffle=True, random_state=cfg['seed'])
    candidates, selection = {}, {}
    for name, (estimator, grid) in specifications(y, quick).items():
        if quick:
            grid = {k: v[:1] for k, v in grid.items()}
        log.info('Training %s', name)
        search = GridSearchCV(make_pipeline(estimator), grid, scoring='average_precision', cv=cv, n_jobs=1, return_train_score=False)
        search.fit(X, y)
        pd.DataFrame(search.cv_results_).to_csv(reports / (name.lower().replace(' ', '_') + '_cv.csv'), index=False)
        base = search.best_estimator_
        raw = base.predict_proba(Xv)[:, 1]
        calibrated = CalibratedClassifierCV(base, method='sigmoid', cv=cv, n_jobs=1, ensemble=False)
        calibrated.fit(X, y)
        cal_p = calibrated.predict_proba(Xv)[:, 1]
        use_cal = brier_score_loss(yv, cal_p) < brier_score_loss(yv, raw) - .001
        model, p = (calibrated, cal_p) if use_cal else (base, raw)
        candidates[name] = model
        selection[name] = {'cv_pr_auc': search.best_score_, 'best_params': search.best_params_,
            'validation_pr_auc': average_precision_score(yv, p), 'uncalibrated_brier': brier_score_loss(yv, raw),
            'sigmoid_brier': brier_score_loss(yv, cal_p), 'calibrated': use_cal, 'threshold': choose_threshold(yv, p)}
    # All selection and threshold decisions are locked before the test set is scored.
    selected = max(selection, key=lambda n: selection[n]['validation_pr_auc'])
    version = 'telco-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    report = {'version': version, 'selected_model': selected, 'selection': selection, 'test': {},
        'split_sizes': {'train': len(train_df), 'validation': len(val_df), 'test': len(test_df)},
        'split_customer_ids': {name: part.customerID.tolist() for name, part in [('train', train_df), ('validation', val_df), ('test', test_df)]},
        'training_churn_rate': float(y.mean()), 'quality': quality,
        'dataset_sha256': hashlib.sha256(Path(data).read_bytes()).hexdigest(),
        'methodology': '3-fold stratified CV on training; validation AP selection, sigmoid Brier check, F2 threshold; test evaluated after all decisions. PR-AUC uses average precision.',
        'python': platform.python_version(), 'quick_mode': quick}
    yt = (test_df.Churn == 'Yes').astype(int)
    if tracking:
        import mlflow
        # Explicitly local; ignores any externally configured tracking URI.
        mlflow.set_tracking_uri((ROOT / 'mlruns').as_uri())
        mlflow.set_experiment('Churn Studio / IBM Telco')
    manifest = {}
    for name, model in candidates.items():
        report['test'][name] = evaluate(yt, model.predict_proba(test_df[FEATURES])[:, 1], selection[name]['threshold'])
        filename = name.lower().replace(' ', '_') + '.joblib'
        joblib.dump(model, output / filename, compress=3)
        manifest[filename] = hashlib.sha256((output / filename).read_bytes()).hexdigest()
        if tracking:
            with mlflow.start_run(run_name=name) as run:
                mlflow.log_params({'algorithm': name, 'seed': 42, 'calibrated': selection[name]['calibrated'], **selection[name]['best_params']})
                mlflow.log_metrics({'cv_pr_auc': selection[name]['cv_pr_auc'], 'validation_pr_auc': selection[name]['validation_pr_auc'],
                    **{'test_' + k: v for k, v in report['test'][name]['metrics'].items()}})
                mlflow.set_tags({'model_version': version, 'selected': str(name == selected), 'dataset_sha256': report['dataset_sha256']})
                mlflow.log_artifact(str(output / filename), artifact_path='models')
                report['selection'][name]['mlflow_run_id'] = run.info.run_id
    background = X.sample(min(cfg['background_rows'], len(X)), random_state=42)
    background.to_csv(output / 'background.csv', index=False)
    train_df[FEATURES].to_csv(output / 'reference.csv', index=False)
    val_df[FEATURES].sample(min(cfg['global_shap_rows'], len(val_df)), random_state=42).to_csv(output / 'explain_sample.csv', index=False)
    report['model_file'] = selected.lower().replace(' ', '_') + '.joblib'
    json_write(output / 'metadata.json', report)
    # Integrity hashes detect accidental corruption; they are not a trust signature.
    manifest['metadata.json'] = hashlib.sha256((output / 'metadata.json').read_bytes()).hexdigest()
    json_write(output / 'manifest.json', manifest)
    json_write(reports / 'evaluation.json', report)
    pd.DataFrame({n: r['metrics'] for n, r in report['test'].items()}).T.to_csv(reports / 'model_comparison.csv')
    json_write(reports / 'data_quality.json', quality)
    df.drop(columns='Churn').head(15).to_csv(ROOT / 'data/samples/batch_template.csv', index=False)
    log.info('Selected %s; held-out metrics: %s', selected, report['test'][selected]['metrics'])
    return report

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--quick', action='store_true', help='Smoke training only, not final evaluation')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    train(quick=args.quick)
