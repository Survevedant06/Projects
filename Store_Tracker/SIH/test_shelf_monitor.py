"""
Smart India Hackathon (SIH) - Verification & Test Script for Shelf Monitor

Tests shelf out-of-stock (OOS) monitoring:
1. Generates a synthetic dynamic shelf feed where items are removed one by one.
2. Demonstrates edge-density analysis and temporal debouncing (5-second rule).
3. Renders the OpenCV preview with Green -> Yellow -> Red color feedback and fill gauges.
4. Prints JSON telemetry alerts when depletion occurs.

Usage:
    python test_shelf_monitor.py
    # or with your own video/camera:
    python test_shelf_monitor.py --source my_shelf_video.mp4
"""

import cv2
import time
import json
import argparse
import numpy as np
from shelf_monitor import ShelfMonitor


def create_synthetic_shelf_frame(item_count: int, width=800, height=600):
    """
    Creates a synthetic retail frame with a shelf and `item_count` cereal/snack boxes.
    Generates realistic package textures (edges) to test Canny edge density accurately.
    """
    frame = np.full((height, width, 3), 40, dtype=np.uint8)  # Dark store aisle background

    # Shelf area (x: 100 to 700, y: 200 to 450)
    # Draw shelf structure
    cv2.rectangle(frame, (80, 180), (720, 470), (70, 70, 70), -1)
    cv2.rectangle(frame, (90, 440), (710, 460), (120, 120, 120), -1)  # Shelf plank

    # Draw items on shelf with rich package edges (text, barcodes, stripes)
    box_width = 50
    spacing = 10
    start_x = 110
    shelf_y = 435

    for i in range(item_count):
        bx = start_x + i * (box_width + spacing)
        if bx + box_width > 700:
            break
        # Box body
        color = ((i * 45) % 255, (i * 80 + 100) % 255, (255 - i * 30) % 255)
        cv2.rectangle(frame, (bx, shelf_y - 120), (bx + box_width, shelf_y), color, -1)
        cv2.rectangle(frame, (bx, shelf_y - 120), (bx + box_width, shelf_y), (255, 255, 255), 2)
        
        # Package details (labels/edges)
        cv2.putText(frame, f"P{i+1}", (bx + 8, shelf_y - 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        cv2.rectangle(frame, (bx + 5, shelf_y - 30), (bx + box_width - 5, shelf_y - 10), (255, 255, 255), -1)
        for line_x in range(bx + 8, bx + box_width - 8, 5):
            cv2.line(frame, (line_x, shelf_y - 28), (line_x, shelf_y - 12), (0, 0, 0), 1)

    return frame


def run_test(source=None):
    # Define a sample shelf polygon matching the shelf ROI
    shelf_configs = [
        {
            "shelf_id": "Aisle_1_Snacks",
            "name": "Aisle 1 Snacks Rack",
            "polygon": [[90, 200], [710, 200], [710, 455], [90, 455]],
            "threshold_low_pct": 25.0,
            "threshold_moderate_pct": 50.0,
            "alert_persistence_sec": 3.0  # 3 seconds for fast demo/test
        }
    ]

    monitor = ShelfMonitor(shelves_config=shelf_configs)

    print("================================================================")
    print(" SIH Milestone 4: Shelf Out-of-Stock (OOS) Monitor Test ")
    print("================================================================")
    print("[INFO] Press 'q' or ESC in preview window to exit.")

    if source:
        cap = cv2.VideoCapture(source)
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            monitor.process_frame(frame)
            annotated = monitor.draw_overlays(frame)
            cv2.imshow("SIH Shelf Monitor Test", annotated)

            alerts = monitor.get_telemetry_alerts()
            if alerts:
                print(f"[ALERT TRIGGERED]: {json.dumps(alerts)}")

            if cv2.waitKey(30) & 0xFF in [ord('q'), 27]:
                break
        cap.release()
    else:
        # Synthetic Depletion Simulation:
        # Starts with 9 items (100% full), removes 1 item every 3 seconds until empty
        print("[INFO] Running in SYNTHETIC DEPLETION mode.")
        print("[INFO] Watch products get depleted; observe Green -> Yellow -> Red (Alert).")

        item_count = 9
        last_removal_time = time.time()
        last_print_time = time.time()

        while True:
            current_time = time.time()

            # Every 3.5 seconds, simulate a customer taking 1 item
            if current_time - last_removal_time > 3.5 and item_count > 0:
                item_count -= 1
                last_removal_time = current_time
                print(f"\n[SIMULATION] Shopper bought an item! Items remaining on shelf: {item_count}")

            frame = create_synthetic_shelf_frame(item_count)
            statuses = monitor.process_frame(frame, current_time)
            annotated = monitor.draw_overlays(frame)

            # Print telemetry alerts once per second
            if current_time - last_print_time >= 1.0:
                alerts = monitor.get_telemetry_alerts()
                status_summary = {
                    "fill_percentage": statuses[0]["fill_percentage"],
                    "status": statuses[0]["status"],
                    "shelf_alerts": alerts
                }
                print(f"[TELEMETRY STREAM] {json.dumps(status_summary)}")
                last_print_time = current_time

            # Add instruction banner
            cv2.putText(
                annotated,
                f"Simulated Items: {item_count}/9 | Auto-depleting every 3.5s",
                (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2
            )

            cv2.imshow("SIH Shelf Monitor Test", annotated)
            key = cv2.waitKey(30) & 0xFF
            if key in [ord('q'), 27]:
                break

    cv2.destroyAllWindows()
    print("[INFO] Test completed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test Shelf OOS Monitor")
    parser.add_argument("--source", type=str, default=None, help="Optional path to test video file")
    args = parser.parse_args()
    run_test(args.source)
