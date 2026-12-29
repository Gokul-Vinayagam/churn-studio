"""Exercise the real Windows executable, not the source Python app."""
import json, os, socket, subprocess, tempfile, time, urllib.request
from pathlib import Path
import numpy as np
import pandas as pd
from playwright.sync_api import sync_playwright, expect
from churn.predict import Predictor

root = Path(__file__).resolve().parents[1]
exe = root / 'dist/ChurnStudio.exe'
out = root / 'reports/ci/windows'
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as td:
    env = {**os.environ, 'CHURN_DESKTOP_HOME': td, 'CHURN_DB_PATH': str(Path(td)/'history.sqlite3')}
    result = Path(td)/'self-test.json'
    try:
        subprocess.run([str(exe), '--self-test', str(result)], env=env, check=True, timeout=240)
    except Exception:
        diagnostic = Path(td) / 'runtime.log'
        if diagnostic.exists():
            (out/'runtime.log').write_text(diagnostic.read_text())
            print(diagnostic.read_text())
        raise
    frozen = json.loads(result.read_text())
    expected, _ = Predictor().predict(pd.read_csv(root/'data/samples/batch_template.csv'))
    assert frozen['rows'] == 15 and np.allclose(frozen['probabilities'], expected.churn_probability, atol=1e-12)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
    env['CHURN_DESKTOP_PORT']=str(port)
    url=f'http://127.0.0.1:{port}'
    with (out/'server.log').open('w') as log:
        proc=subprocess.Popen([str(exe),'--serve'],env=env,stdout=log,stderr=log)
        try:
            deadline=time.monotonic()+120
            while True:
                try:
                    with urllib.request.urlopen(url+'/_stcore/health',timeout=1) as r: assert r.read()==b'ok'
                    break
                except OSError:
                    assert proc.poll() is None and time.monotonic()<deadline, 'EXE server startup failed'
                    time.sleep(.5)
            with sync_playwright() as p:
                browser=p.chromium.launch()
                page=browser.new_page(viewport={'width':1440,'height':1000})
                expect.set_options(timeout=90000)
                page.set_default_timeout(90000)
                errors=[]
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(url)
                for name in ['Executive Dashboard','Individual Prediction','Batch Prediction','Explainable AI','Model Performance','Prediction History','Model Monitoring']:
                    page.get_by_text(name,exact=True).click()
                    page.wait_for_timeout(500)
                    expect(page.get_by_test_id('stApp')).to_have_attribute('data-test-script-state', 'notRunning')
                    headings = {'Executive Dashboard':'Customer retention, in focus.', 'Individual Prediction':'Make the next conversation count.', 'Explainable AI':'Understand the score.', 'Model Performance':'Measured on unseen customers.', 'Prediction History':'A record of every saved decision.', 'Model Monitoring':'Keep an eye on change.'}
                    if name in headings:
                        expect(page.get_by_role('heading',name=headings[name],exact=True)).to_be_visible()
                    else:
                        expect(page.locator('input[type=file]')).to_have_count(1)
                    expect(page.get_by_text('Powered by Gokul',exact=True)).to_have_count(1)
                    expect(page.get_by_test_id('stException')).to_have_count(0)
                page.get_by_text('Individual Prediction',exact=True).click()
                page.get_by_role('button',name='Predict churn',exact=True).click()
                expect(page.get_by_text('Churn probability',exact=True)).to_be_visible()
                expect(page.get_by_text('Baseline ',exact=False).last).to_be_visible()
                page.get_by_role('button',name='Save prediction to history',exact=True).click()
                expect(page.get_by_text('Prediction saved.',exact=True)).to_be_visible()
                page.get_by_text('Batch Prediction',exact=True).click()
                page.locator('input[type=file]').set_input_files(str(root/'data/samples/batch_template.csv'))
                page.get_by_role('button',name='Run batch prediction',exact=True).click()
                expect(page.get_by_text('15 customers scored. Results refer to the last successful run.',exact=True)).to_be_visible()
                with page.expect_download() as dl: page.get_by_role('button',name='Download scored CSV',exact=True).click()
                assert len(pd.read_csv(dl.value.path()))==15
                page.get_by_text('Executive Dashboard',exact=True).click()
                page.get_by_text('Powered by Gokul',exact=True).scroll_into_view_if_needed()
                page.screenshot(path=str(out/'windows-dashboard.png'))
                assert not errors, errors
                browser.close()
        finally:
            subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
            diagnostic = Path(td)/'runtime.log'
            if diagnostic.exists():
                (out/'runtime.log').write_text(diagnostic.read_text())
                print(diagnostic.read_text()[-5000:])
    # Launch the actual no-argument desktop controller and close its native window.
    gui = subprocess.Popen([str(exe)], env=env)
    try:
        deadline=time.monotonic()+120
        while True:
            try:
                with urllib.request.urlopen(url+'/_stcore/health',timeout=1) as response:
                    assert response.read()==b'ok'
                break
            except OSError:
                assert gui.poll() is None and time.monotonic()<deadline
                time.sleep(.5)
        from churn.store import Store
        assert len(Store(Path(env['CHURN_DB_PATH'])).history()) == 1
        script = "$p=Get-Process ChurnStudio | Where-Object {$_.MainWindowTitle -eq 'Churn Studio'}; if (!$p) {exit 1}; $p | ForEach-Object {$_.CloseMainWindow()}"
        subprocess.run(['powershell','-NoProfile','-Command',script],check=True,capture_output=True)
        gui.wait(timeout=30)
        assert gui.returncode == 0
        frozen['native_launcher_and_persistence'] = True
    finally:
        subprocess.run(['taskkill','/PID',str(gui.pid),'/T','/F'],capture_output=True)
    frozen.update({'seven_pages':True,'prediction_shap':True,'csv_upload_export':True,'footer':True,'page_errors':errors})
    (out/'result.json').write_text(json.dumps(frozen,indent=2))
print('Windows EXE acceptance passed')
