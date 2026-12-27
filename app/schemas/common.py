from pydantic import BaseModel


class ErrorResponse(BaseModel):
    detail: str


class Health(BaseModel):
    status: str
    database: str


class ServiceInfo(BaseModel):
    purpose: str
    model: str
    version: str
    feature_count: int
    threshold_pp: float


class Statistics(BaseModel):
    total_calls: int
    avg_duration_ms: float | None
    p50_duration_ms: float | None
    p95_duration_ms: float | None
    p99_duration_ms: float | None
