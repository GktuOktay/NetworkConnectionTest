# Usage guide

Dashboard: **http://localhost:3000**

Language: use the **TR | EN** toggle in the header (saved in `localStorage` as `netconnection.lang`). Default is Turkish.

The tabs are:

1. Dashboard  
2. Disconnect events (*Kopma Olayları*)  
3. Speed tests (*Hız Testleri*)  
4. System settings (*Sistem Ayarları*)  

**Türkçe:** [../tr/USAGE.md](../tr/USAGE.md)

---

## 1. Dashboard

- **Collector status:** Online if last heartbeat is within ~15 seconds.
- **Network name:** Wi‑Fi SSID when available (`WiFi: …`).
- **Latency / jitter charts:** `minutely` · `hourly` · `daily` · `weekly`.
- **Daily timeline:** Hourly buckets for the selected day.
- **PDF report:** ISP-oriented report with Unicode fonts (`?lang=tr|en`).
- **Excel export:** Full raw dataset as multi-sheet `.xlsx` (Summary, Ping, Disconnects, Speedtests, DNS).

Charts may be empty for a few minutes after first install.

---

## 2. Disconnect events

After consecutive all-target ping failures (default **3**), a disconnect row is stored:

- Start time / duration  
- Network name  
- Expandable **traceroute** snapshot (home vs upstream hop)

Traceroute runs toward `8.8.8.8` by default at disconnect time.

---

## 3. Speed tests

The collector runs `speedtest-cli` periodically (default **30 minutes**):

- Download / upload Mbps and ping  
- Server name  
- History table + chart  

The first test can be slow; it runs in the background.

---

## 4. System settings

Persisted via `/api/system/config`; the collector pulls them on sync.

| Setting | Meaning | Typical value |
|---|---|---|
| Committed speed | Plan Mbps for the report | e.g. `100` |
| Ping targets | ICMP targets | `8.8.8.8`, `1.1.1.1` |
| Ping interval | Seconds | `3` |
| Speedtest interval | Seconds | `1800` |
| Disconnect threshold | Failed rounds | `3` |
| Collector active | Global start/stop | on / off |
| Network filter mode | `all` · `allowlist` · `denylist` | `all` |
| Network filter list | SSID / network names | e.g. `WiFi: Home` |

**Network rules:** historical metrics are never deleted. On a non-matching network the collector pauses *new* measurements, keeps heartbeats, and resumes when you return to an allowed network (or change the rules). Use header **Start/Stop** for a global pause.

On each new browser session a startup dialog asks whether to begin scanning after confirming the detected network.

Wait one sync cycle (seconds to tens of seconds) after saving.

> Defaults in `collector/collector.py` apply mainly to first boot / local SQLite. Prefer the Settings UI for lasting changes.

---

## ISP report

The dashboard PDF includes summary metrics, committed-speed comparison, disconnects, and tables (ReportLab). Gathering a few days of data before filing a ticket improves evidence quality.

---

## Collector behavior

| Metric | Default cadence |
|---|---|
| Ping / jitter / loss | ~3s (~1s during outage) |
| DNS resolve | ~5 min |
| Speedtest | ~30 min |
| Backend sync | ~10s |
| Local buffer | `collector/collector.db` (offline-first, ~7 days) |

---

## Try the API

```bash
curl -s http://localhost:8000/api/system/status | jq
curl -s http://localhost:8000/api/system/config | jq

curl -s -X POST http://localhost:8000/api/metrics/bulk \
  -H "Authorization: Bearer dev-api-key" \
  -H "Content-Type: application/json" \
  -d '[]'
```

Dashboard GET endpoints are unauthenticated — keep them on a trusted local network.

---

## Troubleshooting

| Symptom | What to try |
|---|---|
| UI won’t load | `docker compose ps` / `docker compose logs frontend` |
| Collector offline | Check the OS service; run `python3 collector/collector.py` in foreground |
| Empty charts | Wait a few minutes; confirm ping targets are reachable |
| No speedtests | Run `python -m speedtest --json` on the host |
| No Windows service | Register with NSSM — [SETUP.md](SETUP.md#windows) |
| POST 401 | Bearer token must match `dev-api-key` (unless you changed code) |

---

## Developer notes

- Frontend API base URL is hardcoded: `http://localhost:8000` (`frontend/src/App.tsx`).
- Collector does not read env vars for `BACKEND_URL` / `API_KEY`.
- Design notes (Turkish): `internet-izleme-sistemi-proje-plani.md` — some planned items may not match the code yet.
