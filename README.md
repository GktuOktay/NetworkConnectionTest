# NetworkConnectionTest

**[English](#english)** · **[Türkçe](#türkçe)**

Open-source **home internet quality monitor**: latency, jitter, packet loss, disconnects, DNS, and speed — logged 24/7 so you can hand your ISP evidence instead of “it feels laggy.”


|               |                                                                |
| ------------- | -------------------------------------------------------------- |
| **Dashboard** | [http://localhost:3000](http://localhost:3000)                 |
| **API**       | [http://localhost:8000](http://localhost:8000)                 |
| **License**   | [MIT](LICENSE)                                                 |
| **Setup**     | [English](docs/en/SETUP.md) · [Türkçe](docs/tr/SETUP.md)       |
| **Usage**     | [English](docs/en/USAGE.md) · [Türkçe](docs/tr/USAGE.md)       |
| **Security**  | [English](docs/en/SECURITY.md) · [Türkçe](docs/tr/SECURITY.md) |
| **Testing**   | [English](docs/en/TESTING.md) · [Türkçe](docs/tr/TESTING.md)   |


```
┌──────────────────┐      ┌─────────────────────┐      ┌─────────────────┐
│  Data Collector  │ HTTP │  Backend (FastAPI)  │ REST │  React Dashboard │
│  Compose or host │─────▶│  + TimescaleDB      │◀─────│  TR | EN UI      │
│                  │      │  Docker :8000       │      │  Nginx :3000     │
└──────────────────┘      └─────────────────────┘      └─────────────────┘
```

---



## English



### Why this exists

ISP support often runs a short speed test and closes the ticket. Gaming lag, evening congestion, and brief drops rarely show up in that window. NetConnection runs in the background on a home PC, stores time-stamped metrics, auto-captures **traceroute on disconnect**, and exports a **PDF report** you can send to your provider.

**What you get**

- Continuous ICMP ping (default `8.8.8.8`, `1.1.1.1`) with latency, jitter, and loss
- Disconnect detection + automatic traceroute snapshot
- Periodic download/upload speed tests
- DNS resolve timing
- Offline-first local SQLite buffer (sync when the link returns)
- **TR | EN** dashboard (header toggle) + Turkish PDF report
- One-command Docker Compose stack: **db + backend + frontend + collector**



### Features (product)


| Area           | Behavior                                                                             |
| -------------- | ------------------------------------------------------------------------------------ |
| Live dashboard | Collector online status, current network name (Wi‑Fi SSID when available), charts    |
| Time ranges    | minutely · hourly · daily · weekly aggregates                                        |
| Disconnects    | Duration, network name, expandable traceroute                                        |
| Speed history  | Mbps down/up, ping, server name                                                      |
| Settings       | Ping targets, intervals, disconnect threshold, committed plan speed, pause collector |
| Language       | TR / EN UI toggle (persisted in the browser)                                         |
| Reports        | Downloadable PDF (`internet_izleme_raporu.pdf`)                                      |




### Quick start

**Requirements:** [Docker Desktop](https://www.docker.com/products/docker-desktop) (or Engine + Compose)

```bash
# macOS / Linux
chmod +x install.sh && ./install.sh

# Windows (CMD / PowerShell)
install.bat

# or directly
docker compose up -d --build
```

Then open **[http://localhost:3000](http://localhost:3000)** (db + backend + frontend + collector).

UI language: **TR | EN** in the header. Modes (Compose / local / host collector): [docs/en/SETUP.md](docs/en/SETUP.md). Usage: [docs/en/USAGE.md](docs/en/USAGE.md). Tests: [docs/en/TESTING.md](docs/en/TESTING.md).

### Manual install

```bash
cp .env.example .env          # optional
docker compose up -d --build  # full stack
```

For more accurate home-line ICMP on Docker Desktop:

```bash
docker compose stop collector
python3 -m pip install -r collector/requirements.txt
python3 collector/install_service.py   # Windows: python collector\install_service.py
```

### Tech stack


| Layer     | Stack                                                                                            |
| --------- | ------------------------------------------------------------------------------------------------ |
| Collector | Python 3.11+, `requests`, `speedtest-cli`, host `ping` / traceroute, SQLite buffer               |
| Backend   | FastAPI, SQLAlchemy, TimescaleDB (hypertables + continuous aggregates), ReportLab PDF            |
| Frontend  | React 19, TypeScript, Vite 8, Recharts, Lucide                                                   |
| Ops       | Docker Compose, `install.sh` / `install.bat`, launchd (macOS) · systemd (Linux) · NSSM (Windows) |




### Architecture & data flow

1. Collector measures on the **host** (ICMP must leave the real home link, not only a container network).
2. Rows land in `collector/collector.db`, then POST in bulk to `/api/*/bulk` every ~10s (`Authorization: Bearer <API_KEY>`).
3. Backend stores time-series in TimescaleDB and serves aggregates + PDF.
4. Browser talks to `http://localhost:8000` (hardcoded in `frontend/src/App.tsx`).

**Default ports:** UI `3000` · API `8000` · Postgres `5432`

**Default collector cadence**


| Metric                                             | Interval                          |
| -------------------------------------------------- | --------------------------------- |
| Ping / jitter / loss                               | ~~3s (~~1s during outage)         |
| DNS (`google.com`, `cloudflare.com`, `amazon.com`) | ~5 min                            |
| Speedtest                                          | ~30 min                           |
| Disconnect threshold                               | 3 consecutive all-target failures |
| Local buffer retention                             | ~7 days                           |




### API surface (summary)


| Method   | Path                                                                                  | Auth    |
| -------- | ------------------------------------------------------------------------------------- | ------- |
| POST     | `/api/metrics/bulk`, `/api/disconnects/bulk`, `/api/speedtests/bulk`, `/api/dns/bulk` | API key |
| GET      | `/api/metrics/aggregate`, `/api/disconnects`, `/api/speedtests`, …                    | none    |
| GET/POST | `/api/system/config`, `/api/system/status`, `/api/system/timeline`                    | none    |
| GET      | `/api/report/generate`                                                                | none    |




### Repository layout

```
├── backend/                 # FastAPI app + tests/
├── collector/               # agent (+ Docker) + tests/
├── frontend/                # React dashboard (TR/EN)
├── docs/en · docs/tr        # setup, usage, security, testing
├── docker-compose.yml       # db + backend + frontend + collector
├── install.sh / install.bat
├── run_tests.sh
└── .env.example
```



### Configuration notes

- Compose reads `.env` (`POSTGRES_*`, `DATABASE_URL`, `API_KEY`).
- **Today:** `backend/app/main.py` still hardcodes `API_KEY = "dev-api-key"` — changing compose alone does not change auth.
- Collector does **not** read env vars; defaults live in `collector.py` / local SQLite; UI settings sync via `/api/system/config`.



### Security (short)

Built for **localhost / trusted home use**. Defaults: DB `postgres`/`postgres`, API key `dev-api-key`, open CORS, unauthenticated GETs. Do not expose ports to the internet without hardening — read [docs/en/SECURITY.md](docs/en/SECURITY.md).

Never commit `collector.db`, `*.log`, or `.env` (Wi‑Fi SSIDs and home paths can appear in runtime data).

### Development (local)

```bash
docker compose up -d db backend
cd frontend && npm install && npm run dev
# Vite defaults to http://localhost:8000

export BACKEND_URL=http://localhost:8000 API_KEY=dev-api-key
python3 collector/collector.py
```

### Running tests (local)

Details: [docs/en/TESTING.md](docs/en/TESTING.md). No Docker/TimescaleDB required.

```bash
./run_tests.sh
```

### Contributing & license

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under [MIT](LICENSE).

---



## Türkçe



### Neden var?

Operatör desteği çoğu zaman kısa bir hız testi yapıp kaydı kapatır. Oyun lag’i, akşam yoğunluğu ve kısa kopmalar bu pencerede görünmez. NetConnection ev bilgisayarında arka planda çalışır, zaman damgalı metrik tutar, **kopmada otomatik traceroute** alır ve sağlayıcıya iletebileceğiniz bir **PDF rapor** üretir.

**Ne sunar?**

- Sürekli ICMP ping (varsayılan `8.8.8.8`, `1.1.1.1`) — gecikme, jitter, kayıp
- Kopma tespiti + traceroute anlığı
- Periyodik indirme/yükleme hız testi
- DNS çözümleme süresi
- Offline-first SQLite buffer (bağlantı gelince sync)
- **TR | EN** panel (başlıkta dil seçimi) + Türkçe PDF
- Tek komutluk Compose: **db + backend + frontend + collector**



### Özellikler (ürün)


| Alan             | Davranış                                                            |
| ---------------- | ------------------------------------------------------------------- |
| Canlı panel      | Collector online, ağ adı (mümkünse Wi‑Fi SSID), grafikler           |
| Zaman aralıkları | minutely · hourly · daily · weekly                                  |
| Kopmalar         | Süre, ağ adı, traceroute                                            |
| Hız geçmişi      | Mbps down/up, ping, sunucu                                          |
| Ayarlar          | Hedefler, aralıklar, eşik, taahhüt edilen hız, collector duraklatma |
| Dil              | TR / EN panel seçici                                                |
| Rapor            | PDF indirme (`internet_izleme_raporu.pdf`)                          |




### Hızlı başlangıç

**Gereksinimler:** [Docker Desktop](https://www.docker.com/products/docker-desktop)

```bash
chmod +x install.sh && ./install.sh
# veya: docker compose up -d --build
```

Panel: **[http://localhost:3000](http://localhost:3000)** (dört servis). Dil: **TR | EN**. Detay: [docs/tr/SETUP.md](docs/tr/SETUP.md) · Testler: [docs/tr/TESTING.md](docs/tr/TESTING.md).

### Manuel kurulum

```bash
cp .env.example .env          # isteğe bağlı
docker compose up -d --build
```

Daha doğru ICMP için host collector:

```bash
docker compose stop collector
python3 -m pip install -r collector/requirements.txt
python3 collector/install_service.py
```

### Teknik yığın


| Katman    | Teknoloji                                                                   |
| --------- | --------------------------------------------------------------------------- |
| Collector | Python 3.11+, `requests`, `speedtest-cli`, host `ping` / traceroute, SQLite |
| Backend   | FastAPI, SQLAlchemy, TimescaleDB, ReportLab                                 |
| Frontend  | React 19, TypeScript, Vite 8, Recharts, Lucide                              |
| Ops       | Docker Compose, install script’leri, launchd / systemd / NSSM               |




### Mimari

1. Collector ölçümü **host** üzerinde yapar (ev hattından gerçek ICMP).
2. Veri önce `collector/collector.db`’ye yazılır, ~10 sn’de bir `/api/*/bulk` ile gönderilir.
3. Backend TimescaleDB’de saklar, agregasyon ve PDF üretir.
4. Tarayıcı `http://localhost:8000` adresine bağlanır (`frontend/src/App.tsx`).

**Portlar:** UI `3000` · API `8000` · Postgres `5432`

### Güvenlik (kısa)

**Yerel / güvenilir ev kullanımı** içindir. Varsayılanlar zayıftır; portları internete açmadan [docs/tr/SECURITY.md](docs/tr/SECURITY.md) okuyun. `collector.db`, log ve `.env` commit edilmemeli.

### Geliştirme (yerel)

```bash
docker compose up -d db backend
cd frontend && npm install && npm run dev
python3 collector/collector.py
```

### Testler (yerel)

Ayrıntı: [docs/tr/TESTING.md](docs/tr/TESTING.md).

```bash
./run_tests.sh
```

### Katkı ve lisans

[CONTRIBUTING.md](CONTRIBUTING.md) · [MIT](LICENSE)
