from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.db import get_session
from app.models.auth_session import AuthSession
from app.models.user import User
from app.repositories import sessions
from app.security import decode_access_token

DB = Annotated[Session, Depends(get_session, scope="function")]

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/login", description="Введите email в поле username и пароль."
)


def current_session(
    request: Request,
    db: DB,
    token: Annotated[str, Depends(oauth2_scheme)]
) -> AuthSession:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        user_id, jti = decode_access_token(token)
    except jwt.InvalidTokenError:
        raise credentials_exception

    session = sessions.get_by_jti(db, jti)
    if session is None or session.user_id != user_id or not sessions.is_active(session):
        raise credentials_exception
    request.state.user_id = user_id
    return session


CurrentSession = Annotated[AuthSession, Depends(current_session)]


def current_user(session: CurrentSession) -> User:
    return session.user


CurrentUser = Annotated[User, Depends(current_user)]
