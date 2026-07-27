from datetime import datetime, timedelta, timezone


def test_post_metrics_bulk_and_idempotent(client, auth_headers, sample_metric):
    res = client.post("/api/metrics/bulk", json=[sample_metric], headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["count"] == 1

    # Same timestamp+target should not duplicate
    res2 = client.post("/api/metrics/bulk", json=[sample_metric], headers=auth_headers)
    assert res2.status_code == 200

    status = client.get("/api/system/status").json()
    assert status["total_ping_records"] == 1
    assert status["collector_connected"] is True
    assert status["current_network"] == "WiFi: TestNet"


def test_post_disconnects_bulk_create_and_update(client, auth_headers):
    started = datetime.now(timezone.utc)
    payload = [
        {
            "started_at": started.isoformat(),
            "ended_at": None,
            "duration_seconds": None,
            "traceroute_snapshot": None,
            "network_name": "WiFi: TestNet",
        }
    ]
    res = client.post("/api/disconnects/bulk", json=payload, headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["count"] == 1

    ended = started + timedelta(seconds=42)
    payload[0]["ended_at"] = ended.isoformat()
    payload[0]["duration_seconds"] = 42
    payload[0]["traceroute_snapshot"] = "hop1"
    res2 = client.post("/api/disconnects/bulk", json=payload, headers=auth_headers)
    assert res2.status_code == 200

    listed = client.get("/api/disconnects").json()
    assert len(listed) == 1
    assert listed[0]["duration_seconds"] == 42
    assert listed[0]["traceroute_snapshot"] == "hop1"


def test_post_speedtests_and_list(client, auth_headers):
    ts = datetime.now(timezone.utc).isoformat()
    payload = [
        {
            "timestamp": ts,
            "download_mbps": 80.5,
            "upload_mbps": 20.1,
            "ping_ms": 15.0,
            "server_name": "Test Server",
            "network_name": "WiFi: TestNet",
        }
    ]
    res = client.post("/api/speedtests/bulk", json=payload, headers=auth_headers)
    assert res.status_code == 200

    listed = client.get("/api/speedtests").json()
    assert len(listed) == 1
    assert listed[0]["download_mbps"] == 80.5


def test_post_dns_bulk(client, auth_headers):
    payload = [
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "domain": "google.com",
            "resolve_time_ms": 18.2,
            "success": True,
        }
    ]
    res = client.post("/api/dns/bulk", json=payload, headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["count"] == 1


def test_disconnects_min_duration_filter(client, auth_headers):
    now = datetime.now(timezone.utc)
    payload = [
        {
            "started_at": (now - timedelta(minutes=2)).isoformat(),
            "ended_at": (now - timedelta(minutes=1)).isoformat(),
            "duration_seconds": 60,
            "traceroute_snapshot": None,
            "network_name": None,
        },
        {
            "started_at": now.isoformat(),
            "ended_at": (now + timedelta(seconds=5)).isoformat(),
            "duration_seconds": 5,
            "traceroute_snapshot": None,
            "network_name": None,
        },
    ]
    client.post("/api/disconnects/bulk", json=payload, headers=auth_headers)
    filtered = client.get("/api/disconnects", params={"min_duration": 30}).json()
    assert len(filtered) == 1
    assert filtered[0]["duration_seconds"] == 60
