"""Shared fixtures: FastAPI TestClient against in-memory SQLite (no TimescaleDB)."""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
import app.main as main_module


API_KEY = "dev-api-key"
AUTH = {"Authorization": f"Bearer {API_KEY}"}


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    main_module.last_collector_heartbeat = None
    main_module.current_network_name = None
    main_module.collector_measuring = True
    main_module.collector_pause_reason = None

    with patch("app.main.init_db_with_retry"):
        with TestClient(app) as test_client:
            yield test_client

    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers():
    return AUTH.copy()


@pytest.fixture()
def sample_metric():
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "target": "8.8.8.8",
        "latency_ms": 12.5,
        "packet_lost": False,
        "jitter_ms": 1.2,
        "network_name": "WiFi: TestNet",
    }
