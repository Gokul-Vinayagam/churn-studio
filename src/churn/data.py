"""Strict feature contract, deterministic cleaning and bounded CSV ingestion."""
import csv
import io
from pathlib import Path
import numpy as np
import pandas as pd
from .config import DATA, MAX_BYTES, MAX_ROWS

CATEGORIES = {
    'gender': ['Female', 'Male'],
    'SeniorCitizen': ['0', '1'],
    'Partner': ['No', 'Yes'],
    'Dependents': ['No', 'Yes'],
    'PhoneService': ['No', 'Yes'],
    'MultipleLines': ['No', 'Yes', 'No phone service'],
    'InternetService': ['DSL', 'Fiber optic', 'No'],
    **{k: ['No', 'Yes', 'No internet service'] for k in
       ['OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV', 'StreamingMovies']},
    'Contract': ['Month-to-month', 'One year', 'Two year'],
    'PaperlessBilling': ['No', 'Yes'],
    'PaymentMethod': ['Electronic check', 'Mailed check', 'Bank transfer (automatic)', 'Credit card (automatic)'],
}
NUMERIC = ['tenure', 'MonthlyCharges', 'TotalCharges']
FEATURES = list(CATEGORIES) + NUMERIC
BOUNDS = {'tenure': (0, 120), 'MonthlyCharges': (0, 1000), 'TotalCharges': (0, 200000)}

class DataError(ValueError):
    """A user-readable input validation error."""


def validate(frame: pd.DataFrame, *, target=False, deduplicate=False):
    if frame.empty:
        raise DataError('The dataset is empty.')
    if frame.columns.duplicated().any():
        raise DataError('Duplicate column names are not allowed.')
    required = FEATURES + (['Churn', 'customerID'] if target else [])
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise DataError('Missing required columns: ' + ', '.join(missing))
    allowed = set(required + ['customerID'])
    extra = sorted(set(frame.columns) - allowed)
    if extra:
        raise DataError('Unexpected columns (remove target or export metadata): ' + ', '.join(extra))
    out = frame.copy()
    exact_duplicates = int(out.duplicated().sum())
    if deduplicate:
        out = out.drop_duplicates().copy()
    for col, values in CATEGORIES.items():
        out[col] = out[col].astype('string').str.strip()
        # CSV readers may infer SeniorCitizen as float if nulls were present.
        if col == 'SeniorCitizen':
            out[col] = out[col].replace({'0.0': '0', '1.0': '1'})
        if (~out[col].isin(values)).any():
            raise DataError(f'{col}: use one of {", ".join(values)}; missing values are not allowed.')
        out[col] = out[col].astype(str)
    imputed = {}
    for col, (low, high) in BOUNDS.items():
        raw = out[col].map(lambda v: np.nan if isinstance(v, str) and not v.strip() else v)
        val = pd.to_numeric(raw, errors='coerce')
        if (raw.notna() & val.isna()).any():
            raise DataError(f'{col}: contains a nonnumeric value.')
        if col != 'TotalCharges' and val.isna().any():
            raise DataError(f'{col}: missing values are not allowed.')
        if ((val.notna() & ~np.isfinite(val)) | (val < low) | (val > high)).any():
            raise DataError(f'{col}: values must be finite and between {low} and {high}.')
        if col == 'tenure' and (val.dropna() % 1 != 0).any():
            raise DataError('tenure: use whole months.')
        imputed[col] = int(val.isna().sum())
        out[col] = val.astype(float)
    no_phone = out.PhoneService == 'No'
    if (no_phone != (out.MultipleLines == 'No phone service')).any():
        raise DataError('MultipleLines must be "No phone service" exactly when PhoneService is No.')
    no_internet = out.InternetService == 'No'
    for col in ['OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV', 'StreamingMovies']:
        if (no_internet != (out[col] == 'No internet service')).any():
            raise DataError(f'{col}: use "No internet service" exactly when InternetService is No.')
    if 'customerID' in out:
        out['customerID'] = out.customerID.astype('string').str.strip()
        if out.customerID.isna().any() or (~out.customerID.str.len().between(1, 100)).any():
            raise DataError('customerID must contain 1–100 characters.')
        if out.customerID.str.contains(r'[\x00-\x1f\x7f]', regex=True).any():
            raise DataError('customerID must not contain control characters.')
        if target and out.customerID.duplicated().any():
            raise DataError('Conflicting or repeated customerID records: resolve before splitting.')
    if target:
        if (~out.Churn.isin(['Yes', 'No'])).any():
            raise DataError('Churn must be Yes or No.')
    return out.reset_index(drop=True), {'input_rows': len(frame), 'rows': len(out),
        'exact_duplicates': exact_duplicates, 'missing_values': imputed,
        'repeated_customer_ids': int(out.customerID.duplicated().sum()) if 'customerID' in out else 0}


def load_dataset(path=DATA):
    return validate(pd.read_csv(Path(path), dtype={'customerID': 'string'}, keep_default_na=False), target=True, deduplicate=True)


def read_upload(content: bytes, filename: str):
    if not filename.lower().endswith('.csv'):
        raise DataError('Only UTF-8 CSV files are supported.')
    if len(content) > MAX_BYTES:
        raise DataError('CSV exceeds the 5 MB upload limit.')
    try:
        text = content.decode('utf-8-sig')
        if '\x00' in text:
            raise DataError('CSV must not contain NUL bytes.')
        headers = next(csv.reader(io.StringIO(text)))
        if len(set(headers)) != len(headers):
            raise DataError('Duplicate column names are not allowed.')
        df = pd.read_csv(io.StringIO(text), nrows=MAX_ROWS + 1,
                         dtype={'customerID': 'string'}, keep_default_na=False)
    except (UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError, StopIteration) as exc:
        raise DataError('Could not read a valid UTF-8 CSV.') from exc
    if len(df) > MAX_ROWS:
        raise DataError(f'At most {MAX_ROWS:,} rows can be predicted at once.')
    return validate(df)


def safe_csv(frame):
    """Protect spreadsheet applications from formula injection in untrusted strings."""
    out = frame.copy()
    for col in out.select_dtypes(include=['object', 'string']):
        out[col] = out[col].map(lambda v: "'" + v if isinstance(v, str) and v.lstrip().startswith(('=', '+', '-', '@')) else v)
    return out.to_csv(index=False).encode('utf-8-sig')
