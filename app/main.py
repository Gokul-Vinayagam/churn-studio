"""Churn Studio: one interface, seven operational modules."""
import logging
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from churn import config
from churn.data import CATEGORIES, FEATURES, DataError, load_dataset, read_upload, safe_csv
from churn.predict import Predictor, retention_actions
from churn.store import Store
from churn.monitor import drift_report, history_features

st.set_page_config(page_title='Churn Studio · Customer intelligence', page_icon=str(ROOT / 'desktop/logo.png'), layout='wide')
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)
COLORS = ['#087f8c', '#e89558', '#6a74b9', '#d3596b']
px.defaults.color_discrete_sequence = COLORS
st.markdown('''<style>
.block-container {padding-top:2.3rem; max-width:1500px; padding-bottom:3rem}
h1 {font-size:2.5rem!important;letter-spacing:-1.3px;font-weight:750!important}
h2 {letter-spacing:-.5px} h3 {font-size:1.15rem!important}
[data-testid="stSidebar"] {background:#11283e}
[data-testid="stSidebar"] * {color:#e7eff7}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {color:#afc1d0}
[data-testid="stMetric"] {background:white;border:1px solid #e2e8ef;border-radius:14px;padding:18px}
[data-testid="stMetricLabel"] {font-size:.85rem;color:#6d7d8e}
[data-testid="stMetricValue"] {font-size:1.9rem;letter-spacing:-.7px}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:14px}
[data-testid="stDataFrame"] {border-radius:10px}
.eyebrow {font-size:.75rem;color:#087f8c;font-weight:750;letter-spacing:2px;margin-bottom:8px}
@media (max-width:700px) {h1 {font-size:1.9rem!important}.block-container{padding:1rem}}
</style>''', unsafe_allow_html=True)

@st.cache_resource
def get_predictor():
    return Predictor()

@st.cache_data
def get_dataset():
    return load_dataset()

@st.cache_resource
def get_explainer():
    from churn.explain import Explainer
    return Explainer(get_predictor())


def chart(fig, **kwargs):
    fig.update_layout(font=dict(family='Arial', color='#34465a'), paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)', margin=dict(l=15, r=15, t=35, b=15), legend_title_text='')
    st.plotly_chart(fig, width='stretch', **kwargs)


def header(label, title, subtitle):
    st.markdown(f'<div class="eyebrow">{label}</div>', unsafe_allow_html=True)
    st.title(title)
    st.caption(subtitle)


def record_quality(store, quality=None, rejected=False):
    if not config.read_only():
        store.quality_event(quality, rejected)


def explain_customer(row, prefix):
    st.caption('SHAP contributions explain this model’s probability, including calibration. They are associations, not causal effects.')
    with st.spinner('Computing a local SHAP explanation…'):
        explanation = get_explainer().explain(row[FEATURES])
    vals = explanation.values[0]
    base = float(explanation.base_values[0])
    order = np.argsort(np.abs(vals))[::-1]
    top = order[:8]
    labels = [FEATURES[i] for i in top] + ['Other features']
    contributions = [float(vals[i]) for i in top] + [float(vals[order[8:]].sum())]
    fig = go.Figure(go.Waterfall(orientation='h', y=['Baseline'] + labels + ['Prediction'],
        x=[base] + contributions + [0], measure=['absolute'] + ['relative'] * len(labels) + ['total'],
        increasing=dict(marker=dict(color='#d3596b')), decreasing=dict(marker=dict(color='#087f8c')),
        totals=dict(marker=dict(color='#11283e'))))
    fig.update_layout(height=470, xaxis_title='Churn probability (contributions are probability points)', yaxis=dict(autorange='reversed'))
    chart(fig, key=prefix + '_waterfall')
    table = pd.DataFrame({'Feature': FEATURES, 'Customer value': row[FEATURES].iloc[0].astype(str).values,
        'Contribution (percentage points)': vals * 100}).iloc[order]
    st.dataframe(table, hide_index=True, width='stretch')
    st.caption(f'Baseline {base:.1%} + contributions {vals.sum():+.1%} = {base + vals.sum():.1%}. Background: 40 training customers; 3 permutation cycles. Correlated inputs and masked combinations limit interpretation.')


def dashboard(df):
    header('PORTFOLIO OVERVIEW', 'Customer retention, in focus.', 'IBM Telco sample · historical snapshot · all analysis runs locally')
    chosen = st.multiselect('Contract segment', CATEGORIES['Contract'], default=CATEGORIES['Contract'])
    subset = df[df.Contract.isin(chosen)].copy()
    if subset.empty:
        st.info('Select at least one contract segment.'); return
    churn = subset.Churn == 'Yes'
    cols = st.columns(4)
    for col, label, value in zip(cols, ['Total customers', 'Churned customers', 'Retained customers', 'Churn rate'],
        [f'{len(subset):,}', f'{churn.sum():,}', f'{(~churn).sum():,}', f'{churn.mean():.1%}']):
        col.metric(label, value)
    st.write('')
    left, right = st.columns([1, 1.7])
    with left:
        with st.container(border=True):
            st.subheader('Retention snapshot')
            counts = subset.Churn.map({'Yes':'Churned', 'No':'Retained'}).value_counts().reset_index()
            counts.columns = ['Outcome', 'Customers']
            chart(px.pie(counts, values='Customers', names='Outcome', hole=.68,
                color='Outcome', color_discrete_map={'Retained':'#087f8c','Churned':'#e89558'}))
    with right:
        with st.container(border=True):
            st.subheader('Churn by contract')
            contracts = subset.assign(Churned=churn.astype(int)).groupby('Contract').agg(Customers=('Churned','size'), Churn_rate=('Churned','mean')).reset_index()
            fig = px.bar(contracts, x='Contract', y='Churn_rate', hover_data=['Customers'], text_auto='.1%')
            fig.update_yaxes(tickformat='.0%'); chart(fig)
    a, b, c = st.columns(3)
    a.metric('Monthly charges · retained', f'${subset.loc[~churn,"MonthlyCharges"].sum():,.0f}')
    b.metric('Monthly charge exposure · churned', f'${subset.loc[churn,"MonthlyCharges"].sum():,.0f}')
    c.metric('Average monthly charge', f'${subset.MonthlyCharges.mean():,.2f}')
    st.caption('Charge totals are snapshot indicators, not recognized revenue, actual loss, or forecast savings. Currency is shown as dataset dollar units.')
    with st.container(border=True):
        st.subheader('Tenure cohorts')
        subset['Tenure cohort'] = pd.cut(subset.tenure, [-1, 12, 24, 36, 48, 60, 120], labels=['0–12','13–24','25–36','37–48','49–60','61+'])
        cohort = subset.assign(Churned=churn.astype(int)).groupby('Tenure cohort', observed=True).agg(Churn_rate=('Churned','mean'), Customers=('Churned','size')).reset_index()
        cohort['Tenure cohort'] = cohort['Tenure cohort'].astype(str)
        fig = px.line(cohort, x='Tenure cohort', y='Churn_rate', markers=True, hover_data=['Customers'])
        fig.update_yaxes(tickformat='.0%'); chart(fig)
        st.caption('Tenure is measured in months. These are cross-sectional cohorts; the dataset has no dated churn events, so this is not a time trend.')


def individual(df, predictor, store):
    header('CUSTOMER WORKSPACE', 'Make the next conversation count.', 'Enter a customer profile for a local prediction and an explanation.')
    example = df.iloc[0]
    with st.container(border=True):
        customer_id = st.text_input('Customer ID', value='demo-customer', max_chars=100, key='input_id')
        st.subheader('Profile & billing')
        fields = {}
        cols = st.columns(3)
        for i, col in enumerate(['gender','SeniorCitizen','Partner','Dependents','Contract','PaymentMethod','PaperlessBilling']):
            fields[col] = cols[i % 3].selectbox(col, CATEGORIES[col], index=CATEGORIES[col].index(str(example[col])), key='input_' + col)
        a, b, c = st.columns(3)
        fields['tenure'] = a.number_input('Tenure (months)', 0, 120, 12, key='input_tenure')
        fields['MonthlyCharges'] = b.number_input('Monthly charges ($)', 0., 1000., 65., step=1., key='input_monthly')
        unknown_total = c.checkbox('Total charges unknown', key='unknown_total')
        fields['TotalCharges'] = np.nan if unknown_total else c.number_input('Total charges ($)', 0., 200000., 780., step=10., key='input_total')
        st.subheader('Services')
        a, b, c = st.columns(3)
        fields['PhoneService'] = a.selectbox('Phone service', ['Yes','No'], key='input_phone')
        lines = ['No','Yes'] if fields['PhoneService'] == 'Yes' else ['No phone service']
        fields['MultipleLines'] = b.selectbox('Multiple lines', lines, key='input_lines')
        fields['InternetService'] = c.selectbox('Internet service', CATEGORIES['InternetService'], key='input_internet')
        cols = st.columns(3)
        for i, col in enumerate(['OnlineSecurity','OnlineBackup','DeviceProtection','TechSupport','StreamingTV','StreamingMovies']):
            options = ['No','Yes'] if fields['InternetService'] != 'No' else ['No internet service']
            fields[col] = cols[i % 3].selectbox(col, options, key='input_' + col)
        submitted = st.button('Predict churn', type='primary', width='stretch')
    if submitted:
        st.session_state.pop('individual_result', None)
        st.session_state.pop('individual_saved', None)
        try:
            frame = pd.DataFrame([{'customerID':customer_id, **fields}])
            result, quality = predictor.predict(frame)
            st.session_state.individual_result = result
            record_quality(store, quality)
        except DataError as exc:
            record_quality(store, rejected=True); st.error(str(exc))
    if 'individual_result' in st.session_state:
        result = st.session_state.individual_result
        row = result.iloc[0]
        st.divider()
        st.subheader('Last scored profile')
        st.write('Customer:', row.customerID)
        a, b, c = st.columns(3)
        a.metric('Churn probability', f'{row.churn_probability:.1%}')
        b.metric('Risk category', row.risk)
        c.metric('Retention review', 'Recommended' if row.predicted_churn else 'Routine')
        st.caption(f'Decision threshold: {predictor.threshold:.1%}, tuned for recall using F2. Low < threshold; Medium threshold–70%; High ≥70%. These are model estimates, not guarantees.')
        st.subheader('Suggested retention actions')
        for action in retention_actions(row):
            st.write('• ' + action)
        st.caption('Suggestions are business heuristics to test with customers; they are not causal treatment recommendations. Demographics do not drive these suggestions.')
        with st.expander('View scored inputs'):
            st.dataframe(result[FEATURES], hide_index=True)
        with st.expander('Explain this prediction', expanded=True):
            explain_customer(result, 'individual')
        if not config.read_only():
            if st.button('Save prediction to history', disabled=st.session_state.get('individual_saved', False)):
                store.save(result); st.session_state.individual_saved = True; st.success('Prediction saved.')
        st.download_button('Download prediction', safe_csv(result), 'customer_prediction.csv', 'text/csv')


def batch(predictor, store):
    header('BATCH WORKSPACE', 'From a list to a retention plan.', 'Upload a UTF-8 CSV · up to 5 MB and 10,000 customers · strict schema validation')
    st.download_button('Download CSV template', (ROOT / 'data/samples/batch_template.csv').read_bytes(), 'batch_template.csv', 'text/csv')
    st.caption('Remove Churn and any prior prediction columns. Blank TotalCharges is supported and imputed from training data. All other features are required. Duplicate rows are retained and reported.')
    uploaded = st.file_uploader('Customer CSV', type=['csv'])
    if uploaded is not None and st.button('Run batch prediction', type='primary'):
        st.session_state.pop('batch_result', None)
        st.session_state.pop('batch_saved', None)
        try:
            clean, quality = read_upload(uploaded.getvalue(), uploaded.name)
            with st.spinner('Scoring customers locally…'):
                result, _ = predictor.predict(clean)
            record_quality(store, quality)
            st.session_state.batch_result = result
            st.session_state.batch_quality = quality
        except DataError as exc:
            record_quality(store, rejected=True); st.error(str(exc))
    if 'batch_result' in st.session_state:
        result = st.session_state.batch_result
        st.success(f'{len(result):,} customers scored. Results refer to the last successful run.')
        a,b,c = st.columns(3)
        a.metric('Scored', f'{len(result):,}')
        b.metric('Review recommended', f'{result.predicted_churn.sum():,}')
        c.metric('High risk', f'{(result.risk == "High").sum():,}')
        with st.expander('Validation report'):
            st.json(st.session_state.batch_quality)
        st.dataframe(result, hide_index=True, width='stretch')
        st.download_button('Download scored CSV', safe_csv(result), 'batch_predictions.csv', 'text/csv', type='primary')
        if not config.read_only() and st.button('Save batch to history', disabled=st.session_state.get('batch_saved', False)):
            n = store.save(result, 'batch'); st.session_state.batch_saved = True; st.success(f'{n:,} records saved in one transaction.')


def explain_page(df, predictor):
    header('MODEL EXPLAINABILITY', 'Understand the score.', 'Global and individual SHAP explanations of the deployed probability model')
    with st.container(border=True):
        st.subheader('What influences the model?')
        from churn.explain import global_importance
        importance = global_importance(predictor).head(15).iloc[::-1]
        chart(px.bar(importance, x='mean_abs_shap', y='feature', orientation='h', labels={'mean_abs_shap':'Mean absolute probability contribution','feature':''}))
        st.caption('Global importance: 60 validation customers, 40 training background rows, 3 permutation cycles. This is an approximate sampled view, not a full-population causal ranking.')
    sample_id = st.selectbox('Explore a sample customer', df.customerID.tolist())
    if st.button('Explain selected customer', type='primary'):
        row = df[df.customerID == sample_id].drop(columns='Churn')
        result, _ = predictor.predict(row)
        st.metric('Predicted churn probability', f'{result.iloc[0].churn_probability:.1%}')
        explain_customer(result, 'sample')
    st.info('Changing a feature can change the model score without changing real-world churn. Validate retention interventions through controlled experiments.')


def performance(predictor):
    meta = predictor.metadata
    header('MODEL EVALUATION', 'Measured on unseen customers.', f'Frozen held-out test set · {meta["split_sizes"]["test"]:,} customers · model {meta["version"]}')
    st.success(f'Selected model: {meta["selected_model"]} · chosen by validation average precision, before test evaluation.')
    comparison = pd.DataFrame({n:r['metrics'] for n,r in meta['test'].items()}).T
    st.dataframe(comparison.style.format('{:.3f}'), width='stretch')
    st.caption('PR-AUC is reported as average precision. Classification metrics use each model’s validation-selected F2 threshold. F2 emphasizes recall and accepts more false positives; it does not estimate campaign profit.')
    roc = go.Figure(); pr = go.Figure(); calibration = go.Figure()
    for i,(name, report) in enumerate(meta['test'].items()):
        roc.add_trace(go.Scatter(x=report['roc']['fpr'], y=report['roc']['tpr'], name=name, line=dict(color=COLORS[i])))
        pr.add_trace(go.Scatter(x=report['pr']['recall'], y=report['pr']['precision'], name=name, line=dict(color=COLORS[i])))
        calibration.add_trace(go.Scatter(x=report['calibration']['predicted'], y=report['calibration']['observed'], name=name, mode='lines+markers'))
    roc.add_trace(go.Scatter(x=[0,1],y=[0,1],name='Chance',line=dict(dash='dash',color='#aaaaaa')))
    roc.update_layout(title='ROC curve', xaxis_title='False positive rate', yaxis_title='True positive rate')
    pr.update_layout(title='Precision–recall curve', xaxis_title='Recall', yaxis_title='Precision')
    a,b = st.columns(2)
    with a: chart(roc)
    with b: chart(pr)
    selected = st.selectbox('Confusion matrix model', list(meta['test']))
    matrix = meta['test'][selected]['confusion_matrix']
    chart(px.imshow(matrix, x=['Predicted retained','Predicted churn'], y=['Actual retained','Actual churn'], text_auto=True, color_continuous_scale='Teal'))
    with st.expander('Calibration & model selection details'):
        calibration.add_trace(go.Scatter(x=[0,1], y=[0,1], name='Ideal', line=dict(dash='dash')))
        calibration.update_layout(xaxis_title='Mean predicted probability', yaxis_title='Observed churn rate')
        chart(calibration)
        st.json({'split_sizes':meta['split_sizes'], 'selection':meta['selection'], 'methodology':meta['methodology']})
    st.download_button('Download model comparison', safe_csv(comparison.reset_index(names='model')), 'model_comparison.csv', 'text/csv')


def history(store):
    header('PREDICTION HISTORY', 'A record of every saved decision.', 'Local SQLite history · explicit saves only · timestamps in UTC')
    if config.read_only():
        st.info('Public demo mode: history, exports, backups, and record changes are disabled.'); return
    a,b = st.columns([2,1])
    customer = a.text_input('Search customer ID')
    risk = b.selectbox('Filter risk', ['All','High','Medium','Low'])
    records = store.history(customer, risk)
    st.caption(f'Showing {len(records):,} most recent matching records (maximum 10,000). Customer search is a literal substring.')
    st.dataframe(records.drop(columns='features_json'), hide_index=True, width='stretch')
    if not records.empty:
        st.download_button('Export matching history', safe_csv(records), 'prediction_history.csv', 'text/csv')
        ids = st.multiselect('Select record IDs to delete', records.id.tolist())
        confirm = st.checkbox('I confirm permanent deletion of the selected records')
        if st.button('Delete selected records', disabled=not (ids and confirm)):
            store.delete(ids); st.rerun()
        with st.expander('Inspect stored customer features'):
            selected = st.selectbox('Record ID', records.id.tolist())
            st.json(records.loc[records.id == selected, 'features_json'].iloc[0])
    if st.button('Prepare database backup'):
        st.session_state.backup = store.backup_bytes()
    if 'backup' in st.session_state:
        st.download_button('Download SQLite backup', st.session_state.backup, 'churn-backup.sqlite3', 'application/vnd.sqlite3')
    st.caption('Backups contain all saved customer profiles. Store them privately. A backup includes committed records even when SQLite uses WAL.')


def monitoring(predictor, store):
    header('MODEL OPERATIONS', 'Keep an eye on change.', 'Saved-prediction monitoring · distribution drift · local experiment records')
    st.caption(f'Active version: {predictor.version} · {predictor.metadata["selected_model"]}')
    if config.read_only():
        st.info('Public demo mode: operational history is hidden.')
    else:
        count, daily, risks, quality = store.summary()
        a,b,c = st.columns(3)
        a.metric('Saved predictions', f'{count:,}')
        b.metric('Rejected scoring requests', int(quality.rejected_batches.iloc[0]))
        c.metric('Missing total charges seen', int(quality.missing_total_charges.iloc[0]))
        st.caption('Quality counters include all successful scoring requests and rejected submissions. Volume and drift include explicitly saved predictions only. Deleting a prediction removes it from volume and drift; aggregate quality counters remain.')
        if count:
            a,b = st.columns(2)
            with a: chart(px.bar(daily, x='day', y='predictions', title='Saved prediction volume · UTC'))
            with b: chart(px.pie(risks, names='risk', values='predictions', hole=.6, title='Saved risk distribution'))
            records = store.history()
            current = history_features(records)
            if len(current) < 50:
                st.warning('Fewer than 50 saved predictions: drift estimates are unstable and only exploratory.')
            reference = pd.read_csv(predictor.directory / 'reference.csv', dtype={k:str for k in CATEGORIES})
            drift = drift_report(reference, current)
            st.dataframe(drift, hide_index=True, width='stretch')
            st.caption('PSI compares the most recent 10,000 saved rows against training data using fixed training quantile bins and a missing-value bucket. <0.1 Stable; 0.1–0.25 Watch; ≥0.25 Investigate are heuristics, not significance tests. Repeated customers can bias drift.')
        else:
            st.info('Save individual or batch predictions to populate monitoring.')
    st.warning('No observed outcome labels are collected. Live accuracy, concept drift, and business impact cannot be measured from prediction inputs alone.')
    st.subheader('Experiment tracking')
    runs = []
    for name, detail in predictor.metadata['selection'].items():
        runs.append({'Model':name, 'CV average precision':detail['cv_pr_auc'], 'Validation average precision':detail['validation_pr_auc'], 'Sigmoid calibration':detail['calibrated'], 'MLflow run ID':detail.get('mlflow_run_id','Not logged')})
    st.dataframe(pd.DataFrame(runs), hide_index=True, width='stretch')
    st.caption('Real local MLflow runs are included in mlruns/. The portable export is reports/experiments.json. Training and tracking are never invoked during application startup.')


def main():
    predictor = get_predictor()
    df, quality = get_dataset()
    store = Store(config.DB)
    with st.sidebar:
        st.markdown('## ◈ CHURN STUDIO')
        st.caption('CUSTOMER INTELLIGENCE')
        st.divider()
        page = st.radio('Workspace', ['Executive Dashboard','Individual Prediction','Batch Prediction','Explainable AI','Model Performance','Prediction History','Model Monitoring'], label_visibility='collapsed')
        st.divider()
        st.caption('LOCAL MODEL · NO EXTERNAL AI')
        st.caption(predictor.metadata['selected_model'])
        st.caption('Public demo mode' if config.read_only() else 'Private local workspace')
        st.caption('IBM Telco sample · v1.0')
    pages = {'Executive Dashboard':lambda:dashboard(df), 'Individual Prediction':lambda:individual(df,predictor,store),
        'Batch Prediction':lambda:batch(predictor,store), 'Explainable AI':lambda:explain_page(df,predictor),
        'Model Performance':lambda:performance(predictor), 'Prediction History':lambda:history(store),
        'Model Monitoring':lambda:monitoring(predictor,store)}
    pages[page]()
    st.markdown('<div style="text-align:center;font-size:0.75rem;color:#748291;margin-top:2rem;pointer-events:none">Powered by Gokul</div>', unsafe_allow_html=True)

try:
    main()
except (OSError, sqlite3.Error, RuntimeError, ValueError) as exc:
    log.exception('Application operation failed')
    st.error('This operation could not be completed. Check model files and writable storage; see the application log for details.')
    st.caption('Your application remains local. No customer data was sent to an external inference service.')
