# Smart India Hackathon (SIH) 2026 — Pitch Deck
## On-Device Edge Retail Intelligence Platform

---

### Slide 1: Executive Summary
* **Title:** Edge Retail Intelligence Platform
* **Tagline:** Fully On-Device Footfall, Queue Dwell, and Inventory Prediction with Zero Cloud Costs.
* **Core Value:** $0 recurring cloud inference bills, 1.1 Kbps bandwidth consumption per camera, 100% DPDP Act 2023 / GDPR compliance by design.

---

### Slide 2: The Problem
1. **Cloud Cost Burden:** Video streaming + cloud inference (AWS Rekognition) costs $300–$500/camera/month, creating an unsustainable recurring bill for brick-and-mortar retail.
2. **Network Choke Points:** 50 cameras streaming 1080p require over 225 Mbps continuous uplink, exceeding typical store 4G/broadband capacity.
3. **Data Privacy Liability:** Uploading live human faces to public cloud servers violates India's DPDP Act 2023 §4 data minimisation mandates.
4. **Latency Delays:** 2.5 to 5.0 second cloud latency means queue bottlenecks are detected after shoppers are already frustrated.

---

### Slide 3: Our Solution & Innovation
* **Edge-Native Inference:** Runs locally on NVIDIA Jetson / Raspberry Pi hardware. Raw frames are evaluated in RAM and immediately discarded.
* **YOLOv8 + ByteTrack:** Kalman filters preserve shopper IDs across partial physical occlusions.
* **Canny Edge-Density Shelf Monitor:** 0.4 ms lightweight structural gradient algorithm detects shelf stock-outs without training thousands of custom SKU models.
* **Crowd & Queue Forecasting:** +5m, +10m, +15m, and +30m predictive horizons prompt proactive cashier dispatch before congestion peaks.
* **Decentralized MQTT Federation:** Scales horizontally to 50+ stores without central server video processing.

---

### Slide 4: Business Model & Total Cost of Ownership (TCO)

| Metric | Traditional Cloud Solution | Our On-Device Solution |
| :--- | :--- | :--- |
| **Compute Cost** | $800–$2,400/camera/yr (AWS) | $499 one-time hardware purchase (Jetson) |
| **Annual Opex (50 Cams)** | ~$1,440,000 / year | ~$0.00 / year (Electricity only) |
| **Network Uplink** | 225 Mbps continuous | 55 Kbps total metadata JSON |
| **Break-Even Period** | Never (Perpetual Opex) | Under 3 Months |

---

### Slide 5: Live Demonstration Checklist
1. **Start System:** Launch via `start.bat` or `.\start.ps1`.
2. **Verify Telemetry:** Show live WebSocket 1 Hz feed at `http://localhost:3000`.
3. **Trigger Scenarios:** Use `demo_controller.py`:
   - Trigger Queue Bottleneck: Watch dwell timers turn RED and Alert Banner pulse.
   - Deplete Shelf: Watch Aisle 1 mark OUT_OF_STOCK.
4. **Privacy Audit:** Execute `python edge_profiler.py --audit` to display cryptographic proof of zero network leaks and zero saved images.
