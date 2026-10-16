#!/usr/bin/env bash
# SIH 2026 -- Register edge node as systemd service for auto-boot start
set -euo pipefail
PROJ_DIR="${1:-/opt/sih}"
SERVICE_FILE="/etc/systemd/system/sih-edge-node.service"
cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=SIH 2026 Edge Retail Intelligence Node
After=network.target mosquitto.service
Wants=mosquitto.service

[Service]
Type=simple
User=root
WorkingDirectory=$PROJ_DIR
ExecStart=/bin/bash $PROJ_DIR/deploy/run_edge_node.sh
Restart=always
RestartSec=10s
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable sih-edge-node
systemctl start sih-edge-node
echo "[SIH] Service installed. Check status: systemctl status sih-edge-node"
