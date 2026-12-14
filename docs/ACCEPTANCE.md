# Initial delivery acceptance — 14 December 2026

The later [final release audit](FINAL_RELEASE_AUDIT.md) supersedes the test counts and release status below. This document preserves the original delivery evidence.

## Outcome

The complete seven-module application, self-contained ML core, three trained
models, preprocessing, public sample dataset, SQLite persistence, SHAP explanations,
local MLflow records, executed notebook, tests and deployment files are delivered.
The project was developed and tested in the provided cloud workspace. No paid
service, API key, external AI inference, or remote database is required.

**Final executed automated suite: 52 passed in 26.65 seconds.** Core package line
coverage: **91% (390/429 statements)**. See `reports/tests.log`, `pytest.xml` and
`coverage.xml`. This coverage measure is for `src/churn/`, not browser rendering.
The Streamlit presentation layer is exercised by 13 application tests.

## Phase record

| Phase | Delivered files / implementation | Executed verification and status |
|---|---|---|
| 1. Inspection and architecture | `docs/ARCHITECTURE.md`, project structure | Empty starting workspace inspected; no existing repository to preserve |
| 2. Acquisition and validation | `data/raw/telco.csv`, `data/provenance.json`, `src/churn/data.py` | IBM CSV downloaded; 7,043 rows, 1,869 positives, 11 blank TotalCharges; checksum recorded |
| 3. Cleaning and EDA | `notebooks/01_telco_analysis.ipynb`, report plots | Nine code cells actually executed, five rich plot outputs; duplicate/missing handling tested |
| 4. Features and preprocessing | `features.py`, `configs/features.json` | Fold-fitted imputation, scaling, encoding; split disjointness and imputer isolation tested |
| 5. Train three algorithms | `train.py`, all three `models/*.joblib` | Real full-grid Logistic Regression, Random Forest, XGBoost training completed |
| 6. Evaluation and optimization | CV tables, `evaluation.json`, comparison CSV | 18 candidate configurations with 3-fold CV; validation calibration/selection/F2 threshold; held-out test evaluated after choices |
| 7. SHAP | `explain.py`, `global_shap.npz`, plots | Global 60×19 explanations generated; individual probability additivity and model-version binding tested |
| 8. MLflow | `mlruns/`, experiment CSV/JSON | Three actual final-model runs with parameters, metrics and artifacts recorded/exported |
| 9. Persistence | `store.py`, `database/README.md` | Initialization, reopen, concurrent writes, atomic rollback, SQL safety, deletion and backup tested |
| 10. Dashboard | `app/main.py`, theme config | All seven pages render under AppTest; individual/batch scoring, history, explanation and management actions tested |
| 11. API decision | Direct reusable Python modules | Separate API intentionally unnecessary for the single Streamlit interface |
| 12. Automated tests | `tests/`, XML/log reports | Final 52-test run passed; a separate HTTP startup health check returned `ok` |
| 13. Security and optimization | CPU-only dependencies, upload bounds, safe CSV/SQL, local paths, public demo mode | Offline-inference, invalid-input, integrity, read-only visibility and concurrency tests passed; compilation and shell syntax checked |
| 14. Optional hosting | `docs/DEPLOYMENT.md`, Dockerfile, Compose, GitHub workflow | Free-service documentation reviewed; no account setup or public deployment performed |
| 15. Documentation and audit | README, model card, architecture, testing, deployment, license, lockfile | Evidence and limitations recorded; final archive portability check documented in delivery report |

## Selected model

XGBoost with out-of-fold sigmoid calibration, selected by validation average
precision (0.6492), threshold 0.14 selected by validation F2.

| Test metric | Measured value |
|---|---:|
| ROC-AUC | 0.8436 |
| Average precision | 0.6604 |
| Accuracy | 0.6806 |
| Precision | 0.4479 |
| Recall | 0.8743 |
| F1 | 0.5924 |
| F2 | 0.7345 |
| Brier score | 0.1377 |

Test sample: 1,409 customers. Confusion matrix: TN=632, FP=403, FN=47,
TP=327. The threshold deliberately prioritizes recall; false positives are
material, so scores support human-reviewed outreach rather than guarantees.

## Unverified or intentionally excluded

- **Real-browser acceptance:** Chromium was unavailable and its download returned
  HTTP 403. Remote browser access to the workspace server was unavailable. The
  browser test is supplied but its rendering, real file picker/download and mobile
  assertions were not completed. In-process application tests and HTTP startup
  succeeded. No screenshot-based visual approval is claimed.
- **Docker execution:** no Docker engine was available; Dockerfile/Compose supplied,
  but image build and container execution are unverified.
- **Hosted CI/public deployment:** GitHub workflow supplied; no hosted run or public
  URL exists. Community Cloud is an optional documented path, not a deployed result.
- **Jupyter kernel:** notebook cell code executed in-process because socket-based
  kernel startup is unavailable here; captured outputs are genuine. A standard
  notebook and normal kernel execution path are also included.
- **Real-world production acceptance:** the fictional benchmark does not validate
  contemporary churn, treatment effects, fairness or realized revenue. Authentication
  and tenant isolation are not included in this single-user application.

These limits are explicit and must not be relabeled as passed checks.
