"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Milestone 1: Real-time Person Tracking, Queue Headcount & Dwell Time Monitor

Tech Stack:
- OpenCV (cv2) for video capture, frame drawing, and mouse interaction
- Ultralytics YOLOv8 for person detection and multi-object tracking (ByteTrack / BoT-SORT)
- NumPy for geometric points and polygon masks
"""

import cv2
import json
import time
import argparse
import numpy as np
from ultralytics import YOLO


# ==============================================================================
# CONFIGURATION & DEFAULT PARAMETERS
# ==============================================================================

# COCO dataset class index for 'person' is 0
PERSON_CLASS_ID = 0

# Default polygon coordinates for the "Checkout Queue" region of interest (ROI).
# Order: [Top-Left, Top-Right, Bottom-Right, Bottom-Left] in pixel coordinates (X, Y).
# You can override these using the interactive mouse clicker (see instructions).
DEFAULT_QUEUE_POLYGON = [
    [150, 200],   # Top-Left
    [450, 200],   # Top-Right
    [450, 480],   # Bottom-Right
    [150, 480],   # Bottom-Left
]


# ==============================================================================
# HELPER: INTERACTIVE CALIBRATION (MOUSE CLICK LISTENER)
# ==============================================================================

clicked_points = []

def mouse_callback(event, x, y, flags, param):
    """
    OpenCV Mouse Callback:
    Allows you to click directly on the video window to discover pixel coordinates.
    Great for quickly defining polygon zones without guessing!
    """
    if event == cv2.EVENT_LBUTTONDOWN:
        clicked_points.append([x, y])
        print(f"[CALIBRATE] Clicked Point #{len(clicked_points)}: [{x}, {y}]")
        if len(clicked_points) >= 3:
            print(f"[CALIBRATE] Current polygon list: {clicked_points}")


# ==============================================================================
# CORE TRACKING & QUEUE LOGIC
# ==============================================================================

class RetailQueueMonitor:
    """
    Manages video ingestion, YOLOv8 tracking, point-in-polygon zone checks,
    dwell time calculation, visual overlays, and periodic JSON telemetry.
    """

    def __init__(self, model_weight="yolov8n.pt", zone_polygon=None, conf_thresh=0.4):
        """
        Args:
            model_weight (str): YOLOv8 model file. 'yolov8n.pt' is nano (fastest on edge/CPU).
            zone_polygon (list): List of [x, y] coordinates defining the queue polygon.
            conf_thresh (float): Minimum detection confidence (0.0 to 1.0).
        """
        print(f"[INIT] Loading YOLOv8 model ({model_weight})...")
        # Load the pre-trained model (downloads automatically on first run)
        self.model = YOLO(model_weight)
        self.conf_thresh = conf_thresh

        # Setup polygon as a NumPy array (required by OpenCV cv2.pointPolygonTest)
        polygon_coords = zone_polygon if zone_polygon else DEFAULT_QUEUE_POLYGON
        self.queue_polygon = np.array(polygon_coords, dtype=np.int32)

        # Dictionary to track dwell times: { track_id: first_entered_zone_timestamp }
        # Analogy: Like a JavaScript Map / object tracking session start times.
        self.zone_dwell_records = {}

        # Telemetry timer: Emits JSON stats once per second
        self.last_telemetry_time = time.time()
        self.telemetry_interval = 1.0  # seconds

    def is_inside_queue_zone(self, point):
        """
        Determines whether an (x, y) point is inside the configured polygon.

        Vision concept:
        cv2.pointPolygonTest takes:
          1. Polygon contours (np.int32 array)
          2. The test point (x, y)
          3. measureDist (False = returns +1 inside, 0 on edge, -1 outside)
        """
        result = cv2.pointPolygonTest(self.queue_polygon, point, measureDist=False)
        return result >= 0

    def process_stream(self, source=0, display=True):
        """
        Main video processing loop.

        Args:
            source: 0 for default webcam, or string path to an .mp4 file.
            display (bool): Whether to render the OpenCV GUI preview window.
        """
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            print(f"[ERROR] Unable to open video source: {source}")
            return

        window_name = "SIH - On-Device Retail Analytics (Press 'q' to quit)"
        if display:
            cv2.namedWindow(window_name)
            cv2.setMouseCallback(window_name, mouse_callback)

        print("[INFO] Video stream started. Processing frames locally...")
        print("[INFO] Tip: Left-click anywhere on the video window to log pixel coordinates for calibration.")

        try:
            while cap.isOpened():
                success, frame = cap.read()
                if not success:
                    print("[INFO] End of video stream or camera disconnected.")
                    break

                current_time = time.time()

                # -----------------------------------------------------------------
                # STEP 1: RUN YOLOV8 TRACKING
                # -----------------------------------------------------------------
                # 'persist=True': Maintains ID consistency across successive frames.
                # 'classes=[PERSON_CLASS_ID]': Filters inference exclusively to humans (class 0).
                # 'conf=self.conf_thresh': Ignores low-confidence false positives.
                # 'verbose=False': Keeps standard stdout clean for JSON telemetry.
                results = self.model.track(
                    source=frame,
                    persist=True,
                    classes=[PERSON_CLASS_ID],
                    conf=self.conf_thresh,
                    verbose=False
                )

                # Track total store occupancy (all detected humans in this frame)
                total_store_occupancy = 0
                current_queue_ids = []
                queue_dwell_times = {}

                # -----------------------------------------------------------------
                # STEP 2: PARSE DETECTIONS & TRACK IDS
                # -----------------------------------------------------------------
                if results and len(results) > 0 and results[0].boxes is not None and results[0].boxes.id is not None:
                    boxes = results[0].boxes.xyxy.cpu().numpy()     # Bounding box [x1, y1, x2, y2]
                    track_ids = results[0].boxes.id.cpu().numpy().astype(int)  # Unique integer track IDs
                    confs = results[0].boxes.conf.cpu().numpy()     # Confidence scores

                    total_store_occupancy = len(track_ids)

                    for box, track_id, conf in zip(boxes, track_ids, confs):
                        x1, y1, x2, y2 = map(int, box)

                        # FEET-LOCATION ANCHOR POINT:
                        # Rather than using the center of the bounding box, we use the bottom-center
                        # ((x1 + x2) / 2, y2). This represents where the person's feet touch the floor,
                        # which is far more accurate for ground-plane queue zones!
                        foot_point = (int((x1 + x2) / 2), int(y2))

                        # Check if this person is inside the checkout queue polygon
                        in_queue = self.is_inside_queue_zone(foot_point)

                        if in_queue:
                            current_queue_ids.append(track_id)

                            # First time seen in queue? Record entry timestamp
                            if track_id not in self.zone_dwell_records:
                                self.zone_dwell_records[track_id] = current_time

                            # Calculate elapsed dwell time in seconds
                            dwell_seconds = round(current_time - self.zone_dwell_records[track_id], 1)
                            queue_dwell_times[track_id] = dwell_seconds

                            # Visual indicator: Orange box for Queue Member
                            box_color = (0, 140, 255)  # BGR format: Orange
                            label = f"ID: {track_id} | In Queue: {dwell_seconds}s"
                        else:
                            # Person is in store but outside the checkout queue
                            # If they were previously in the queue and stepped out, remove their active dwell
                            if track_id in self.zone_dwell_records:
                                del self.zone_dwell_records[track_id]

                            # Visual indicator: Green box for regular store customer
                            box_color = (0, 255, 100)  # BGR format: Soft Green
                            label = f"ID: {track_id} ({conf:.2f})"

                        # -------------------------------------------------------------
                        # STEP 3: VISUAL ANNOTATIONS (ON LOCAL FRAME)
                        # -------------------------------------------------------------
                        if display:
                            # Draw bounding box
                            cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)

                            # Draw foot anchor point (red dot)
                            cv2.circle(frame, foot_point, 4, (0, 0, 255), -1)

                            # Draw text badge above bounding box
                            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                            cv2.rectangle(frame, (x1, y1 - 22), (x1 + tw + 6, y1), box_color, -1)
                            cv2.putText(
                                frame, label, (x1 + 3, y1 - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA
                            )

                # Clean up records of IDs that have disappeared from camera view completely
                active_set = set(current_queue_ids)
                stale_ids = [tid for tid in self.zone_dwell_records if tid not in active_set]
                for tid in stale_ids:
                    del self.zone_dwell_records[tid]

                # -----------------------------------------------------------------
                # STEP 4: EMIT STRUCTURED JSON TELEMETRY (EVERY 1 SECOND)
                # -----------------------------------------------------------------
                if current_time - self.last_telemetry_time >= self.telemetry_interval:
                    queue_count = len(current_queue_ids)
                    max_wait_time = max(queue_dwell_times.values()) if queue_dwell_times else 0.0

                    telemetry_payload = {
                        "event": "telemetry_update",
                        "timestamp": round(current_time, 2),
                        "total_store_occupancy": total_store_occupancy,
                        "queue_count": queue_count,
                        "max_wait_time_sec": max_wait_time,
                        "active_queue_details": [
                            {"track_id": tid, "wait_time_sec": dwell}
                            for tid, dwell in queue_dwell_times.items()
                        ]
                    }

                    # Pure JSON telemetry emitted (no raw video frames leave the device!)
                    print(json.dumps(telemetry_payload))
                    self.last_telemetry_time = current_time

                # -----------------------------------------------------------------
                # STEP 5: DRAW QUEUE ZONE & HEADS-UP DISPLAY (HUD)
                # -----------------------------------------------------------------
                if display:
                    # Draw semi-transparent queue polygon overlay
                    overlay = frame.copy()
                    zone_color = (0, 165, 255) if len(current_queue_ids) > 0 else (255, 200, 0)
                    cv2.fillPoly(overlay, [self.queue_polygon], color=zone_color)
                    cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)

                    # Draw solid polygon boundary border
                    cv2.polylines(frame, [self.queue_polygon], isClosed=True, color=(0, 215, 255), thickness=2)

                    # Top HUD Dashboard bar
                    cv2.rectangle(frame, (10, 10), (380, 110), (20, 20, 20), -1)
                    cv2.rectangle(frame, (10, 10), (380, 110), (100, 100, 100), 1)

                    hud_queue_count = len(current_queue_ids)
                    hud_max_wait = max(queue_dwell_times.values()) if queue_dwell_times else 0.0

                    cv2.putText(frame, "RETAIL INTELLIGENCE EDGE AGENT", (20, 32),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 220, 255), 1, cv2.LINE_AA)
                    cv2.putText(frame, f"Store Occupancy : {total_store_occupancy}", (20, 56),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
                    cv2.putText(frame, f"Queue Headcount : {hud_queue_count}", (20, 80),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 165, 255) if hud_queue_count > 0 else (255, 255, 255), 2, cv2.LINE_AA)
                    cv2.putText(frame, f"Max Dwell Time  : {hud_max_wait:.1f}s", (20, 102),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1, cv2.LINE_AA)

                    # Show frame in window
                    cv2.imshow(window_name, frame)

                    # Press 'q' or 'ESC' to exit cleanly
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q') or key == 27:
                        print("[INFO] User terminated the session.")
                        break

        finally:
            # Resource cleanup
            cap.release()
            if display:
                cv2.destroyAllWindows()
            print("[INFO] Video capture released and preview windows closed.")


# ==============================================================================
# ENTRY POINT
# ==============================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SIH Edge Retail Intelligence - Queue & Footfall Tracker")
    parser.add_argument(
        "--source",
        type=str,
        default="0",
        help="Path to video file (.mp4) or camera index (default: '0' for built-in webcam)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="yolov8n.pt",
        help="YOLO model checkpoint ('yolov8n.pt', 'yolov8s.pt')"
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.4,
        help="Detection confidence threshold (default: 0.4)"
    )
    parser.add_argument(
        "--no-display",
        action="store_true",
        help="Run in headless mode without opening GUI window (ideal for background/server execution)"
    )

    args = parser.parse_args()

    # Convert numeric string to integer if using webcam device index
    video_source = int(args.source) if args.source.isdigit() else args.source

    monitor = RetailQueueMonitor(
        model_weight=args.model,
        conf_thresh=args.conf
    )

    monitor.process_stream(
        source=video_source,
        display=not args.no_display
    )
