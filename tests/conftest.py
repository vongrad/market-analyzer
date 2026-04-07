"""Shared pytest fixtures.

Adds backend/ to sys.path so test modules can import backend packages
without a src-layout install.
"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Make backend/ importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from db import Base  # noqa: E402
from api.deps import get_db  # noqa: E402


@pytest.fixture(scope="session")
def engine():
    """In-memory SQLite engine for the test session."""
    _engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=_engine)
    yield _engine
    Base.metadata.drop_all(bind=_engine)


@pytest.fixture
def db(engine):
    """Transactional test database session, rolled back after each test."""
    connection = engine.connect()
    transaction = connection.begin()
    Session = sessionmaker(bind=connection)
    session = Session()
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db):
    """TestClient with the real app but using the test DB session."""
    from main import app  # noqa: E402

    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
