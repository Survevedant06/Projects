#!/usr/bin/env bash
# SIH 2026 -- Raspberry Pi 4/5 Setup Script
set -euo pipefail
GREEN="\033[0;32m"; RESET="\033[0m"
echo "${GREEN}[SIH] Raspberry Pi Edge Node Setup -- Starting${RESET}"
apt-get update -qq && apt-get upgrade -y -qq
apt-get install -y --no-install-recommends python3-pip python3-venv libopencv-dev mosquitto mosquitto-clients git
cd /opt && python3 -m venv sih_env && source sih_env/bin/activate
pip install --upgrade pip
pip install onnxruntime
pip install ultralytics>=8.0.0
[ -f /opt/sih/requirements.txt ] && pip install -r /opt/sih/requirements.txt
systemctl enable mosquitto && systemctl start mosquitto
echo "${GREEN}[SIH] Raspberry Pi setup complete.${RESET}"
