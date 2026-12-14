"""Read-only artifact audit plus isolated database/HTTP startup checks.
Run from an extracted project using its installed Python environment.
"""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import joblib
import numpy as np
import pandas as pd
from churn.data import FEATURES, load_dataset
from churn.predict import Predictor
from churn.explain import Explainer, global_importance
from churn.store import Store
from churn.train import evaluate


def verify_core():
    # Deny network calls before loading artifacts or computing predictions/SHAP.
    original_connect, original_connection = socket.socket.connect, socket.create_connection
    def blocked(*args, **kwargs):
        raise AssertionError('Network attempted by offline core')
    socket.socket.connect = blocked
    socket.create_connection = blocked
    try:
        p = Predictor(ROOT / 'models')
        df, _ = load_dataset(ROOT / 'data/raw/telco.csv')
        actual_hash = hashlib.sha256((ROOT / 'data/raw/telco.csv').read_bytes()).hexdigest()
        assert actual_hash == json.loads((ROOT / 'data/provenance.json').read_text())['sha256'] == p.metadata['dataset_sha256']
        test = df.set_index('customerID').loc[p.metadata['split_customer_ids']['test']]
        metrics = {}
        for name, recorded in p.metadata['test'].items():
            model = joblib.load(ROOT / 'models' / (name.lower().replace(' ', '_') + '.joblib'))
            probability = model.predict_proba(test[FEATURES])[:, 1]
            measured = evaluate((test.Churn == 'Yes').astype(int), probability, recorded['threshold'])
            assert measured['confusion_matrix'] == recorded['confusion_matrix']
            for key, value in measured['metrics'].items():
                assert np.isclose(value, recorded['metrics'][key], atol=1e-7), (name, key)
            metrics[name] = measured['metrics']
        batch = df.head(15).drop(columns='Churn')
        scored, quality = p.predict(batch)
        one_by_one = [p.predict(batch.iloc[[i]])[0].churn_probability.iloc[0] for i in range(len(batch))]
        np.testing.assert_allclose(scored.churn_probability, one_by_one, atol=1e-7)
        shap = Explainer(p).explain(batch.iloc[:2])
        np.testing.assert_allclose(shap.base_values + shap.values.sum(axis=1), scored.churn_probability.iloc[:2], atol=1e-6)
        assert len(global_importance(p)) == 19
        with tempfile.TemporaryDirectory() as td:
            database = Store(Path(td) / 'source.db')
            database.save(scored, 'audit')
            database.quality_event(quality)
            backup = database.backup_bytes()
            database.delete(database.history().id.tolist())
            restored_path = Path(td) / 'restored.db'
            restored_path.write_bytes(backup)
            restored = Store(restored_path)
            assert len(restored.history()) == 15
            assert restored.summary()[3].rows_count.iloc[0] == 15
            restored.save(scored.iloc[:1])
            assert len(Store(restored_path).history()) == 16
        return {'artifact_checksums': 'passed', 'all_three_recorded_test_metrics': metrics,
                'offline_cold_model_loading': 'passed', 'individual_batch_consistency': 'passed',
                'offline_shap_additivity': 'passed', 'global_explanation_version': 'passed',
                'sqlite_backup_restore_and_write_after_restore': 'passed'}
    finally:
        socket.socket.connect, socket.create_connection = original_connect, original_connection


def verify_startup(launcher=False):
    with tempfile.TemporaryDirectory() as td:
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        env = {**os.environ, 'CHURN_DB_PATH': str(Path(td) / 'startup.db'),
               'STREAMLIT_SERVER_PORT': str(port), 'PYTHONNOUSERSITE': '1'}
        cmd = ['bash', 'run.sh'] if launcher else [sys.executable, '-m', 'streamlit', 'run', 'app/main.py', '--server.address=127.0.0.1', f'--server.port={port}']
        with (Path(td) / 'server.log').open('w+') as log:
            proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                deadline = time.monotonic() + 120
                while True:
                    try:
                        with urllib.request.urlopen(f'http://127.0.0.1:{port}/_stcore/health', timeout=1) as response:
                            assert response.read() == b'ok'
                        with urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=3) as response:
                            assert response.status == 200 and b'<html' in response.read().lower()
                        return {'command': cmd, 'health': 'ok', 'root_http_status': 200}
                    except (OSError, AssertionError):
                        if proc.poll() is not None or time.monotonic() > deadline:
                            log.seek(0)
                            raise RuntimeError('Startup failed: ' + log.read()[-5000:])
                        time.sleep(.2)
            finally:
                import signal
                os.killpg(proc.pid, signal.SIGTERM) if proc.poll() is None else None
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()


if __name__ == '__main__':
    result = verify_core()
    result['startup'] = verify_startup('--launcher' in sys.argv)
    print(json.dumps(result, indent=2))
