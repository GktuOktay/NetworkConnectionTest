#!/bin/bash

echo "=========================================================="
echo "   Internet Connection Monitor Setup (macOS/Linux)   "
echo "=========================================================="

if ! command -v docker &> /dev/null
then
    echo "ERROR: Docker could not be found. Please install Docker Desktop before continuing."
    echo "Link: https://www.docker.com/products/docker-desktop"
    exit 1
fi

echo "Starting full stack (db, backend, frontend, collector)..."
docker compose up -d --build

echo ""
echo "Optional: for the most accurate home-line ICMP on Docker Desktop,"
echo "stop the container collector and run a host collector instead:"
echo "  docker compose stop collector"
echo "  python3 -m pip install -r collector/requirements.txt"
echo "  python3 collector/install_service.py"
echo ""

echo "=========================================================="
echo "Setup complete! Dashboard: http://localhost:3000"
echo "API:           http://localhost:8000"
echo "=========================================================="

if [[ "$OSTYPE" == "darwin"* ]]; then
    open http://localhost:3000
else
    xdg-open http://localhost:3000 &> /dev/null || echo "Please open http://localhost:3000 in your browser."
fi
