#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "==> Backend tests"
cd "$ROOT/backend"
python3 -m pip install -q -r requirements.txt -r requirements-dev.txt
python3 -m pytest -q

echo "==> Collector tests"
cd "$ROOT/collector"
python3 -m pip install -q -r requirements.txt -r requirements-dev.txt
python3 -m pytest -q

echo "All local tests passed."
