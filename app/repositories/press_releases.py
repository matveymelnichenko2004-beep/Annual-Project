from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.press_release import PressRelease


def list_all(
    db: Session,
    *,
    limit: int = 50,
    offset: int = 0,
) -> list[PressRelease]:
    stmt = (
        select(PressRelease)
        .order_by(PressRelease.meeting_date.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt))


def get_by_id(db: Session, press_release_id: int) -> PressRelease | None:
    return db.get(PressRelease, press_release_id)


def get_by_meeting_date(db: Session, meeting_date: date) -> PressRelease | None:
    stmt = select(PressRelease).where(PressRelease.meeting_date == meeting_date)
    return db.scalar(stmt)


def create(db: Session, **fields: object) -> PressRelease:
    press_release = PressRelease(**fields)
    db.add(press_release)
    db.flush()
    return press_release
