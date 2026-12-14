"""Validated, local-only prediction. Never load user-supplied pickle files."""
import hashlib
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from .config import MODELS, MAX_ROWS
from .data import FEATURES, DataError, validate

class Predictor:
    def __init__(self, directory=MODELS):
        self.directory = Path(directory)
        try:
            manifest = json.loads((self.directory / 'manifest.json').read_text())
            for filename, digest in manifest.items():
                if Path(filename).name != filename:
                    raise ValueError('Invalid manifest path')
                if hashlib.sha256((self.directory / filename).read_bytes()).hexdigest() != digest:
                    raise ValueError(f'Model integrity check failed: {filename}')
            self.metadata = json.loads((self.directory / 'metadata.json').read_text())
            filename = self.metadata['model_file']
            if filename not in manifest:
                raise ValueError('Selected model is not in manifest')
            self.model = joblib.load(self.directory / filename)
            self.threshold = float(self.metadata['selection'][self.metadata['selected_model']]['threshold'])
            self.version = self.metadata['version']
        except FileNotFoundError as exc:
            raise RuntimeError('Model files are missing. Restore the bundled models or run python -m churn.train.') from exc

    def predict(self, frame):
        if len(frame) > MAX_ROWS:
            raise DataError(f'At most {MAX_ROWS:,} rows per prediction.')
        clean, quality = validate(frame)
        probabilities = np.concatenate([self.model.predict_proba(clean[FEATURES].iloc[i:i+500])[:, 1]
                                         for i in range(0, len(clean), 500)])
        if not np.isfinite(probabilities).all() or ((probabilities < 0) | (probabilities > 1)).any():
            raise RuntimeError('Model returned invalid probabilities.')
        result = clean.copy()
        if 'customerID' not in result:
            result.insert(0, 'customerID', ['row-' + str(i+1) for i in range(len(result))])
        result['churn_probability'] = probabilities
        result['predicted_churn'] = probabilities >= self.threshold
        result['risk'] = np.where(probabilities >= .7, 'High', np.where(probabilities >= self.threshold, 'Medium', 'Low'))
        result['model_version'] = self.version
        return result, quality


def retention_actions(row):
    actions = []
    if row['Contract'] == 'Month-to-month':
        actions.append('Offer an optional longer contract with clear terms and a customer-approved incentive.')
    if row['tenure'] < 12:
        actions.append('Schedule an onboarding check-in and resolve early service problems.')
    if row['TechSupport'] == 'No' and row['InternetService'] != 'No':
        actions.append('Offer a support review to identify unresolved service issues.')
    if row['MonthlyCharges'] > 80:
        actions.append('Review plan fit and discuss lower-cost options if appropriate.')
    return actions or ['Ask about satisfaction and service needs before proposing a retention offer.']
