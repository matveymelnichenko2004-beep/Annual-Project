from collections.abc import Iterator
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Connection, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.schema import CreateSchema

from app import middleware
from app.db import engine, get_session
from app.main import app
from scripts import load_press_releases, seed_model_version


@pytest.fixture(scope="session")
def connection() -> Iterator[Connection]:
    # Схема создаётся внутри транзакции. При закрытии соединения PostgreSQL
    # откатит её вместе с тестовыми записями. Таблицы public не очищаются.
    schema = f"cp4_test_{uuid4().hex}"
    with engine.connect() as conn, pytest.MonkeyPatch.context() as patch:
        conn.execute(CreateSchema(schema))
        conn.execute(text(f"SET LOCAL search_path TO {schema}"))
        config = Config("alembic.ini")
        config.attributes["connection"] = conn
        command.upgrade(config, "head")

        factory = sessionmaker(
            bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
        )
        patch.setattr(load_press_releases, "SessionLocal", factory)
        patch.setattr(seed_model_version, "SessionLocal", factory)
        load_press_releases.load()
        seed_model_version.seed()
        yield conn


@pytest.fixture
def client(connection: Connection, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    transaction = connection.begin_nested()
    test_sessions = sessionmaker(
        bind=connection,
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    def override_get_session() -> Iterator[Session]:
        with test_sessions() as session:
            yield session

    monkeypatch.setattr(middleware, "SessionLocal", test_sessions)
    app.dependency_overrides[get_session] = override_get_session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_session, None)
        transaction.rollback()
