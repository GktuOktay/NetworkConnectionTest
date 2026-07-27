# Test notları

NetConnection için yerel birim/entegrasyon testleri. **Docker veya TimescaleDB gerekmez.**

**English:** [../en/TESTING.md](../en/TESTING.md)

---

## Hızlı çalıştırma

Repo kökünden:

```bash
./run_tests.sh
```

Beklenen: **17** backend + **8** collector = **25** test yeşil.

### Yalnız backend

```bash
cd backend
python3 -m pip install -r requirements.txt -r requirements-dev.txt
python3 -m pytest -q
```

### Yalnız collector

```bash
cd collector
python3 -m pip install -r requirements.txt -r requirements-dev.txt
python3 -m pytest -q
```

---

## Ne kapsanıyor?

| Alan | Kontroller |
|---|---|
| API auth | Eksik anahtar → 401, yanlış → 403, Bearer + ham anahtar |
| Ingest | Metrics / disconnect / speedtest / DNS bulk; idempotent metrik; disconnect güncelleme |
| Config | Varsayılan GET; POST gidiş-dönüş |
| Status | Heartbeat yoksa offline; ingest sonrası online; eski heartbeat |
| PDF | `%PDF` ile başlayan baytlar; rapor endpoint |
| Collector buffer | SQLite şema, config, ping/DNS/speedtest/kopma yazımı |
| Ping parse | Unix / Windows `ping` çıktısı (mock subprocess) |

Backend **bellek içi SQLite**, collector **geçici SQLite** kullanır. Timescale startup mock’lanır.

---

## Ne kapsanmıyor?

- Timescale’e özel SQL (`time_bucket`, hypertable, continuous aggregate)
- Gerçek ICMP / traceroute / `speedtest-cli`
- Frontend UI / e2e
- Compose smoke (yerelde `docker compose up` ile deneyin)

---

## Gereksinimler

- Python 3.9+ (önerilen 3.11+)
- `pytest`, `httpx` (`requirements-dev.txt`)

---

## Düzen

```
backend/tests/
collector/tests/
run_tests.sh
```
