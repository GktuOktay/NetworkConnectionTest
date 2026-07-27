# Kurulum kılavuzu (platformlara göre)

Varsayılan olarak dört Compose servisi ayağa kalkar:

1. **TimescaleDB** (`db`)  
2. **Backend** (FastAPI)  
3. **Frontend** (Nginx + React)  
4. **Collector** (Docker içindeki Python ajan)

Panel: `http://localhost:3000` · API: `http://localhost:8000`

**English:** [../en/SETUP.md](../en/SETUP.md)

---

## Taze kurulum / yeniden kurulum

`git clone` + `docker compose up -d --build` (veya `./install.sh`) sonrası:

| Beklenti | Açıklama |
|---|---|
| İlk açılışta boş panel | Normal — henüz geçmiş metrik yok |
| Collector ~1–2 dk’da online | Backend healthcheck bitince ping/sync başlar |
| Grafikler yavaş dolar | İlk noktalar birkaç dakikada; speedtest ~30 dk’da bir |
| Restart’ta veri kalır | Volume: `pgdata` + `collector_data` |
| Sıfırdan başlamak | `docker compose down -v` sonra tekrar `up` (DB + buffer silinir) |

Taze kurulumda host collector ile Compose collector’ı **aynı anda** çalıştırmayın.

---

## Modlar

| Mod | Nasıl | Ne zaman |
|---|---|---|
| **Tam yığın (önerilen)** | `docker compose up -d --build` veya `./install.sh` / `install.bat` | En kolay: dört servis birlikte |
| **Yerel / geliştirme** | `db`+`backend` Compose; Vite + host collector | UI/API geliştirirken |
| **Host collector (doğru ölçüm)** | Compose collector’ı durdur; `install_service.py` host’ta | Docker Desktop’ta en doğru ev-hat ICMP |

**ICMP notu:** Docker Desktop (macOS/Windows) üzerinde container ölçümü VM/NAT üzerinden gider. Operatöre kanıt için host collector tercih edin.

---

## Ortak gereksinimler

| Yazılım | Not |
|---|---|
| Docker Desktop / Engine + Compose | `docker compose` |
| Python 3.11+ | Host collector ve yerel testler için |
| Yönetici / sudo | Linux systemd; Windows NSSM |

Portlar: UI `3000` · API `8000` · Postgres `5432`

Opsiyonel: `.env.example` → `.env`. [SECURITY.md](SECURITY.md)

---

## Tam yığın (Compose)

```bash
# macOS / Linux
chmod +x install.sh && ./install.sh

# veya
docker compose up -d --build
```

```bat
REM Windows
install.bat
```

Doğrulama:

```bash
docker compose ps
curl -s http://localhost:8000/api/system/status
```

Arayüz dili: başlıktaki **TR | EN** ( `localStorage` ).

### Kaldırma

```bash
docker compose down
docker compose down -v
```

---

## Host collector (doğru ölçüm)

```bash
docker compose stop collector
python3 -m pip install -r collector/requirements.txt
python3 collector/install_service.py   # Windows: python collector\install_service.py
```

Host collector varsayılan `http://localhost:8000` kullanır. Container ve host collector’ı aynı anda çalıştırmayın.

### Servis yönetimi

**macOS**

```bash
launchctl list | grep internet.monitoring
launchctl unload ~/Library/LaunchAgents/com.internet.monitoring.collector.plist
launchctl load ~/Library/LaunchAgents/com.internet.monitoring.collector.plist
tail -f collector/collector.log
```

**Linux**

```bash
sudo systemctl status internet-collector
sudo systemctl restart internet-collector
sudo journalctl -u internet-collector -f
```

**Windows (NSSM)** — `install_service.py` sonrası:

```bat
nssm install InternetCollectorService "C:\Path\To\python.exe" "C:\Path\To\NetworkConnection\collector\collector.py"
nssm set InternetCollectorService AppDirectory "C:\Path\To\NetworkConnection\collector"
nssm set InternetCollectorService Start SERVICE_AUTO_START
nssm start InternetCollectorService
```

---

## Yerel / geliştirme

```bash
docker compose up -d db backend

cd frontend
npm install
npm run dev
# Vite varsayılan: http://localhost:8000
```

Collector ön planda:

```bash
export BACKEND_URL=http://localhost:8000
export API_KEY=dev-api-key
python3 collector/collector.py
```

Compose’daki production frontend, boş `VITE_BACKEND_URL` ile aynı origin `/api` (Nginx proxy) kullanır.

---

## Platform notları

### macOS

- Compose için Docker Desktop.
- Kanıt kalitesi için host collector önerilir.

### Linux

- Docker Engine yeter.
- Firewall’da `3000`/`8000` mümkünse localhost.

### Windows

- Docker Desktop + WSL2.
- Host servis için NSSM.

---

## Sorun giderme

| Belirti | Deneyin |
|---|---|
| Panel var, veri yok | `docker compose logs -f collector backend` |
| Collector offline | ~15 sn bekleyin; `BACKEND_URL` / API key |
| Grafik boş | `db` healthy mi bakın |
| Dev UI API’ye gidemiyor | `VITE_BACKEND_URL=http://localhost:8000` |

Testler: [TESTING.md](TESTING.md) · Kullanım: [USAGE.md](USAGE.md)
