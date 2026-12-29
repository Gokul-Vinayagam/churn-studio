# Churn Studio

An offline-capable customer churn analytics application with seven Streamlit modules,
trained ML pipelines, SHAP explanations, SQLite history and local MLflow tracking.
Explore a public telecom benchmark, score individual customers or CSV batches, and
explain predictions in one Python application.

**READY WITH DOCUMENTED LIMITATIONS.** The audited release passed 56 automated tests
with 91% core coverage. Real Chromium smoke tests now pass on GitHub-hosted
runners. Full manual browser acceptance remains incomplete; see
[browser verification](docs/BROWSER_VERIFICATION.md) for the exact scope. Docker execution and Streamlit Community Cloud deployment
have **not** been verified. The first hosted GitHub Actions run passed; see
[Tests and CI](#tests-and-ci) for evidence. See the
[release audit](docs/FINAL_RELEASE_AUDIT.md) and
[repository preparation report](docs/REPOSITORY_PREPARATION.md).

The public dataset, three trained pipelines and explanation artifacts are bundled.
No retraining, API keys, paid services, external AI inference or cloud database is
needed. Installation needs internet; normal local use works offline afterward.
The screenshot below is captured from the real application using fictional sample
data. Follow the [three-minute walkthrough](docs/DEMO_WALKTHROUGH.md) to reproduce it.

![Churn Studio executive dashboard](docs/images/executive-dashboard.png)

[View a genuine SHAP explanation](docs/images/shap-explanation.png) ·
[Mobile dashboard](docs/images/mobile-dashboard.png) ·
[Verification scope](docs/BROWSER_VERIFICATION.md)

## Seven dashboard modules

| Module | Purpose |
|---|---|
| Executive Dashboard | Customer counts, churn distribution, contract filters, tenure cohorts and labeled charge proxies |
| Individual Prediction | Validated 19-feature form, probability, risk band, review decision, SHAP waterfall and heuristic actions |
| Batch Prediction | CSV template, bounded upload, strict validation, batch scoring, safe CSV export and explicit history save |
| Explainable AI | Sampled global SHAP importance and per-customer explanations of deployed probabilities |
| Model Performance | Three-model comparison, confusion matrices, ROC/PR curves and calibration metrics |
| Prediction History | SQLite persistence, customer/risk filtering, CSV export, backup and confirmed deletion |
| Model Monitoring | Saved prediction volume, risk distribution, quality counts, feature PSI and real MLflow run IDs |

Predictions remain in session memory until **Save** is clicked. Aggregate validation
counters may persist separately. Monitoring covers saved predictions, not every
model call; without outcome labels it cannot measure live accuracy.
See [feature behavior](docs/FEATURES.md).

## Architecture

```mermaid
flowchart TD
  UI["Streamlit: seven modules"] --> Validate["Input validation"]
  Validate --> Model["Bundled preprocessing and model"]
  Model --> Score["Churn probability and decision"]
  Model --> Explain["Probability-space SHAP"]
  Score --> Save["Explicit save"]
  Save --> DB["Local SQLite history"]
  DB --> Monitor["Monitoring, export and backup"]
  Train["Optional training workflow"] --> Model
  Train --> Track["Local MLflow and evaluation reports"]
```

No separate API server is required. Reusable modules live in `src/churn/`; the
entry point is `app/main.py`. Training never runs on startup.
See [architecture and trust boundaries](docs/ARCHITECTURE.md).

## Installation and local execution

Use **Python 3.12 on Linux x86_64**, the verified platform. A Windows launcher is
supplied but was not executed during acceptance. Other platforms require their own
wheel-availability and runtime verification. Run from the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
```

On Windows Command Prompt, use `.venv\Scripts\activate.bat` instead of `source`.
Then install and launch:

```sh
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m pip check
python -m streamlit run app/main.py --server.address=127.0.0.1 --server.port=8501
```

Open [http://localhost:8501](http://localhost:8501) on the same computer. A remote
workspace needs a supported private preview or a browser in the same execution
environment; a remote browser's localhost may point elsewhere.

`bash run.sh` and `run.bat` automate first-time setup and launch. The Windows launcher
does not automatically reinstall changed requirements. `requirements-lock.txt` is
the original Linux dependency snapshot, not a cross-platform lockfile. The audited
installation path uses `requirements.txt`.

## Individual and batch predictions

In **Individual Prediction**, keep the example values or enter a customer ID and
19 features, click **Predict churn**, and inspect probability, risk and SHAP.
Click **Save prediction to history** only when persistence is wanted.

A reproducible Python example using the public sample:

```python
from pathlib import Path
from churn.data import read_upload
from churn.predict import Predictor

sample = Path("data/samples/batch_template.csv")
frame, quality = read_upload(sample.read_bytes(), sample.name)
result, quality = Predictor().predict(frame.iloc[:1])
print(result[["customerID", "churn_probability", "predicted_churn", "risk"]])
```

For batch scoring:

1. Open **Batch Prediction** and upload
   [data/samples/batch_template.csv](data/samples/batch_template.csv).
2. Click **Run batch prediction**; the template contains 15 customers.
3. Click **Download scored CSV** to export or **Save batch to history** to persist.

Use the template headers and valid category spellings. Include all 19 predictors;
customer IDs are preserved as text. Exclude `Churn`, previous prediction columns
and additional fields. Uploads must be UTF-8 CSV, at most **5 MiB and 10,000 rows**.
Invalid input clears stale batch output. Missing `TotalCharges` uses the fitted
imputer; missing required categories are rejected. See [data validation](data/README.md).
Keep private customer files outside Git.

## Model comparison

These measured results come from [reports/evaluation.json](reports/evaluation.json),
on **1,409 held-out rows**. The stratified split is 4,225 training / 1,409 validation /
1,409 test, seed 42. Selection used validation average precision; thresholds used
validation F2, not the test scores below.

| Model | ROC-AUC | AP (PR-AUC) | Accuracy | Precision | Recall | F1 | Brier | Threshold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 0.8431 | 0.6354 | 0.6579 | 0.4328 | 0.9305 | 0.5908 | 0.1377 | 0.13 |
| Random Forest | 0.8426 | 0.6469 | 0.6856 | 0.4525 | 0.8797 | 0.5976 | 0.1374 | 0.14 |
| **XGBoost — selected** | **0.8436** | **0.6604** | 0.6806 | 0.4479 | 0.8743 | 0.5924 | 0.1377 | 0.14 |

Random Forest and XGBoost use sigmoid calibration. Logistic Regression retains its
uncalibrated probabilities. The selected threshold favors recall and has substantial
false positives: XGBoost's confusion matrix is TN=632, FP=403, FN=47, TP=327.
Neither the threshold nor these metrics establishes campaign profitability.

Imputation, scaling, one-hot encoding and deterministic feature engineering live
inside the fitted pipeline. Customer ID and target are excluded. The selected model
remains fitted on the training partition. See [the model card](docs/MODEL_CARD.md).

## Explainability and experiment tracking

Permutation SHAP explains the deployed **churn probability**, including calibration.
Local contributions plus the baseline are checked against predictions. The sampled
global artifact is tied to the model version. SHAP is approximate, associative and
sensitive to background choice and correlated inputs; it does not establish causality.

Real experiment records and model copies remain in `mlruns/`; portable exports are
in [reports/experiments.csv](reports/experiments.csv). If using the MLflow file-store
SDK after moving the repository, run:

```sh
python scripts/relocate_mlflow.py
```

This updates local file-store paths. Keep those machine-specific changes out of
commits. The pinned file-store backend is deprecated upstream. See
[CONTRIBUTING.md](CONTRIBUTING.md) for optional research/reproduction; no regeneration
is required to run this release.

## Dataset and licensing

The data comes from [IBM's Telco Customer Churn repository](https://github.com/IBM/telco-customer-churn-on-icp4d):
7,043 fictional sample customers, 21 columns and 1,869 churn cases. Source and checksum
are recorded in [data/provenance.json](data/provenance.json). The upstream Apache-2.0
license is included as [data/IBM-LICENSE](data/IBM-LICENSE).

The project's existing [MIT license](LICENSE) is retained unchanged. Third-party
packages and data retain their own terms. Models were trained by this project,
not downloaded as third-party pretrained weights. See [licensing review](docs/LICENSING.md).

## Tests and CI

```sh
python -m pip install -r requirements-dev.txt
python -m pip install -e . --no-deps
python -m pip check
python scripts/check_repository.py
python -m pytest --cov=churn --cov-report=term-missing --cov-report=xml:reports/ci/coverage.xml --cov-report=html:reports/ci/htmlcov --junitxml=reports/ci/pytest.xml --cov-fail-under=90
python scripts/release_check.py
```

The suite covers all seven pages through **Streamlit AppTest**, real model loading,
single/batch consistency, offline inference, SHAP additivity, SQLite persistence,
filtering/deletion, backup/restore and drift. Training smoke tests use temporary
models and never replace the bundled artifacts. **AppTest is not Chrome testing.**

[CI](.github/workflows/test.yml) uses Python 3.12, validates configuration and artifacts,
runs tests and startup checks, and retains coverage/JUnit results. It requires no
user-provided secrets or paid service. The [first hosted run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/49326468467)
passed on commit `37c4b5b`: 56 tests, 90.93% core coverage, repository validation,
offline artifact checks and HTTP startup. The optional browser job was skipped.
The existing real Chromium smoke script remains a separate manual CI option; it covers
only part of the complete browser acceptance plan. See [testing](docs/TESTING.md).

## Persistence, Docker and deployment

SQLite initializes automatically. See [backup and restore](database/README.md).
Copy [.env.example](.env.example) to ignored `.env` for optional `CHURN_DB_PATH`,
`CHURN_MODEL_DIR`, `CHURN_DATA_PATH` and `CHURN_READ_ONLY` overrides. Use absolute paths.

With Docker and Compose installed:

```sh
docker compose -f deployment/compose.yaml up --build
docker compose -f deployment/compose.yaml down
```

Compose binds to localhost and stores SQLite in a named volume. Do not use `down -v`
if you need to retain data. **Docker build/runtime remain unverified here.**

Optional Community Cloud instructions use `app/main.py`, Python 3.12 and
`CHURN_READ_ONLY=true`. They are configuration instructions, **not a verified hosted
deployment**. Publication requires explicit owner approval. See
[deployment instructions](docs/DEPLOYMENT.md).

## Limitations and responsible use

- Browser visuals, genuine upload/download and mobile acceptance remain unverified;
  Docker, Windows and hosted deployment also need acceptance.
- This is a single-user portfolio app without authentication or tenant isolation.
  SQLite and backups are not encrypted by the app.
- The fictional cross-sectional benchmark does not validate real-world accuracy,
  fairness, revenue forecasts or retention effects. Gender and senior-citizen status
  need appropriateness and fairness review before real-world use.
- No outcome ingestion exists. PSI measures feature-distribution change, not live
  accuracy; small samples and repeated customers can distort it.
- Load only trusted joblib artifacts. Hashes detect corruption, not malicious
  replacement of both model and manifest. Never commit real customer records.

Use predictions to support human review, not consequential decisions about people
without appropriate validation and oversight. Retention suggestions are heuristics.
See [SECURITY.md](SECURITY.md).

## Repository map

| Path | Contents |
|---|---|
| `app/`, `src/churn/` | Dashboard and reusable application modules |
| `configs/`, `.streamlit/` | Feature/training contract and UI configuration |
| `data/`, `models/` | Public sample, provenance, fitted pipelines and SHAP artifacts |
| `database/` | Persistence guide; runtime databases are ignored |
| `mlruns/`, `reports/`, `notebooks/` | Original experiments, measured results and executed analysis |
| `tests/`, `scripts/` | Automated tests, integrity checks and maintenance utilities |
| `docs/`, `deployment/`, `.github/workflows/` | Technical documentation, Compose and CI |

See [contributing](CONTRIBUTING.md) and [proposed portfolio metadata](docs/PORTFOLIO.md).

## Download website

The standalone [download website](website/README.md) lives in `website/`. It includes
an animated 3D hero, genuine dashboard screenshots, all seven module descriptions,
model evidence, a creator section and relative Windows download links. Place the
verified `ChurnStudio.exe` beside `website/index.html` before hosting. The executable
is distributed separately and is ignored by Git. No website deployment is performed
by CI; CI only tests the page on localhost in Chromium.
