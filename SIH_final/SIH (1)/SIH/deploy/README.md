# SIH 2026 — Edge Retail Intelligence Platform
## Deployment Guide

### Supported Hardware

| Platform | RAM | GPU | Recommended Use |
|---|---|---|---|
| NVIDIA Jetson Orin | 8–32 GB | 1024-core Ampere | Primary production node |
| NVIDIA Jetson NX  | 8 GB | 384-core Volta | Budget production node |
| Raspberry Pi 5    | 8 GB | — | Lightweight / low-traffic stores |
| Raspberry Pi 4    | 4 GB | — | Shelf-monitor-only mode |
| Windows/Linux PC  | 8+ GB | Any | Development & demo |

---

### Quick Start

#### 1. Jetson Orin/NX
```bash
# On the Jetson, as root:
git clone https://github.com/your-org/sih2026 /opt/sih
chmod +x /opt/sih/deploy/setup_jetson.sh
sudo /opt/sih/deploy/setup_jetson.sh

# Register as systemd service:
sudo /opt/sih/deploy/install_service.sh /opt/sih

# Monitor:
sudo journalctl -fu sih-edge-node
```

#### 2. Raspberry Pi 4/5
```bash
git clone https://github.com/your-org/sih2026 /opt/sih
chmod +x /opt/sih/deploy/setup_rpi.sh
sudo /opt/sih/deploy/setup_rpi.sh
sudo /opt/sih/deploy/install_service.sh /opt/sih
```

#### 3. Windows / Linux PC (Development)
```powershell
# Windows
.\start.ps1

# Linux
python main.py --source 0
```

---

### Multi-Node MQTT Federation

Run the MQTT bridge on any central machine to aggregate multiple edge nodes:

```bash
# Install Mosquitto broker first:
# Ubuntu: sudo apt install mosquitto
# macOS:  brew install mosquitto

# Start bridge (aggregates all nodes):
python mqtt_bridge.py --host localhost --port 1883

# In another terminal — start the simulator (for demo):
python simulate_nodes.py --nodes 4 --interval 2
```

---

### System Requirements (Per Node)

| Component | Minimum | Recommended |
|---|---|---|
| Python | 3.10 | 3.11 |
| RAM | 2 GB | 4 GB |
| Storage | 1 GB | 4 GB |
| Camera | USB/CSI | 1080p 30fps |
| Network | 10 Mbps | 100 Mbps |

---

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `PROJ_DIR` | `/opt/sih` | Project root path |
| `SIH_PORT` | `8000` | FastAPI server port |
| `SIH_SOURCE` | `0` | Camera source (0=webcam, URL=IP cam) |
| `SIH_MOCK` | `false` | Enable mock mode (no camera) |

---

### Privacy & Compliance

- **No biometric data stored** — only bounding box coordinates
- **No face recognition** — all inference is person-class only
- **Data purged** every 7 days (configurable in `config.json`)
- Fully DPDP Act 2023 & GDPR-compliant on-device processing
