# SIH 2026 ? Edge Retail Intelligence Platform
# Makefile ? Cross-platform build targets
# Usage: make <target>
#
# On Windows, install GNU Make via: winget install GnuWin32.Make
# or use: python -m invoke <target>  (if invoke is installed)

PYTHON   = python
PIP      = pip
VENV_DIR = venv
PORT     = 8000
DASH_PORT = 3000
SSH_HOST ?= pi@raspberrypi.local

.DEFAULT_GOAL := help

.PHONY: help dev backend dashboard audit test export-onnx deploy-rpi clean install

help:  ## Show this help message
	@echo ""
	@echo "  SIH 2026 -- Edge Retail Intelligence Platform"
	@echo "  =============================================="
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""

install:  ## Create venv and install all dependencies
	$(PYTHON) -m venv $(VENV_DIR)
	$(VENV_DIR)/bin/pip install --upgrade pip
	$(VENV_DIR)/bin/pip install -r requirements.txt
	cd dashboard && npm install

dev: install  ## Start backend + open Next.js dev dashboard (parallel)
	@echo "[SIH] Starting full dev environment..."
	$(PYTHON) server.py --mock &
	cd dashboard && npm run dev -- --port $(DASH_PORT) &
	sleep 4
	open http://localhost:$(DASH_PORT) 2>/dev/null || start http://localhost:$(DASH_PORT)

backend:  ## Start backend server only (mock mode)
	$(PYTHON) -m uvicorn server:app --host 0.0.0.0 --port $(PORT) --reload

dashboard:  ## Start Next.js dashboard dev server only
	cd dashboard && npm run dev -- --port $(DASH_PORT)

test:  ## Run full test suite
	$(PYTHON) -m pytest tests/ -v --tb=short

audit:  ## Run privacy audit + edge profiler report
	$(PYTHON) edge_profiler.py --audit

export-onnx:  ## Export YOLOv8 model to ONNX format
	$(PYTHON) -c "\
from ultralytics import YOLO; \
m = YOLO('yolov8n.pt'); \
m.export(format='onnx', dynamic=False, imgsz=640); \
print('[OK] ONNX model exported.')"

mqtt-sim:  ## Start MQTT multi-node simulator (4 nodes)
	$(PYTHON) simulate_nodes.py --nodes 4

mqtt-bridge:  ## Start MQTT federation bridge
	$(PYTHON) mqtt_bridge.py

verify:  ## Run full system verification script
	$(PYTHON) verify_full.py

deploy-rpi:  ## SSH deploy to Raspberry Pi (set SSH_HOST=user@host)
	@echo "[SIH] Deploying to $(SSH_HOST)..."
	rsync -avz --exclude=venv --exclude=.git --exclude=__pycache__ \
		--exclude=node_modules --exclude=.next \
		./ $(SSH_HOST):/opt/sih/
	ssh $(SSH_HOST) "cd /opt/sih && bash deploy/setup_rpi.sh && bash deploy/install_service.sh /opt/sih"
	@echo "[OK] Deployed to $(SSH_HOST)"

clean:  ## Remove build artifacts and caches
	rm -rf $(VENV_DIR) __pycache__ .pytest_cache
	find . -name "*.pyc" -delete 2>/dev/null || true
	cd dashboard && rm -rf .next node_modules 2>/dev/null || true
	@echo "[OK] Clean complete"
