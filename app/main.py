from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.routers.auth import router as auth_router
from app.exceptions import validation_exception_handler


app = FastAPI(
    title="Key Rate Prediction API",
    description="Bank of Russia key rate prediction service",
    version="0.1.0"
)

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)

app.include_router(auth_router)