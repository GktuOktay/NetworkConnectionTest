@echo off
echo ==========================================================
echo    Internet Connection Monitor Setup (Windows)
echo ==========================================================

where docker >nul 2>nul
if %errorlevel% neq 0 (
    echo ERROR: Docker is not installed. Please install Docker Desktop before continuing.
    echo Link: https://www.docker.com/products/docker-desktop
    pause
    exit /b
)

echo Starting backend and database containers...
docker compose up -d --build

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo WARNING: python was not found. Please install Python 3.11+ to run the Collector.
    pause
) else (
    echo Installing collector dependencies...
    python -m pip install -r collector\requirements.txt
    echo Installing background data collector service...
    python collector\install_service.py
)

echo ==========================================================
echo Setup complete! Opening dashboard at http://localhost:3000
echo ==========================================================
start http://localhost:3000
pause
