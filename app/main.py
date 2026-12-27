from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.exceptions import validation_exception_handler
from app.middleware import log_api_call
from app.ml.features import macro_tables
from app.ml.model import load_model
from app.routers.auth import router as auth_router
from app.routers.catalog import router as catalog_router
from app.routers.predictions import router as predictions_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    load_model()
    macro_tables()
    yield


app = FastAPI(
    title="Key Rate Prediction API",
    description=(
        "Прогноз ключевой ставки на следующем заседании Банка России. "
        "Зарегистрируйтесь через /auth/register, затем в Authorize укажите email "
        "в поле username и свой пароль. Для /forward и /history нужен JWT."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.middleware("http")(log_api_call)
app.include_router(catalog_router)
app.include_router(auth_router)
app.include_router(predictions_router)
