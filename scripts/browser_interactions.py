"""Browser-only interaction cases using fictional, temporary customer records."""
import io
import re
from pathlib import Path
import pandas as pd
from playwright.sync_api import expect


def run_interactions(page, root, report, out):
    expect.set_options(timeout=15000)
    def passed(name):
        report['checks'].append({'check': name, 'status': 'passed'})
        print('BROWSER PASS: ' + name, flush=True)

    def nav(name):
        page.get_by_text(name, exact=True).click()

    def button(name):
        return page.get_by_role('button', name=name, exact=True)

    def settle():
        # Streamlit sends widget events asynchronously; wait through debounce and
        # the completed script state before interacting with refreshed controls.
        page.wait_for_timeout(500)
        expect(page.get_by_test_id('stApp')).to_have_attribute(
            'data-test-script-state', 'notRunning')

    def export(label):
        settle()
        with page.expect_download() as download:
            button(label).click()
        return pd.read_csv(download.value.path(), dtype={'customerID': str})

    def upload(data):
        remove = button('Remove acceptance.csv')
        if remove.count():
            remove.click()
        expect(button('Run batch prediction')).to_have_count(0)
        page.locator('input[type=file]').set_input_files(
            {'name': 'acceptance.csv', 'mimeType': 'text/csv', 'buffer': data})
        button('Run batch prediction').click()

    def scored(rows):
        expect(page.get_by_text(f'{rows:,} customers scored. Results refer to the last successful run.', exact=True)).to_be_visible(timeout=90000)
        result = export('Download scored CSV')
        assert len(result) == rows and result.churn_probability.between(0, 1).all()
        return result

    nav('Individual Prediction')
    identity = page.get_by_role('textbox', name='Customer ID', exact=True)
    identity.click()
    identity.press('Tab')
    assert page.evaluate('document.activeElement.tagName') != 'BODY'
    page.keyboard.press('Shift+Tab')
    expect(identity).to_be_focused()
    identity.fill('')
    button('Predict churn').focus()
    page.keyboard.press('Enter')
    expect(page.get_by_text('customerID must contain 1–100 characters.', exact=True)).to_be_visible()
    expect(button('Download prediction')).to_have_count(0)
    identity.fill('K' * 100)
    expect(identity).to_have_value('K' * 100)
    passed('Keyboard Tab/Shift+Tab, Enter submission, empty ID rejection and 100-character ID entry')
    # Arrow-key radio navigation activates the next workspace without a mouse.
    radio = page.get_by_role('radio', name='Individual Prediction', exact=True)
    page.get_by_text('Individual Prediction', exact=True).click()
    page.keyboard.press('ArrowDown')
    expect(page.get_by_role('radio', name='Batch Prediction', exact=True)).to_be_checked()
    expect(page.locator('input[type=file]')).to_have_count(1)
    expect(button('Run batch prediction')).to_have_count(0)
    passed('Keyboard sidebar arrow navigation and no-file prediction gating')

    sample = pd.read_csv(root / 'data/samples/batch_template.csv', keep_default_na=False)
    row = sample.iloc[[0]].copy()
    def csv(frame):
        return frame.to_csv(index=False).encode()
    bounds = pd.concat([row, row, row], ignore_index=True)
    bounds['customerID'] = ['L', 'U' * 100, 'unknown-total']
    bounds.loc[0, ['tenure', 'MonthlyCharges', 'TotalCharges']] = [0, 0, 0]
    bounds.loc[1, ['tenure', 'MonthlyCharges', 'TotalCharges']] = [120, 1000, 200000]
    bounds.loc[2, 'TotalCharges'] = ''
    upload(csv(bounds)); scored(3)
    passed('Inclusive numeric minimum/maximum, ID length 1/100, unknown TotalCharges')

    cases = [('empty CSV', b'', 'Could not read a valid UTF-8 CSV.'),
             ('headers only', csv(row.iloc[:0]), 'The dataset is empty.'),
             ('invalid UTF-8', b'\xff\xfe', 'Could not read a valid UTF-8 CSV.'),
             ('NUL byte', b'customerID\x00\n', 'CSV must not contain NUL bytes.'),
             ('duplicate headers', b'customerID,customerID\na,a\n', 'Duplicate column names are not allowed.')]
    def invalid(name, column, value, message):
        frame = row.copy(); frame[column] = value
        cases.append((name, csv(frame), message))
    for column, maximum in [('tenure',120),('MonthlyCharges',1000),('TotalCharges',200000)]:
        for value in [-1, maximum + 1]:
            invalid(f'{column} outside range {value}', column, value,
                    f'{column}: values must be finite and between 0 and {maximum}.')
    invalid('fractional tenure', 'tenure', .5, 'tenure: use whole months.')
    invalid('nonnumeric charge', 'MonthlyCharges', 'oops', 'MonthlyCharges: contains a nonnumeric value.')
    invalid('infinite charge', 'MonthlyCharges', 'inf', 'MonthlyCharges: values must be finite and between 0 and 1000.')
    invalid('missing category', 'gender', '', 'gender: use one of Female, Male; missing values are not allowed.')
    invalid('empty customer ID', 'customerID', '', 'customerID must contain 1–100 characters.')
    invalid('overlong customer ID', 'customerID', 'x'*101, 'customerID must contain 1–100 characters.')
    cases.append(('row limit exceeded', csv(pd.concat([row]*10001, ignore_index=True)), 'At most 10,000 rows can be predicted at once.'))
    for name, content, message in cases:
        upload(content)
        expect(page.get_by_text(message, exact=True)).to_be_visible()
        expect(button('Download scored CSV')).to_have_count(0)
        passed('Rejected ' + name + '; no stale export')

    # Test the inclusive row cap through a real browser upload and CSV download.
    upload(csv(pd.concat([row]*10000, ignore_index=True))); scored(10000)
    passed('10,000-row inclusive upload/scoring/export boundary')
    upload((root / 'data/samples/batch_template.csv').read_bytes()); scored(15)
    button('Save batch to history').click()
    expect(page.get_by_text('15 records saved in one transaction.', exact=True)).to_be_visible()
    nav('Prediction History')
    expect(page.get_by_text('Showing 16 most recent matching records', exact=False)).to_be_visible()
    original = export('Export matching history')
    assert len(original) == 16
    def select_risk(risk):
        page.get_by_role('combobox', name=re.compile('Filter risk')).click()
        page.get_by_role('option', name=risk, exact=True).click()
        settle()
    for risk in ['High','Medium','Low']:
        select_risk(risk)
        expected = original[original.risk == risk]
        expect(page.get_by_text(f'Showing {len(expected)} most recent matching records', exact=False)).to_be_visible()
        if len(expected):
            actual = export('Export matching history')
            assert set(actual.id) == set(expected.id), {
                'risk': risk, 'expected': expected.id.tolist(), 'actual': actual.id.tolist()}
        else:
            expect(button('Export matching history')).to_have_count(0)
        passed('History risk filter and export: ' + risk)
    select_risk('All')
    customer = str(sample.customerID.iloc[0])
    search = page.get_by_role('textbox', name='Search customer ID', exact=True)
    search.fill(customer); search.press('Enter'); settle()
    expect(page.get_by_text('Showing 1 most recent matching records', exact=False)).to_be_visible()
    target = int(export('Export matching history').id.iloc[0])
    expect(button('Delete selected records')).to_be_disabled()
    page.get_by_role('combobox', name=re.compile('Select record IDs to delete')).click()
    page.get_by_role('option', name=str(target), exact=True).click()
    page.keyboard.press('Escape')
    settle()
    expect(button('Delete selected records')).to_be_disabled()
    page.get_by_text('I confirm permanent deletion of the selected records', exact=True).click()
    expect(button('Delete selected records')).to_be_enabled()
    button('Delete selected records').focus(); page.keyboard.press('Enter')
    expect(page.get_by_text('Showing 0 most recent matching records', exact=False)).to_be_visible()
    search.fill(''); search.press('Enter'); settle()
    expect(page.get_by_text('Showing 15 most recent matching records', exact=False)).to_be_visible()
    remaining = export('Export matching history')
    assert set(remaining.id) == set(original.id) - {target}
    page.reload(); nav('Prediction History')
    expect(page.get_by_text('Showing 15 most recent matching records', exact=False)).to_be_visible()
    assert set(export('Export matching history').id) == set(remaining.id)
    passed('History search, confirmation-gated deletion, unaffected records and persistence after reload')
    page.screenshot(path=str(out / 'history-after-deletion.png'), full_page=True)

    nav('Individual Prediction')
    page.get_by_role('textbox', name='Customer ID', exact=True).focus()
    page.keyboard.press('Tab')
    page.keyboard.press('Escape')
    page.keyboard.press('Control+End')
    # A real button scrolls into view through keyboard focus traversal below.
    button('Predict churn').focus()
    expect(button('Predict churn')).to_be_in_viewport()
    assert page.get_by_test_id('stMain').evaluate('(el) => el.scrollTop') > 0
    passed('Keyboard-focused button remains reachable after page scrolling')
    expect(page.get_by_test_id('stException')).to_have_count(0)
