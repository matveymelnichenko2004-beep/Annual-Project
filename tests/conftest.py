import asyncio
from collections.abc import AsyncIterator, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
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

    test_engine = create_async_engine(
        test_database_url,
        poolclass=NullPool,
    )

    TestSessionLocal = async_sessionmaker(
        test_engine,
        expire_on_commit=False,
    )

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with TestSessionLocal() as session:
            yield session

    async def clear_users() -> None:
        async with TestSessionLocal() as session:
            await session.execute(delete(User))
            await session.commit()

    asyncio.run(clear_users())

    app.dependency_overrides[get_session] = override_get_session

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_session, None)

        try:
            asyncio.run(clear_users())
        finally:
            asyncio.run(test_engine.dispose())