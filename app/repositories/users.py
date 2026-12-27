from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_by_email(db: Session, email: str) -> User | None:
    stmt = select(User).where(User.email == email.strip().lower())
    return db.scalar(stmt)


def create(db: Session, *, email: str, name: str, hashed_password: str) -> User:
    user = User(
        email=email.strip().lower(),
        name=name,
        hashed_password=hashed_password,
    )
    db.add(user)
    db.flush()
    return user
