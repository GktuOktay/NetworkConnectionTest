# Setup guide (by platform)

NetConnection has four Compose services by default:

1. **TimescaleDB** (`db`)  
2. **Backend** (FastAPI)  
3. **Frontend** (Nginx + React)  
4. **Collector** (Python agent in Docker)

Dashboard: `http://localhost:3000` · API: `http://localhost:8000`

**Türkçe:** [../tr/SETUP.md](../tr/SETUP.md)

---

## Fresh install / reinstall

After `git clone` + `docker compose up -d --build` (or `./install.sh`):

| Expectation | Detail |
|---|---|
| Empty dashboard at first | Normal — no historical metrics yet |
| Collector comes online in ~1–2 min | Waits for backend healthcheck, then starts ping/sync |
| Charts fill gradually | First points within a few minutes; speedtests every ~30 min |
| Data survives restart | Docker volumes `pgdata` + `collector_data` |
| Wipe everything | `docker compose down -v` then `up` again (deletes DB + buffer) |

Do **not** run a host collector and the Compose collector at the same time on a fresh install.

---

## Modes

| Mode | Command / approach | When to use |
|---|---|---|
| **Full stack (recommended)** | `docker compose up -d --build` or `./install.sh` / `install.bat` | Easiest: all four services |
| **Local / dev** | Compose for `db`+`backend` (optional `frontend`); Vite + host collector | UI/API development |
| **Host collector (accurate)** | Stop Compose collector; run `collector/install_service.py` on the host | Best home-line ICMP evidence on Docker Desktop |

**ICMP note:** On Docker Desktop (macOS/Windows), the collector container measures via the VM/NAT path. For the most faithful ISP-facing evidence, use the host collector mode.

---

## Shared requirements

| Software | Notes |
|---|---|
| Docker Desktop (or Engine + Compose) | Compose v2: `docker compose` |
| Python 3.11+ | Only needed for host collector / local tests |
| Admin / sudo | Linux systemd host collector; Windows NSSM |

Default ports: UI `3000` · API `8000` · Postgres `5432`

Optional: copy `.env.example` → `.env`. See [SECURITY.md](SECURITY.md).

---

## Full stack (Compose)

```bash
# macOS / Linux
chmod +x install.sh && ./install.sh

# or
docker compose up -d --build
```

```bat
REM Windows
install.bat
```

Verify:

```bash
docker compose ps
# db, backend, frontend, collector should be running
open http://localhost:3000   # or browse manually
curl -s http://localhost:8000/api/system/status
```

UI language: use the **TR | EN** toggle in the header (stored in `localStorage`).

### Stop / remove

```bash
docker compose down          # keep volumes
docker compose down -v       # delete DB + collector buffer volumes
```

---

## Host collector (accurate measurement)

Keep the stack, replace only the collector:

```bash
docker compose stop collector
python3 -m pip install -r collector/requirements.txt
python3 collector/install_service.py   # Windows: python collector\install_service.py
```

Set host collector to reach the API at `http://localhost:8000` (default). Do not run host and container collectors at the same time.

### Service management

**macOS (LaunchAgent)**

```bash
launchctl list | grep internet.monitoring
launchctl unload ~/Library/LaunchAgents/com.internet.monitoring.collector.plist
launchctl load ~/Library/LaunchAgents/com.internet.monitoring.collector.plist
tail -f collector/collector.log
```

**Linux (systemd)**

```bash
sudo systemctl status internet-collector
sudo systemctl restart internet-collector
sudo journalctl -u internet-collector -f
```

**Windows (NSSM)** — after `install_service.py`:

```bat
nssm install InternetCollectorService "C:\Path\To\python.exe" "C:\Path\To\NetworkConnection\collector\collector.py"
nssm set InternetCollectorService AppDirectory "C:\Path\To\NetworkConnection\collector"
nssm set InternetCollectorService Start SERVICE_AUTO_START
nssm start InternetCollectorService
```

See also [nssm.cc](https://nssm.cc/release/nssm-2.24.zip).

---

## Local / development

```bash
# API + DB
docker compose up -d db backend

# Frontend (hot reload) — talks to http://localhost:8000
cd frontend
cp ../.env.example .env.local  # optional
# or: echo 'VITE_BACKEND_URL=http://localhost:8000' > .env.development
npm install
npm run dev
```

Collector in the foreground:

```bash
export BACKEND_URL=http://localhost:8000
export API_KEY=dev-api-key
python3 collector/collector.py
```

Production frontend build uses same-origin `/api` via Nginx when `VITE_BACKEND_URL` is empty (Compose default).

---

## Platform notes

### macOS

- Docker Desktop required for Compose.
- First speedtest may take several minutes.
- Prefer host collector for evidence-quality ICMP.

### Linux

- Docker Engine is enough (no Desktop).
- Container ICMP is often closer to host; still verify with `ping`.
- Firewall: keep `3000`/`8000` on localhost when possible.

### Windows

- Prefer WSL2 backend in Docker Desktop.
- Host collector needs NSSM for a Windows service.
- Firewall may prompt on first `ping` / Python run.

---

## Troubleshooting

| Symptom | Try |
|---|---|
| UI loads, no data | `docker compose logs -f collector backend` |
| Collector offline | Wait ~15s after start; check API key / `BACKEND_URL` |
| Charts empty | Aggregates need Timescale; ensure `db` is healthy |
| Dev UI cannot reach API | Set `VITE_BACKEND_URL=http://localhost:8000` |

Tests: [TESTING.md](TESTING.md) · Usage: [USAGE.md](USAGE.md)
