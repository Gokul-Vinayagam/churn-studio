import pytest
from streamlit.testing.v1 import AppTest
from churn import config

PAGES = ['Executive Dashboard','Individual Prediction','Batch Prediction','Explainable AI','Model Performance','Prediction History','Model Monitoring']

@pytest.fixture
def app(tmp_path,monkeypatch):
    monkeypatch.setattr(config,'DB',tmp_path/'app.db')
    monkeypatch.setenv('CHURN_READ_ONLY','false')
    return AppTest.from_file('app/main.py',default_timeout=60).run()

@pytest.mark.parametrize('page',PAGES)
def test_each_page_renders(app,page):
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
    assert not app.error
    assert len(app.title) == 1


def test_individual_save_and_history(app):
    app.sidebar.radio[0].set_value('Individual Prediction').run()
    next(b for b in app.button if b.label=='Predict churn').click().run(timeout=60)
    assert not app.exception and not app.error
    assert any(m.label=='Churn probability' for m in app.metric)
    next(b for b in app.button if b.label=='Save prediction to history').click().run(timeout=60)
    assert any('saved' in s.value for s in app.success)
    app.sidebar.radio[0].set_value('Prediction History').run()
    assert len(app.dataframe[0].value) == 1
    app.sidebar.radio[0].set_value('Model Monitoring').run()
    assert not app.error and not app.exception
    assert app.metric[0].value == '1'


def test_explain_sample(app):
    app.sidebar.radio[0].set_value('Explainable AI').run()
    next(b for b in app.button if b.label=='Explain selected customer').click().run(timeout=60)
    assert not app.exception and not app.error
    assert app.metric[0].label == 'Predicted churn probability'


def test_readonly_hides_history(app,monkeypatch):
    monkeypatch.setenv('CHURN_READ_ONLY','true')
    app.sidebar.radio[0].set_value('Prediction History').run()
    assert not app.dataframe and not app.button
    assert any('disabled' in i.value for i in app.info)


def test_invalid_individual_id(app):
    app.sidebar.radio[0].set_value('Individual Prediction').run()
    app.text_input(key='input_id').set_value('')
    next(b for b in app.button if b.label=='Predict churn').click().run()
    assert any('customerID' in e.value for e in app.error)
    assert not app.exception


def test_batch_scoring_save_and_invalid_upload(app,monkeypatch):
    # AppTest does not expose a file-uploader setter. Supply the same UploadedFile
    # interface in-process; parsing, prediction, state and persistence are real.
    import io
    import streamlit
    from pathlib import Path
    uploaded=io.BytesIO(Path('data/samples/batch_template.csv').read_bytes())
    uploaded.name='batch_template.csv'
    monkeypatch.setattr(streamlit,'file_uploader',lambda *args,**kwargs:uploaded)
    app.sidebar.radio[0].set_value('Batch Prediction').run()
    next(b for b in app.button if b.label=='Run batch prediction').click().run()
    assert not app.exception and not app.error
    assert len(app.dataframe[0].value)==15
    next(b for b in app.button if b.label=='Save batch to history').click().run()
    assert any('15 records saved' in s.value for s in app.success)
    app.sidebar.radio[0].set_value('Prediction History').run()
    assert len(app.dataframe[0].value)==15
    uploaded=io.BytesIO(b'customerID\nbad\n'); uploaded.name='bad.csv'
    app.sidebar.radio[0].set_value('Batch Prediction').run()
    next(b for b in app.button if b.label=='Run batch prediction').click().run()
    assert any('Missing required' in e.value for e in app.error)
    assert 'batch_result' not in app.session_state


def test_history_delete_and_backup(app):
    app.sidebar.radio[0].set_value('Individual Prediction').run()
    next(b for b in app.button if b.label=='Predict churn').click().run(timeout=60)
    next(b for b in app.button if b.label=='Save prediction to history').click().run(timeout=60)
    app.sidebar.radio[0].set_value('Prediction History').run()
    next(b for b in app.button if b.label=='Prepare database backup').click().run()
    assert app.session_state.backup.startswith(b'SQLite format 3')
    record_id=int(app.dataframe[0].value.id.iloc[0])
    app.multiselect[0].set_value([record_id])
    app.checkbox[0].check().run()
    next(b for b in app.button if b.label=='Delete selected records').click().run()
    assert app.dataframe[0].value.empty
