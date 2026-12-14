import pytest
from churn.data import load_dataset
from churn.predict import Predictor

@pytest.fixture(scope='session')
def dataset():
    return load_dataset()[0]

@pytest.fixture(scope='session')
def predictor():
    return Predictor()

@pytest.fixture
def sample(dataset):
    return dataset.drop(columns='Churn').head(5).copy()
