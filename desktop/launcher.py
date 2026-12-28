"""Offline Windows launcher; a small controller owns the local server process."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
DATA_HOME = Path(os.environ.get('CHURN_DESKTOP_HOME', Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'ChurnStudio'))
DATA_HOME.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('CHURN_DB_PATH', str(DATA_HOME / 'churn.sqlite3'))
os.environ.setdefault('OMP_NUM_THREADS', '2')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
os.chdir(ROOT)
# Windowed executables have no console streams; retain diagnostic output locally.
if sys.stdout is None:
    sys.stdout = (DATA_HOME / 'runtime.log').open('a', encoding='utf-8', buffering=1)
if sys.stderr is None:
    sys.stderr = sys.stdout


def self_test(destination):
    import numpy as np
    import pandas as pd
    from churn.predict import Predictor
    from churn.explain import Explainer
    from churn.store import Store
    from churn.data import FEATURES
    # Fail any accidental remote network use while loading/scoring/explaining.
    socket.socket.connect = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('Network disabled for frozen self-test'))
    predictor = Predictor()
    sample = pd.read_csv(ROOT / 'data/samples/batch_template.csv')
    result, _ = predictor.predict(sample)
    explanation = Explainer(predictor).explain(sample[FEATURES].iloc[:1])
    assert np.allclose(explanation.base_values + explanation.values.sum(axis=1), result.churn_probability.iloc[:1], atol=1e-5)
    store = Store(Path(os.environ['CHURN_DB_PATH']))
    assert store.backup_bytes()[:16] == b'SQLite format 3\x00'
    Path(destination).write_text(json.dumps({'rows': len(result), 'probabilities': result.churn_probability.tolist(), 'offline_shap': True, 'sqlite_backup': True}))


def serve():
    from streamlit.web import bootstrap
    options = {
        'server.address': '127.0.0.1', 'server.port': int(os.environ['CHURN_DESKTOP_PORT']),
        'server.headless': True, 'server.fileWatcherType': 'none',
        'browser.gatherUsageStats': False, 'global.developmentMode': False,
    }
    bootstrap.load_config_options(flag_options=options)
    bootstrap.run(str(ROOT / 'app/main.py'), False, [], options)


def launch():
    import tkinter as tk
    from tkinter import messagebox
    window = tk.Tk()
    window.title('Churn Studio')
    window.geometry('430x220')
    window.resizable(False, False)
    window.configure(bg='#11283e')
    window.iconbitmap(str(ROOT / 'desktop/logo.ico'))
    tk.Label(window, text='CHURN STUDIO', font=('Segoe UI', 20, 'bold'), bg='#11283e', fg='white').pack(pady=(25, 6))
    state = tk.StringVar(value='Starting your private dashboard…')
    tk.Label(window, textvariable=state, font=('Segoe UI', 10), bg='#11283e', fg='#e7eff7').pack(pady=8)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0)); port = int(os.environ.get('CHURN_DESKTOP_PORT', sock.getsockname()[1]))
    url = f'http://127.0.0.1:{port}'
    env = {**os.environ, 'CHURN_DESKTOP_PORT': str(port)}
    log = (DATA_HOME / 'launcher.log').open('a', encoding='utf-8')
    args = [sys.executable, '--serve'] if getattr(sys, 'frozen', False) else [sys.executable, __file__, '--serve']
    process = subprocess.Popen(args, env=env, stdout=log, stderr=log, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    opened = False
    started = time.monotonic()
    def stop():
        if process.poll() is None:
            process.terminate()
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
        log.close(); window.destroy()
    def ready():
        nonlocal opened
        if process.poll() is not None or time.monotonic() - started > 120 and not opened:
            messagebox.showerror('Churn Studio', f'Startup failed. Details: {DATA_HOME / "launcher.log"}')
            stop(); return
        if not opened:
            try:
                with urllib.request.urlopen(url + '/_stcore/health', timeout=.2) as response:
                    if response.read() == b'ok':
                        opened = True; state.set('Running locally · close this window to stop')
                        open_button.config(state='normal'); webbrowser.open(url)
            except OSError: pass
        window.after(500, ready)
    open_button = tk.Button(window, text='Open dashboard', command=lambda: webbrowser.open(url), state='disabled')
    open_button.pack(pady=8)
    tk.Label(window, text='Powered by Gokul', font=('Segoe UI', 9), bg='#11283e', fg='#afc1d0').pack(pady=5)
    window.protocol('WM_DELETE_WINDOW', stop)
    window.after(300, ready)
    window.mainloop()


if __name__ == '__main__':
    import multiprocessing
    multiprocessing.freeze_support()
    try:
        if '--serve' in sys.argv: serve()
        elif '--self-test' in sys.argv: self_test(sys.argv[sys.argv.index('--self-test') + 1])
        else: launch()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
