from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.auth import UserCreate
from app.security import hash_password, verify_password


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


async def get_user_by_email(
    db: AsyncSession,
    email: str
) -> User | None:
    stmt = select(User).where(
        User.email == email.strip().lower()
    )
    return await db.scalar(stmt)


async def register_user(
    db: AsyncSession,
    data: UserCreate
) -> User:
    hashed_password = await run_in_threadpool(
        hash_password, data.password
    )

    user = User(
        email=data.email.lower(),
        name=data.name,
        hashed_password=hashed_password
    )

    db.add(user)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()

        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise EmailAlreadyRegisteredError() from exc

        raise

    return user


async def authenticate_user(
    db: AsyncSession,
    email: str,
    password: str
) -> User:
    user = await get_user_by_email(db, email)

    if user is None:
        raise InvalidCredentialsError()

    is_valid = await run_in_threadpool(
        verify_password,
        password,
        user.hashed_password
    )

    if not is_valid:
        raise InvalidCredentialsError()

    return user