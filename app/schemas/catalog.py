from datetime import date

from pydantic import BaseModel, ConfigDict


class ReleaseSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    meeting_date: date
    rate_current: float
    title: str
    url: str


class ReleaseDetail(ReleaseSummary):
    text_clean: str


class ModelInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    version: str
    algorithm: str
    feature_count: int
    macro_f1_train: float | None
    macro_f1_test: float | None
    is_active: bool
