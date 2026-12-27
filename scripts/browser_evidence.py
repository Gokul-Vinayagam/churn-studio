"""Capture real Chromium evidence with public sample data and an isolated database.

Complements browser_smoke.py; does not claim exhaustive manual visual acceptance.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/ci/browser'
PAGES = {
    'Executive Dashboard': 'Customer retention, in focus.',
    'Individual Prediction': 'Make the next conversation count.',
    'Batch Prediction': None,
    'Explainable AI': 'Understand the score.',
    'Model Performance': 'Measured on unseen customers.',
    'Prediction History': 'A record of every saved decision.',
    'Model Monitoring': 'Keep an eye on change.',
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    expect.set_options(timeout=90000)
    report = {'status': 'failed', 'engine': 'Chromium', 'checks': [],
              'console_errors': [], 'page_errors': [],
              'scope': 'Automated browser evidence; manual visual review remains required.'}
    with tempfile.TemporaryDirectory() as td:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        env = {**os.environ, 'CHURN_DB_PATH': str(Path(td) / 'evidence.db'),
               'CHURN_READ_ONLY': 'false', 'OMP_NUM_THREADS': '2'}
        with (OUT / 'server.log').open('w') as log:
            proc = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run',
                'app/main.py', '--server.address=127.0.0.1', f'--server.port={port}',
                '--server.headless=true', '--browser.gatherUsageStats=false'],
                cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            try:
                url = f'http://127.0.0.1:{port}'
                deadline = time.monotonic() + 60
                while True:
                    try:
                        with urllib.request.urlopen(url + '/_stcore/health', timeout=1) as r:
                            assert r.read() == b'ok'
                        break
                    except (OSError, AssertionError):
                        if proc.poll() is not None or time.monotonic() > deadline:
                            raise RuntimeError('Streamlit failed to become healthy')
                        time.sleep(.2)
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True,
                        executable_path=os.environ.get('CHURN_CHROMIUM_PATH') or None)
                    report['browser_version'] = browser.version
                    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
                    page.set_default_timeout(90000)
                    page.on('pageerror', lambda error: report['page_errors'].append(str(error)))
                    page.on('console', lambda msg: report['console_errors'].append(msg.text)
                            if msg.type == 'error' else None)
                    page.goto(url)
                    for index, (name, heading) in enumerate(PAGES.items(), 1):
                        page.get_by_text(name, exact=True).click()
                        if heading:
                            expect(page.get_by_role('heading', name=heading, exact=True)).to_be_visible()
                        else:
                            expect(page.locator('input[type=file]')).to_have_count(1)
                        if name == 'Individual Prediction':
                            page.get_by_role('button', name='Predict churn', exact=True).click()
                            expect(page.get_by_text('Churn probability', exact=True)).to_be_visible()
                            expect(page.get_by_text('Baseline ', exact=False).last).to_be_visible()
                            page.get_by_role('button', name='Save prediction to history', exact=True).click()
                            expect(page.get_by_text('Prediction saved.', exact=True)).to_be_visible()
                        if name == 'Explainable AI':
                            page.get_by_role('button', name='Explain selected customer', exact=True).click()
                            expect(page.get_by_text('Predicted churn probability', exact=True)).to_be_visible()
                            expect(page.get_by_text('Baseline ', exact=False).last).to_be_visible()
                        expect(page.get_by_test_id('stException')).to_have_count(0)
                        if name in ('Executive Dashboard', 'Individual Prediction', 'Explainable AI', 'Model Performance'):
                            expect(page.get_by_test_id('stPlotlyChart').first).to_be_visible()
                        page.get_by_test_id('stMain').evaluate('(el) => el.scrollTop = 0')
                        page.screenshot(path=str(OUT / f'{index:02d}-desktop.png'), full_page=True)
                        if name in ('Individual Prediction', 'Explainable AI'):
                            plot = page.get_by_test_id('stPlotlyChart').last
                            plot.scroll_into_view_if_needed()
                            page.get_by_test_id('stMain').evaluate('(el) => el.scrollTop = Math.max(0, el.scrollTop - 100)')
                            plot.screenshot(path=str(OUT / f'{index:02d}-shap.png'))
                        report['checks'].append({'page': name, 'viewport': '1440x1000', 'status': 'passed'})
                    from browser_interactions import run_interactions
                    run_interactions(page, ROOT, report, OUT)
                    for name in ('Executive Dashboard', 'Individual Prediction'):
                        page = browser.new_page(viewport={'width': 1440, 'height': 1000})
                        page.set_default_timeout(90000)
                        page.on('pageerror', lambda error: report['page_errors'].append(str(error)))
                        page.on('console', lambda msg: report['console_errors'].append(msg.text) if msg.type == 'error' else None)
                        page.goto(url)
                        page.get_by_text(name, exact=True).click()
                        expect(page.get_by_role('heading', name=PAGES[name], exact=True)).to_be_visible()
                        page.get_by_test_id('stSidebarCollapseButton').get_by_role('button').click()
                        expect(page.get_by_test_id('stSidebar')).to_have_attribute('aria-expanded', 'false')
                        page.set_viewport_size({'width': 390, 'height': 844})
                        page.wait_for_function("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().right <= 1")
                        page.get_by_test_id('stMain').evaluate('(el) => el.scrollTop = 0')
                        expect(page.get_by_role('heading', name=PAGES[name], exact=True)).to_be_visible()
                        assert not page.evaluate('document.documentElement.scrollWidth > innerWidth + 2'), name
                        page.screenshot(path=str(OUT / f'{name.lower().replace(" ", "-")}-mobile.png'), full_page=True)
                        report['checks'].append({'page': name, 'viewport': '390x844', 'status': 'passed'})
                    assert not report['page_errors'], report['page_errors']
                    browser.close()
                    report['status'] = 'passed'
            except Exception as exc:
                report['failure'] = f'{type(exc).__name__}: {exc}'
                raise
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                (OUT / 'result.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
