from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from app.dependencies import DB, CurrentSession, CurrentUser
from app.schemas.auth import Token, UserCreate, UserOut
from app.schemas.common import ErrorResponse
from app.services.auth import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    authenticate_user,
    end_session,
    register_user,
    start_session,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Email уже занят"}}
)
def register(data: UserCreate, db: DB):
    try:
        return register_user(db, data)
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )


@router.post("/login", response_model=Token, responses={401: {"model": ErrorResponse}})
def login(
    request: Request,
    form: Annotated[
        OAuth2PasswordRequestForm, Depends()
    ],
    db: DB
):
    """Передайте email как username в форме OAuth2. Каждый вход создаёт отдельную сессию."""
    try:
        user = authenticate_user(
            db, form.username, form.password
        )
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return Token(
        access_token=start_session(
            db, user.id, request.client.host if request.client else None,
            request.headers.get("user-agent", "")[:512],
        )
    )


@router.get("/me", response_model=UserOut, responses={401: {"model": ErrorResponse}})
def me(user: CurrentUser):
    return user


@router.post("/logout", status_code=204, responses={401: {"model": ErrorResponse}})
def logout(db: DB, session: CurrentSession) -> None:
    """Отозвать только текущую сессию."""
    end_session(db, session)
