def test_get_config_defaults(client):
    res = client.get("/api/system/config")
    assert res.status_code == 200
    data = res.json()
    assert data["COMMITTED_SPEED"] == 100
    assert data["PING_TARGETS"] == ["8.8.8.8", "1.1.1.1"]
    assert data["PING_INTERVAL"] == 3.0
    assert data["SPEEDTEST_INTERVAL"] == 1800.0
    assert data["DISCONNECT_THRESHOLD"] == 3
    assert data["COLLECTOR_ACTIVE"] is False
    assert data["NETWORK_FILTER_MODE"] == "all"
    assert data["NETWORK_FILTER_LIST"] == []


def test_post_config_roundtrip(client):
    payload = {
        "COMMITTED_SPEED": 50,
        "PING_TARGETS": ["1.1.1.1"],
        "PING_INTERVAL": 5.0,
        "SPEEDTEST_INTERVAL": 900.0,
        "DISCONNECT_THRESHOLD": 5,
        "COLLECTOR_ACTIVE": False,
        "NETWORK_FILTER_MODE": "allowlist",
        "NETWORK_FILTER_LIST": ["WiFi: Home"],
    }
    res = client.post("/api/system/config", json=payload)
    assert res.status_code == 200
    assert res.json()["status"] == "success"

    data = client.get("/api/system/config").json()
    assert data["COMMITTED_SPEED"] == 50
    assert data["PING_TARGETS"] == ["1.1.1.1"]
    assert data["PING_INTERVAL"] == 5.0
    assert data["SPEEDTEST_INTERVAL"] == 900.0
    assert data["DISCONNECT_THRESHOLD"] == 5
    assert data["COLLECTOR_ACTIVE"] is False
    assert data["NETWORK_FILTER_MODE"] == "allowlist"
    assert data["NETWORK_FILTER_LIST"] == ["WiFi: Home"]


def test_network_filter_mode_validation(client):
    res = client.post("/api/system/config", json={"NETWORK_FILTER_MODE": "invalid"})
    assert res.status_code == 400


def test_heartbeat_updates_status(client, auth_headers):
    res = client.post(
        "/api/system/heartbeat",
        json={
            "network_name": "WiFi: Home",
            "measuring": False,
            "pause_reason": "network_filter",
        },
        headers=auth_headers,
    )
    assert res.status_code == 200
    status = client.get("/api/system/status").json()
    assert status["collector_connected"] is True
    assert status["current_network"] == "WiFi: Home"
    assert status["measuring"] is False
    assert status["pause_reason"] == "network_filter"


def test_timeline_rejects_bad_date(client):
    res = client.get("/api/system/timeline", params={"date": "24-07-2026"})
    assert res.status_code == 400
