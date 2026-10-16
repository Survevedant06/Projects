@echo off
setlocal enabledelayedexpansion
TITLE SIH 2026 - Edge Retail Intelligence Platform
COLOR 0B

echo ======================================================================
echo      SIH 2026: ON-DEVICE RETAIL INTELLIGENCE PLATFORM
echo      YOLOv8 + ByteTrack  ^|  Privacy-First  ^|  No Cloud
echo ======================================================================
echo.

REM 1. Verify Python availability + version
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH. Install Python 3.10+ first.
    pause & exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PY_VER=%%v
for /f "tokens=1,2 delims=." %%a in ("!PY_VER!") do (
    set PY_MAJOR=%%a
    set PY_MINOR=%%b
)
if !PY_MAJOR! LSS 3 goto :bad_python
if !PY_MAJOR! EQU 3 if !PY_MINOR! LSS 10 goto :bad_python
echo [INFO] Python !PY_VER! -- OK
goto :python_ok

:bad_python
echo [ERROR] Python 3.10+ required. Detected: Python !PY_VER!
pause & exit /b 1

:python_ok

REM 2. Check or create virtual environment
if exist "venv\Scripts\activate.bat" goto :activate_venv

echo [INFO] Creating Python virtual environment in .\venv
python -m venv venv
if errorlevel 1 (
    echo [ERROR] Failed to create venv.
    pause
    exit /b 1
)
echo [INFO] Installing dependencies. Please wait.
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
goto :launch_all

:activate_venv
echo [INFO] Activating existing virtual environment
call venv\Scripts\activate.bat

:launch_all

REM 3. Launch backend server (in new window, non-blocking)
echo.
echo [INFO] Launching Edge Intelligence backend on port 8000...
start "SIH Backend" cmd /k "python run.py --integrated"

REM 4. Wait briefly then open browser
ping 127.0.0.1 -n 4 >nul
echo [INFO] Opening Mission Control Dashboard...
start "" "http://localhost:8000/dashboard-preview"

REM 5. Start Next.js dashboard if available
if exist "dashboard\package.json" (
    echo [INFO] Starting Next.js dashboard on port 3000...
    start "SIH Dashboard" cmd /k "cd dashboard && npm run dev"
    ping 127.0.0.1 -n 6 >nul
    start "" "http://localhost:3000"
)

echo.
echo ======================================================================
echo   Backend API   : http://localhost:8000
echo   Mission Ctrl  : http://localhost:8000/dashboard-preview
echo   Next.js Dash  : http://localhost:3000
echo   WebSocket     : ws://localhost:8000/ws/telemetry
echo   API Docs      : http://localhost:8000/docs
echo ======================================================================
echo   Both browser windows should have opened automatically.
echo   Close this window to stop monitoring (backend runs in its own window).
echo ======================================================================
pause
