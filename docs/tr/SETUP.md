# Kurulum kılavuzu (platformlara göre)

NetConnection üç parçadan oluşur:

1. **Docker:** TimescaleDB + Backend + Frontend  
2. **Collector:** Ev bilgisayarında sürekli çalışan Python servisi  
3. **Tarayıcı:** `http://localhost:3000`

ICMP ping için collector’ın host’ta çalışması gerekir (Docker ağı içinden anlamlı ev-hat ölçümü yapılamaz).

**English:** [../en/SETUP.md](../en/SETUP.md)

---

## Ortak gereksinimler

| Yazılım | Not |
|---|---|
| Docker Desktop (veya Docker Engine + Compose) | v2 `docker compose` |
| Python 3.11+ | Collector için (Windows’ta `python`, Unix’te `python3`) |
| Yönetici / sudo | Linux systemd kurulumu; Windows NSSM servis kaydı |

Portlar (varsayılan):

| Servis | Port |
|---|---|
| Dashboard | `3000` |
| API | `8000` |
| PostgreSQL / TimescaleDB | `5432` |

Opsiyonel: `.env.example` → `.env` kopyalayın. Ayrıntılar: [SECURITY.md](SECURITY.md).

---

## macOS

### Tek komut

```bash
chmod +x install.sh
./install.sh
```

Script Docker’ı ayağa kaldırır, pip bağımlılıklarını kurar ve **LaunchAgent** yazar:

- Plist: `~/Library/LaunchAgents/com.internet.monitoring.collector.plist`
- Label: `com.internet.monitoring.collector`
- Loglar: `collector/collector.log`, `collector/collector_error.log`

### Manuel

```bash
docker compose up -d --build
python3 -m pip install -r collector/requirements.txt
python3 collector/install_service.py
```

### Servis yönetimi

```bash
launchctl list | grep internet.monitoring

launchctl unload ~/Library/LaunchAgents/com.internet.monitoring.collector.plist
launchctl load ~/Library/LaunchAgents/com.internet.monitoring.collector.plist

tail -f collector/collector.log
```

### Notlar

- İlk speedtest birkaç dakika sürebilir.
- macOS güvenlik ayarları bazen ağ araçlarını kısıtlar; collector’ın Terminal/Python’a ağ erişimi olduğundan emin olun.
- Homebrew Python kullanıyorsanız `python3` yolunun LaunchAgent’taki ile aynı olduğundan emin olun (`which python3`).

---

## Linux

### Tek komut

```bash
chmod +x install.sh
./install.sh
```

Collector **systemd** birimi olarak kurulur (`sudo` ister):

- Unit: `/etc/systemd/system/internet-collector.service`
- `Restart=always`

### Manuel

```bash
docker compose up -d --build
python3 -m pip install -r collector/requirements.txt
python3 collector/install_service.py
```

### Servis yönetimi

```bash
sudo systemctl status internet-collector
sudo systemctl restart internet-collector
sudo systemctl stop internet-collector
sudo journalctl -u internet-collector -f
```

### Notlar

- Headless sunucuda Docker Engine yeterlidir; Docker Desktop şart değildir.
- ICMP için bazı dağıtımlarda yetki gerekir (`ping` setuid veya `CAP_NET_RAW`). Kurulum sonrası `ping -c 1 8.8.8.8` çalışıyorsa genelde sorun yoktur.
- Firewall’da `3000` / `8000` yalnızca localhost için açık tutmanız önerilir.

---

## Windows

### Tek komut

```bat
install.bat
```

Script Docker’ı başlatır ve bağımlılıkları kurar. Windows’ta tam otomatik servis kaydı **yoktur**; `install_service.py` NSSM talimatı ve `collector\register_win_service.bat` üretir.

### Manuel Docker

```bat
docker compose up -d --build
python -m pip install -r collector\requirements.txt
python collector\install_service.py
```

### Collector’ı Windows servisi yapmak (NSSM)

1. [NSSM 2.24](https://nssm.cc/release/nssm-2.24.zip) indirin, `nssm.exe`’yi PATH’e veya bilinen bir klasöre koyun.
2. **Yönetici** CMD’de (yolları kendi kurulumunuza göre düzenleyin):

```bat
nssm install InternetCollectorService "C:\Path\To\python.exe" "C:\Path\To\NetworkConnection\collector\collector.py"
nssm set InternetCollectorService AppDirectory "C:\Path\To\NetworkConnection\collector"
nssm set InternetCollectorService Start SERVICE_AUTO_START
nssm start InternetCollectorService
```

`install_service.py` çalıştırıldıysa üretilen `register_win_service.bat` benzer adımları içerir.

### Servis yönetimi

```bat
nssm status InternetCollectorService
nssm restart InternetCollectorService
nssm stop InternetCollectorService
```

### Notlar

- Docker Desktop’ta **WSL2** backend önerilir.
- Windows Firewall, Python/`ping` için ilk çalıştırmada izin isteyebilir.
- `python` yerine `py -3.11` kullanıyorsanız NSSM komut satırında da aynı yorumlayıcıyı verin.

---

## Doğrulama

1. `docker compose ps` — üç servis de `running` / healthy olmalı.
2. Tarayıcı: http://localhost:3000 — dashboard açılmalı.
3. API: http://localhost:8000/api/system/status — JSON dönmeli.
4. Birkaç dakika sonra panelde latency grafikleri dolmaya başlamalı; collector durumu **çevrimiçi** görünmeli.

Collector çalışmıyorsa:

```bash
# macOS / Linux — ön planda test
python3 collector/collector.py

docker compose logs -f backend
```

---

## Kaldırma

```bash
docker compose down          # konteynerleri durdur
docker compose down -v       # + TimescaleDB volume (veri silinir)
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

Yerel buffer: `collector/collector.db` (gitignore’da; isteğe bağlı silin).
