# Model card — telco-20261214T000925Z

## Intended use

Portfolio demonstration and human-reviewed customer-retention prioritization on
the fictional IBM Telco benchmark. Not validated for actual operational decisions,
a current customer population, financial guarantees, or automated adverse treatment.

## Training data and evaluation

7,043 public sample customers; 19 original input features. Training contains
4,225 customers, validation 1,409, and test 1,409, stratified with seed 42. The
training churn prevalence is 26.5325%. Eleven blank TotalCharges
values in the source are handled through fold-fitted median imputation. Two derived
features count subscribed online services and estimate historical average charges.

Customer IDs are used for split audit only and excluded from the feature matrix.
All preprocessing is inside CV pipelines. No target-based feature engineering or
pre-split resampling is used. No time-based validation is possible because the
sample does not provide dated events. The availability of TotalCharges and other
billing fields at a real prediction cutoff must be established before production.

Each model is tuned using three-fold training CV average precision. Sigmoid
calibration uses out-of-fold training predictions and is kept only when validation
Brier improves by at least 0.001. Validation AP selects the final model; validation
F2 selects thresholds. The test labels are accessed for evaluation after choices
are fixed. The test set was not used to pick an algorithm or a threshold.

## Recorded test results

| Model | ROC-AUC | AP | Precision | Recall | F1 | Accuracy | Brier | Threshold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 0.8431 | 0.6354 | 0.4328 | 0.9305 | 0.5908 | 0.6579 | 0.1377 | 0.13 |
| Random Forest | 0.8426 | 0.6469 | 0.4525 | 0.8797 | 0.5976 | 0.6856 | 0.1374 | 0.14 |
| XGBoost | 0.8436 | 0.6604 | 0.4479 | 0.8743 | 0.5924 | 0.6806 | 0.1377 | 0.14 |

Selected: **XGBoost**. Model selection and threshold choice are
reported transparently even if a different model has a better test metric.
For the selected model, the confusion matrix is
`[[632, 403], [47, 327]]` with rows actual
[retained, churn] and columns predicted [retained, churn].

The 0.14 threshold favors recall. Risk labels are Low below the threshold,
Medium from threshold to 0.70, and High from 0.70. Those are UI heuristics,
not externally validated risk categories. AP is average precision (step-weighted
precision–recall area), not a trapezoidal PR calculation. Brier measures squared
probability error; observed reliability curves are available in the dashboard.

## Explanations

Model-agnostic permutation SHAP explains calibrated churn probability over the
19 original inputs. The pipeline recomputes derived fields for each masked
sample. SHAP additivity is checked against the actual predictor. The global
report uses 60 validation customers and 40 training background customers, with
three permutation cycles. A contribution of +0.05 is +5 probability points.

Contributions show model associations, not causal effects. Masking dependent
features may create implausible service combinations. Feature importance changes
with population, background, and model version. Retention suggestions are explicit
business rules, not learned causal recommendations.

## Bias, privacy and monitoring

Gender and SeniorCitizen remain in the benchmark feature set. No fairness claim
is made; actual deployment requires subgroup evaluation, permissible-use review,
consent and a justification for each feature. Do not use this score as a basis
for denying services. Logs do not intentionally contain raw profiles; explicit
history saves do store validated profiles in unencrypted local SQLite.

PSI is monitored against the training reference with fixed quantile bins and a
missing bucket. <0.1 / 0.1–0.25 / ≥0.25 are screening heuristics. Saved predictions
are a selected sample, may repeat customers, and lack outcome labels. Monitoring
therefore cannot establish live accuracy, concept drift, or realized retention.

## Reproducibility and integrity

Full trained pipelines, training split IDs, tuning tables, dataset SHA-256,
model SHA-256 and local MLflow IDs are included. Models require the pinned
Python/scikit-learn/XGBoost environment. Only trusted artifacts may be loaded.
Manifest hashes are corruption checks, not digital signatures. Retraining may
vary slightly across hardware/library builds; do not change the test split or
repeatedly optimize against its results for a future model release.
