#!/usr/bin/env bash
# SIH 2026 -- Run Edge Node in Headless Mode (with auto-restart)
set -euo pipefail
PROJ_DIR="${PROJ_DIR:-/opt/sih}"
VENV="$PROJ_DIR/venv"
LOG_FILE="$PROJ_DIR/edge_node.log"
while true; do
    echo "[$(date)] Starting edge node pipeline..." | tee -a "$LOG_FILE"
    source "$VENV/bin/activate"
    python "$PROJ_DIR/main.py" --source 0 >> "$LOG_FILE" 2>&1 || true
    echo "[$(date)] Pipeline exited. Restarting in 5s..." | tee -a "$LOG_FILE"
    sleep 5
done
