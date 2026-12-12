import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import app


@pytest.fixture(autouse=True)
def database(tmp_path, monkeypatch):
    """Give each test a fresh database seeded from data/."""
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "undercover.db"))
    db.init()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
