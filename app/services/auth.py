from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models.auth_session import AuthSession
from app.models.user import User
from app.repositories import sessions, users
from app.schemas.auth import UserCreate
from app.security import create_access_token, hash_password, verify_password


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def register_user(
    db: Session,
    data: UserCreate
) -> User:
    hashed_password = hash_password(data.password)

    try:
        user = users.create(
            db, email=data.email, name=data.name, hashed_password=hashed_password
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()

        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise EmailAlreadyRegisteredError() from exc

        raise

    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str
) -> User:
    user = users.get_by_email(db, email)

    if user is None:
        raise InvalidCredentialsError()

    is_valid = verify_password(
        password,
        user.hashed_password
    )

    if not is_valid:
        raise InvalidCredentialsError()

    return user


def start_session(db: Session, user_id: int, ip: str | None, user_agent: str) -> str:
    expires_at = datetime.now(UTC).replace(microsecond=0) + timedelta(
        minutes=settings.jwt_expire_minutes
    )
    jti = uuid4().hex
    sessions.create(
        db, user_id=user_id, jti=jti, expires_at=expires_at, ip=ip, user_agent=user_agent
    )
    token = create_access_token(user_id, jti, expires_at)
    db.commit()
    return token


def end_session(db: Session, session: AuthSession) -> None:
    sessions.revoke(db, session)
    db.commit()
