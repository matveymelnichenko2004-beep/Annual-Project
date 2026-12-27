from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import settings
from app.db import get_session
from app.main import app
from app.models.user import User


@pytest.fixture
def client() -> Iterator[TestClient]:
    test_database_url = make_url(
        settings.database_url
    ).set(database="key_rate_test")

    test_engine = create_engine(
        test_database_url,
        poolclass=NullPool,
    )

    TestSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_get_session() -> Iterator[Session]:
        with TestSessionLocal() as session:
            yield session

    def clear_users() -> None:
        with TestSessionLocal() as session:
            session.execute(delete(User))
            session.commit()

    try:
        clear_users()

        app.dependency_overrides[get_session] = override_get_session

        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_session, None)

        try:
            clear_users()
        finally:
            test_engine.dispose()