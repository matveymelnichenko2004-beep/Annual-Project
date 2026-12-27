import pandas as pd
from sqlalchemy.orm import Session

from app.ml.features import MACRO, build_features, direction_from_change, macro_on
from app.ml.model import ARTIFACT, NAME, VERSION, load_model
from app.models.model_version import ModelVersion
from app.models.prediction import Prediction
from app.repositories import model_versions, predictions, press_releases
from app.schemas.predictions import (
    CustomRelease,
    Forecast,
    History,
    HistoryQuery,
    OfficialRelease,
    PredictionOut,
)

DIRECTIONS = {-1: "Снижение", 0: "Сохранение", 1: "Повышение"}


class ReleaseNotFound(Exception):
    pass


class InsufficientHistory(Exception):
    pass


class ModelUnavailable(Exception):
    pass


def active_model(db: Session) -> ModelVersion:
    version = model_versions.get_active(db)
    if (
        version is None
        or version.name != NAME
        or version.version != VERSION
        or version.artifact_path != ARTIFACT
        or version.feature_count != load_model().n_features_in_
    ):
        raise ModelUnavailable
    return version


def _public_result(row: Prediction, viewer_id: int) -> PredictionOut:
    # Не отдаём клиенту исходный запрос, текст, идентификатор или email автора.
    forecast = Forecast.model_validate(row.input_payload["forecast"])
    return PredictionOut(
        **forecast.model_dump(),
        prediction_id=row.id,
        press_release_id=row.press_release_id,
        source="official" if row.press_release_id is not None else "custom",
        created_at=row.created_at,
        is_mine=row.user_id == viewer_id,
    )


def forward(db: Session, data: OfficialRelease | CustomRelease, user_id: int) -> PredictionOut:
    release_id = None
    if isinstance(data, OfficialRelease):
        release = press_releases.get_by_id(db, data.press_release_id)
        if release is None:
            raise ReleaseNotFound
        release_id = release.id
        day, rate, text = release.meeting_date, release.rate_current, release.text_clean
    else:
        day, rate, text = data.meeting_date, data.rate_current, data.text

    previous = press_releases.rates_before(db, day)
    if not previous:
        raise InsufficientHistory("До этой даты в базе нет предыдущих заседаний")
    snapshot = macro_on(day)
    if not all(name in snapshot for name in MACRO):
        raise InsufficientHistory("Недостаточно опубликованных макропоказателей")

    version = active_model(db)
    frame = pd.DataFrame([*previous, (day, rate)], columns=["date", "rate_current"])
    frame["date"] = pd.to_datetime(frame["date"])
    # Текстовые признаки для прогноза нужны только у текущего релиза.
    frame["text_clean"] = ""
    frame.loc[frame.index[-1], "text_clean"] = text
    inputs = build_features(frame).tail(1).copy()
    for name in MACRO:
        inputs[name] = snapshot[name].value
    change = float(load_model().predict(inputs)[0])
    predicted_rate = min(100.0, max(0.0, rate + change))
    predicted_class = direction_from_change(predicted_rate - rate)
    forecast = Forecast(
        model_version=version.version,
        meeting_date=day,
        rate_current=rate,
        predicted_rate=round(predicted_rate, 6),
        predicted_class=predicted_class,
        direction=DIRECTIONS[predicted_class],
        previous_meeting_date=previous[-1][0],
        macro=snapshot,
    )
    # Снимок прогноза остаётся воспроизводимым при смене активной версии модели.
    row = predictions.create(
        db,
        user_id=user_id,
        press_release_id=release_id,
        model_version_id=version.id,
        input_payload={
            "request": data.model_dump(mode="json"),
            "forecast": forecast.model_dump(mode="json"),
        },
        predicted_class=predicted_class,
    )
    result = _public_result(row, user_id)
    db.commit()
    return result


def history(db: Session, query: HistoryQuery, viewer_id: int) -> History:
    custom = None if query.source is None else query.source == "custom"
    rows = predictions.list_history(
        db,
        press_release_id=query.press_release_id,
        predicted_class=query.predicted_class,
        custom=custom,
        limit=query.limit,
        offset=query.offset,
    )
    total = predictions.count_history(
        db,
        press_release_id=query.press_release_id,
        predicted_class=query.predicted_class,
        custom=custom,
    )
    return History(total=total, items=[_public_result(row, viewer_id) for row in rows])


def clear_history(db: Session, user_id: int) -> int:
    deleted = predictions.delete_history(db, user_id=user_id)
    db.commit()
    return deleted
