# Contributing

Thanks for considering a contribution.

## Before you open a PR

1. Do not commit `collector.db`, logs, `.env`, or `node_modules`.
2. Keep changes focused; update both `docs/en/` and `docs/tr/` if behavior or setup steps change.
3. Prefer local Docker + collector smoke test, and run unit tests before opening a PR:

```bash
./run_tests.sh
docker compose up -d --build
python3 collector/collector.py   # foreground smoke test
```

## Scope tips

- Security hardening (env-based API key, dashboard auth) is especially welcome.
- UI copy is primarily Turkish; keep new user-facing strings consistent unless adding i18n.

## License

By contributing, you agree your changes are licensed under the MIT License.
