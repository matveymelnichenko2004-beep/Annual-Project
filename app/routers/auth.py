from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.dependencies import DB, CurrentUser
from app.schemas.auth import UserCreate, UserOut, Token
from app.security import create_access_token
from app.services.auth import (
    register_user,
    authenticate_user,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED
)
async def register(data: UserCreate, db: DB):
    try:
        return await register_user(db, data)
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )


@router.post("/login", response_model=Token)
async def login(
    form: Annotated[
        OAuth2PasswordRequestForm, Depends()
    ],
    db: DB
):
    try:
        user = await authenticate_user(
            db, form.username, form.password
        )
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return Token(
        access_token=create_access_token(user.id)
    )


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user