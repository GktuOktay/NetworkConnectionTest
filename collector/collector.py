import os
import sys
import time
import sqlite3
import subprocess
import re
import socket
import json
import threading
import requests
from datetime import datetime, timezone

# Configuration Defaults (can be updated via API sync).
# BACKEND_URL / API_KEY may be seeded from environment (Docker Compose).
CONFIG = {
    "BACKEND_URL": os.environ.get("BACKEND_URL", "http://localhost:8000"),
    "API_KEY": os.environ.get("API_KEY", "dev-api-key"),
    "PING_TARGETS": ["8.8.8.8", "1.1.1.1"],
    "PING_INTERVAL": 3.0,          # seconds
    "SPEEDTEST_INTERVAL": 1800.0,  # 30 minutes
    "DNS_INTERVAL": 300.0,        # 5 minutes
    "DISCONNECT_THRESHOLD": 3,     # consecutive failed pings to all targets
    "MAX_BUFFER_AGE_DAYS": 7,
    "COLLECTOR_ACTIVE": False,
    # all | allowlist | denylist — never deletes historical data; only gates new measurements
    "NETWORK_FILTER_MODE": "all",
    "NETWORK_FILTER_LIST": [],
}

DB_PATH = os.environ.get(
    "COLLECTOR_DB_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "collector.db"),
)

def apply_env_overrides():
    """Docker Compose / process env wins over local SQLite for connection settings."""
    if os.environ.get("BACKEND_URL"):
        CONFIG["BACKEND_URL"] = os.environ["BACKEND_URL"]
    if os.environ.get("API_KEY"):
        CONFIG["API_KEY"] = os.environ["API_KEY"]
    if os.environ.get("COLLECTOR_DB_PATH"):
        # path already applied at import via DB_PATH; keep for clarity
        pass

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_network_name():
    # 1. Try to get WiFi SSID on macOS
    try:
        process = subprocess.Popen(['/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport', '-I'], stdout=subprocess.PIPE)
        out, err = process.communicate()
        for line in out.decode('utf-8').split('\n'):
            if ' SSID' in line:
                ssid = line.split(':')[1].strip()
                if ssid:
                    return f"WiFi: {ssid}"
    except Exception:
        pass
    
    # 2. Try networksetup on macOS
    try:
        out = subprocess.check_output(["networksetup", "-getairportnetwork", "en0"]).decode("utf-8")
        if "Current Wi-Fi Network:" in out:
            ssid = out.split("Current Wi-Fi Network:")[1].strip()
            if ssid:
                return f"WiFi: {ssid}"
    except Exception:
        pass

    # 3. Linux: nmcli / iwgetid
    try:
        out = subprocess.check_output(
            ["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"],
            text=True,
            timeout=3,
        )
        for line in out.splitlines():
            if line.startswith("yes:"):
                ssid = line.split(":", 1)[1].strip()
                if ssid:
                    return f"WiFi: {ssid}"
    except Exception:
        pass
    try:
        out = subprocess.check_output(["iwgetid", "-r"], text=True, timeout=3).strip()
        if out:
            return f"WiFi: {out}"
    except Exception:
        pass

    # 4. Windows: netsh
    if sys.platform.lower().startswith("win"):
        try:
            out = subprocess.check_output(
                ["netsh", "wlan", "show", "interfaces"],
                text=True,
                timeout=5,
                errors="ignore",
            )
            for line in out.splitlines():
                if "SSID" in line and "BSSID" not in line:
                    ssid = line.split(":", 1)[1].strip()
                    if ssid:
                        return f"WiFi: {ssid}"
        except Exception:
            pass
        
    # 5. Fallback: get gateway IP and interface name (macOS/BSD)
    try:
        out = subprocess.check_output("route -n get default | grep interface", shell=True).decode("utf-8")
        if "interface:" in out:
            iface = out.split("interface:")[1].strip()
            return f"Ethernet ({iface})"
    except Exception:
        pass

    # 6. Linux default route interface
    try:
        out = subprocess.check_output(
            ["ip", "route", "show", "default"],
            text=True,
            timeout=3,
        )
        parts = out.split()
        if "dev" in parts:
            iface = parts[parts.index("dev") + 1]
            return f"Ethernet ({iface})"
    except Exception:
        pass
        
    return "Wired/Unknown"


def network_rule_matches(rule: str, network: str) -> bool:
    """Case-insensitive exact or substring match."""
    r = (rule or "").strip().lower()
    n = (network or "").strip().lower()
    if not r or not n:
        return False
    return r == n or r in n or n in r


def should_measure_on_network(network: str) -> bool:
    """
    Gate new measurements by network rules.
    Does not delete or rewrite historical data.
    """
    mode = CONFIG.get("NETWORK_FILTER_MODE", "all") or "all"
    rules = CONFIG.get("NETWORK_FILTER_LIST") or []
    if not isinstance(rules, list):
        rules = []

    if mode == "all":
        return True
    if mode == "allowlist":
        if not rules:
            return False
        return any(network_rule_matches(rule, network) for rule in rules)
    if mode == "denylist":
        if not rules:
            return True
        return not any(network_rule_matches(rule, network) for rule in rules)
    return True


def send_heartbeat(network_name: str, measuring: bool, pause_reason=None):
    try:
        headers = {"Authorization": f"Bearer {CONFIG['API_KEY']}"}
        requests.post(
            f"{CONFIG['BACKEND_URL']}/api/system/heartbeat",
            json={
                "network_name": network_name,
                "measuring": measuring,
                "pause_reason": pause_reason,
            },
            headers=headers,
            timeout=5,
        )
    except Exception:
        pass


def measurement_allowed():
    """Master switch + network filter. Returns (allowed, network, pause_reason)."""
    network = get_network_name()
    if not CONFIG.get("COLLECTOR_ACTIVE", False):
        return False, network, "stopped"
    if not should_measure_on_network(network):
        return False, network, "network_filter"
    return True, network, None

def init_db():
    with get_db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ping_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                target TEXT NOT NULL,
                latency_ms REAL,
                packet_lost INTEGER NOT NULL,
                jitter_ms REAL,
                network_name TEXT,
                synced INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS disconnect_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                duration_seconds INTEGER,
                traceroute_snapshot TEXT,
                network_name TEXT,
                synced INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS speedtests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                download_mbps REAL,
                upload_mbps REAL,
                ping_ms REAL,
                server_name TEXT,
                network_name TEXT,
                synced INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS dns_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                domain TEXT NOT NULL,
                resolve_time_ms REAL,
                success INTEGER NOT NULL,
                synced INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS config (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        # Run migrations on local SQLite just in case
        for table in ["ping_metrics", "disconnect_events", "speedtests"]:
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN network_name TEXT")
            except Exception:
                pass
        conn.commit()

# Load/Save Config
def load_config():
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for key, val in CONFIG.items():
            cursor.execute("SELECT value FROM config WHERE key = ?", (key,))
            row = cursor.fetchone()
            if row:
                try:
                    if isinstance(val, list):
                        CONFIG[key] = json.loads(row[0])
                    elif isinstance(val, bool):
                        CONFIG[key] = str(row[0]).lower() in ("true", "1", "yes")
                    elif isinstance(val, float):
                        CONFIG[key] = float(row[0])
                    elif isinstance(val, int):
                        CONFIG[key] = int(row[0])
                    else:
                        CONFIG[key] = row[0]
                except Exception:
                    pass
            else:
                cursor.execute("INSERT INTO config (key, value) VALUES (?, ?)", 
                               (key, json.dumps(val) if isinstance(val, list) else str(val)))
        conn.commit()

# Ping Parser
def ping_target(target):
    is_windows = sys.platform.lower().startswith("win")
    cmd = ["ping", "-n", "1", "-w", "2000", target] if is_windows else ["ping", "-c", "1", "-W", "2", target]
    
    start_time = time.time()
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=3.0)
        output = proc.stdout
        if proc.returncode == 0:
            # Parse latency
            # Windows: time=12ms or time<1ms
            # Unix: time=12.3 ms
            match = re.search(r"time[=<]([\d\.]+)\s*(ms)?", output, re.IGNORECASE)
            if match:
                return float(match.group(1))
            return (time.time() - start_time) * 1000.0
    except Exception:
        pass
    return None

def run_traceroute(target="8.8.8.8"):
    is_windows = sys.platform.lower().startswith("win")
    cmd = ["tracert", "-d", "-h", "15", "-w", "1000", target] if is_windows else ["traceroute", "-n", "-m", "15", "-q", "1", target]
    
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30.0)
        return proc.stdout
    except Exception as e:
        return f"Traceroute failed: {str(e)}"

# Metrics buffer writers
def log_ping(target, latency, packet_lost, jitter):
    with get_db_connection() as conn:
        conn.execute(
            "INSERT INTO ping_metrics (timestamp, target, latency_ms, packet_lost, jitter_ms, network_name) VALUES (?, ?, ?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), target, latency, int(packet_lost), jitter, get_network_name())
        )
        conn.commit()

def log_dns(domain, resolve_time, success):
    with get_db_connection() as conn:
        conn.execute(
            "INSERT INTO dns_metrics (timestamp, domain, resolve_time_ms, success) VALUES (?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), domain, resolve_time, int(success))
        )
        conn.commit()

def start_disconnect(started_at, traceroute_snapshot):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO disconnect_events (started_at, traceroute_snapshot, network_name) VALUES (?, ?, ?)",
            (started_at.isoformat(), traceroute_snapshot, get_network_name())
        )
        conn.commit()
        return cursor.lastrowid

def end_disconnect(event_id, ended_at, duration):
    with get_db_connection() as conn:
        conn.execute(
            "UPDATE disconnect_events SET ended_at = ?, duration_seconds = ?, synced = 0 WHERE id = ?",
            (ended_at.isoformat(), int(duration), event_id)
        )
        conn.commit()

def log_speedtest(download, upload, ping, server_name):
    with get_db_connection() as conn:
        conn.execute(
            "INSERT INTO speedtests (timestamp, download_mbps, upload_mbps, ping_ms, server_name, network_name) VALUES (?, ?, ?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), download, upload, ping, server_name, get_network_name())
        )
        conn.commit()

# Speedtest Thread Loop
def speedtest_loop():
    while True:
        allowed, network, pause_reason = measurement_allowed()
        if not allowed:
            send_heartbeat(network, False, pause_reason)
            time.sleep(5.0)
            continue
        try:
            # We run speedtest-cli via subprocess to avoid memory leak or library issues
            proc = subprocess.run([sys.executable, "-m", "speedtest", "--json"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=90.0)
            if proc.returncode == 0:
                data = json.loads(proc.stdout)
                download = data.get("download", 0) / 1_000_000.0  # bps to Mbps
                upload = data.get("upload", 0) / 1_000_000.0
                ping = data.get("ping", 0)
                server = data.get("server", {}).get("sponsor", "Unknown") + " (" + data.get("server", {}).get("name", "") + ")"
                log_speedtest(download, upload, ping, server)
                print(f"[{datetime.now().isoformat()}] Speedtest completed: Down={download:.2f} Mbps, Up={upload:.2f} Mbps")
            else:
                print(f"[{datetime.now().isoformat()}] Speedtest failed: {proc.stderr}")
        except Exception as e:
            print(f"[{datetime.now().isoformat()}] Speedtest exception: {e}")
        
        # Unbundled sleep to check for interval changes dynamically at runtime
        elapsed = 0
        while elapsed < CONFIG["SPEEDTEST_INTERVAL"]:
            allowed, _, _ = measurement_allowed()
            if not allowed:
                break
            time.sleep(1.0)
            elapsed += 1

# DNS Lookup Thread Loop
def dns_loop():
    domains = ["google.com", "cloudflare.com", "amazon.com"]
    while True:
        allowed, network, pause_reason = measurement_allowed()
        if not allowed:
            send_heartbeat(network, False, pause_reason)
            time.sleep(5.0)
            continue
        for domain in domains:
            start = time.time()
            try:
                socket.gethostbyname(domain)
                resolve_time = (time.time() - start) * 1000.0
                log_dns(domain, resolve_time, True)
            except Exception:
                log_dns(domain, None, False)
        time.sleep(CONFIG["DNS_INTERVAL"])

# API sync loop (offline buffer sync)
def sync_loop():
    while True:
        try:
            headers = {"Authorization": f"Bearer {CONFIG['API_KEY']}"}
            
            with get_db_connection() as conn:
                # 1. Sync Ping Metrics
                pings = conn.execute("SELECT * FROM ping_metrics WHERE synced = 0 LIMIT 100").fetchall()
                if pings:
                    payload = [dict(p) for p in pings]
                    res = requests.post(f"{CONFIG['BACKEND_URL']}/api/metrics/bulk", json=payload, headers=headers, timeout=10)
                    if res.status_code == 200:
                        ids = [p["id"] for p in pings]
                        conn.executemany("UPDATE ping_metrics SET synced = 1 WHERE id = ?", [(id_,) for id_ in ids])
                        conn.commit()

                # 2. Sync Disconnect Events
                events = conn.execute("SELECT * FROM disconnect_events WHERE synced = 0").fetchall()
                if events:
                    payload = [dict(e) for e in events]
                    res = requests.post(f"{CONFIG['BACKEND_URL']}/api/disconnects/bulk", json=payload, headers=headers, timeout=10)
                    if res.status_code == 200:
                        ids = [e["id"] for e in events]
                        conn.executemany("UPDATE disconnect_events SET synced = 1 WHERE id = ?", [(id_,) for id_ in ids])
                        conn.commit()

                # 3. Sync Speedtests
                speedtests = conn.execute("SELECT * FROM speedtests WHERE synced = 0").fetchall()
                if speedtests:
                    payload = [dict(s) for s in speedtests]
                    res = requests.post(f"{CONFIG['BACKEND_URL']}/api/speedtests/bulk", json=payload, headers=headers, timeout=10)
                    if res.status_code == 200:
                        ids = [s["id"] for s in speedtests]
                        conn.executemany("UPDATE speedtests SET synced = 1 WHERE id = ?", [(id_,) for id_ in ids])
                        conn.commit()

                # 4. Sync DNS
                dns = conn.execute("SELECT * FROM dns_metrics WHERE synced = 0 LIMIT 100").fetchall()
                if dns:
                    payload = [dict(d) for d in dns]
                    res = requests.post(f"{CONFIG['BACKEND_URL']}/api/dns/bulk", json=payload, headers=headers, timeout=10)
                    if res.status_code == 200:
                        ids = [d["id"] for d in dns]
                        conn.executemany("UPDATE dns_metrics SET synced = 1 WHERE id = ?", [(id_,) for id_ in ids])
                        conn.commit()
                        
                # Cleanup synced metrics older than MAX_BUFFER_AGE_DAYS to save disk space
                conn.execute(
                    "DELETE FROM ping_metrics WHERE synced = 1 AND timestamp < datetime('now', ?)",
                    (f"-{CONFIG['MAX_BUFFER_AGE_DAYS']} days",)
                )
                conn.execute(
                    "DELETE FROM dns_metrics WHERE synced = 1 AND timestamp < datetime('now', ?)",
                    (f"-{CONFIG['MAX_BUFFER_AGE_DAYS']} days",)
                )
                conn.commit()
                
                # 5. Sync Configuration from Backend
                try:
                    res_config = requests.get(f"{CONFIG['BACKEND_URL']}/api/system/config", headers=headers, timeout=5)
                    if res_config.status_code == 200:
                        backend_cfg = res_config.json()
                        with get_db_connection() as local_conn:
                            cursor = local_conn.cursor()
                            
                            # Ping Interval
                            if "PING_INTERVAL" in backend_cfg:
                                val = float(backend_cfg["PING_INTERVAL"])
                                if CONFIG["PING_INTERVAL"] != val:
                                    CONFIG["PING_INTERVAL"] = val
                                    cursor.execute("INSERT OR REPLACE INTO config (key, value) VALUES ('PING_INTERVAL', ?)", (str(val),))
                                    print(f"[{datetime.now().isoformat()}] Config updated PING_INTERVAL={val}")
                            
                            # Ping Targets
                            if "PING_TARGETS" in backend_cfg:
                                val = backend_cfg["PING_TARGETS"]
                                if CONFIG["PING_TARGETS"] != val:
                                    CONFIG["PING_TARGETS"] = val
                                    cursor.execute("INSERT OR REPLACE INTO config (key, value) VALUES ('PING_TARGETS', ?)", (json.dumps(val),))
                                    print(f"[{datetime.now().isoformat()}] Config updated PING_TARGETS={val}")
                                    
                            # Speedtest Interval
                            if "SPEEDTEST_INTERVAL" in backend_cfg:
                                val = float(backend_cfg["SPEEDTEST_INTERVAL"])
                                if CONFIG["SPEEDTEST_INTERVAL"] != val:
                                    CONFIG["SPEEDTEST_INTERVAL"] = val
                                    cursor.execute("INSERT OR REPLACE INTO config (key, value) VALUES ('SPEEDTEST_INTERVAL', ?)", (str(val),))
                                    print(f"[{datetime.now().isoformat()}] Config updated SPEEDTEST_INTERVAL={val}")
                                    
                            # Disconnect Threshold
                            if "DISCONNECT_THRESHOLD" in backend_cfg:
                                val = int(backend_cfg["DISCONNECT_THRESHOLD"])
                                if CONFIG["DISCONNECT_THRESHOLD"] != val:
                                    CONFIG["DISCONNECT_THRESHOLD"] = val
                                    cursor.execute("INSERT OR REPLACE INTO config (key, value) VALUES ('DISCONNECT_THRESHOLD', ?)", (str(val),))
                                    print(f"[{datetime.now().isoformat()}] Config updated DISCONNECT_THRESHOLD={val}")
                                    
                            # Collector Active Status
                            if "COLLECTOR_ACTIVE" in backend_cfg:
                                val = bool(backend_cfg["COLLECTOR_ACTIVE"])
                                if CONFIG.get("COLLECTOR_ACTIVE") != val:
                                    CONFIG["COLLECTOR_ACTIVE"] = val
                                    cursor.execute("INSERT OR REPLACE INTO config (key, value) VALUES ('COLLECTOR_ACTIVE', ?)", (str(val),))
                                    print(f"[{datetime.now().isoformat()}] Config updated COLLECTOR_ACTIVE={val}")

                            if "NETWORK_FILTER_MODE" in backend_cfg:
                                val = str(backend_cfg["NETWORK_FILTER_MODE"])
                                if CONFIG.get("NETWORK_FILTER_MODE") != val:
                                    CONFIG["NETWORK_FILTER_MODE"] = val
                                    cursor.execute(
                                        "INSERT OR REPLACE INTO config (key, value) VALUES ('NETWORK_FILTER_MODE', ?)",
                                        (val,),
                                    )
                                    print(f"[{datetime.now().isoformat()}] Config updated NETWORK_FILTER_MODE={val}")

                            if "NETWORK_FILTER_LIST" in backend_cfg:
                                val = backend_cfg["NETWORK_FILTER_LIST"]
                                if CONFIG.get("NETWORK_FILTER_LIST") != val:
                                    CONFIG["NETWORK_FILTER_LIST"] = val
                                    cursor.execute(
                                        "INSERT OR REPLACE INTO config (key, value) VALUES ('NETWORK_FILTER_LIST', ?)",
                                        (json.dumps(val),),
                                    )
                                    print(f"[{datetime.now().isoformat()}] Config updated NETWORK_FILTER_LIST={val}")
                                    
                            local_conn.commit()
                except Exception:
                    pass
                
        except Exception as e:
            # Exponential backoff is handled naturally by the loop sleep time
            pass
        
        time.sleep(10.0)

# Main Collector Ping Loop
def main():
    load_config()
    apply_env_overrides()
    print("Data Collector started.")
    print(f"Backend URL: {CONFIG['BACKEND_URL']}")
    
    # Start background threads
    threading.Thread(target=speedtest_loop, daemon=True).start()
    threading.Thread(target=dns_loop, daemon=True).start()
    threading.Thread(target=sync_loop, daemon=True).start()
    
    latency_history = {target: [] for target in CONFIG["PING_TARGETS"]}
    consecutive_failures = 0
    disconnect_id = None
    disconnect_start_time = None
    
    while True:
        allowed, network, pause_reason = measurement_allowed()
        if not allowed:
            consecutive_failures = 0
            disconnect_id = None
            disconnect_start_time = None
            send_heartbeat(network, False, pause_reason)
            time.sleep(2.0)
            continue

        send_heartbeat(network, True, None)
            
        loop_start = time.time()
        
        # Check all targets
        ping_results = {}
        all_failed = True
        
        for target in CONFIG["PING_TARGETS"]:
            if target not in latency_history:
                latency_history[target] = []
            lat = ping_target(target)
            if lat is not None:
                all_failed = False
                # Keep history size at 10 for jitter std-dev
                history = latency_history[target]
                history.append(lat)
                if len(history) > 10:
                    history.pop(0)
                # Calculate jitter (standard deviation of last 10)
                mean = sum(history) / len(history)
                variance = sum((x - mean) ** 2 for x in history) / len(history)
                jitter = variance ** 0.5
                
                log_ping(target, lat, False, jitter)
                ping_results[target] = lat
            else:
                log_ping(target, None, True, None)
                ping_results[target] = None
        
        # Connection status tracking
        if all_failed:
            consecutive_failures += 1
            if consecutive_failures == CONFIG["DISCONNECT_THRESHOLD"] and disconnect_id is None:
                # Connection dropped
                disconnect_start_time = datetime.now(timezone.utc)
                print(f"[{disconnect_start_time.isoformat()}] Connection dropped detected! Recording start immediately...")
                
                # Save start event instantly to avoid race condition with recovery
                disconnect_id = start_disconnect(disconnect_start_time, None)
                
                # Run traceroute asynchronously in background and update the row afterwards
                def async_trace(id_):
                    trace = run_traceroute()
                    with get_db_connection() as conn:
                        conn.execute("UPDATE disconnect_events SET traceroute_snapshot = ?, synced = 0 WHERE id = ?", (trace, id_))
                        conn.commit()
                
                threading.Thread(target=async_trace, args=(disconnect_id,), daemon=True).start()
        else:
            if consecutive_failures >= CONFIG["DISCONNECT_THRESHOLD"] and disconnect_start_time is not None:
                # Connection recovered
                ended_at = datetime.now(timezone.utc)
                duration = (ended_at - disconnect_start_time).total_seconds()
                print(f"[{ended_at.isoformat()}] Connection recovered! Disconnected for {duration:.1f}s")
                
                # disconnect_id is guaranteed to be set since it was written instantly
                if disconnect_id is not None:
                    end_disconnect(disconnect_id, ended_at, duration)
                
                disconnect_id = None
                disconnect_start_time = None
            consecutive_failures = 0

        # Maintain constant interval (account for ping execution time)
        elapsed = time.time() - loop_start
        # If we are experiencing failures or are currently disconnected, ping every 1 second
        current_interval = 1.0 if (all_failed or disconnect_start_time is not None) else CONFIG["PING_INTERVAL"]
        sleep_time = max(0.1, current_interval - elapsed)
        time.sleep(sleep_time)

if __name__ == "__main__":
    main()
