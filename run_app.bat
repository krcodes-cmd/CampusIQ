@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0"
title CampusIQ Portable Launcher

set "NO_BROWSER=0"
if /I "%~1"=="--no-browser" set "NO_BROWSER=1"

echo ============================================================================
echo   CampusIQ - AI-Powered Education ^& Career Intelligence Platform
echo   Universal Portable Windows 11 Bootstrap ^& Launcher
echo ============================================================================
echo.

REM ---------------------------------------------------------------------------
REM [1/8] Locate uv / Provision Python 3.11 Virtual Environment (.venv)
REM ---------------------------------------------------------------------------
:step_1_venv
echo [1/8] Checking Python 3.11 virtual environment...

set "UV_BIN="
if exist "%~dp0.tools\uv\uv.exe" set "UV_BIN=%~dp0.tools\uv\uv.exe"
if not "!UV_BIN!"=="" goto :found_uv

where uv >nul 2>&1
if errorlevel 1 goto :found_uv
for /f "delims=" %%U in ('where uv') do (
    set "UV_BIN=%%U"
    goto :found_uv
)

:found_uv
set "VENV_OK=0"
if not exist ".venv\Scripts\python.exe" goto :check_venv_done
".venv\Scripts\python.exe" -c "import sys; assert sys.version_info[:2]==(3,11)" >nul 2>&1
if not errorlevel 1 set "VENV_OK=1"

:check_venv_done
if "!VENV_OK!"=="1" (
    echo [OK] Python 3.11 virtual environment ready at .venv
    goto :step_2_pydeps
)

if exist ".venv" (
    echo [INFO] Recreating relocated or incompatible .venv for this machine...
    rmdir /s /q ".venv" >nul 2>&1
)

if "!UV_BIN!"=="" (
    echo [INFO] Bootstrapping portable uv into .tools\uv ...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "New-Item -ItemType Directory -Force '.tools\uv' | Out-Null; Invoke-WebRequest -Uri 'https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip' -OutFile '.tools\uv\uv.zip'; Expand-Archive -Path '.tools\uv\uv.zip' -DestinationPath '.tools\uv' -Force; Remove-Item '.tools\uv\uv.zip' -Force"
    if exist "%~dp0.tools\uv\uv.exe" set "UV_BIN=%~dp0.tools\uv\uv.exe"
)

if not "!UV_BIN!"=="" (
    echo [INFO] Provisioning Python 3.11 virtual environment via uv...
    "!UV_BIN!" venv --python 3.11 .venv
    if errorlevel 1 (
        set "FAIL_MSG=Failed to create Python 3.11 .venv via uv."
        goto :fail
    )
    goto :step_2_pydeps
)

py -3.11 --version >nul 2>&1
if errorlevel 1 (
    set "FAIL_MSG=Could not provision Python 3.11 or uv. Check internet connection or install Python 3.11."
    goto :fail
)
echo [INFO] Creating Python 3.11 virtual environment via py -3.11...
py -3.11 -m venv .venv
if errorlevel 1 (
    set "FAIL_MSG=Failed to create Python 3.11 .venv via py -3.11."
    goto :fail
)

REM ---------------------------------------------------------------------------
REM [2/8] Install / Verify Python Dependencies (CPU PyTorch + FastAPI + ML)
REM ---------------------------------------------------------------------------
:step_2_pydeps
echo [2/8] Checking Python dependencies...
set "REQ_HASH="
for /f "skip=1 delims=" %%H in ('certutil -hashfile "backend\requirements.txt" SHA256 ^| findstr /v "CertUtil"') do (
    set "REQ_HASH=%%H"
    goto :got_req_hash
)
:got_req_hash
set "REQ_HASH=%REQ_HASH: =%"
set "NEED_PY_INSTALL=1"

if not exist ".venv\.req_hash" goto :maybe_install_py
set /p SAVED_REQ_HASH=<".venv\.req_hash"
if not "!SAVED_REQ_HASH!"=="!REQ_HASH!" goto :maybe_install_py
".venv\Scripts\python.exe" -c "import fastapi,sqlalchemy,torch,sklearn,sentence_transformers,psycopg2" >nul 2>&1
if not errorlevel 1 set "NEED_PY_INSTALL=0"

:maybe_install_py
if "!NEED_PY_INSTALL!"=="0" (
    echo [OK] Python dependencies verified.
    goto :step_3_frontend
)

echo [INFO] Installing backend and AI/ML dependencies [CPU PyTorch + Scikit-learn + FastAPI]...
if not "!UV_BIN!"=="" (
    "!UV_BIN!" pip install --python .venv\Scripts\python.exe --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match -r backend\requirements.txt
) else (
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\python.exe -m pip install --extra-index-url https://download.pytorch.org/whl/cpu -r backend\requirements.txt
)
if errorlevel 1 (
    set "FAIL_MSG=Python dependency installation failed."
    goto :fail
)
>".venv\.req_hash" echo !REQ_HASH!
echo [OK] Python dependencies installed.

REM ---------------------------------------------------------------------------
REM [3/8] Detect Node.js / Frontend Mode (Vite Dev or Portable Static Fallback)
REM ---------------------------------------------------------------------------
:step_3_frontend
echo [3/8] Checking frontend runtime...
set "FRONTEND_MODE=static"

where node >nul 2>&1
if errorlevel 1 goto :check_static_dist
where npm >nul 2>&1
if errorlevel 1 goto :check_static_dist

set "FRONTEND_MODE=vite"
set "PKG_HASH="
for /f "skip=1 delims=" %%H in ('certutil -hashfile "frontend\package.json" SHA256 ^| findstr /v "CertUtil"') do (
    set "PKG_HASH=%%H"
    goto :got_pkg_hash
)
:got_pkg_hash
set "PKG_HASH=!PKG_HASH: =!"
set "NEED_NPM_INSTALL=1"

if not exist "frontend\node_modules\.pkg_hash" goto :maybe_install_npm
set /p SAVED_PKG_HASH=<"frontend\node_modules\.pkg_hash"
if not "!SAVED_PKG_HASH!"=="!PKG_HASH!" goto :maybe_install_npm
if exist "frontend\node_modules\.bin\vite.cmd" set "NEED_NPM_INSTALL=0"

:maybe_install_npm
if "!NEED_NPM_INSTALL!"=="0" (
    echo [OK] Frontend Vite dependencies verified.
    goto :step_4_postgres
)

echo [INFO] Installing frontend npm dependencies...
pushd frontend
call npm install
set "NPM_ERR=!errorlevel!"
popd
if "!NPM_ERR!"=="0" (
    >"frontend\node_modules\.pkg_hash" echo !PKG_HASH!
    echo [OK] Frontend dependencies installed.
    goto :step_4_postgres
)

echo [WARN] npm install failed; falling back to pre-built portable frontend bundle.
set "FRONTEND_MODE=static"

:check_static_dist
if not exist "frontend\dist\index.html" (
    set "FAIL_MSG=Node.js was not found and pre-built frontend\dist\index.html is missing."
    goto :fail
)
echo [OK] Using portable pre-built frontend server - no Node.js installation required.

REM ---------------------------------------------------------------------------
REM [4/8] Bootstrap Portable PostgreSQL 16.6 (postgres/postgres) & Sync .env
REM ---------------------------------------------------------------------------
:step_4_postgres
echo [4/8] Configuring PostgreSQL [user: postgres / password: postgres] and .env...
.venv\Scripts\python.exe scripts\setup_postgres.py
if errorlevel 1 (
    set "FAIL_MSG=PostgreSQL setup failed."
    goto :fail
)

REM ---------------------------------------------------------------------------
REM [5/8] Apply Alembic Database Migrations
REM ---------------------------------------------------------------------------
:step_5_migrate
echo [5/8] Applying PostgreSQL schema migrations...
pushd backend
..\.venv\Scripts\alembic.exe upgrade head
set "MIG_ERR=!errorlevel!"
popd
if not "!MIG_ERR!"=="0" (
    set "FAIL_MSG=Database migration failed."
    goto :fail
)

REM ---------------------------------------------------------------------------
REM [6/8] Verify Datasets Readability, ML Models & Demo Login Accounts
REM ---------------------------------------------------------------------------
:step_6_verify
echo [6/8] Verifying UCI datasets, ML models, and demo login accounts...
.venv\Scripts\python.exe scripts\verify_portable_data.py
if errorlevel 1 (
    set "FAIL_MSG=Dataset, ML model, or login verification failed."
    goto :fail
)

REM ---------------------------------------------------------------------------
REM [7/8] Start Backend (port 8000) & Frontend (port 5173) if not already up
REM ---------------------------------------------------------------------------
:step_7_launch
echo [7/8] Launching CampusIQ AI/ML Backend and Website...

.venv\Scripts\python.exe -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)" >nul 2>&1
if errorlevel 1 (
    start "CampusIQ Backend & AI/ML Engine" cmd /k "cd /d ""%~dp0backend"" && ""%~dp0.venv\Scripts\uvicorn.exe"" app.main:app --host 0.0.0.0 --port 8000"
) else (
    echo [OK] Backend API already running on port 8000.
)

.venv\Scripts\python.exe -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5173/', timeout=2)" >nul 2>&1
if errorlevel 1 goto :start_frontend
echo [OK] Frontend UI already running on port 5173.
goto :step_8_done

:start_frontend
if "!FRONTEND_MODE!"=="vite" (
    start "CampusIQ Frontend UI" cmd /k "cd /d ""%~dp0frontend"" && npm run dev -- --port 5173"
) else (
    start "CampusIQ Portable Frontend UI" cmd /k "cd /d ""%~dp0"" && ""%~dp0.venv\Scripts\python.exe"" scripts\serve_static_frontend.py"
)

REM ---------------------------------------------------------------------------
REM [8/8] Wait for Readiness, Show Accessible Credentials & Open Browser
REM ---------------------------------------------------------------------------
:step_8_done
echo [8/8] Waiting for CampusIQ API readiness on http://127.0.0.1:8000/api/health ...
.venv\Scripts\python.exe scripts\verify_all.py --wait

echo.
echo ============================================================================
echo   CampusIQ is LIVE!
echo   Website UI      : http://localhost:5173
echo   Backend API     : http://localhost:8000
echo   Swagger API Docs: http://localhost:8000/docs
echo.
echo   PostgreSQL DB   : localhost - user: postgres / password: postgres / db: campusiq
echo   Login Datasets  : DEMO_LOGINS.txt
echo                     datasets\demo_credentials.json
echo                     datasets\demo_credentials.csv
echo.
echo   Primary Demo Accounts:
echo     Super Admin       : superadmin@campusiq.edu / SuperAdmin@123
echo     College Admin AIT : admin@apex.edu          / Admin@123
echo     Faculty AIT       : faculty@apex.edu        / Faculty@123
echo     Placement AIT     : placement@apex.edu      / Placement@123
echo     Student AIT       : student@apex.edu        / Student@123
echo     College Admin NEC : admin@nec.edu           / Admin@123
echo ============================================================================
echo.

if "!NO_BROWSER!"=="0" start "" http://localhost:5173
exit /b 0

:fail
echo.
echo [ERROR] !FAIL_MSG!
pause
exit /b 1
