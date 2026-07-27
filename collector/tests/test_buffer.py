from datetime import datetime, timezone
from unittest.mock import patch


def test_init_db_creates_tables(collector):
    collector.init_db()
    with collector.get_db_connection() as conn:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
    assert {
        "ping_metrics",
        "disconnect_events",
        "speedtests",
        "dns_metrics",
        "config",
    }.issubset(tables)


def test_load_config_persists_defaults_and_reloads(collector):
    collector.load_config()
    assert collector.CONFIG["PING_INTERVAL"] == 3.0

    with collector.get_db_connection() as conn:
        conn.execute(
            "UPDATE config SET value = ? WHERE key = ?",
            ("5.5", "PING_INTERVAL"),
        )
        conn.execute(
            "UPDATE config SET value = ? WHERE key = ?",
            ('["9.9.9.9"]', "PING_TARGETS"),
        )
        conn.commit()

    collector.load_config()
    assert collector.CONFIG["PING_INTERVAL"] == 5.5
    assert collector.CONFIG["PING_TARGETS"] == ["9.9.9.9"]


def test_log_ping_and_dns_buffer(collector):
    collector.init_db()
    with patch.object(collector, "get_network_name", return_value="WiFi: Lab"):
        collector.log_ping("8.8.8.8", 14.2, False, 0.8)
        collector.log_dns("google.com", 22.0, True)

    with collector.get_db_connection() as conn:
        ping = conn.execute("SELECT * FROM ping_metrics").fetchone()
        dns = conn.execute("SELECT * FROM dns_metrics").fetchone()

    assert ping["target"] == "8.8.8.8"
    assert ping["latency_ms"] == 14.2
    assert ping["packet_lost"] == 0
    assert ping["network_name"] == "WiFi: Lab"
    assert ping["synced"] == 0

    assert dns["domain"] == "google.com"
    assert dns["success"] == 1
    assert dns["synced"] == 0


def test_disconnect_lifecycle(collector):
    collector.init_db()
    started = datetime.now(timezone.utc)
    with patch.object(collector, "get_network_name", return_value="Ethernet (en0)"):
        event_id = collector.start_disconnect(started, None)
        collector.end_disconnect(event_id, started, 12)

    with collector.get_db_connection() as conn:
        row = conn.execute(
            "SELECT * FROM disconnect_events WHERE id = ?", (event_id,)
        ).fetchone()

    assert row["duration_seconds"] == 12
    assert row["network_name"] == "Ethernet (en0)"
    assert row["synced"] == 0


def test_log_speedtest(collector):
    collector.init_db()
    with patch.object(collector, "get_network_name", return_value="WiFi: Lab"):
        collector.log_speedtest(100.0, 20.0, 12.0, "Server A")

    with collector.get_db_connection() as conn:
        row = conn.execute("SELECT * FROM speedtests").fetchone()

    assert row["download_mbps"] == 100.0
    assert row["upload_mbps"] == 20.0
    assert row["server_name"] == "Server A"
