"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Master Production Pipeline (main_pipeline.py)

Integrates all 5 Hardened Edge Modules:
1. Dynamic Resolution Denormalization (config.json + coord_utils.py)
2. Resilient Threaded Video Ingestion (stream_worker.py)
3. Occlusion-Resistant Dwell Stabilizer (tracker_stabilizer.py)
4. Local SQLite Write-Ahead Logging Persistence (edge_storage.py)
5. Air-Gapped LAN Staff Alert Dispatcher (local_dispatcher.py)
"""

import cv2
import json
import time
import argparse
import numpy as np
from datetime import datetime, timezone
from ultralytics import YOLO

from coord_utils import load_config, denormalize_polygon
from stream_worker import ResilientStreamCapture
from tracker_stabilizer import TrackStabilizer
from shelf_monitor import ShelfMonitor
from edge_storage import LocalTelemetryDB
from local_dispatcher import LocalAlertDispatcher
from edge_profiler import EdgeProfiler


def run_hardened_pipeline(
    source="0",
    config_file="config.json",
    display=True,
    headless=False
):
    print("\n" + "=" * 70)
    print(" SIH 2026: HARDENED ON-DEVICE RETAIL INTELLIGENCE PIPELINE ")
    print("=" * 70)

    # 1. Load Configuration
    config = load_config(config_file)
    sys_cfg = config["system"]
    queue_cfg = config["queue_zone"]
    disp_cfg = config.get("dispatcher", {})
    storage_cfg = config.get("storage", {})

    print(f"[CONFIG] Loaded configuration from {config_file}")

    # 2. Initialize Resilient Modules
    profiler = EdgeProfiler()
    db = LocalTelemetryDB(db_path=storage_cfg.get("db_path", "retail_edge_telemetry.db"))
    
    dispatcher = LocalAlertDispatcher(
        target_url=disp_cfg.get("target_url", "http://192.168.1.120:5000/api/staff/alert"),
        enabled=disp_cfg.get("enabled", False),
        cooldown_sec=disp_cfg.get("cooldown_sec", 45.0)
    )

    stabilizer = TrackStabilizer(
        max_lost_sec=queue_cfg.get("max_lost_sec", 2.5),
        reassociate_dist_px=queue_cfg.get("reassociate_dist_px", 80.0)
    )

    # 3. Initialize Resilient Threaded Capture
    stream = ResilientStreamCapture(source=source, loop_video=True)

    # 4. Load YOLOv8 Model
    model = YOLO(sys_cfg.get("model_path", "yolov8n.pt"))
    conf_thresh = sys_cfg.get("conf_threshold", 0.35)

    # Dynamic ROI tracking (will denormalize on first frame)
    active_frame_shape = None
    queue_polygon = None
    shelf_monitor = None

    last_telemetry_time = time.time()
    window_name = "SIH 2026 - Hardened Retail Edge Agent"
    if display and not headless:
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, 1024, 768)

    print("[PIPELINE] Background stream acquisition and inference loop engaged...\n")

    try:
        while True:
            profiler.start_frame()

            # Read freshest frame from non-blocking worker
            success, frame = stream.read(timeout=1.0)
            if not success or frame is None:
                continue

            h_frame, w_frame = frame.shape[:2]
            current_time = time.time()

            # -----------------------------------------------------------------
            # MODULE 1: DYNAMIC RESOLUTION DENORMALIZATION
            # -----------------------------------------------------------------
            # If camera resolution changes, recalculate polygon pixel boundaries
            if active_frame_shape != (h_frame, w_frame):
                active_frame_shape = (h_frame, w_frame)
                queue_polygon = denormalize_polygon(queue_cfg["normalized_polygon"], w_frame, h_frame)

                # Initialize or update shelves with denormalized coordinates
                shelf_configs = []
                for s in config.get("shelves", []):
                    shelf_configs.append({
                        "shelf_id": s["shelf_id"],
                        "name": s["name"],
                        "polygon": denormalize_polygon(s["normalized_polygon"], w_frame, h_frame).tolist(),
                        "threshold_low_pct": s.get("threshold_low_pct", 25.0),
                        "threshold_moderate_pct": s.get("threshold_moderate_pct", 50.0),
                        "alert_persistence_sec": s.get("alert_persistence_sec", 5.0)
                    })
                shelf_monitor = ShelfMonitor(shelf_configs)
                print(f"[GEOMETRY] Denormalized zones for resolution: {w_frame}x{h_frame}")

            # -----------------------------------------------------------------
            # RUN YOLOV8 TRACKING (PERSON CLASS 0)
            # -----------------------------------------------------------------
            results = model.track(
                source=frame,
                persist=True,
                classes=[0],
                conf=conf_thresh,
                verbose=False
            )

            total_store_occupancy = 0
            current_queue_candidates = []

            if results and len(results) > 0 and results[0].boxes is not None and results[0].boxes.id is not None:
                boxes = results[0].boxes.xyxy.cpu().numpy()
                track_ids = results[0].boxes.id.cpu().numpy().astype(int)
                total_store_occupancy = len(track_ids)

                for box, track_id in zip(boxes, track_ids):
                    x1, y1, x2, y2 = map(int, box)
                    foot_point = (int((x1 + x2) / 2), int(y2))

                    # Test if foot is inside the denormalized checkout polygon
                    if cv2.pointPolygonTest(queue_polygon, foot_point, False) >= 0:
                        current_queue_candidates.append((track_id, foot_point))

                    if display and not headless:
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 220, 100), 2)
                        cv2.circle(frame, foot_point, 4, (0, 0, 255), -1)

            # -----------------------------------------------------------------
            # MODULE 3: OCCLUSION-RESISTANT TRACK STABILIZER
            # -----------------------------------------------------------------
            queue_stats = stabilizer.update(current_queue_candidates, current_time)
            queue_count = queue_stats["queue_count"]
            max_wait_time = queue_stats["max_wait_time_sec"]
            avg_wait_time = queue_stats["avg_wait_time_sec"]

            # -----------------------------------------------------------------
            # MODULE 4: LIGHTWEIGHT SHELF OOS MONITORING
            # -----------------------------------------------------------------
            if shelf_monitor:
                shelf_monitor.process_frame(frame, current_time)
                shelf_alerts = shelf_monitor.get_telemetry_alerts()
            else:
                shelf_alerts = []

            # Alert thresholds
            alert_wait_thresh = queue_cfg.get("alert_wait_sec_threshold", 120.0)
            alert_queue_thresh = queue_cfg.get("alert_queue_count_threshold", 4)
            queue_alert_active = (max_wait_time >= alert_wait_thresh) or (queue_count >= alert_queue_thresh)

            # -----------------------------------------------------------------
            # MODULE 5 & 4: TELEMETRY DISPATCH & SQLITE PERSISTENCE (1 Hz)
            # -----------------------------------------------------------------
            if current_time - last_telemetry_time >= sys_cfg.get("telemetry_interval_sec", 1.0):
                iso_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                telemetry_payload = {
                    "timestamp": iso_time,
                    "store_occupancy": total_store_occupancy,
                    "queue_count": queue_count,
                    "max_wait_time_sec": max_wait_time,
                    "avg_wait_time_sec": avg_wait_time,
                    "queue_alert_active": queue_alert_active,
                    "shelf_alerts": shelf_alerts
                }

                # 1. Output Telemetry JSON
                print(f"[TELEMETRY] {json.dumps(telemetry_payload)}")

                # 2. Local SQLite Persistence (WAL Mode)
                db.insert_snapshot(telemetry_payload)

                # 3. Air-gapped LAN Staff Notification
                if queue_alert_active:
                    dispatcher.dispatch(
                        alert_type="QUEUE_BOTTLENECK",
                        message=f"Checkout Queue Congested: {queue_count} customers, max wait {max_wait_time:.1f}s. Open next counter.",
                        payload=telemetry_payload
                    )

                if shelf_alerts:
                    for sa in shelf_alerts:
                        dispatcher.dispatch(
                            alert_type="SHELF_OUT_OF_STOCK",
                            message=f"Shelf '{sa['shelf_name']}' critically depleted ({sa['fill_percentage']}%)! Restock required.",
                            payload=sa
                        )

                last_telemetry_time = current_time

            # -----------------------------------------------------------------
            # VISUAL ANNOTATIONS & ON-SCREEN HUD
            # -----------------------------------------------------------------
            if display and not headless:
                # Draw queue polygon
                overlay = frame.copy()
                q_color = (0, 140, 255) if queue_count > 0 else (255, 180, 0)
                cv2.fillPoly(overlay, [queue_polygon], q_color)
                cv2.addWeighted(overlay, 0.22, frame, 0.78, 0, frame)
                cv2.polylines(frame, [queue_polygon], True, (0, 215, 255), 2)

                # Draw stabilized queue member badges with recovery indicators
                for member in queue_stats["members"]:
                    fx, fy = member["foot_pos"]
                    sid = member["stabilized_id"]
                    wait = member["wait_time_sec"]
                    rec_flag = " [REC]" if member.get("is_recovered") else ""
                    badge_label = f"Shopper #{sid}: {wait}s{rec_flag}"
                    cv2.putText(frame, badge_label, (fx - 40, fy - 15),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 140, 255), 2, cv2.LINE_AA)

                # Draw shelf overlays
                if shelf_monitor:
                    frame = shelf_monitor.draw_overlays(frame)

                # Draw Edge Hardware Profiler HUD
                frame = profiler.draw_hud(frame, x=10, y=125)

                # Top Analytics HUD
                cv2.rectangle(frame, (10, 10), (320, 115), (20, 20, 20), -1)
                cv2.rectangle(frame, (10, 10), (320, 115), (70, 70, 70), 1)
                cv2.putText(frame, "RETAIL INTELLIGENCE [HARDENED]", (20, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 255), 1, cv2.LINE_AA)
                cv2.putText(frame, f"Occupancy  : {total_store_occupancy}", (20, 52),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
                cv2.putText(frame, f"Queue Count: {queue_count}", (20, 74),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255) if queue_count > 0 else (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(frame, f"Max Wait   : {max_wait_time:.1f}s (Avg: {avg_wait_time:.1f}s)", (20, 96),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 255, 255), 1, cv2.LINE_AA)

                cv2.imshow(window_name, frame)
                if cv2.waitKey(1) & 0xFF in [ord('q'), 27]:
                    break

            profiler.end_frame()

    finally:
        stream.release()
        if display and not headless:
            cv2.destroyAllWindows()
        print("\n[PIPELINE] Graceful shutdown completed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SIH 2026 Hardened Retail Intelligence Master Pipeline")
    parser.add_argument("--source", type=str, default="0", help="Camera index, RTSP URL, or path to MP4")
    parser.add_argument("--config", type=str, default="config.json", help="Path to config.json")
    parser.add_argument("--headless", action="store_true", help="Run without OpenCV GUI window")

    args = parser.parse_args()
    run_hardened_pipeline(
        source=args.source,
        config_file=args.config,
        headless=args.headless
    )
