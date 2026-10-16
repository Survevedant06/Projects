"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Milestone 5: Production Master Pipeline & Judge Presentation Runner

Integrates:
- Real-time YOLOv8 Person Tracking (ByteTrack)
- Checkout Queue Dwell Time & Headcount Monitor
- Lightweight Canny Edge-Density Shelf Out-of-Stock (OOS) Monitor
- Edge Performance Profiler (FPS, Latency ms, CPU %, RAM MB)
- Endless Presentation Loop (--loop for demo surveillance videos)
- Local Privacy Verification (--audit-privacy)
"""

import cv2
import json
import time
import argparse
import numpy as np
from datetime import datetime, timezone
from ultralytics import YOLO

from edge_profiler import EdgeProfiler, run_privacy_audit
from shelf_monitor import ShelfMonitor

# ==============================================================================
# DEFAULT ROI CONFIGURATIONS
# ==============================================================================

DEFAULT_QUEUE_POLYGON = [
    [150, 200],
    [450, 200],
    [450, 480],
    [150, 480],
]

DEFAULT_SHELVES = [
    {
        "shelf_id": "Aisle_1_Snacks",
        "name": "Snacks & Chips Rack",
        "polygon": [[500, 150], [640, 150], [640, 420], [500, 420]],
        "threshold_low_pct": 25.0,
        "threshold_moderate_pct": 50.0,
        "alert_persistence_sec": 5.0
    }
]


def run_pipeline(
    source="0",
    model_path="yolov8n.pt",
    loop_video=True,
    display=True,
    conf_thresh=0.35,
    telemetry_callback=None
):
    print("\n" + "=" * 65)
    print(" SIH 2026: ON-DEVICE RETAIL INTELLIGENCE PLATFORM ")
    print("=" * 65)
    print(f"[CONFIG] Video Source : {source} (Loop: {loop_video})")
    print(f"[CONFIG] YOLO Model   : {model_path}")
    print(f"[CONFIG] Privacy Mode : 100% On-Device (Zero Cloud Egress)")

    # 1. Initialize Edge Performance Profiler
    profiler = EdgeProfiler()

    # 2. Initialize Shelf OOS Monitor
    shelf_monitor = ShelfMonitor(DEFAULT_SHELVES)

    # 3. Initialize YOLOv8 Model
    print(f"[INIT] Loading {model_path}...")
    model = YOLO(model_path)

    # 4. Open Video Capture
    video_src = int(source) if source.isdigit() else source
    cap = cv2.VideoCapture(video_src)

    if not cap.isOpened():
        print(f"[ERROR] Could not open video source: {source}")
        return

    # Tracking state
    queue_polygon = np.array(DEFAULT_QUEUE_POLYGON, dtype=np.int32)
    zone_dwell_records = {}
    last_telemetry_time = time.time()

    window_name = "SIH 2026 - Edge Retail Intelligence (Press 'q' to exit)"
    if display:
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, 1024, 768)

    try:
        while cap.isOpened():
            profiler.start_frame()

            success, frame = cap.read()
            if not success:
                if loop_video and isinstance(source, str) and not source.isdigit():
                    # Endless loop for hackathon presentations!
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                else:
                    print("[INFO] Video stream ended.")
                    break

            current_time = time.time()

            # -----------------------------------------------------------------
            # 1. PERSON TRACKING (YOLOv8 ByteTrack)
            # -----------------------------------------------------------------
            results = model.track(
                source=frame,
                persist=True,
                classes=[0],  # Class 0 = Person
                conf=conf_thresh,
                verbose=False
            )

            total_store_occupancy = 0
            current_queue_ids = []
            queue_dwell_times = {}

            if results and len(results) > 0 and results[0].boxes is not None and results[0].boxes.id is not None:
                boxes = results[0].boxes.xyxy.cpu().numpy()
                track_ids = results[0].boxes.id.cpu().numpy().astype(int)
                total_store_occupancy = len(track_ids)

                for box, track_id in zip(boxes, track_ids):
                    x1, y1, x2, y2 = map(int, box)
                    foot_point = (int((x1 + x2) / 2), int(y2))

                    # Point-in-polygon checkout zone check
                    if cv2.pointPolygonTest(queue_polygon, foot_point, False) >= 0:
                        current_queue_ids.append(track_id)
                        if track_id not in zone_dwell_records:
                            zone_dwell_records[track_id] = current_time

                        dwell = round(current_time - zone_dwell_records[track_id], 1)
                        queue_dwell_times[track_id] = dwell

                        box_color = (0, 140, 255)  # Orange for queue
                        label = f"ID:{track_id} | {dwell}s"
                    else:
                        if track_id in zone_dwell_records:
                            del zone_dwell_records[track_id]
                        box_color = (0, 255, 120)  # Green for general shopper
                        label = f"ID:{track_id}"

                    if display:
                        cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)
                        cv2.circle(frame, foot_point, 4, (0, 0, 255), -1)
                        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                        cv2.rectangle(frame, (x1, y1 - 20), (x1 + tw + 6, y1), box_color, -1)
                        cv2.putText(frame, label, (x1 + 3, y1 - 5),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)

            # Clean up disappeared customer IDs
            active_set = set(current_queue_ids)
            stale_ids = [tid for tid in zone_dwell_records if tid not in active_set]
            for tid in stale_ids:
                del zone_dwell_records[tid]

            # -----------------------------------------------------------------
            # 2. SHELF OOS MONITORING (Zero Extra Neural Network)
            # -----------------------------------------------------------------
            shelf_monitor.process_frame(frame, current_time)

            # -----------------------------------------------------------------
            # 3. TELEMETRY EMISSION (1 Hz)
            # -----------------------------------------------------------------
            if current_time - last_telemetry_time >= 1.0:
                queue_count = len(current_queue_ids)
                max_wait = max(queue_dwell_times.values()) if queue_dwell_times else 0.0
                dwell_list = list(queue_dwell_times.values())
                avg_wait = round(sum(dwell_list) / len(dwell_list), 1) if dwell_list else 0.0
                queue_alert = (max_wait > 120.0) or (queue_count >= 4)

                shelf_alerts = shelf_monitor.get_telemetry_alerts()
                iso_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                telemetry_payload = {
                    "timestamp": iso_time,
                    "store_occupancy": total_store_occupancy,
                    "queue_count": queue_count,
                    "max_wait_time_sec": max_wait,
                    "avg_wait_time_sec": avg_wait,
                    "queue_alert_active": queue_alert,
                    "shelf_alerts": shelf_alerts
                }

                print(f"[TELEMETRY] {json.dumps(telemetry_payload)}")

                if telemetry_callback:
                    telemetry_callback(telemetry_payload)

                last_telemetry_time = current_time

            # -----------------------------------------------------------------
            # 4. VISUAL ANNOTATIONS & EDGE HUD
            # -----------------------------------------------------------------
            if display:
                # A. Draw checkout queue polygon overlay
                overlay = frame.copy()
                q_color = (0, 140, 255) if len(current_queue_ids) > 0 else (255, 180, 0)
                cv2.fillPoly(overlay, [queue_polygon], q_color)
                cv2.addWeighted(overlay, 0.22, frame, 0.78, 0, frame)
                cv2.polylines(frame, [queue_polygon], True, (0, 215, 255), 2)
                cv2.putText(frame, "CHECKOUT QUEUE ZONE", (queue_polygon[0][0], queue_polygon[0][1] - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 215, 255), 1, cv2.LINE_AA)

                # B. Draw shelf monitor boundaries & fill gauges
                frame = shelf_monitor.draw_overlays(frame)

                # C. Top Analytics HUD
                cv2.rectangle(frame, (10, 10), (320, 115), (20, 20, 20), -1)
                cv2.rectangle(frame, (10, 10), (320, 115), (70, 70, 70), 1)
                cv2.putText(frame, "STORE ANALYTICS", (20, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 255), 1, cv2.LINE_AA)
                cv2.putText(frame, f"Store Occupancy: {total_store_occupancy}", (20, 52),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
                cv2.putText(frame, f"Queue Count    : {len(current_queue_ids)}", (20, 74),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255) if len(current_queue_ids) > 0 else (255, 255, 255), 2, cv2.LINE_AA)
                m_wait = max(queue_dwell_times.values()) if queue_dwell_times else 0.0
                cv2.putText(frame, f"Max Wait Time  : {m_wait:.1f}s", (20, 96),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)

                # D. Draw Hardware Performance HUD (FPS, Latency, CPU, RAM)
                frame = profiler.draw_hud(frame, x=10, y=125)

                cv2.imshow(window_name, frame)
                key = cv2.waitKey(1) & 0xFF
                if key in [ord('q'), 27]:
                    break

            # Complete profiling measurement for this frame
            profiler.end_frame()

    finally:
        cap.release()
        if display:
            cv2.destroyAllWindows()
        print("\n[SESSION SUMMARY]")
        final_stats = profiler.get_stats()
        print(f"Total Frames Processed : {final_stats['total_frames']}")
        print(f"Average Inference Rate : {final_stats['fps']} FPS")
        print(f"Average Frame Latency  : {final_stats['latency_ms']} ms")
        print(f"Peak RAM Usage         : {final_stats['ram_mb']} MB")


def export_model_to_onnx(model_path="yolov8n.pt", half=False):
    """
    Exports PyTorch model to ONNX for 2x faster inference on edge CPUs and NPUs.
    """
    print(f"\n[OPTIMIZATION] Exporting {model_path} to ONNX (Half FP16: {half})...")
    model = YOLO(model_path)
    exported_path = model.export(format="onnx", half=half, dynamic=False, imgsz=640)
    print(f"[SUCCESS] Optimized ONNX model saved to: {exported_path}")
    print(f"[USAGE] Run: python main.py --model {exported_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SIH 2026 Edge Retail Intelligence Master Runner")
    parser.add_argument("--source", type=str, default="0", help="Camera index or path to video file")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="YOLO checkpoint or .onnx model")
    parser.add_argument("--loop", action="store_true", default=True, help="Loop video clip continuously for demos")
    parser.add_argument("--no-display", action="store_true", help="Headless execution")
    parser.add_argument("--export-onnx", action="store_true", help="Export yolov8n.pt to ONNX and exit")
    parser.add_argument("--fp16", action="store_true", help="Use FP16 half precision during ONNX export")
    parser.add_argument("--audit-privacy", action="store_true", help="Run automated privacy audit and exit")

    args = parser.parse_args()

    if args.audit_privacy:
        run_privacy_audit()
    elif args.export_onnx:
        export_model_to_onnx(args.model, half=args.fp16)
    else:
        run_pipeline(
            source=args.source,
            model_path=args.model,
            loop_video=args.loop,
            display=not args.no_display
        )
