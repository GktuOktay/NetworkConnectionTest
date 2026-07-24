# Security & privacy

NetConnection is intended for **local monitoring on a home / trusted machine**. Default settings are **not** safe for a public internet-facing deploy.

**Türkçe:** [../tr/SECURITY.md](../tr/SECURITY.md)

---

## Default credentials (warning)

| What | Default | Where |
|---|---|---|
| PostgreSQL user / password | `postgres` / `postgres` | `docker-compose.yml`, `.env.example` |
| Collector → API key | `dev-api-key` | `collector/collector.py`, `backend/app/main.py`, compose |
| Dashboard API (GET) | **No auth** | aggregates, disconnects, report, etc. |
| CORS | `allow_origins=["*"]` | `backend/app/main.py` |

Also:

- Compose defines `API_KEY`, but **`main.py` currently hardcodes** `"dev-api-key"`. Changing compose alone does not change auth.
- The collector does not read env vars; the key lives in code / local SQLite config.

---

## Never commit

`.gitignore` excludes (still verify before `git add`):

- `collector/collector.db` — metrics + **Wi‑Fi SSID** history  
- `collector/*.log` — may contain absolute home paths  
- `.env` — real secrets  
- `frontend/node_modules/`

```bash
git status
# collector.db / *.log / .env must not appear
```

---

## Runtime personal / local data

| Data | Risk |
|---|---|
| Wi‑Fi SSID (`network_name`) | Home network name in DB/report |
| Traceroute hops | Topology hints |
| Speed / latency series | Usage patterns |
| Absolute paths in logs | Username / home directory |

Do not ship runtime DB or logs in release archives. Consider redacting SSIDs before sharing PDFs.

---

## Before exposing ports

If you plan to open `3000`, `8000`, or `5432` beyond localhost:

1. Strong `POSTGRES_PASSWORD` and a unique API key (update **code** as well as env).  
2. Add auth for dashboard GETs, or put a reverse proxy with basic auth in front.  
3. Tighten CORS.  
4. Do not publish Postgres to the host; keep it on the Docker network.  
5. Use HTTPS / a reverse proxy.

Public deploy without these steps is **not recommended**.

---

## License & liability

Software is provided under [MIT](../../LICENSE). Whether measurements count as “evidence” for an ISP depends on local law and provider process. Authors are not responsible for leaks from misconfiguration.
