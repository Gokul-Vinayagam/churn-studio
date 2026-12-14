# Feature guide

All seven pages use the shared validation contract and bundled prediction pipeline.
No external inference service or startup training is involved.

| Module | Interaction | Result |
|---|---|---|
| Executive Dashboard | Bundled data and contract filter | Churn counts, cohorts and labeled charge proxies |
| Individual Prediction | Customer ID and 19 features; Predict churn | Probability, decision, risk, SHAP and heuristic actions; explicit save |
| Batch Prediction | UTF-8 CSV; 5 MiB/10,000-row limit | Ordered scores, safe download and atomic explicit save |
| Explainable AI | Global report or selected sample customer | Global mean absolute SHAP and local probability contributions |
| Model Performance | Stored evaluation for three models | Metrics, confusion matrices, ROC/PR and calibration |
| Prediction History | Literal customer substring and risk filters | Latest 10,000 matches, details, export, backup and confirmed deletion |
| Model Monitoring | Saved predictions and training reference | Volume, risk, quality counts, PSI and model/run identifiers |

Inputs are checked for required fields, categorical domains, finite numeric ranges
and consistent service fields. TotalCharges may be missing and is imputed by the
fitted pipeline. Duplicate scoring IDs are reported and retained as distinct events.
Leading-zero IDs and the literal `NA` survive CSV ingestion.

The selected threshold is 0.14. Display risk bands are Low below the threshold,
Medium from the threshold to below 0.70, and High at or above 0.70. They are heuristics,
not validated business segments. The recall-focused threshold has many false positives.

Invalid batches clear stale results. CSV exports neutralize formula-like strings.
Predictions require explicit save; aggregate quality counts are separate. History
deletion requires selection and confirmation. Public demo mode hides operational
records and disables persistence controls.

All seven pages have Streamlit AppTest coverage. AppTest substitutes an in-memory
upload for the native file picker. Actual Chrome rendering, upload/download,
console, viewport and scrolling acceptance remain unverified. See
[testing](TESTING.md), [model card](MODEL_CARD.md) and [architecture](ARCHITECTURE.md).
