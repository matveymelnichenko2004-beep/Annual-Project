from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.dependencies import DB
from app.ml.features import THRESHOLD_PP
from app.ml.model import ALGORITHM, FEATURE_COUNT, VERSION
from app.repositories import api_calls, model_versions, press_releases
from app.schemas.catalog import ModelInfo, ReleaseDetail, ReleaseSummary
from app.schemas.common import ErrorResponse, Health, ServiceInfo, Statistics
from app.schemas.predictions import RecordId
from app.services.predictions import ModelUnavailable, active_model

router = APIRouter(tags=["Сервис и данные"])


@router.get("/info", summary="Назначение сервиса и модель")
def info() -> ServiceInfo:
    return ServiceInfo(
        purpose="Прогноз ключевой ставки Банка России на следующем заседании по тексту релиза, истории ставки и макропоказателям.",
        model=ALGORITHM,
        version=VERSION,
        feature_count=FEATURE_COUNT,
        threshold_pp=THRESHOLD_PP,
    )


@router.get("/health", summary="Готовность БД и модели", responses={503: {"model": ErrorResponse}})
def health(db: DB) -> Health:
    try:
        db.execute(text("SELECT 1"))
        active_model(db)
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Database unavailable") from exc
    except ModelUnavailable as exc:
        raise HTTPException(503, "Модель недоступна") from exc
    return Health(status="ok", database="connected")


@router.get("/stats", summary="Число вызовов, среднее время и квантили в миллисекундах")
def stats(db: DB) -> Statistics:
    """Учитываются завершённые запросы к API, включая ошибки. Проверки готовности исключены."""
    return Statistics.model_validate(api_calls.get_stats(db))


@router.get("/models", summary="Версии модели и метрики третьего чекпоинта")
def models(db: DB) -> list[ModelInfo]:
    return [ModelInfo.model_validate(row) for row in model_versions.list_all(db)]


@router.get("/press-releases", summary="Пресс-релизы ЦБ от новых к старым")
def releases(
    db: DB,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
) -> list[ReleaseSummary]:
    rows = press_releases.list_all(db, limit=limit, offset=offset)
    return [ReleaseSummary.model_validate(row) for row in rows]


@router.get(
    "/press-releases/{release_id}",
    summary="Текст пресс-релиза",
    responses={404: {"model": ErrorResponse}},
)
def release_detail(release_id: RecordId, db: DB) -> ReleaseDetail:
    row = press_releases.get_by_id(db, release_id)
    if row is None:
        raise HTTPException(404, "Релиз не найден")
    return ReleaseDetail.model_validate(row)
