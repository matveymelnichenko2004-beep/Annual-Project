from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def validation_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise exc
    errors = []

    for error in exc.errors():
        errors.append({
            "type": error["type"],
            "loc": error["loc"],
            "msg": error["msg"],
        })

    return JSONResponse(
        status_code=422,
        content={"detail": errors},
    )
