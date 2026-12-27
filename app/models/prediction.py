from sqlalchemy import CheckConstraint, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.mixins import CreatedAtMixin, IdMixin


class Prediction(Base, IdMixin, CreatedAtMixin):
    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint("predicted_class IN (-1, 0, 1)", name="ck_predictions_class"),
    )

    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    model_version_id: Mapped[int] = mapped_column(
        ForeignKey("model_versions.id"),
        nullable=False,
        index=True,
    )
    press_release_id: Mapped[int | None] = mapped_column(ForeignKey("press_releases.id"))
    input_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    predicted_class: Mapped[int] = mapped_column(Integer, nullable=False)

    user: Mapped["User | None"] = relationship(back_populates="predictions")
    model_version: Mapped["ModelVersion"] = relationship(back_populates="predictions")
    press_release: Mapped["PressRelease | None"] = relationship(back_populates="predictions")
