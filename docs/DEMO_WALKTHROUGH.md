# Three-minute portfolio walkthrough

Use only the bundled fictional IBM sample. Run the application locally with the
README commands. This walkthrough needs no paid service or external inference.

1. **Executive Dashboard:** explain the benchmark population, churn prevalence,
   and contract filter. Charge totals are descriptive proxies, not profit forecasts.
2. **Individual Prediction:** score the example profile. Show probability, the
   validation-selected threshold and the saved input snapshot. Open the SHAP
   waterfall; explain that contributions describe the model, not causal effects.
3. **Batch Prediction:** upload `data/samples/batch_template.csv`, score 15 rows,
   download the scored CSV, then explicitly save the fictional results to history.
4. **Prediction History:** search a sample customer ID, filter by risk and export
   matching rows. Explain that local SQLite persists explicit saves only.
5. **Model Performance:** compare all three models. Explain why validation average
   precision selected XGBoost and why the recall-oriented threshold also creates
   many false positives. Do not present benchmark scores as production guarantees.
6. **Model Monitoring:** show the saved volume and small-sample drift warning.
   Without real outcome labels this page cannot measure production accuracy.

## Evidence and honest scope

The original real Chromium smoke workflow passed on commit `eb852aa`:
https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/51215025677
It exercised real CSV upload/download, prediction, history search, invalid-input
handling and a 390px overflow check. This is not exhaustive manual acceptance.

The additional browser-evidence workflow captures seven desktop pages, two mobile
views, SHAP rendering, visible application exceptions and browser console messages.
Its JSON report and PNGs are workflow artifacts. Only use images from a successful
run after inspecting them; a screenshot alone is not proof that a feature works.

The final expanded run passed 36 browser checks, including keyboard navigation,
empty/invalid/boundary inputs, risk-filter exports and confirmed history deletion
with persistence after reload. See [verification](BROWSER_VERIFICATION.md).
Remaining manual checks include formal accessibility, detailed chart readability,
all mobile pages and device/browser combinations.
Docker, Windows and hosted application deployment remain unverified. No public
application demo is currently deployed.
