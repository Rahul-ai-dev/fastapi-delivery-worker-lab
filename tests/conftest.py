import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base, get_session
from app.main import app


def build_test_engine(tmp_path: Path) -> Engine:
    test_database_url = os.getenv("TEST_DATABASE_URL")
    if test_database_url is not None:
        parsed_url = make_url(test_database_url)
        if parsed_url.database != "delivery_lab_test":
            raise RuntimeError(
                "refusing database-backed tests outside delivery_lab_test"
            )
        return create_engine(test_database_url, pool_pre_ping=True)

    database_path = tmp_path / "test.db"
    return create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False, "timeout": 10},
    )


def clear_tables(engine: Engine) -> None:
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    engine = build_test_engine(tmp_path)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    Base.metadata.create_all(engine)
    clear_tables(engine)

    def override_session() -> Generator[Session, None, None]:
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    clear_tables(engine)
    engine.dispose()
