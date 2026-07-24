#!/bin/bash

echo "=========================================================="
echo "   Internet Connection Monitor & Reporting Setup (macOS/Linux)   "
echo "=========================================================="

# 1. Check Docker
if ! command -v docker &> /dev/null
then
    echo "ERROR: Docker could not be found. Please install Docker Desktop before continuing."
    echo "Link: https://www.docker.com/products/docker-desktop"
    exit 1
fi

# 2. Start Backend & DB Containers
echo "Starting backend and database containers..."
docker compose up -d --build

# 3. Check Python
if ! command -v python3 &> /dev/null
then
    echo "WARNING: python3 is not found. Unable to automatically install Data Collector background service."
    echo "Please install Python 3.11+ and run: python3 collector/install_service.py"
else
    # 4. Install Collector Dependencies & Service
    echo "Installing collector dependencies..."
    python3 -m pip install -r collector/requirements.txt
    
    echo "Installing background data collector service..."
    python3 collector/install_service.py
fi

echo "=========================================================="
echo "Setup complete! Opening dashboard at http://localhost:3000"
echo "=========================================================="

if [[ "$OSTYPE" == "darwin"* ]]; then
    open http://localhost:3000
else
    xdg-open http://localhost:3000 &> /dev/null || echo "Please open http://localhost:3000 in your browser."
fi
