import numpy as np
import pandas as pd
import pytest
from churn.data import DataError, validate, load_dataset, read_upload, safe_csv


def test_ibm_dataset():
    df, quality = load_dataset()
    assert len(df) == 7043
    assert (df.Churn == 'Yes').sum() == 1869
    assert quality['missing_values']['TotalCharges'] == 11
    assert quality['exact_duplicates'] == 0


def test_duplicate_policy(dataset, sample):
    df, quality = validate(pd.concat([dataset, dataset.head(1)]), target=True, deduplicate=True)
    assert len(df) == len(dataset) and quality['exact_duplicates'] == 1
    dup = dataset.copy(); dup.loc[1, 'customerID'] = dup.loc[0, 'customerID']
    with pytest.raises(DataError, match='customerID'):
        validate(dup, target=True, deduplicate=True)
    df, quality = validate(pd.concat([sample, sample.head(1)]))
    assert len(df) == 6 and quality['repeated_customer_ids'] == 1

@pytest.mark.parametrize('column,value', [('tenure',-1),('tenure',1.5),('MonthlyCharges',np.inf),('MonthlyCharges','oops'),('gender','Unknown'),('Partner',None),('customerID',''),('customerID','a\nb')])
def test_invalid_values(sample, column, value):
    sample[column] = sample[column].astype(object)
    sample.loc[0, column] = value
    with pytest.raises(DataError): validate(sample)


def test_missing_and_leakage(sample):
    with pytest.raises(DataError, match='Missing'): validate(sample.drop(columns='tenure'))
    with pytest.raises(DataError, match='Unexpected'): validate(sample.assign(Churn='Yes'))
    sample.loc[0,'TotalCharges'] = np.nan
    assert validate(sample)[1]['missing_values']['TotalCharges'] == 1


def test_service_consistency(sample):
    sample.loc[0,'InternetService'] = 'No'
    with pytest.raises(DataError, match='internet service'): validate(sample)


def test_csv_round_trip(sample):
    df, _ = read_upload(safe_csv(sample), 'customers.CSV')
    assert len(df) == 5

@pytest.mark.parametrize('content,name', [(b'','x.csv'),(b'\xff','x.csv'),(b'a,a\n1,2','x.csv'),(b'abc','x.exe'),(b'x'*(5*1024*1024+1),'x.csv'),(b'a\x00b','x.csv')], ids=['empty','invalid-utf8','duplicate-header','wrong-extension','too-large','nul-byte'])
def test_bad_uploads(content, name):
    with pytest.raises(DataError): read_upload(content,name)


def test_row_limit(sample):
    body = pd.concat([sample.iloc[:1]]*10001).to_csv(index=False).encode()
    with pytest.raises(DataError, match='10,000'): read_upload(body,'many.csv')


def test_csv_formula_safety():
    data = pd.DataFrame({'id':['=SUM(1,1)','  @evil','ordinary'], 'probability':[.2,.3,.4]})
    out = safe_csv(data).decode('utf-8-sig')
    assert "'=SUM" in out and "'  @evil" in out and 'ordinary' in out
