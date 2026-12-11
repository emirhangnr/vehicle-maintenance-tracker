import os

# Point the app at an in-memory database before it is imported, so tests never touch a real file.
os.environ["DATABASE_URL"] = "sqlite://"

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import models  # noqa: E402, F401  (registers tables on Base.metadata)
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Vehicle  # noqa: E402


@pytest.fixture
def session_factory() -> Iterator[sessionmaker]:
    """A fresh, empty in-memory database for each test."""
    # StaticPool keeps a single connection, so every session sees the same in-memory database.
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def db(session_factory: sessionmaker) -> Iterator[Session]:
    with session_factory() as session:
        yield session


@pytest.fixture
def client(session_factory: sessionmaker) -> Iterator[TestClient]:
    """HTTP client whose requests use the test database, one session per request as in production."""

    def override_get_db() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def vehicle(db: Session) -> Vehicle:
    v = Vehicle(plate="34 ABC 123", brand="Örnek Marka", model="Model A", year=2020, current_km=50000)
    db.add(v)
    db.commit()
    return v
