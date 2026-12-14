"""Real Chromium UI smoke test; uses an isolated database and starts its own server."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
results=[]
with tempfile.TemporaryDirectory() as td:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
    env={**os.environ,'CHURN_DB_PATH':str(Path(td)/'browser.db'),'CHURN_READ_ONLY':'false','OMP_NUM_THREADS':'2'}
    logfile=(ROOT/'reports/browser-server.log').open('w')
    proc=subprocess.Popen([sys.executable,'-m','streamlit','run','app/main.py','--server.address=127.0.0.1',f'--server.port={port}'],cwd=ROOT,env=env,stdout=logfile,stderr=subprocess.STDOUT)
    url=f'http://127.0.0.1:{port}'
    try:
        deadline=time.monotonic()+40
        while True:
            try:
                with urllib.request.urlopen(url+'/_stcore/health',timeout=1) as r:
                    assert r.read()==b'ok'; break
            except Exception:
                if time.monotonic()>deadline: raise
                time.sleep(.2)
        results.append({'check':'HTTP health','status':'passed'})
        with sync_playwright() as p:
            executable=os.getenv('CHURN_CHROMIUM_PATH') or None
            browser=p.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
            page.set_default_timeout(60000)
            page.goto(url)
            expect(page.get_by_role('heading',name='Customer retention, in focus.')).to_be_visible()
            # Screenshots are optional and not retained by the test.
            results.append({'check':'Executive dashboard browser render','status':'passed'})
            page.get_by_text('Batch Prediction',exact=True).click()
            page.locator('input[type=file]').set_input_files(str(ROOT/'data/samples/batch_template.csv'))
            page.get_by_role('button',name='Run batch prediction',exact=True).click()
            expect(page.get_by_text('15 customers scored. Results refer to the last successful run.')).to_be_visible()
            with page.expect_download() as download_info:
                page.get_by_role('button',name='Download scored CSV',exact=True).click()
            download=download_info.value
            download.save_as(Path(td)/'scored.csv')
            import pandas as pd
            scored=pd.read_csv(Path(td)/'scored.csv')
            assert len(scored)==15 and scored.churn_probability.between(0,1).all()
            results.append({'check':'CSV upload, prediction and download','status':'passed','rows':15})
            page.get_by_role('button',name='Save batch to history',exact=True).click()
            expect(page.get_by_text('15 records saved in one transaction.')).to_be_visible()
            page.get_by_text('Prediction History',exact=True).click()
            expect(page.get_by_text('Showing 15 most recent matching records (maximum 10,000). Customer search is a literal substring.')).to_be_visible()
            page.get_by_label('Search customer ID',exact=True).fill(str(scored.customerID.iloc[0]))
            page.get_by_label('Search customer ID',exact=True).press('Enter')
            expect(page.get_by_text('Showing 1 most recent matching records (maximum 10,000). Customer search is a literal substring.')).to_be_visible()
            results.append({'check':'Batch history persistence and customer search','status':'passed'})
            page.get_by_text('Model Monitoring',exact=True).click()
            expect(page.get_by_role('heading',name='Keep an eye on change.')).to_be_visible()
            expect(page.get_by_text('Fewer than 50 saved predictions: drift estimates are unstable and only exploratory.')).to_be_visible()
            page.get_by_text('Individual Prediction',exact=True).click()
            page.get_by_role('button',name='Predict churn',exact=True).click()
            expect(page.get_by_text('Churn probability',exact=True)).to_be_visible()
            results.append({'check':'Individual prediction browser interaction','status':'passed'})
            # Invalid upload must not reuse stale batch results.
            page.get_by_text('Batch Prediction',exact=True).click()
            page.locator('input[type=file]').set_input_files({'name':'bad.csv','mimeType':'text/csv','buffer':b'customerID\nbad\n'})
            page.get_by_role('button',name='Run batch prediction',exact=True).click()
            expect(page.get_by_text('Missing required columns:',exact=False)).to_be_visible()
            expect(page.get_by_role('button',name='Download scored CSV',exact=True)).to_have_count(0)
            results.append({'check':'Invalid CSV error and stale-output removal','status':'passed'})
            page.get_by_text('Executive Dashboard',exact=True).click()
            page.set_viewport_size({'width':390,'height':844})
            expect(page.get_by_role('heading',name='Customer retention, in focus.')).to_be_visible()
            # Mobile verification checks document width and visible heading.
            overflow=page.evaluate('document.documentElement.scrollWidth > window.innerWidth + 2')
            assert not overflow, 'Mobile document overflows horizontally'
            results.append({'check':'390px mobile layout without document overflow','status':'passed'})
            browser.close()
    finally:
        proc.terminate()
        try: proc.wait(timeout=10)
        except subprocess.TimeoutExpired: proc.kill()
        logfile.close()
        (ROOT/'reports/browser_smoke.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
