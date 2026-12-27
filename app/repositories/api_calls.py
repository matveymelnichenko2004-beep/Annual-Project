from sqlalchemy import Float, cast, func, select
from sqlalchemy.orm import Session

from app.models.api_call import ApiCall


def create(
    db: Session,
    *,
    method: str,
    path: str,
    status_code: int,
    duration_ms: int,
    user_id: int | None = None,
    ip: str | None = None,
    user_agent: str | None = None,
) -> ApiCall:
    api_call = ApiCall(
        user_id=user_id,
        method=method,
        path=path,
        status_code=status_code,
        duration_ms=duration_ms,
        ip=ip,
        user_agent=user_agent,
    )
    db.add(api_call)
    db.flush()
    return api_call


def get_stats(db: Session) -> dict[str, float | int | None]:
    duration = cast(ApiCall.duration_ms, Float)
    stmt = select(
        func.count(ApiCall.id),
        func.avg(duration),
        func.percentile_cont(0.5).within_group(duration),
        func.percentile_cont(0.95).within_group(duration),
        func.percentile_cont(0.99).within_group(duration),
    )
    total, avg_ms, p50_ms, p95_ms, p99_ms = db.execute(stmt).one()
    return {
        "total_calls": int(total or 0),
        "avg_duration_ms": float(avg_ms) if avg_ms is not None else None,
        "p50_duration_ms": float(p50_ms) if p50_ms is not None else None,
        "p95_duration_ms": float(p95_ms) if p95_ms is not None else None,
        "p99_duration_ms": float(p99_ms) if p99_ms is not None else None,
    }
