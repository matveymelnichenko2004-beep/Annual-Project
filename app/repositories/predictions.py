from pydantic import JsonValue
from sqlalchemy import ColumnElement, CursorResult, delete, func, select
from sqlalchemy.orm import Session

from app.models.prediction import Prediction


def create(
    db: Session,
    *,
    model_version_id: int,
    input_payload: dict[str, JsonValue],
    predicted_class: int,
    user_id: int | None = None,
    press_release_id: int | None = None,
) -> Prediction:
    prediction = Prediction(
        user_id=user_id,
        model_version_id=model_version_id,
        press_release_id=press_release_id,
        input_payload=input_payload,
        predicted_class=predicted_class,
    )
    db.add(prediction)
    db.flush()
    return prediction


def _filters(
    user_id: int | None,
    predicted_class: int | None,
    press_release_id: int | None,
    custom: bool | None,
) -> list[ColumnElement[bool]]:
    conditions = []
    if user_id is not None:
        conditions.append(Prediction.user_id == user_id)
    if predicted_class is not None:
        conditions.append(Prediction.predicted_class == predicted_class)
    if press_release_id is not None:
        conditions.append(Prediction.press_release_id == press_release_id)
    if custom is not None:
        column = Prediction.press_release_id
        conditions.append(column.is_(None) if custom else column.is_not(None))
    return conditions


def list_history(
    db: Session,
    *,
    user_id: int | None = None,
    predicted_class: int | None = None,
    press_release_id: int | None = None,
    custom: bool | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[Prediction]:
    stmt = select(Prediction).where(*_filters(user_id, predicted_class, press_release_id, custom))
    stmt = stmt.order_by(Prediction.created_at.desc(), Prediction.id.desc())
    stmt = stmt.limit(limit).offset(offset)
    return list(db.scalars(stmt))


def count_history(
    db: Session,
    *,
    user_id: int | None = None,
    predicted_class: int | None = None,
    press_release_id: int | None = None,
    custom: bool | None = None,
) -> int:
    stmt = select(func.count()).select_from(Prediction)
    stmt = stmt.where(*_filters(user_id, predicted_class, press_release_id, custom))
    return int(db.scalar(stmt) or 0)


def delete_history(db: Session, *, user_id: int) -> int:
    stmt = delete(Prediction).where(Prediction.user_id == user_id)
    result = db.execute(stmt)
    assert isinstance(result, CursorResult)
    return result.rowcount
