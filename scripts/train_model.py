"""Воспроизведение выбранного SGD + Huber из ml.ipynb без запуска ноутбука."""

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import SGDRegressor
from sklearn.metrics import f1_score, mean_absolute_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.features import MACRO, PARSER, ROOT, build_features, direction_from_change, macro_on
from app.ml.model import ARTIFACT


def numeric_preprocessor() -> Pipeline:
    return Pipeline(
        [
            ("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("scale", StandardScaler()),
        ]
    )


def train() -> Pipeline:
    df = pd.read_csv(PARSER / "input/cbr_releases.csv", parse_dates=["date", "next_date"])
    df = df.sort_values("date").reset_index(drop=True)
    split = int(len(df) * 0.8)
    if df.next_date.iloc[:split].max() > df.date.iloc[split]:
        raise ValueError("Training labels overlap the test period")

    x = build_features(df)
    numeric = list(x.columns)
    snapshots = [macro_on(day) for day in df.date.dt.date]
    x[MACRO] = pd.DataFrame(
        [{name: obs.value for name, obs in row.items()} for row in snapshots], columns=MACRO
    )
    features = ColumnTransformer(
        [("numeric", numeric_preprocessor(), numeric), ("macro", numeric_preprocessor(), MACRO)],
        transformer_weights={"macro": 0.25},
    )
    regressor = SGDRegressor(
        loss="huber",
        penalty="l2",
        alpha=0.3,
        learning_rate="invscaling",
        eta0=0.005,
        epsilon=0.5,
        max_iter=10_000,
        tol=1e-5,
        n_iter_no_change=20,
        random_state=42,
        average=True,
    )
    # Обёртка RateFromCurrent в ноутбуке обучает регрессию на изменении ставки.
    model = Pipeline([("features", features), ("regressor", regressor)])
    delta = df.rate_next - df.rate_current
    model.fit(x.iloc[:split], delta.iloc[:split])
    forecast = np.clip(df.rate_current + model.predict(x), 0, 100)
    direction = (forecast - df.rate_current).map(direction_from_change)
    for name, part in [("train", slice(None, split)), ("test", slice(split, None))]:
        actual = np.sign(delta.iloc[part])
        predicted = direction.iloc[part]
        score = f1_score(actual, predicted, labels=[-1, 0, 1], average="macro", zero_division=0)
        mae = mean_absolute_error(df.rate_next.iloc[part], forecast.iloc[part])
        print(
            f"{name}: {sum(actual == predicted)}/{len(actual)}, Macro-F1={score:.3f}, MAE={mae:.3f}"
        )
    return model


if __name__ == "__main__":
    path = ROOT / ARTIFACT
    path.parent.mkdir(exist_ok=True)
    joblib.dump(train(), path, compress=3)
    print(path)
