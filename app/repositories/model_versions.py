from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.model_version import ModelVersion


def list_all(db: Session) -> list[ModelVersion]:
    stmt = select(ModelVersion).order_by(ModelVersion.created_at.desc())
    return list(db.scalars(stmt))


def get_by_id(db: Session, model_version_id: int) -> ModelVersion | None:
    return db.get(ModelVersion, model_version_id)


def get_active(db: Session) -> ModelVersion | None:
    stmt = select(ModelVersion).where(ModelVersion.is_active.is_(True))
    return db.scalar(stmt)


def create(
    db: Session,
    *,
    name: str,
    version: str,
    algorithm: str,
    feature_count: int,
    artifact_path: str | None = None,
    macro_f1_train: float | None = None,
    macro_f1_test: float | None = None,
    is_active: bool = False,
) -> ModelVersion:
    if is_active:
        db.execute(update(ModelVersion).values(is_active=False))

    model_version = ModelVersion(
        name=name,
        version=version,
        algorithm=algorithm,
        feature_count=feature_count,
        artifact_path=artifact_path,
        macro_f1_train=macro_f1_train,
        macro_f1_test=macro_f1_test,
        is_active=is_active,
    )
    db.add(model_version)
    db.flush()
    return model_version
