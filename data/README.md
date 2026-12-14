# IBM Telco Customer Churn

Source: https://github.com/IBM/telco-customer-churn-on-icp4d

`raw/telco.csv` is the downloaded IBM sample, unchanged. SHA-256, date, and source
URL are recorded in `provenance.json`. The repository's Apache-2.0 license is
included as `IBM-LICENSE`. This is public fictional sample data, not private
customer information.

The 21 original columns comprise customerID, 19 predictors and Churn. There are
7,043 customers and 1,869 churn cases. Eleven TotalCharges cells are blank.
Ingestion rejects unknown categories, missing required values, non-finite or
out-of-domain numbers, contradictory service fields and conflicting repeated IDs.
Exact duplicates are removed in training before splitting. Missing TotalCharges
values remain missing until fold-fitted imputation. Do not impute the full dataset
before splitting or include Churn/customerID as model features.

`samples/batch_template.csv` contains 15 public sample customers without targets.
Duplicate customer IDs in scoring batches are reported and retained, because
separate prediction events can legitimately refer to the same customer. Targets
and previous prediction columns must be removed from uploaded scoring files.

`python scripts/restore_dataset.py` explicitly redownloads the same checksum from
IBM if needed. The app never calls it automatically and works with the bundled data.
