# Architecture

One Python process serves seven Streamlit modules. It calls reusable `churn`
modules directly; a separate FastAPI service would add deployment complexity
without helping this single-interface, local application.

```mermaid
flowchart TD
  A[Streamlit UI] --> B[Input validation]
  B --> C[Saved sklearn pipeline]
  C --> D[Churn probability]
  C --> E[Permutation SHAP]
  D --> F[Explicit save]
  F --> G[SQLite history]
  G --> H[Monitoring and backup]
  I[Training CLI] --> C
  I --> J[Local MLflow and reports]
```

## Modules

- `data.py`: one feature contract, cross-field validation, duplicate policy,
  bounded UTF-8 CSV parser, spreadsheet-safe exports.
- `features.py`: deterministic feature creation; fold-fitted preprocessing.
- `train.py`: stratified splits, grid searches, calibration decisions, threshold
  optimization, locked test evaluation, artifact integrity manifests, tracking.
- `predict.py`: trusted artifact loading, bounded batches, risk bands, heuristics.
- `explain.py`: probability-space explanations including the calibrated estimator.
- `store.py`: parameterized SQL, transaction scope, quality aggregates, backups.
- `monitor.py`: fixed training-reference PSI with a missing-value bucket.
- `app/main.py`: seven UI modules and explicit save controls.

## Lifecycle and reliability

Models and the sample dataset ship with the source. Startup does not download,
train or call external inference. The model is cached per process. SHAP is computed
on request; the global report is precomputed. Predictions process at most 500 rows
per model call, with 10,000-row and 5-MB upload caps. History displays at most the
latest 10,000 matching records; full backups include every record. Missing models
or unwritable storage produce an actionable application error and server log.

Cloud hosting is optional. Offline operation requires Python dependencies to have
been installed beforehand, or a previously built Docker image. Loss of internet
does not affect inference, history, EDA, or explanations. A cloud outage naturally
makes that hosted instance inaccessible; the copied local core is independent.

## Security boundary

The default launch binds to localhost. There is no multi-user authentication or
tenant isolation. Real customer uploads, predictions and backups must stay out of
Git. Public demo mode disables writes and hides all operational history. SQLite
is not encrypted at rest; rely on private filesystem access and disk encryption
where needed. Streamlit telemetry is disabled. No credentials are required.

Model joblib files are executable Python serialization: load only the bundled,
trusted artifacts or your own retrained models. SHA-256 manifests detect accidental
corruption, not malicious substitution of both a model and its manifest. The UI
never accepts model uploads. Customer strings are never interpolated into HTML or
SQL; CSV exports prefix spreadsheet formula characters. Validation never silently
coerces unknown categories into known ones.
