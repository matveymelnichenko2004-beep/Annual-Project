from typing import Annotated

from fastapi import APIRouter, Body, HTTPException, Query

from app.dependencies import DB, CurrentUser
from app.schemas.common import ErrorResponse
from app.schemas.predictions import (
    CustomRelease,
    Deleted,
    History,
    HistoryQuery,
    OfficialRelease,
    PredictionOut,
)
from app.services import predictions

router = APIRouter(
    tags=["Прогнозы"],
    responses={401: {"model": ErrorResponse, "description": "Требуется активная сессия"}},
)


@router.post(
    "/forward",
    summary="Спрогнозировать ставку и направление на следующем заседании",
    responses={
        400: {"model": ErrorResponse, "description": "Недостаточно данных до даты заседания"},
        404: {"model": ErrorResponse, "description": "Релиз не найден"},
        503: {"model": ErrorResponse, "description": "Модель недоступна"},
    },
)
def forward(
    data: Annotated[
        OfficialRelease | CustomRelease,
        Body(
            openapi_examples={
                "official": {
                    "summary": "Официальный пресс-релиз",
                    "value": {"press_release_id": 111},
                },
                "custom": {
                    "summary": "Свой текст",
                    "value": {
                        "text": "Банк России допускает снижение ключевой ставки на ближайшем заседании.",
                        "meeting_date": "2026-10-23",
                        "rate_current": 14.0,
                    },
                },
            }
        ),
    ],
    db: DB,
    user: CurrentUser,
) -> PredictionOut:
    """Передайте ID официального релиза либо текст, дату и ставку в процентах.
    Сервис сохраняет каждый вызов. Классы −1, 0 и 1 означают снижение, сохранение и повышение.
    """
    try:
        return predictions.forward(db, data, user.id)
    except predictions.ReleaseNotFound as exc:
        raise HTTPException(404, "Релиз не найден") from exc
    except predictions.InsufficientHistory as exc:
        raise HTTPException(400, str(exc)) from exc
    except predictions.ModelUnavailable as exc:
        raise HTTPException(503, "Модель недоступна") from exc


@router.get("/history", summary="Общая история без пользовательских текстов")
def history(query: Annotated[HistoryQuery, Query()], db: DB, user: CurrentUser) -> History:
    """Фильтр source=custom показывает прогнозы по присланным текстам, official — по релизам ЦБ."""
    return predictions.history(db, query, user.id)


@router.delete("/history", summary="Удалить все свои прогнозы")
def delete_history(db: DB, user: CurrentUser) -> Deleted:
    """Владелец определяется по JWT. Чужие записи и статистика запросов сохраняются."""
    return Deleted(deleted=predictions.clear_history(db, user.id))
