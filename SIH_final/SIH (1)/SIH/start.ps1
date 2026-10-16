# SIH 2026 - Edge Retail Intelligence Platform (PowerShell Launcher)
# Enhanced with: Python version check, venv creation, auto-browser, color banner

$ErrorActionPreference = "Stop"
$PORT = 8000
$DASH_PORT = 3000

Write-Host ""
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "   SIH 2026 -- EDGE RETAIL INTELLIGENCE PLATFORM                     " -ForegroundColor Yellow
Write-Host "   On-Device YOLOv8 + ByteTrack | Privacy-First | No Cloud           " -ForegroundColor Gray
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host ""

# -- 1. Python version check --------------------------------------------------
try {
    $pyOut = python --version 2>&1
    $pyVer = ($pyOut -replace "Python ","").Trim()
    $major, $minor = $pyVer.Split(".")[0,1]
    if ([int]$major -lt 3 -or ([int]$major -eq 3 -and [int]$minor -lt 10)) {
        Write-Host "[ERROR] Python 3.10+ required. Detected: Python $pyVer" -ForegroundColor Red
        exit 1
    }
    Write-Host "[INFO] Python $pyVer detected -- OK" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Python not found in PATH. Install Python 3.10+ first." -ForegroundColor Red
    exit 1
}

# -- 2. Virtual environment ---------------------------------------------------
if (-not (Test-Path ".\venv\Scripts\Activate.ps1")) {
    Write-Host "[INFO] Creating virtual environment..." -ForegroundColor Cyan
    python -m venv venv
    & ".\venv\Scripts\Activate.ps1"
    Write-Host "[INFO] Installing dependencies (first run -- ~2 minutes)..." -ForegroundColor Yellow
    python -m pip install --upgrade pip -q
    pip install -r requirements.txt -q
} else {
    & ".\venv\Scripts\Activate.ps1"
    Write-Host "[INFO] Virtual environment activated." -ForegroundColor Green
}

# -- 3. Start backend server in background ------------------------------------
Write-Host ""
Write-Host "[INFO] Starting Edge Intelligence backend on port $PORT..." -ForegroundColor Cyan
$backendJob = Start-Job -ScriptBlock {
    Set-Location $using:PWD
    python run.py --integrated
}

# -- 4. Wait for server to become ready ---------------------------------------
Write-Host "[INFO] Waiting for API server to start..." -ForegroundColor Gray
$maxWait = 20
$waited = 0
$ready = $false
while ($waited -lt $maxWait -and -not $ready) {
    Start-Sleep -Seconds 1
    $waited++
    try {
        $resp = Invoke-WebRequest -Uri "http://localhost:$PORT/health" -TimeoutSec 1 -ErrorAction Stop
        if ($resp.StatusCode -eq 200) { $ready = $true }
    } catch {}
}

if ($ready) {
    Write-Host "[OK] Backend ready after ${waited}s" -ForegroundColor Green
} else {
    Write-Host "[WARN] Backend health check timed out -- opening anyway" -ForegroundColor Yellow
}

# -- 5. Auto-open browser to dashboard ----------------------------------------
$dashUrl = "http://localhost:$PORT/dashboard-preview"
Write-Host "[INFO] Opening Mission Control Dashboard: $dashUrl" -ForegroundColor Cyan
Start-Process $dashUrl

# -- 6. Also start Next.js dashboard if present --------------------------------
if (Test-Path ".\dashboard\package.json") {
    Write-Host "[INFO] Starting Next.js dashboard on port $DASH_PORT..." -ForegroundColor Cyan
    $nextJob = Start-Job -ScriptBlock {
        Set-Location "$using:PWD\dashboard"
        npm run dev -- --port $using:DASH_PORT
    }
    Start-Sleep -Seconds 5
    Start-Process "http://localhost:$DASH_PORT"
    Write-Host "[INFO] Next.js dashboard: http://localhost:$DASH_PORT" -ForegroundColor Green
}

Write-Host ""
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "  Backend API   : http://localhost:$PORT"
Write-Host "  Mission Ctrl  : http://localhost:$PORT/dashboard-preview"
Write-Host "  Next.js Dash  : http://localhost:$DASH_PORT"
Write-Host "  WebSocket     : ws://localhost:$PORT/ws/telemetry"
Write-Host "  API Docs      : http://localhost:$PORT/docs"
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "  Press Ctrl+C to stop all services." -ForegroundColor Gray
Write-Host ""

# -- 7. Keep running and stream backend logs -----------------------------------
Receive-Job -Job $backendJob -Wait -AutoRemoveJob
