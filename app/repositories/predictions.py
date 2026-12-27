from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.prediction import Prediction


def create(
    db: Session,
    *,
    model_version_id: int,
    input_payload: dict,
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


def list_history(
    db: Session,
    *,
    user_id: int | None = None,
    predicted_class: int | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[Prediction]:
    stmt = select(Prediction).order_by(Prediction.created_at.desc())
    if user_id is not None:
        stmt = stmt.where(Prediction.user_id == user_id)
    if predicted_class is not None:
        stmt = stmt.where(Prediction.predicted_class == predicted_class)
    stmt = stmt.limit(limit).offset(offset)
    return list(db.scalars(stmt))


def count_history(
    db: Session,
    *,
    user_id: int | None = None,
    predicted_class: int | None = None,
) -> int:
    stmt = select(func.count()).select_from(Prediction)
    if user_id is not None:
        stmt = stmt.where(Prediction.user_id == user_id)
    if predicted_class is not None:
        stmt = stmt.where(Prediction.predicted_class == predicted_class)
    return int(db.scalar(stmt) or 0)


def delete_history(db: Session, *, user_id: int | None = None) -> int:
    stmt = delete(Prediction)
    if user_id is not None:
        stmt = stmt.where(Prediction.user_id == user_id)
    result = db.execute(stmt)
    db.flush()
    return int(result.rowcount or 0)
