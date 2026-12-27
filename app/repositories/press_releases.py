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


def rates_before(db: Session, meeting_date: date) -> list[tuple[date, float]]:
    """Только уже объявленные ставки, без меток и без текущего заседания."""
    stmt = (
        select(PressRelease.meeting_date, PressRelease.rate_current)
        .where(PressRelease.meeting_date < meeting_date)
        .order_by(PressRelease.meeting_date)
    )
    return [(day, rate) for day, rate in db.execute(stmt)]
