from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth_session import AuthSession


def create(
    db: Session,
    *,
    user_id: int,
    jti: str,
    expires_at: datetime,
    ip: str | None = None,
    user_agent: str | None = None,
) -> AuthSession:
    session_row = AuthSession(
        user_id=user_id,
        jti=jti,
        expires_at=expires_at,
        ip=ip,
        user_agent=user_agent,
    )
    db.add(session_row)
    db.flush()
    return session_row


def get_by_jti(db: Session, jti: str) -> AuthSession | None:
    stmt = select(AuthSession).where(AuthSession.jti == jti)
    return db.scalar(stmt)


def is_active(session_row: AuthSession, *, now: datetime | None = None) -> bool:
    current_time = now or datetime.now(UTC)
    if session_row.revoked_at is not None:
        return False
    return session_row.expires_at > current_time


def revoke(db: Session, session_row: AuthSession) -> AuthSession:
    session_row.revoked_at = datetime.now(UTC)
    db.flush()
    return session_row
