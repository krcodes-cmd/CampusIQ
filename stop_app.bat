@echo off
setlocal
cd /d "%~dp0"

echo Stopping CampusIQ Frontend, Backend, and Portable PostgreSQL...
taskkill /FI "WINDOWTITLE eq CampusIQ Backend*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq CampusIQ Frontend*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq CampusIQ Portable Frontend*" /T /F >nul 2>&1

if exist ".venv\Scripts\python.exe" (
    .venv\Scripts\python.exe scripts\setup_postgres.py --stop
)
echo [OK] CampusIQ services stopped.
pause
