from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.mixins import CreatedAtMixin, IdMixin, UpdatedAtMixin

if TYPE_CHECKING:
    from app.models.prediction import Prediction


class ModelVersion(Base, IdMixin, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "model_versions"
    __table_args__ = (UniqueConstraint("name", "version"),)

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(100), nullable=False)
    feature_count: Mapped[int] = mapped_column(Integer, nullable=False)
    artifact_path: Mapped[str | None] = mapped_column(String(255))
    macro_f1_train: Mapped[float | None] = mapped_column(Float)
    macro_f1_test: Mapped[float | None] = mapped_column(Float)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    predictions: Mapped[list["Prediction"]] = relationship(back_populates="model_version")
