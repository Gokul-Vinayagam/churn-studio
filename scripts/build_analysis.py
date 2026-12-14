"""Generate and execute the notebook and portable reports from real artifacts."""
import hashlib
import json
import sys
from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from churn.data import CATEGORIES, FEATURES

cells = [
nb.v4.new_markdown_cell('''# Churn Studio — IBM Telco analysis

A reproducible data-quality, cohort, model-evaluation and explainability notebook.

**Scope:** fictional IBM Telco sample; cross-sectional associations, not causal conclusions or dated revenue forecasts. The models were selected using validation data before test evaluation. This notebook is a retrospective report; it does not tune against test outcomes.'''),
nb.v4.new_code_cell('''from pathlib import Path
import sys, json
ROOT = Path.cwd()
if not (ROOT / "src").exists(): ROOT = ROOT.parent
sys.path.insert(0,str(ROOT / "src"))
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from churn.data import load_dataset, FEATURES
from churn.train import split_data
sns.set_theme(style="whitegrid", palette=["#087f8c", "#e89558", "#6a74b9"])
df, quality = load_dataset(ROOT / "data/raw/telco.csv")
quality'''),
nb.v4.new_markdown_cell('''## Data quality and feature contract

IDs and Churn are excluded from predictors. Exact duplicate rows are removed before splitting; conflicting repeated IDs are rejected. Eleven blank TotalCharges values are retained as missing and imputed from training-fold medians. All remaining features are required and validated. Missing targets are rejected.'''),
nb.v4.new_code_cell('''display(df.head())
display(df.select_dtypes(include="number").describe())
display(df.isna().sum().to_frame("missing"))
print("Exact duplicates:", quality["exact_duplicates"])
print("Churn prevalence:", (df.Churn == "Yes").mean())'''),
nb.v4.new_code_cell('''fig, axes = plt.subplots(1, 2, figsize=(12,4))
sns.countplot(data=df, x="Churn", ax=axes[0], hue="Churn", legend=False)
axes[0].set_title("Target distribution")
rates = df.assign(churned=(df.Churn=="Yes").astype(int)).groupby("Contract").churned.mean()
rates.plot.bar(ax=axes[1], color="#087f8c", rot=0)
axes[1].set_title("Churn rate by contract"); axes[1].set_ylabel("Churn rate")
fig.tight_layout(); fig.savefig(ROOT/"reports/target_contract.png", dpi=150)
plt.show()'''),
nb.v4.new_code_cell('''fig, axes = plt.subplots(1,2,figsize=(12,4))
sns.histplot(data=df, x="tenure", hue="Churn", multiple="stack", bins=18, ax=axes[0])
sns.boxplot(data=df,x="Churn",y="MonthlyCharges",hue="Churn",legend=False,ax=axes[1])
fig.tight_layout(); fig.savefig(ROOT/"reports/tenure_charges.png", dpi=150)
plt.show()
print("Monthly charges from retained customers:", df.loc[df.Churn=="No","MonthlyCharges"].sum())
print("Monthly-charge exposure for churned customers:", df.loc[df.Churn=="Yes","MonthlyCharges"].sum())'''),
nb.v4.new_markdown_cell('''## Leakage prevention and feature engineering

Stratified 60/20/20 train/validation/test split, seed 42. All one-hot encoding, median imputation and scaling fit inside training folds. ServiceCount and AverageHistoricalCharge are computed deterministically; zero-tenure ratios are missing and fold-imputed. Customer IDs do not enter the feature matrix. Billing and service fields must be known at scoring time; the source has no dated event sequence to validate a production prediction horizon.'''),
nb.v4.new_code_cell('''train, val, test = split_data(df)
assert set(train.customerID).isdisjoint(val.customerID)
assert set(train.customerID).isdisjoint(test.customerID)
assert set(val.customerID).isdisjoint(test.customerID)
pd.DataFrame({name: {"rows":len(part),"churn_rate":(part.Churn=="Yes").mean()} for name,part in [("train",train),("validation",val),("test",test)]}).T'''),
nb.v4.new_markdown_cell('''## Model comparison

Three-fold stratified cross-validation optimizes average precision. Logistic Regression explores class weighting; Random Forest uses balanced weights; XGBoost compares unweighted and imbalance-ratio weights. Sigmoid calibration is trained with out-of-fold training predictions and retained only when validation Brier improves by at least 0.001. Model selection uses validation average precision; thresholds maximize validation F2. The test set is evaluated only after those decisions.

F2 weights recall more heavily than precision. Campaign costs and treatment effects are unknown; these thresholds are not profit-optimal claims.'''),
nb.v4.new_code_cell('''meta = json.loads((ROOT/"models/metadata.json").read_text())
display(pd.DataFrame(meta["selection"]).T)
comparison = pd.read_csv(ROOT/"reports/model_comparison.csv",index_col=0)
display(comparison)
print("Selected:",meta["selected_model"])'''),
nb.v4.new_code_cell('''fig, axes = plt.subplots(1,2,figsize=(12,5))
for name,r in meta["test"].items():
    axes[0].plot(r["roc"]["fpr"],r["roc"]["tpr"],label=name)
    axes[1].plot(r["pr"]["recall"],r["pr"]["precision"],label=name)
axes[0].plot([0,1],[0,1],"k--",alpha=.3)
axes[0].set(xlabel="False positive rate",ylabel="True positive rate",title="Held-out ROC")
axes[1].set(xlabel="Recall",ylabel="Precision",title="Held-out precision–recall")
for ax in axes: ax.legend()
fig.tight_layout(); fig.savefig(ROOT/"reports/evaluation_curves.png",dpi=150)
plt.show()'''),
nb.v4.new_markdown_cell('''## SHAP explanations

Permutation SHAP explains the deployed, calibrated probability using reversible category codes. It recomputes derived features through the pipeline and aggregates at the original 19 input features. Background: 40 training customers; global sample: 60 validation customers; 3 permutation cycles. Additivity is tested, but individual contributions are approximate and can vary with background and seed. Correlated inputs produce potentially unrealistic masked combinations; contributions are not intervention effects.'''),
nb.v4.new_code_cell('''importance = pd.read_csv(ROOT/"reports/global_importance.csv")
fig, ax = plt.subplots(figsize=(8,6))
importance.head(15).iloc[::-1].plot.barh(x="feature",y="mean_abs_shap",ax=ax,color="#087f8c",legend=False)
ax.set_xlabel("Mean absolute probability contribution"); ax.set_ylabel("")
fig.tight_layout(); fig.savefig(ROOT/"reports/global_importance.png",dpi=150)
plt.show()'''),
nb.v4.new_code_cell('''from churn.predict import Predictor
from churn.explain import Explainer
import shap
predictor=Predictor(ROOT/"models")
customer=val.iloc[:1].drop(columns="Churn")
explanation=Explainer(predictor).explain(customer)
probability=predictor.predict(customer)[0].churn_probability.iloc[0]
assert np.isclose(explanation.base_values[0]+explanation.values[0].sum(),probability,atol=1e-6)
shap.plots.waterfall(explanation[0],show=False)
plt.tight_layout(); plt.savefig(ROOT/"reports/example_waterfall.png",dpi=150,bbox_inches="tight")
plt.show()
print("Probability:",probability)'''),
nb.v4.new_markdown_cell('''## Limits and operational next steps

This fictional, historical benchmark does not establish performance on present-day customers. Gender and senior-citizen status are included for benchmark parity; a real deployment needs a documented fairness and feature-use review. No dated outcomes means no live accuracy or concept-drift evaluation. PSI is an univariate screening heuristic sensitive to sample size and repeated customers. Run controlled retention experiments, obtain consent for customer processing, and validate on a recent time-based holdout before operational use.''')]
notebook=nb.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}})
if '--inprocess' in sys.argv:
    # Execute actual cell code without a networked Jupyter kernel in restricted hosts.
    import ast, contextlib, io, os
    from IPython.core.interactiveshell import InteractiveShell
    from IPython.utils.capture import capture_output
    from IPython.display import display, Image
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    InteractiveShell.instance()
    def show_figures(*args, **kwargs):
        for number in plt.get_fignums():
            buf=io.BytesIO()
            plt.figure(number).savefig(buf,format='png',bbox_inches='tight')
            display(Image(data=buf.getvalue()))
        plt.close('all')
    plt.show=show_figures
    namespace={'__name__':'__main__','display':display}
    os.chdir(ROOT)
    counter=0
    for cell in notebook.cells:
        if cell.cell_type != 'code': continue
        counter+=1
        tree=ast.parse(cell.source)
        last=tree.body.pop() if tree.body and isinstance(tree.body[-1],ast.Expr) else None
        with capture_output() as captured:
            exec(compile(tree,'<notebook-cell>','exec'),namespace)
            if last is not None:
                value=eval(compile(ast.Expression(last.value),'<notebook-cell>','eval'),namespace)
                if value is not None: display(value)
        outputs=[]
        if captured.stdout: outputs.append(nb.v4.new_output('stream',name='stdout',text=captured.stdout))
        if captured.stderr: outputs.append(nb.v4.new_output('stream',name='stderr',text=captured.stderr))
        for output in captured.outputs:
            outputs.append(nb.v4.new_output('display_data',data=output.data,metadata=output.metadata))
        cell.outputs=outputs
        cell.execution_count=counter
    notebook.metadata['execution_note']='Executed real cell code in-process with captured rich outputs; Jupyter kernel sockets unavailable in build host.'
else:
    NotebookClient(notebook,timeout=180,kernel_name='python3',resources={'metadata':{'path':str(ROOT)}}).execute()
nb.write(notebook,ROOT/'notebooks/01_telco_analysis.ipynb')
print('Executed notebook:',len(cells),'cells')

import mlflow
mlflow.set_tracking_uri((ROOT/'mlruns').as_uri())
experiment=mlflow.get_experiment_by_name('Churn Studio / IBM Telco')
runs=mlflow.search_runs(experiment_ids=[experiment.experiment_id])
runs.to_json(ROOT/'reports/experiments.json',orient='records',date_format='iso',indent=2)
runs.to_csv(ROOT/'reports/experiments.csv',index=False)
feature_contract={'required_features':FEATURES,'categories':CATEGORIES,'numeric_ranges':{'tenure':[0,120],'MonthlyCharges':[0,1000],'TotalCharges':[0,200000]},'missing_policy':'TotalCharges only; training median imputation', 'derived':['ServiceCount','AverageHistoricalCharge']}
(ROOT/'configs/features.json').write_text(json.dumps(feature_contract,indent=2))
