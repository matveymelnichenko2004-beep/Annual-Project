from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.auth import UserCreate
from app.security import hash_password, verify_password


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def get_user_by_email(
    db: Session,
    email: str
) -> User | None:
    stmt = select(User).where(
        User.email == email.strip().lower()
    )
    return db.scalar(stmt)


def register_user(
    db: Session,
    data: UserCreate
) -> User:
    hashed_password = hash_password(data.password)

    user = User(
        email=data.email.lower(),
        name=data.name,
        hashed_password=hashed_password
    )

    db.add(user)

    try:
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
    user = get_user_by_email(db, email)

    if user is None:
        raise InvalidCredentialsError()

    is_valid = verify_password(
        password,
        user.hashed_password
    )

    if not is_valid:
        raise InvalidCredentialsError()

    return user