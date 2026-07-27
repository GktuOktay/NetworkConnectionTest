# Testing notes

Local unit/integration tests for NetConnection. **No Docker or TimescaleDB required.**

**Türkçe:** [../tr/TESTING.md](../tr/TESTING.md)

---

## Quick run

From the repository root:

```bash
./run_tests.sh
```

Expected: **17** backend + **8** collector = **25** tests passing.

### Backend only

```bash
cd backend
python3 -m pip install -r requirements.txt -r requirements-dev.txt
python3 -m pytest -q
```

### Collector only

```bash
cd collector
python3 -m pip install -r requirements.txt -r requirements-dev.txt
python3 -m pytest -q
```

---

## What is covered

| Area | Checks |
|---|---|
| API auth | Missing key → 401, wrong key → 403, Bearer + raw key accepted |
| Ingest | Metrics / disconnects / speedtests / DNS bulk POST; idempotent metric insert; disconnect update |
| Config | Default GET; POST round-trip |
| Status | Offline without heartbeat; online after ingest; stale heartbeat |
| PDF | `generate_pdf_report` bytes start with `%PDF`; report endpoint |
| Collector buffer | SQLite schema, config persist/reload, ping/DNS/speedtest/disconnect writers |
| Ping parse | Unix and Windows `ping` stdout parsing (mocked subprocess) |

Tests use **in-memory SQLite** (backend) and a **temp SQLite file** (collector). Startup Timescale init is mocked.

---

## What is not covered

- TimescaleDB-specific SQL (`time_bucket`, hypertables, continuous aggregates)
- Live ICMP / traceroute / `speedtest-cli` against the network
- Frontend UI / e2e (React)
- Full Docker Compose smoke in CI (run locally with `docker compose up`)

---

## Prerequisites

- Python 3.9+ (3.11+ recommended)
- `pip` able to install project + `requirements-dev.txt` (pytest, httpx)

---

## Layout

```
backend/tests/          # FastAPI TestClient suites
collector/tests/        # buffer + ping parser
run_tests.sh            # runs both
```
