"""Feature engineering is fitted only inside training folds."""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from .data import CATEGORIES, NUMERIC

class FeatureEngineer(TransformerMixin, BaseEstimator):
    def fit(self, X, y=None):
        self.feature_names_in_ = np.array(X.columns)
        return self

    def transform(self, X):
        out = X.copy()
        out['ServiceCount'] = (out[['OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV', 'StreamingMovies']] == 'Yes').sum(axis=1)
        out['AverageHistoricalCharge'] = out.TotalCharges / out.tenure.replace(0, np.nan)
        return out


def make_pipeline(estimator):
    numerical = Pipeline([('impute', SimpleImputer(strategy='median', add_indicator=True)), ('scale', StandardScaler())])
    categorical = OneHotEncoder(handle_unknown='ignore', sparse_output=False)
    prep = ColumnTransformer([('num', numerical, NUMERIC + ['ServiceCount', 'AverageHistoricalCharge']),
                              ('cat', categorical, list(CATEGORIES))])
    return Pipeline([('features', FeatureEngineer()), ('preprocess', prep), ('model', estimator)])
