from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.mixins import CreatedAtMixin, IdMixin, UpdatedAtMixin

if TYPE_CHECKING:
    from app.models.prediction import Prediction


class PressRelease(Base, IdMixin, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "press_releases"

    meeting_date: Mapped[date] = mapped_column(Date, unique=True, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False))
    next_meeting_date: Mapped[date | None] = mapped_column(Date)
    url: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    text_clean: Mapped[str] = mapped_column(Text, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    len_chars: Mapped[int] = mapped_column(Integer, nullable=False)
    len_words: Mapped[int] = mapped_column(Integer, nullable=False)
    days_since_prev: Mapped[int | None] = mapped_column(Integer)
    rate_current: Mapped[float] = mapped_column(Float, nullable=False)
    # Historical labels from the training corpus. Do not use as model features.
    rate_next: Mapped[float | None] = mapped_column(Float)
    target_next: Mapped[int | None] = mapped_column(Integer)

    predictions: Mapped[list["Prediction"]] = relationship(back_populates="press_release")
