# Setup guide (by platform)

NetConnection has three parts:

1. **Docker:** TimescaleDB + Backend + Frontend  
2. **Collector:** Python service running continuously on the home PC  
3. **Browser:** `http://localhost:3000`

The collector must run on the **host** so ICMP reflects the real home link (not only a container network).

**Türkçe:** [../tr/SETUP.md](../tr/SETUP.md)

---

## Shared requirements

| Software | Notes |
|---|---|
| Docker Desktop (or Engine + Compose) | Compose v2: `docker compose` |
| Python 3.11+ | Collector (`python` on Windows, `python3` on Unix) |
| Admin / sudo | Linux systemd install; Windows NSSM service |

Default ports:

| Service | Port |
|---|---|
| Dashboard | `3000` |
| API | `8000` |
| PostgreSQL / TimescaleDB | `5432` |

Optional: copy `.env.example` → `.env`. See [SECURITY.md](SECURITY.md).

---

## macOS

### One command

```bash
chmod +x install.sh
./install.sh
```

Starts Docker, installs pip deps, and writes a **LaunchAgent**:

- Plist: `~/Library/LaunchAgents/com.internet.monitoring.collector.plist`
- Label: `com.internet.monitoring.collector`
- Logs: `collector/collector.log`, `collector/collector_error.log`

### Manual

```bash
docker compose up -d --build
python3 -m pip install -r collector/requirements.txt
python3 collector/install_service.py
```

### Service management

```bash
launchctl list | grep internet.monitoring

launchctl unload ~/Library/LaunchAgents/com.internet.monitoring.collector.plist
launchctl load ~/Library/LaunchAgents/com.internet.monitoring.collector.plist

tail -f collector/collector.log
```

### Notes

- The first speedtest may take several minutes.
- Grant Terminal/Python network access if macOS prompts you.
- With Homebrew Python, ensure LaunchAgent uses the same binary as `which python3`.

---

## Linux

### One command

```bash
chmod +x install.sh
./install.sh
```

Installs a **systemd** unit (requires `sudo`):

- Unit: `/etc/systemd/system/internet-collector.service`
- `Restart=always`

### Manual

```bash
docker compose up -d --build
python3 -m pip install -r collector/requirements.txt
python3 collector/install_service.py
```

### Service management

```bash
sudo systemctl status internet-collector
sudo systemctl restart internet-collector
sudo systemctl stop internet-collector
sudo journalctl -u internet-collector -f
```

### Notes

- On headless hosts, Docker Engine is enough (Desktop not required).
- Some distros need ICMP privileges (`ping` setuid or `CAP_NET_RAW`). If `ping -c 1 8.8.8.8` works, you are usually fine.
- Prefer keeping `3000` / `8000` bound to localhost only.

---

## Windows

### One command

```bat
install.bat
```

Starts Docker and installs dependencies. Full automatic Windows service install is **not** included; `install_service.py` prints NSSM instructions and may generate `collector\register_win_service.bat`.

### Manual Docker

```bat
docker compose up -d --build
python -m pip install -r collector\requirements.txt
python collector\install_service.py
```

### Register the collector with NSSM

1. Download [NSSM 2.24](https://nssm.cc/release/nssm-2.24.zip) and put `nssm.exe` on PATH (or a known folder).
2. In an **Administrator** CMD (adjust paths):

```bat
nssm install InternetCollectorService "C:\Path\To\python.exe" "C:\Path\To\NetworkConnection\collector\collector.py"
nssm set InternetCollectorService AppDirectory "C:\Path\To\NetworkConnection\collector"
nssm set InternetCollectorService Start SERVICE_AUTO_START
nssm start InternetCollectorService
```

### Service management

```bat
nssm status InternetCollectorService
nssm restart InternetCollectorService
nssm stop InternetCollectorService
```

### Notes

- Prefer the **WSL2** backend in Docker Desktop.
- Windows Firewall may prompt on first `ping` / Python run.
- If you use `py -3.11`, point NSSM at that interpreter.

---

## Verify

1. `docker compose ps` — services running / healthy  
2. Browser: http://localhost:3000  
3. API: http://localhost:8000/api/system/status  
4. Within a few minutes, latency charts should fill and the collector should show **online**

If the collector is down:

```bash
# macOS / Linux — foreground smoke test
python3 collector/collector.py

docker compose logs -f backend
```

---

## Uninstall

```bash
docker compose down          # stop containers
docker compose down -v       # also delete TimescaleDB volume
```

**macOS**

```bash
launchctl unload ~/Library/LaunchAgents/com.internet.monitoring.collector.plist
rm ~/Library/LaunchAgents/com.internet.monitoring.collector.plist
```

**Linux**

```bash
sudo systemctl disable --now internet-collector
sudo rm /etc/systemd/system/internet-collector.service
sudo systemctl daemon-reload
```

**Windows**

```bat
nssm stop InternetCollectorService
nssm remove InternetCollectorService confirm
```

Local buffer: `collector/collector.db` (gitignored; delete optionally).
