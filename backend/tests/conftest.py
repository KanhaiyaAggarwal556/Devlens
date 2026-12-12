import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.database.models import Repository

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

Base = Repository.metadata


@pytest.fixture(scope="session")
def test_engine():
    database_url = os.getenv("TEST_DATABASE_URL")

    if not database_url:
        raise RuntimeError("TEST_DATABASE_URL is not configured")

    url = make_url(database_url)

    if (
        url.host not in ("localhost", "127.0.0.1")
        or url.port != 5433
        or url.database != "devlens_test"
    ):
        raise RuntimeError("Unsafe test database configuration")

    engine = create_engine(database_url, pool_pre_ping=True)

    try:
        Base.create_all(bind=engine)
        yield engine
    finally:
        Base.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def db_session(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.rollback()
        db.close()

        with test_engine.begin() as connection:
            connection.execute(Repository.__table__.delete())