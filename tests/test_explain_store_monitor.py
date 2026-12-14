import sqlite3
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import pytest
from churn.data import FEATURES
from churn.explain import Explainer
from churn.store import Store
from churn.monitor import drift_report, history_features


def test_shap_probability_additivity(predictor,sample):
    explanation = Explainer(predictor).explain(sample.iloc[:2])
    p = predictor.predict(sample.iloc[:2])[0].churn_probability.to_numpy()
    assert explanation.values.shape == (2,len(FEATURES))
    np.testing.assert_allclose(explanation.base_values + explanation.values.sum(axis=1),p,atol=1e-6)


def test_persistence_search_delete_backup(tmp_path,predictor,sample):
    path = tmp_path/'history.db'
    store = Store(path)
    result,quality = predictor.predict(sample)
    result.loc[0,'customerID'] = "x' OR 1=1 --"
    assert store.save(result,'batch') == 5
    reloaded = Store(path)
    assert len(reloaded.history()) == 5
    assert len(reloaded.history("x' OR 1=1 --")) == 1
    assert reloaded.history('%').empty
    assert history_features(reloaded.history()).shape == (5,len(FEATURES))
    store.quality_event(quality); store.quality_event(rejected=True)
    assert store.summary()[3].rejected_batches.iloc[0] == 1
    backup = tmp_path/'backup.db'; backup.write_bytes(store.backup_bytes())
    with sqlite3.connect(backup) as con:
        assert con.execute('SELECT count(*) FROM predictions').fetchone()[0] == 5
    ids = store.history().id.tolist()
    store.delete(ids[:2]); assert len(store.history()) == 3


def test_atomic_batch(tmp_path,predictor,sample):
    store = Store(tmp_path/'atomic.db')
    result,_ = predictor.predict(sample)
    result.loc[2,'churn_probability'] = 2.
    with pytest.raises(sqlite3.IntegrityError): store.save(result)
    assert store.history().empty


def test_concurrent_writes(tmp_path,predictor,sample):
    store = Store(tmp_path/'concurrent.db')
    result,_ = predictor.predict(sample)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda _:store.save(result),range(4)))
    assert len(store.history()) == 20


def test_drift_baseline_and_shift(dataset):
    reference = dataset[FEATURES]
    stable = drift_report(reference,reference)
    assert stable.psi.max() < 1e-9
    shifted = reference.copy(); shifted['Contract'] = 'Two year'; shifted['MonthlyCharges'] = 500
    report = drift_report(reference,shifted).set_index('feature')
    assert report.loc['Contract','psi'] > .25
    assert report.loc['MonthlyCharges','psi'] > .25


def test_global_explanation_version_binding(predictor,tmp_path):
    from types import SimpleNamespace
    from churn.explain import global_importance
    table=global_importance(predictor)
    assert len(table)==len(FEATURES) and (table.mean_abs_shap>=0).all()
    np.savez_compressed(tmp_path/'global_shap.npz',values=np.zeros((2,len(FEATURES))),model_version=np.array('wrong-version'))
    with pytest.raises(RuntimeError,match='does not match'):
        global_importance(SimpleNamespace(directory=tmp_path,version=predictor.version))
