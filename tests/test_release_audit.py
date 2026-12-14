"""Regression and release checks added by the independent final audit."""
import socket
import numpy as np
import pandas as pd
from churn.data import read_upload
from churn.explain import Explainer
from churn.predict import Predictor
from churn.store import Store


def test_csv_preserves_customer_identifiers(sample):
    sample = sample.iloc[:3].copy()
    sample['customerID'] = ['00123', '00456', 'NA']
    loaded, _ = read_upload(sample.to_csv(index=False).encode(), 'ids.csv')
    assert loaded.customerID.tolist() == ['00123', '00456', 'NA']


def test_explanation_normalizes_like_prediction(predictor, sample):
    sample = sample.iloc[:1].copy()
    sample['SeniorCitizen'] = sample.SeniorCitizen.astype(float)
    sample.loc[0, 'TotalCharges'] = np.nan
    result, _ = predictor.predict(sample)
    explanation = Explainer(predictor).explain(sample)
    np.testing.assert_allclose(explanation.base_values + explanation.values.sum(axis=1), result.churn_probability, atol=1e-6)


def test_backup_restores_full_working_database(tmp_path, predictor, sample):
    original = Store(tmp_path / 'original.sqlite3')
    results, quality = predictor.predict(sample)
    original.save(results, 'batch')
    original.quality_event(quality)
    snapshot = original.backup_bytes()
    original.delete(original.history().id.tolist())
    assert original.history().empty
    restored_path = tmp_path / 'restored.sqlite3'
    restored_path.write_bytes(snapshot)
    restored = Store(restored_path)
    assert len(restored.history()) == len(sample)
    assert restored.summary()[3].rows_count.iloc[0] == len(sample)
    restored.save(results.iloc[:1])
    assert len(Store(restored_path).history()) == len(sample) + 1


def test_cold_load_prediction_and_shap_without_network(sample, monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError('Network access forbidden during offline verification')
    monkeypatch.setattr(socket.socket, 'connect', blocked)
    monkeypatch.setattr(socket, 'create_connection', blocked)
    predictor = Predictor()
    result, _ = predictor.predict(sample)
    explanation = Explainer(predictor).explain(sample.iloc[:1])
    assert len(result) == len(sample)
    np.testing.assert_allclose(explanation.base_values + explanation.values.sum(axis=1), result.churn_probability.iloc[:1], atol=1e-6)
