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

echo Starting full stack (db, backend, frontend, collector)...
docker compose up -d --build

echo.
echo Optional: for more accurate home-line ICMP on Docker Desktop,
echo stop the container collector and run a host collector instead:
echo   docker compose stop collector
echo   python -m pip install -r collector\requirements.txt
echo   python collector\install_service.py
echo.

echo ==========================================================
echo Setup complete! Dashboard: http://localhost:3000
echo API:           http://localhost:8000
echo ==========================================================
start http://localhost:3000
pause
