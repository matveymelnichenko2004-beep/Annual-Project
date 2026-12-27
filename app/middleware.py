import logging
from time import perf_counter

from fastapi import Request, Response
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import RequestResponseEndpoint

from app.db import SessionLocal
from app.repositories import api_calls

logger = logging.getLogger(__name__)


def record_call(request: Request, status_code: int, duration_ms: int) -> None:
    try:
        with SessionLocal.begin() as db:
            api_calls.create(
                db,
                method=request.method[:10],
                path=request.url.path[:255],
                status_code=status_code,
                duration_ms=duration_ms,
                user_id=getattr(request.state, "user_id", None),
                ip=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent", "")[:512],
            )
    except SQLAlchemyError:
        # Сбой записи статистики не должен скрывать результат выполненной операции.
        logger.warning("Не удалось записать статистику вызова")


async def log_api_call(request: Request, call_next: RequestResponseEndpoint) -> Response:
    if request.url.path in {"/health", "/docs", "/openapi.json", "/redoc", "/docs/oauth2-redirect"}:
        return await call_next(request)
    start = perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        duration_ms = round((perf_counter() - start) * 1000)
        await run_in_threadpool(record_call, request, status_code, duration_ms)
