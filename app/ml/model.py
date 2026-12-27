from functools import lru_cache

import joblib
from sklearn.pipeline import Pipeline

from app.ml.features import ROOT

NAME = "sgd_huber_rate_history"
VERSION = "1.0"
ALGORITHM = "SGDRegressor + Huber"
FEATURE_COUNT = 21
ARTIFACT = f"models/{NAME}.joblib"


@lru_cache(maxsize=1)
def load_model() -> Pipeline:
    # Загружаем только известный артефакт проекта, путь не передаётся клиентом.
    return joblib.load(ROOT / ARTIFACT)
