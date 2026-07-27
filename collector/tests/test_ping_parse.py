from types import SimpleNamespace
from unittest.mock import patch


UNIX_PING_OK = """
PING 8.8.8.8 (8.8.8.8): 56 data bytes
64 bytes from 8.8.8.8: icmp_seq=0 ttl=117 time=14.532 ms

--- 8.8.8.8 ping statistics ---
1 packets transmitted, 1 packets received, 0.0% packet loss
"""

WINDOWS_PING_OK = """
Pinging 8.8.8.8 with 32 bytes of data:
Reply from 8.8.8.8: bytes=32 time=18ms TTL=117

Ping statistics for 8.8.8.8:
    Packets: Sent = 1, Received = 1, Lost = 0 (0% loss),
"""


def test_ping_target_parses_unix_latency(collector, monkeypatch):
    monkeypatch.setattr(collector.sys, "platform", "darwin")

    def fake_run(*args, **kwargs):
        return SimpleNamespace(returncode=0, stdout=UNIX_PING_OK, stderr="")

    with patch.object(collector.subprocess, "run", side_effect=fake_run):
        latency = collector.ping_target("8.8.8.8")

    assert latency == 14.532


def test_ping_target_parses_windows_latency(collector, monkeypatch):
    monkeypatch.setattr(collector.sys, "platform", "win32")

    def fake_run(*args, **kwargs):
        return SimpleNamespace(returncode=0, stdout=WINDOWS_PING_OK, stderr="")

    with patch.object(collector.subprocess, "run", side_effect=fake_run):
        latency = collector.ping_target("8.8.8.8")

    assert latency == 18.0


def test_ping_target_returns_none_on_failure(collector, monkeypatch):
    monkeypatch.setattr(collector.sys, "platform", "linux")

    def fake_run(*args, **kwargs):
        return SimpleNamespace(returncode=1, stdout="Request timeout", stderr="")

    with patch.object(collector.subprocess, "run", side_effect=fake_run):
        assert collector.ping_target("8.8.8.8") is None
