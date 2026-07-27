import importlib.util
import sys
from pathlib import Path

import pytest


COLLECTOR_FILE = Path(__file__).resolve().parents[1] / "collector.py"


@pytest.fixture()
def collector(tmp_path, monkeypatch):
    """Load collector.py against an isolated temporary SQLite DB."""
    spec = importlib.util.spec_from_file_location("netconnection_collector", COLLECTOR_FILE)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules["netconnection_collector"] = mod
    spec.loader.exec_module(mod)

    db_file = tmp_path / "collector.db"
    monkeypatch.setattr(mod, "DB_PATH", str(db_file))

    mod.CONFIG.clear()
    mod.CONFIG.update(
        {
            "BACKEND_URL": "http://localhost:8000",
            "API_KEY": "dev-api-key",
            "PING_TARGETS": ["8.8.8.8", "1.1.1.1"],
            "PING_INTERVAL": 3.0,
            "SPEEDTEST_INTERVAL": 1800.0,
            "DNS_INTERVAL": 300.0,
            "DISCONNECT_THRESHOLD": 3,
            "MAX_BUFFER_AGE_DAYS": 7,
            "COLLECTOR_ACTIVE": True,
            "NETWORK_FILTER_MODE": "all",
            "NETWORK_FILTER_LIST": [],
        }
    )
    yield mod
    sys.modules.pop("netconnection_collector", None)
