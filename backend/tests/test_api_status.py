from datetime import datetime, timedelta, timezone

import app.main as main_module


def test_status_offline_without_heartbeat(client):
    data = client.get("/api/system/status").json()
    assert data["collector_connected"] is False
    assert data["db_connected"] is True
    assert data["version"] == "1.0.0"
    assert data["total_ping_records"] == 0


def test_status_online_after_recent_ingest(client, auth_headers, sample_metric):
    client.post("/api/metrics/bulk", json=[sample_metric], headers=auth_headers)
    data = client.get("/api/system/status").json()
    assert data["collector_connected"] is True
    assert data["last_heartbeat"] is not None


def test_status_offline_when_heartbeat_stale(client):
    main_module.last_collector_heartbeat = datetime.now(timezone.utc) - timedelta(seconds=30)
    data = client.get("/api/system/status").json()
    assert data["collector_connected"] is False
