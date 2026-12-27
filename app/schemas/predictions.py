from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.ml.features import MacroObservation

RecordId = Annotated[int, Field(gt=0, le=2_147_483_647)]


class OfficialRelease(BaseModel):
    model_config = ConfigDict(extra="forbid")
    press_release_id: RecordId = Field(strict=True, examples=[111])


class CustomRelease(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(
        min_length=1,
        max_length=100_000,
        pattern=r"^[^\x00]+$",
        examples=["Банк России сохранил ставку."],
    )
    meeting_date: date = Field(examples=["2026-10-23"])
    rate_current: float = Field(ge=0, le=100, strict=True, examples=[14.0])


class Forecast(BaseModel):
    model_version: str
    meeting_date: date
    rate_current: float
    predicted_rate: float
    predicted_class: int
    direction: str
    previous_meeting_date: date
    macro: dict[str, MacroObservation]


class PredictionOut(Forecast):
    prediction_id: int
    press_release_id: int | None
    source: Literal["official", "custom"]
    created_at: datetime
    is_mine: bool


class HistoryQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    press_release_id: RecordId | None = None
    source: Literal["official", "custom"] | None = None
    predicted_class: int | None = Field(default=None, ge=-1, le=1)
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=2_147_483_647)

    @model_validator(mode="after")
    def check_source(self) -> "HistoryQuery":
        if self.press_release_id is not None and self.source == "custom":
            raise ValueError("У пользовательского текста нет ID официального релиза")
        return self


class History(BaseModel):
    total: int
    items: list[PredictionOut]


class Deleted(BaseModel):
    deleted: int
