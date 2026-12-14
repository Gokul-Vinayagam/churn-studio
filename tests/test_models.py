import hashlib
import json
import shutil
import socket
import numpy as np
import pytest
from sklearn.base import clone
from churn.config import MODELS
from churn.data import FEATURES
from churn.features import make_pipeline
from churn.train import split_data, specifications, choose_threshold, evaluate
from churn.predict import Predictor, retention_actions


def test_splits_are_disjoint_and_stratified(dataset):
    train, val, test = split_data(dataset)
    assert [len(train),len(val),len(test)] == [4225,1409,1409]
    ids = [set(d.customerID) for d in (train,val,test)]
    assert not ids[0]&ids[1] and not ids[0]&ids[2] and not ids[1]&ids[2]
    for d in (train,val,test): assert abs((d.Churn=='Yes').mean() - .265) < .005

@pytest.mark.parametrize('name',['Logistic Regression','Random Forest','XGBoost'])
def test_actual_algorithm_can_fit(name, dataset):
    small = dataset.sample(180,random_state=42)
    y = (small.Churn=='Yes').astype(int)
    estimator, grid = specifications(y,quick=True)[name]
    pipeline = make_pipeline(estimator)
    pipeline.fit(small[FEATURES],y)
    p = pipeline.predict_proba(small[FEATURES])
    assert p.shape == (180,2) and np.isfinite(p).all()
    assert 'customerID' not in pipeline.named_steps['features'].feature_names_in_


def test_predictions_order_batch_individual_and_missing(predictor,sample):
    result, _ = predictor.predict(sample)
    individual = [predictor.predict(sample.iloc[[i]])[0].churn_probability.iloc[0] for i in range(5)]
    np.testing.assert_allclose(result.churn_probability, individual, atol=1e-7)
    assert result.customerID.tolist() == sample.customerID.tolist()
    assert set(result.risk) <= {'Low','Medium','High'}
    missing = sample.copy(); missing.loc[0,'TotalCharges'] = np.nan
    assert np.isfinite(predictor.predict(missing)[0].churn_probability).all()
    assert retention_actions(result.iloc[0])


def test_inference_needs_no_network(predictor,sample,monkeypatch):
    def fail(*args,**kwargs): raise AssertionError('Network must not be used')
    monkeypatch.setattr(socket,'create_connection',fail)
    monkeypatch.setattr(socket.socket,'connect',fail)
    assert len(predictor.predict(sample)[0]) == 5


def test_model_integrity(tmp_path):
    for p in MODELS.glob('*'):
        if p.is_file(): shutil.copy(p,tmp_path/p.name)
    meta = json.loads((tmp_path/'metadata.json').read_text())
    (tmp_path/meta['model_file']).write_bytes(b'corrupt')
    with pytest.raises(ValueError,match='integrity'): Predictor(tmp_path)


def test_missing_model(tmp_path):
    with pytest.raises(RuntimeError,match='missing'): Predictor(tmp_path)


def test_genuine_artifacts(predictor):
    meta = predictor.metadata
    assert not meta['quick_mode']
    assert len(meta['test']) == 3
    for name, result in meta['test'].items():
        assert np.array(result['confusion_matrix']).sum() == 1409
        assert 0 <= result['metrics']['pr_auc'] <= 1
        assert meta['selection'][name]['mlflow_run_id']
    best = max(meta['selection'],key=lambda n:meta['selection'][n]['validation_pr_auc'])
    assert best == meta['selected_model']


def test_threshold_evaluation():
    y = np.array([0,0,1,1]); p = np.array([.1,.2,.6,.9])
    t = choose_threshold(y,p)
    assert .2 < t <= .6
    assert evaluate(y,p,t)['metrics']['recall'] == 1


def test_fitted_imputer_does_not_learn_prediction_data(dataset):
    from sklearn.linear_model import LogisticRegression
    train = dataset.head(200)[FEATURES]
    pipe = make_pipeline(LogisticRegression(max_iter=500)).fit(train,(dataset.head(200).Churn=='Yes').astype(int))
    imp = pipe.named_steps['preprocess'].named_transformers_['num'].named_steps['impute']
    before = imp.statistics_.copy()
    altered = dataset.tail(5)[FEATURES].copy(); altered['TotalCharges'] = np.nan
    pipe.predict_proba(altered)
    np.testing.assert_equal(before,imp.statistics_)


def test_full_training_workflow_smoke(tmp_path):
    from churn.train import train
    report = train(output=tmp_path/'models',reports=tmp_path/'reports',quick=True,tracking=False)
    assert len(report['test']) == 3
    loaded = Predictor(tmp_path/'models')
    assert loaded.version == report['version']
    assert (tmp_path/'reports/model_comparison.csv').exists()
