# Final independent release audit — Churn Studio

**Status: READY WITH DOCUMENTED LIMITATIONS**  
Audit date: 14 December 2026. Scope: the existing standalone portfolio release.
No redesign, model replacement, paid service, remote database, external AI inference,
publication or deployment was performed.

## Findings and corrections

The original 52-test suite passed before edits. Independent edge-case checks then
reproduced two real defects, which were fixed without retraining:

| Defect | Minimal correction | Verification |
|---|---|---|
| CSV type inference changed customer ID `00123` into `123`, and interpreted literal `NA` as missing | Read customer IDs as strings and disable pandas default NA-token inference; explicit validation still handles blank numeric values | Regression preserves `00123`, `00456`, and `NA` |
| Prediction accepted float-form SeniorCitizen (`0.0`) but SHAP failed with IntCastingNaNError | Validate and normalize original features before SHAP encoding, using the existing feature contract | Regression with float-form binary input and missing TotalCharges checks SHAP against the actual probability |

Application source changes are confined to `src/churn/data.py` and
`src/churn/explain.py`. Added `tests/test_release_audit.py` and
`scripts/release_check.py`; updated README and audit/testing/deployment documents.
All three trained models, model metadata, fitted preprocessing, reference data,
global SHAP artifact and IBM source CSV remain byte-for-byte unchanged from the
original delivered ZIP. The training smoke test uses temporary artifacts only.

## Tests passed and failed

| Check | Result | Evidence |
|---|---|---|
| Original unchanged suite | 52 passed, 0 failed | reports/audit-baseline.log and .xml |
| New regressions before fixes | 2 failed, reproducing the defects above | reports/audit-regressions-before.log |
| Final suite in a newly created Python 3.12 venv | **56 passed, 0 failed, 0 skipped**, 27.26 seconds | reports/audit-tests.log and .xml |
| Core package coverage | 91%, 391/430 statements | reports/audit-coverage.xml |
| Clean dependency installation and pip check | Passed; no broken requirements | reports/audit-clean-install.log |
| Separate extracted runtime-only environment | Passed; no system site packages, pytest absent | reports/audit-runtime-ui.json |
| All seven pages in runtime-only environment | Passed through Streamlit AppTest | reports/audit-runtime-ui.json |
| Actual run.sh launch from extracted project | Health `ok`, HTTP root 200 | reports/audit-extracted-runtime.json |
| Documented Python launch | Health `ok`, HTTP root 200 | reports/audit-core-and-startup.json |
| Individual versus 15-row batch probabilities | Match within 1e-7 | release_check.py and regression suite |
| Offline cold model loading, inference and SHAP | Passed with socket connections blocked during core verification | audit-extracted-runtime.json and offline regression |
| SQLite initialization, save, reopen, backup and restore | Passed; restored database accepts new writes | audit-extracted-runtime.json and regression suite |
| SHAP probability additivity and global model version | Passed | audit-extracted-runtime.json |
| All three stored test evaluations | Independently recomputed and matched, including confusion matrices | audit-extracted-runtime.json |
| MLflow runs, metrics and model artifacts | Three genuine runs verified; SDK reads after relocation passed | audit-inventory.json and audit-mlflow-relocation.log |
| Python/configuration/notebook structure | 22 Python files parsed, TOML/JSON/YAML parsed, notebook validated | audit-inventory.json |
| Shell syntax | bash -n run.sh passed | Audit execution |

No failing automated tests or known blocking application defects remain.

The suite covers validation, preprocessing isolation, real algorithm fitting,
model integrity/loading, individual/batch consistency, SHAP, SQL safety, concurrency,
transaction rollback, monitoring, all seven pages, save/delete controls, backup,
restore and public demo history restrictions. Application tests supply an upload
object in-process; they do not claim real browser file-picker verification.

## Inclusion and portability review

Inspected `src/churn/`, `app/`, `data/`, `models/`, `configs/`, `database/`,
`mlruns/`, `notebooks/`, `reports/`, `tests/`, `scripts/`, `docs/`, `deployment/`,
requirements files, pyproject, launchers, Dockerfile, Streamlit configuration,
GitHub workflow, ignore rules and environment example.

The package includes the IBM CSV and provenance/license, three fitted pipelines,
feature definitions, model hashes, all seven dashboard modules, automatic SQLite
schema initialization, SHAP computation and artifacts, actual MLflow runs, tests,
executed notebook, documentation and deployment configuration. No placeholders,
broken active imports or missing core runtime files were found. A prepopulated
customer database is intentionally absent; initialization is automatic.

Active application paths resolve relative to the project or environment variables.
Historical MLflow file URIs retain the original location; the bundled
`python scripts/relocate_mlflow.py` repairs them after copying. This was verified
against the extracted package and all three runs were read through the MLflow SDK.
Absolute paths in historical logs are evidence, not runtime dependencies.

The candidate ZIP was extracted into a separate directory and its runtime-only
`.venv` was created by the actual launcher. Its source, configuration, models and
data are compared byte-for-byte with the final ZIP during packaging. Archive CRC
and extraction are checked. No virtual environment, credentials, runtime customer
DB, uploads or backups are included. The supplied SHA-256 identifies the final ZIP.

## Deployment readiness

The documented Linux Python launch and `bash run.sh` were executed successfully.
Initial dependency installation requires internet; the installed core runs offline.
The clean environment is isolated from system packages. Runtime package versions
are recorded in reports/audit-runtime-freeze.txt. The existing requirements-lock.txt
is the original environment snapshot; this audit clean-installed the documented
requirements.txt/requirements-dev.txt paths, not that alternate lockfile.

Community Cloud configuration review confirms `app/main.py`, root requirements,
Python 3.12 instructions, Streamlit settings, project-relative assets and documented
CHURN_READ_ONLY demo mode. Official deployment and secrets instructions were
rechecked. This is configuration readiness, **not a verified hosted deployment**.

Sources checked:
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management

Docker configuration was inspected: Python 3.12 image, non-root runtime user,
health check, localhost Compose binding and persistent SQLite volume. No Docker
engine is available, so image build and container execution remain unverified.
No public deployment or publication was attempted.

## Remaining limitations

1. Real-browser rendering, file-picker/download integration and mobile visual
   acceptance remain unverified. The original browser download was blocked and
   no usable Chromium binary was available; those tests were not relabeled passed.
2. Docker build/runtime, hosted GitHub Actions and Streamlit Community Cloud
   deployment remain untested. Windows run.bat was reviewed but not executed.
3. Verified runtime platform is Python 3.12 on Linux x86_64. Other architectures
   and operating systems require their own acceptance, particularly CPU wheels.
4. The executed notebook was structurally audited; its genuine original in-process
   outputs were retained, not rerun during this final audit. Conventional Jupyter
   kernel execution was previously unavailable in this workspace.
5. This is a single-user portfolio application, not a multi-tenant SaaS service.
   There is no authentication/tenant isolation; SQLite and exported backups are
   not encrypted by the app. Public hosting must use demo mode and sample data.
6. The fictional, cross-sectional IBM benchmark does not validate real-world
   production accuracy, fairness, intervention effects or revenue forecasts.
   No dated outcome ingestion exists, so live accuracy/concept drift is not measured.
7. SHAP uses sampled permutation estimates and potentially implausible combinations
   of correlated features. PSI thresholds and retention actions are heuristics.
   The recall-focused threshold has material false positives, disclosed in the UI.
8. MLflow's pinned local file-store backend is deprecated upstream but works here;
   upgrade/migration is future work. Hash manifests detect corruption, not malicious
   replacement of both a model and its manifest. Only trusted models should be loaded.

These are documented acceptance boundaries, not hidden claims of deployment or
production validation. No blocking issue remains for the stated standalone scope.
