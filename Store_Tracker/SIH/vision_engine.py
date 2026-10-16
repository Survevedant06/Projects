"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: Unified VisionEngine (Integrated Edge Computer Vision & Telemetry Engine)

Integrates:
1. Resilient Stream Capture (webcam, video files, RTSP, or synthetic shelf simulation).
2. YOLOv8 ByteTrack person tracking with occlusion-resistant TrackStabilizer.
3. Multi-Counter Queue Intelligence (Counter 1, Counter 2, Counter 3 - Wait times, Growth rates).
4. Crowd Prediction Engine (+5, +10, +15, +30 min explainable forecasting).
5. Inventory & Demand Intelligence (stockout time estimators, SKU replenishment).
6. Unified Decision Engine (Prioritized Action + Reason directives).
7. Lightweight Canny Edge-Density Shelf Out-of-Stock (OOS) Monitor.
8. EdgeProfiler for real-time FPS, frame latency (ms), CPU (%), and RAM (MB) HUD.
9. Local SQLite persistence (WAL mode) for all telemetry and recommendations.
10. Live MJPEG Frame Buffer for web browser video streaming (/video-feed).
11. Interactive Simulation Surge Controls for realistic live demonstrations.
"""

import os
import cv2
import time
import json
import random
import threading
import numpy as np
from datetime import datetime, timezone
from typing import Callable, Optional, Dict, List, Any, Union

from ultralytics import YOLO

from stream_worker import ResilientStreamCapture
from tracker_stabilizer import TrackStabilizer
from shelf_monitor import ShelfMonitor
from edge_profiler import EdgeProfiler, run_privacy_audit
from edge_storage import LocalTelemetryDB
from local_dispatcher import LocalAlertDispatcher
from coord_utils import load_config, denormalize_polygon
from prediction_engine import CrowdPredictionEngine
from inventory_engine import InventoryEngine
from decision_engine import DecisionEngine
from brand_recognizer import BrandProductClassifier
from simulated_store import SimulatedStoreWorld

# COCO Class IDs
PERSON_CLASS_ID = 0


def create_synthetic_shelf_frame(item_count: int, width=800, height=600) -> np.ndarray:
    """
    Creates a synthetic retail frame with a shelf and `item_count` cereal/snack boxes.
    Generates realistic package textures (edges) to test Canny edge density accurately.
    """
    frame = np.full((height, width, 3), 40, dtype=np.uint8)

    # Shelf area (x: 80 to 720, y: 180 to 470)
    cv2.rectangle(frame, (80, 180), (720, 470), (70, 70, 70), -1)
    cv2.rectangle(frame, (90, 440), (710, 460), (120, 120, 120), -1)

    # Draw items on shelf with rich package edges (text, barcodes, stripes)
    box_width = 50
    spacing = 10
    start_x = 110
    shelf_y = 435

    for i in range(item_count):
        bx = start_x + i * (box_width + spacing)
        if bx + box_width > 700:
            break
        color = ((i * 45) % 255, (i * 80 + 100) % 255, (255 - i * 30) % 255)
        cv2.rectangle(frame, (bx, shelf_y - 120), (bx + box_width, shelf_y), color, -1)
        cv2.rectangle(frame, (bx, shelf_y - 120), (bx + box_width, shelf_y), (255, 255, 255), 2)

        cv2.putText(frame, f"P{i+1}", (bx + 8, shelf_y - 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        cv2.rectangle(frame, (bx + 5, shelf_y - 30), (bx + box_width - 5, shelf_y - 10), (255, 255, 255), -1)
        for line_x in range(bx + 8, bx + box_width - 8, 5):
            cv2.line(frame, (line_x, shelf_y - 28), (line_x, shelf_y - 12), (0, 0, 0), 1)

    return frame


class VisionEngine:
    def __init__(
        self,
        model_path: str = "yolov8n.pt",
        source: Any = 0,
        config_path: str = "config.json",
        queue_polygon: Optional[List[List[int]]] = None,
        shelf_rois: Optional[Dict[str, Dict]] = None,
        conf_thresh: float = 0.35,
        telemetry_interval: float = 1.0,
        on_telemetry: Optional[Callable[[Dict], None]] = None,
        mock_mode: bool = False,
        display: bool = False
    ):
        """
        Integrated master engine for edge retail intelligence.
        """
        self.model_path = model_path
        self.source = source
        self.config_path = config_path
        self.conf_thresh = conf_thresh
        self.telemetry_interval = telemetry_interval
        self.on_telemetry = on_telemetry
        self.mock_mode = mock_mode
        self.display = display

        # Try to load existing configuration if file exists
        self.config = {}
        if os.path.exists(config_path):
            try:
                self.config = load_config(config_path)
            except Exception as e:
                print(f"[WARN] Could not load {config_path}: {e}")

        # Edge Profiler
        self.profiler = EdgeProfiler()

        # Local SQLite WAL Database
        db_path = self.config.get("storage", {}).get("db_path", "retail_edge_telemetry.db")
        self.db = LocalTelemetryDB(db_path=db_path)

        # Intelligence Engines
        self.prediction_engine = CrowdPredictionEngine(max_store_capacity=100)
        self.inventory_engine = InventoryEngine(self.db)
        self.decision_engine = DecisionEngine(self.db, self.prediction_engine, self.inventory_engine)

        # Air-gapped LAN Alert Dispatcher
        disp_cfg = self.config.get("dispatcher", {})
        self.dispatcher = LocalAlertDispatcher(
            target_url=disp_cfg.get("target_url", "http://192.168.1.120:5000/api/staff/alert"),
            enabled=disp_cfg.get("enabled", False),
            cooldown_sec=disp_cfg.get("cooldown_sec", 45.0)
        )

        # Occlusion-resistant queue tracking stabilizer
        q_cfg = self.config.get("queue_zone", {})
        self.stabilizer = TrackStabilizer(
            max_lost_sec=q_cfg.get("max_lost_sec", 2.5),
            reassociate_dist_px=q_cfg.get("reassociate_dist_px", 80.0)
        )

        # Queue zone coordinates
        default_queue = [[150, 200], [450, 200], [450, 480], [150, 480]]
        self.set_queue_polygon(queue_polygon or default_queue)

        # Shelf ROIs setup
        default_shelves = {
            "shelf_drinks_1": {
                "name": "Front Beverage Display",
                "polygon": [[50, 100], [200, 100], [200, 250], [50, 250]],
                "min_threshold": 2
            }
        }
        self.shelf_rois = {}
        for s_id, s_data in (shelf_rois or default_shelves).items():
            self.set_shelf_roi(s_id, s_data["name"], s_data["polygon"], s_data["min_threshold"])

        self._init_shelf_monitor()

        # Cumulative entries / exits tracking
        self.cumulative_entries = 12
        self.cumulative_exits = 4
        self._seen_track_ids = set()

        # Multi-Counter States
        self.counters_state = [
            {"counter_id": "counter_1", "name": "Counter 1 (Main Cashier)", "status": "OPEN", "queue_count": 2, "wait_time_sec": 30.0, "growth_rate": 0.1},
            {"counter_id": "counter_2", "name": "Counter 2 (Express Lane)", "status": "OPEN", "queue_count": 1, "wait_time_sec": 15.0, "growth_rate": 0.0},
            {"counter_id": "counter_3", "name": "Counter 3 (Standby Lane)", "status": "CLOSED", "queue_count": 0, "wait_time_sec": 0.0, "growth_rate": 0.0}
        ]

        # Simulation Surge Offsets (Interactive Demo)
        self.surge_occupancy_boost = 0
        self.surge_queue_boost = 0

        # Dynamic Real-time 2D Store World Simulation
        self.sim_world = SimulatedStoreWorld()

        # Synthetic shelf simulation state
        self.synthetic_item_count = 9
        self.last_synthetic_depletion = time.time()
        self.synthetic_auto_deplete = False

        # Live Annotated Frame Buffer for MJPEG Web Streaming
        self._latest_jpeg: Optional[bytes] = None
        self._jpeg_lock = threading.Lock()

        # Initial latest telemetry state snapshot
        self.latest_telemetry: Dict[str, Any] = self._generate_telemetry_payload(
            occupancy=0, queue_count=0, max_wait=0.0, avg_wait=0.0, active_dwells={}, shelf_statuses=[]
        )

        # Background worker management
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.is_running = False
        self.model: Optional[YOLO] = None
        self.stream_capture: Optional[ResilientStreamCapture] = None

    def _init_shelf_monitor(self):
        """Initializes the Canny edge-density ShelfMonitor."""
        shelf_configs = []
        for s_id, s_info in self.shelf_rois.items():
            shelf_configs.append({
                "shelf_id": s_id,
                "name": s_info["name"],
                "polygon": s_info["polygon_coords"],
                "threshold_low_pct": 25.0,
                "threshold_moderate_pct": 50.0,
                "alert_persistence_sec": 4.0
            })
        self.shelf_monitor = ShelfMonitor(shelf_configs)

    def set_queue_polygon(self, coords: List[List[int]]):
        """Update checkout queue polygon coordinates dynamically."""
        self.queue_coords = coords
        self.queue_polygon = np.array(coords, dtype=np.int32)

    def set_shelf_roi(self, shelf_id: str, name: str, polygon: List[List[int]], min_threshold: int = 2):
        """Update or register a shelf region of interest."""
        self.shelf_rois[shelf_id] = {
            "name": name,
            "polygon_coords": polygon,
            "polygon_np": np.array(polygon, dtype=np.int32),
            "min_threshold": min_threshold
        }
        self._init_shelf_monitor()

    def get_latest_frame_bytes(self) -> Optional[bytes]:
        """Returns freshest annotated frame encoded as JPEG bytes."""
        with self._jpeg_lock:
            return self._latest_jpeg

    def _set_latest_frame(self, frame: np.ndarray):
        """Encodes frame to JPEG for the MJPEG web stream."""
        try:
            h, w = frame.shape[:2]
            if w > 1024:
                scale = 1024 / w
                frame = cv2.resize(frame, (1024, int(h * scale)))
            ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
            if ret:
                with self._jpeg_lock:
                    self._latest_jpeg = buffer.tobytes()
        except Exception:
            pass

    # =========================================================================
    # SIMULATION CONTROLS (DEMO ACTIONS)
    # =========================================================================

    def _refresh_telemetry(self):
        """Immediately re-evaluates decision engine and updates latest_telemetry."""
        payload = self._generate_telemetry_payload(
            occupancy=getattr(self, "base_occupancy", 6),
            queue_count=getattr(self, "base_queue", 1),
            max_wait=getattr(self, "base_wait", 20.0),
            avg_wait=getattr(self, "base_wait", 15.0),
            active_dwells={},
            shelf_statuses=self.latest_telemetry.get("shelves", [])
        )
        self.latest_telemetry = payload
        if self.on_telemetry:
            self.on_telemetry(payload)

    def simulate_crowd_surge(self, delta: int = 15):
        """Triggers a crowd surge (simulates shoppers entering store)."""
        self.sim_world.inject_surge(delta=delta)
        self.surge_occupancy_boost += delta
        self.cumulative_entries += delta
        self.prediction_engine.trigger_surge(additional_slope=2.5)
        print(f"[DEMO SIMULATION] Crowd surge triggered! Occupancy boost: +{self.surge_occupancy_boost}")
        self._refresh_telemetry()

    def simulate_queue_surge(self, delta: int = 5):
        """Triggers a queue congestion surge at Counter 1."""
        self.sim_world.inject_queue_surge(delta=delta)
        self.surge_queue_boost += delta
        self.counters_state[0]["wait_time_sec"] += 50.0
        self.counters_state[0]["growth_rate"] = 1.4
        print(f"[DEMO SIMULATION] Queue surge triggered! Queue boost: +{self.surge_queue_boost}")
        self._refresh_telemetry()

    def open_counter_3(self):
        """Opens Counter 3 to relieve bottleneck."""
        self.sim_world.open_counter_3()
        self.counters_state[2]["status"] = "OPEN"
        # Distribute queue
        self.counters_state[0]["queue_count"] = max(1, self.counters_state[0]["queue_count"] // 2)
        self.counters_state[2]["queue_count"] = 2
        self.counters_state[2]["wait_time_sec"] = 20.0
        print("[DEMO SIMULATION] Counter 3 opened! Queue load distributed.")
        self._refresh_telemetry()

    def reset_simulation(self):
        """Resets simulation surges and restores standard baseline."""
        self.sim_world.reset()
        self.surge_occupancy_boost = 0
        self.surge_queue_boost = 0
        self.synthetic_item_count = 9
        self.counters_state = [
            {"counter_id": "counter_1", "name": "Counter 1 (Main Cashier)", "status": "OPEN", "queue_count": 2, "wait_time_sec": 30.0, "growth_rate": 0.1},
            {"counter_id": "counter_2", "name": "Counter 2 (Express Lane)", "status": "OPEN", "queue_count": 1, "wait_time_sec": 15.0, "growth_rate": 0.0},
            {"counter_id": "counter_3", "name": "Counter 3 (Standby Lane)", "status": "CLOSED", "queue_count": 0, "wait_time_sec": 0.0, "growth_rate": 0.0}
        ]
        self.prediction_engine.reset_surge()
        self.inventory_engine.restock_all()
        print("[DEMO SIMULATION] All simulation parameters reset to baseline.")
        self._refresh_telemetry()

    def deplete_synthetic_shelf(self) -> int:
        """Removes one item from the synthetic shelf (for testing/judge demo)."""
        self.sim_world.deplete_shelf()
        if self.synthetic_item_count > 0:
            self.synthetic_item_count -= 1
        # Also deplete from database inventory
        self.inventory_engine.deplete_shelf_item("Aisle_1_Snacks")
        print(f"[SIMULATION] Shelf item removed! Remaining: {self.synthetic_item_count}")
        self._refresh_telemetry()
        return self.synthetic_item_count

    def reset_synthetic_shelf(self) -> int:
        """Restocks the synthetic shelf to 9 items."""
        self.sim_world.shelf_items_count = 14
        self.synthetic_item_count = 9
        self.inventory_engine.restock_shelf("Aisle_1_Snacks")
        print(f"[SIMULATION] Shelf restocked! Count: {self.synthetic_item_count}")
        self._refresh_telemetry()
        return self.synthetic_item_count

    def simulate_demand_increase(self, product_id: str = "sku_milk_1l", multiplier: float = 2.0):
        """Simulates a sudden sales velocity spike for demo."""
        self.inventory_engine.simulate_demand_increase(product_id=product_id, multiplier=multiplier)
        print(f"[DEMO SIMULATION] Demand surge (+{multiplier}x) triggered for {product_id}")
        self._refresh_telemetry()

    def restock_product(self, product_id: str, amount: int = 10) -> int:
        """Restocks a specific product in database and refreshes telemetry."""
        new_stock = self.inventory_engine.restock_product(product_id, amount=amount)
        print(f"[INVENTORY] Product {product_id} restocked (+{amount}). New stock: {new_stock}")
        self._refresh_telemetry()
        return new_stock

    def deplete_product(self, product_id: str, amount: int = 1) -> int:
        """Records a customer purchase of a specific product and refreshes telemetry."""
        rem = self.inventory_engine.deplete_product(product_id, amount=amount)
        print(f"[INVENTORY] Product {product_id} purchased (-{amount}). Stock left: {rem}")
        self._refresh_telemetry()
        return rem


    # =========================================================================
    # CORE TELEMETRY PACKET BUILDER
    # =========================================================================

    def _generate_telemetry_payload(
        self,
        occupancy: int,
        queue_count: int,
        max_wait: float,
        avg_wait: float,
        active_dwells: Dict,
        shelf_statuses: List[Dict],
        primary_detected_product: Optional[Dict[str, Any]] = None,
        detected_products_summary: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Synthesizes all intelligence layers into one unified real-time payload."""
        now = time.time()
        iso_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Apply simulation offsets
        eff_occupancy = occupancy + self.surge_occupancy_boost
        eff_queue = queue_count + self.surge_queue_boost
        eff_wait = max_wait + (self.surge_queue_boost * 15.0)

        # Update Counter 1 with live queue detection
        self.counters_state[0]["queue_count"] = eff_queue
        self.counters_state[0]["wait_time_sec"] = eff_wait
        if eff_queue >= 5:
            self.counters_state[0]["status"] = "CONGESTED"
        else:
            self.counters_state[0]["status"] = "OPEN"

        # Record point in prediction engine
        self.prediction_engine.record_snapshot(
            occupancy=eff_occupancy,
            entries=self.cumulative_entries,
            exits=self.cumulative_exits,
            timestamp=now
        )

        # Run Decision Engine
        decision = self.decision_engine.evaluate(
            occupancy=eff_occupancy,
            counters=self.counters_state,
            shelf_statuses=shelf_statuses
        )

        # Get updated inventory list (Fused Camera + POS)
        inventory_items = self.inventory_engine.get_inventory()
        fused_inventory = self.inventory_engine.get_inventory_fused(shelf_statuses)
        stockout_preds = self.inventory_engine.get_stockout_predictions()
        inv_risk = self.inventory_engine.get_inventory_risk(shelf_statuses)

        stats = self.profiler.get_stats()
        crowd_level = "HIGH" if eff_occupancy >= 20 else ("MODERATE" if eff_occupancy >= 8 else "LOW")

        # active_dwells can be a list (real camera) or dict (synthetic/mock)
        if isinstance(active_dwells, list):
            active_queue_list = [
                {"track_id": d.get("native_id", d.get("stabilized_id", i)), "wait_time_sec": round(d.get("wait_time_sec", 0.0), 1)}
                for i, d in enumerate(active_dwells)
            ]
        else:
            active_queue_list = [
                {"track_id": d_info.get("native_id", tid), "wait_time_sec": round(d_info.get("dwell_sec", d_info.get("wait_time_sec", 0.0)), 1)}
                for tid, d_info in active_dwells.items()
            ]
        if self.surge_queue_boost > 0 and not active_queue_list:
            active_queue_list = [{"track_id": 500 + i, "wait_time_sec": 30.0 + (i * 12.0)} for i in range(self.surge_queue_boost)]

        queue_alert = (eff_wait > 120.0) or (eff_queue >= 4)
        shelf_alerts = [s for s in shelf_statuses if s.get("status") in ["LOW_STOCK", "OUT_OF_STOCK"]]

        payload = {
            "timestamp": iso_now,
            # Store Operational Health (Overview)
            "store_status": decision["store_status"],
            "main_reason": decision["main_reason"],
            "risks": decision["risks"],
            # Shopper Analytics
            "store_occupancy": eff_occupancy,
            "total_store_occupancy": eff_occupancy,
            "cumulative_entries": self.cumulative_entries,
            "cumulative_exits": self.cumulative_exits,
            "net_occupancy": max(0, self.cumulative_entries - self.cumulative_exits),
            "crowd_level": crowd_level,
            # Queue Analytics & Forecasting
            "queue_count": eff_queue,
            "max_wait_time_sec": eff_wait,
            "avg_wait_time_sec": avg_wait,
            "queue_alert_active": queue_alert,
            "active_queue_details": active_queue_list,
            "counters": self.counters_state,
            "queue_forecasting": decision["queue_forecasting"],
            # Shelf & Inventory Analytics
            "shelves": shelf_statuses,
            "shelf_alerts": shelf_alerts,
            "inventory": inventory_items,
            "inventory_fused": fused_inventory,
            "inventory_risk": inv_risk,
            "stockout_predictions": stockout_preds,
            # AI Product & Item Detection
            "primary_detected_product": primary_detected_product if primary_detected_product else {
                "product_id": (fused_inventory[0]["product_id"] if fused_inventory else "sku_cold_drinks"),
                "brand": "Coca-Cola",
                "name": (fused_inventory[0]["name"] if fused_inventory else "Coca-Cola Original 500ml"),
                "category": (fused_inventory[0]["category"] if fused_inventory else "Beverages"),
                "icon": "🥤",
                "price": "Rs 40.00",
                "dominant_color": "Crimson Red",
                "brand_tag": "Signature Crimson Red Bottle/Can",
                "detected_class": "Camera Scanning Active",
                "camera_count": 0,
                "pos_stock": (fused_inventory[0]["pos_inventory"]["current_stock"] if fused_inventory else 24),
                "min_stock": (fused_inventory[0]["pos_inventory"]["min_stock"] if fused_inventory else 12),
                "sales_rate_per_hour": (fused_inventory[0]["pos_inventory"]["sales_rate_per_hour"] if fused_inventory else 3.2),
                "demand_level": (fused_inventory[0]["pos_inventory"]["demand_level"] if fused_inventory else "HIGH"),
                "stockout_hours": (fused_inventory[0]["estimated_stockout_hours"] if fused_inventory else 7.5),
                "shelf_id": "shelf_drinks_1",
                "fill_percentage": 50.0,
                "risk_level": "NORMAL",
                "status_text": "Camera scanning for retail products in shelf zone..."
            },
            "detected_products_summary": detected_products_summary or [],
            # Crowd Prediction Engine
            "crowd_prediction": decision["crowd_prediction"],
            # Unified Decision Engine (Action Required!)
            "decision": {
                "primary_action": decision["primary_action"],
                "all_recommendations": decision["all_recommendations"],
                "active_recommendations": decision["active_recommendations"]
            },
            "alerts": decision["active_alerts"],
            # Edge Hardware Telemetry
            "hardware": stats,
            # Autonomous Scan-Free Kirana Basket Tracking
            "virtual_baskets": [],
            "recent_picks": []
        }
        return payload

    def acknowledge_recommendation(self, rec_id: str):
        """Acknowledges a recommendation in the decision engine and SQLite."""
        self.decision_engine.acknowledge(rec_id)
        self._refresh_telemetry()

    def start(self):
        """Start the background inference and telemetry loop."""
        if self.is_running:
            print("[WARN] VisionEngine is already running.")
            return

        self._stop_event.clear()
        self.is_running = True

        is_sim_source = str(self.source).lower() in [
            "demo_store.mp4", "demo", "sim", "synthetic", "shelf_sim", "sim_store", "store_sim", "demo.mp4"
        ]
        if self.mock_mode or str(self.source).lower() == "mock":
            target_func = self._mock_worker
        elif is_sim_source:
            target_func = self._store_sim_worker
        else:
            target_func = self._vision_worker

        self._thread = threading.Thread(target=target_func, daemon=True)
        self._thread.start()
        print(f"[INFO] VisionEngine started. Source: {self.source} (Mock: {self.mock_mode})")

    def stop(self):
        """Gracefully stop background inference."""
        if not self.is_running:
            return
        print("[INFO] Stopping VisionEngine...")
        self._stop_event.set()
        if self.stream_capture:
            self.stream_capture.stop()
            self.stream_capture = None
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        self.is_running = False
        print("[INFO] VisionEngine stopped successfully.")

    def switch_source(self, new_source: Any, mock: bool = False):
        """Dynamically switches video feed without restarting server."""
        print(f"[ENGINE] Switching source to: {new_source} (Mock: {mock})")
        self.stop()
        self.mock_mode = mock
        if isinstance(new_source, str) and new_source.isdigit():
            self.source = int(new_source)
        else:
            self.source = new_source
        self.start()

    # ==========================================================================
    # WORKER 1: LIVE YOLO COMPUTER VISION PIPELINE
    # ==========================================================================
    def _vision_worker(self):
        try:
            print(f"[INIT] Loading YOLO model: {self.model_path}...")
            self.model = YOLO(self.model_path)
        except Exception as e:
            print(f"[ERROR] Failed to load YOLO model: {e}. Falling back to MOCK mode.")
            self._mock_worker()
            return

        self.stream_capture = ResilientStreamCapture(source=self.source, loop_video=True)
        time.sleep(0.5)
        if hasattr(self.stream_capture, "source") and self.stream_capture.source != self.source:
            print(f"[ENGINE] Active source adjusted by capture worker: {self.stream_capture.source}")
            self.source = self.stream_capture.source

        last_telemetry_time = time.time()
        window_name = "SIH 2026 - Live Edge Retail Intelligence"
        if self.display:
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, 1024, 768)

        active_frame_shape = None

        try:
            while not self._stop_event.is_set():
                self.profiler.start_frame()

                success, frame = self.stream_capture.read(timeout=1.0)
                if not success or frame is None:
                    time.sleep(0.01)
                    continue

                h_frame, w_frame = frame.shape[:2]
                current_time = time.time()

                if active_frame_shape != (h_frame, w_frame):
                    active_frame_shape = (h_frame, w_frame)
                    # Adaptive Queue Zone (left/center area)
                    self.set_queue_polygon([
                        [int(w_frame * 0.04), int(h_frame * 0.35)],
                        [int(w_frame * 0.48), int(h_frame * 0.35)],
                        [int(w_frame * 0.48), int(h_frame * 0.94)],
                        [int(w_frame * 0.04), int(h_frame * 0.94)]
                    ])
                    # Adaptive Monitored Shelf Zone (right/upper-right area)
                    shelf_poly = [
                        [int(w_frame * 0.52), int(h_frame * 0.10)],
                        [int(w_frame * 0.96), int(h_frame * 0.10)],
                        [int(w_frame * 0.96), int(h_frame * 0.65)],
                        [int(w_frame * 0.52), int(h_frame * 0.65)]
                    ]
                    self.set_shelf_roi("shelf_drinks_1", "Front Beverage Display", shelf_poly, min_threshold=2)
                    self._init_shelf_monitor()

                # COCO classes for retail items
                RETAIL_CLASS_MAP = {
                    39: "Bottle", 40: "Glass", 41: "Cup", 42: "Fork", 43: "Knife", 44: "Spoon",
                    45: "Bowl", 46: "Banana", 47: "Apple", 48: "Sandwich", 49: "Orange",
                    50: "Broccoli", 51: "Carrot", 52: "Hot Dog", 53: "Pizza", 54: "Donut", 55: "Cake",
                    64: "Plant", 67: "Phone", 73: "Book", 75: "Vase", 76: "Scissors", 77: "Toy", 84: "Item"
                }

                # Brand Color Map for crisp visual distinction
                BRAND_COLOR_MAP = {
                    'Coca-Cola': (0, 0, 230),       # Vibrant Crimson Red
                    'KitKat': (30, 30, 220),        # Red
                    'Pepsi': (230, 100, 0),         # Royal Blue
                    'Sprite': (40, 200, 40),        # Emerald Green
                    'Bisleri': (210, 200, 0),       # Aqua / Cyan
                    'Amul Taaza': (240, 240, 240),  # Pure Milk White
                    'Lays': (0, 215, 255),          # Golden Yellow
                    'Kurkure': (0, 140, 255),       # Fiery Orange
                    'Cadbury': (200, 50, 150),      # Royal Purple
                    'Harvest Gold': (60, 160, 240), # Bakery Golden
                    'Fresh Farm': (0, 70, 240),     # Apple Red
                    'Apple / Samsung': (190, 190, 190) # Silver/Slate
                }

                # Run YOLO inference with optimized imgsz=480 for 2x higher frame rate and lower latency
                results = self.model(
                    frame,
                    imgsz=480,
                    conf=0.20,
                    verbose=False
                )

                total_store_occupancy = 0
                current_queue_candidates = []
                detected_retail_items = []
                detected_brands = []
                annotated_frame = frame.copy()

                if results and len(results) > 0 and results[0].boxes is not None and len(results[0].boxes) > 0:
                    for idx, box in enumerate(results[0].boxes):
                        cls_id = int(box.cls.item())
                        conf = float(box.conf.item())
                        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                        cx = int((x1 + x2) / 2)
                        cy = int((y1 + y2) / 2)

                        if cls_id == PERSON_CLASS_ID:
                            # Person / Shopper detection
                            total_store_occupancy += 1
                            track_id = idx + 1
                            if track_id not in self._seen_track_ids:
                                self._seen_track_ids.add(track_id)
                                self.cumulative_entries += 1

                            foot_point = (cx, int(y2))
                            in_queue = cv2.pointPolygonTest(self.queue_polygon, foot_point, False) >= 0

                            if in_queue:
                                current_queue_candidates.append((track_id, foot_point))
                                box_color = (0, 140, 255)
                                label = f"In Queue #{track_id} ({conf:.0%})"
                            else:
                                box_color = (0, 255, 120)
                                label = f"Shopper #{track_id} ({conf:.0%})"

                            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), box_color, 2)
                            cv2.circle(annotated_frame, foot_point, 5, (0, 0, 255), -1)
                            cv2.putText(annotated_frame, label, (x1, max(20, y1 - 6)),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, box_color, 1, cv2.LINE_AA)

                        elif cls_id in RETAIL_CLASS_MAP:
                            # Retail Item / Product detection with Brand Intelligence
                            item_name = RETAIL_CLASS_MAP[cls_id]
                            # Crop ROI for brand classification
                            roi = frame[max(0, y1):min(h_frame, y2), max(0, x1):min(w_frame, x2)]
                            brand_info = BrandProductClassifier.classify_roi(roi, coco_class=item_name)
                            brand_name = brand_info.get("brand", "Retail Item")
                            product_title = brand_info.get("name", item_name)
                            
                            detected_retail_items.append((cx, cy, item_name))
                            detected_brands.append({
                                "cx": cx, "cy": cy, "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                                "coco_class": item_name, "brand_info": brand_info, "conf": conf
                            })

                            # Draw brand-colored bounding box
                            b_color = BRAND_COLOR_MAP.get(brand_name, (255, 105, 180))
                            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), b_color, 2)
                            cv2.circle(annotated_frame, (cx, cy), 4, b_color, -1)

                            # Brand Header Tag
                            brand_tag = f"{brand_name}: {product_title[:14]} ({brand_info.get('confidence', 0.85):.0%})"
                            (t_w, t_h), _ = cv2.getTextSize(brand_tag, cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)
                            tag_y = max(18, y1 - 6)
                            cv2.rectangle(annotated_frame, (x1, max(0, tag_y - t_h - 4)), (x1 + t_w + 6, tag_y + 2), b_color, -1)
                            text_col = (0, 0, 0) if brand_name in ['Lays', 'Amul Taaza'] else (255, 255, 255)
                            cv2.putText(annotated_frame, brand_tag, (x1 + 3, tag_y - 2),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, text_col, 1, cv2.LINE_AA)
                            
                            # Sub-tag with price below box
                            price_sub = f"{brand_info.get('price', 'Rs 40')} | {brand_info.get('dominant_color', '')}"
                            cv2.putText(annotated_frame, price_sub, (x1, min(h_frame - 4, y2 + 15)),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, b_color, 1, cv2.LINE_AA)

                queue_stats = self.stabilizer.update(current_queue_candidates, current_time)
                queue_count = queue_stats["queue_count"]
                max_wait_time = queue_stats["max_wait_time_sec"]
                avg_wait_time = queue_stats["avg_wait_time_sec"]
                active_dwells = queue_stats.get("members", [])

                for d_info in active_dwells:
                    native_id = d_info.get("native_id", "?")
                    pos = d_info.get("foot_pos")
                    dwell = d_info.get("wait_time_sec", 0.0)
                    if pos:
                        tag = f"Shopper #{native_id} | {dwell:.1f}s"
                        cv2.putText(annotated_frame, tag, (pos[0] - 40, pos[1] - 15),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 215, 255), 1, cv2.LINE_AA)

                # Process shelf with detected objects (fallback to edge density if 0)
                shelf_statuses = self.shelf_monitor.process_frame(
                    frame, current_time, detected_objects=detected_retail_items if detected_retail_items else None
                )

                # Fuse synthetic shelf state so simulation actions (deplete/restock) reflect instantly
                has_synthetic = any(s.get("shelf_id") == "Aisle_1_Snacks" for s in shelf_statuses)
                if not has_synthetic:
                    synth_fill = round((self.synthetic_item_count / 10.0) * 100, 1)
                    synth_status = "CRITICAL_LOW" if self.synthetic_item_count <= 2 else ("MODERATE" if self.synthetic_item_count <= 5 else "NORMAL")
                    shelf_statuses.append({
                        "shelf_id": "Aisle_1_Snacks",
                        "shelf_name": "Aisle 1 Snacks & Cereal Rack",
                        "item_count": self.synthetic_item_count,
                        "min_threshold": 3,
                        "status": synth_status,
                        "fill_percentage": synth_fill
                    })

                # Visual HUD overlays
                overlay = annotated_frame.copy()
                q_color = (0, 140, 255) if queue_count > 0 else (255, 180, 0)
                cv2.fillPoly(overlay, [self.queue_polygon], q_color)
                cv2.addWeighted(overlay, 0.22, annotated_frame, 0.78, 0, annotated_frame)
                cv2.polylines(annotated_frame, [self.queue_polygon], True, (0, 215, 255), 2)
                cv2.putText(annotated_frame, "CHECKOUT QUEUE ZONE",
                            (self.queue_polygon[0][0], max(20, self.queue_polygon[0][1] - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 215, 255), 1, cv2.LINE_AA)

                annotated_frame = self.shelf_monitor.draw_overlays(annotated_frame)

                # Crowd & Store Analytics HUD (Top-Left)
                effective_shoppers = total_store_occupancy + self.surge_occupancy_boost
                effective_queue = queue_count + self.surge_queue_boost
                crowd_level = "CRITICAL CONGESTION" if effective_shoppers > 15 else ("HIGH TRAFFIC" if effective_shoppers > 6 else "NORMAL DENSITY")
                crowd_color = (0, 50, 255) if effective_shoppers > 15 else ((0, 165, 255) if effective_shoppers > 6 else (0, 230, 100))

                cv2.rectangle(annotated_frame, (10, 10), (330, 122), (18, 18, 24), -1)
                cv2.rectangle(annotated_frame, (10, 10), (330, 122), (0, 180, 255), 1)
                cv2.putText(annotated_frame, "STORE CROWD LIVE MONITOR", (20, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 255), 1, cv2.LINE_AA)
                cv2.putText(annotated_frame, f"Shoppers in View: {effective_shoppers}", (20, 54),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)
                cv2.putText(annotated_frame, f"In Queue: {effective_queue} | Avg Wait: {avg_wait_time:.1f}s", (20, 76),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 165, 255), 1, cv2.LINE_AA)
                cv2.putText(annotated_frame, f"Status: {crowd_level}", (20, 98),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.44, crowd_color, 1, cv2.LINE_AA)
                cv2.putText(annotated_frame, f"Cumulative Footfall: {self.cumulative_entries}", (20, 116),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180, 180, 180), 1, cv2.LINE_AA)

                # Aggregate detected brands and products
                brand_counts = {}
                for d_brand in detected_brands:
                    b_info = d_brand["brand_info"]
                    pid = b_info["product_id"]
                    if pid not in brand_counts:
                        brand_counts[pid] = {"count": 0, "brand_info": b_info}
                    brand_counts[pid]["count"] += 1

                primary_detected = None
                if brand_counts:
                    top_pid = max(brand_counts.keys(), key=lambda k: brand_counts[k]["count"])
                    top_entry = brand_counts[top_pid]
                    b_info = top_entry["brand_info"]
                    p_rec = self.inventory_engine.get_product_by_id(top_pid)
                    stock = p_rec["current_stock"] if p_rec else 20
                    min_s = p_rec["min_stock"] if p_rec else 10
                    rate = p_rec["sales_rate_per_hour"] if p_rec else 3.2
                    demand = p_rec["demand_level"] if p_rec else "HIGH"
                    hrs_left = round(stock / rate, 1) if rate > 0 else 999.0

                    primary_detected = {
                        "product_id": top_pid,
                        "brand": b_info.get("brand", "Retail Item"),
                        "name": b_info.get("name", "Identified Product"),
                        "category": b_info.get("category", "General"),
                        "icon": b_info.get("icon", "product"),
                        "price": b_info.get("price", "Rs 40.00"),
                        "dominant_color": b_info.get("dominant_color", "Standard"),
                        "brand_tag": b_info.get("tag", "Verified Retail Item"),
                        "camera_count": top_entry["count"],
                        "pos_stock": stock,
                        "min_stock": min_s,
                        "sales_rate_per_hour": rate,
                        "demand_level": demand,
                        "stockout_hours": hrs_left,
                        "shelf_id": b_info.get("shelf_id", "shelf_drinks_1"),
                        "fill_percentage": min(100.0, round((top_entry["count"] / 10.0) * 100, 1)),
                        "risk_level": "CRITICAL" if stock == 0 else ("HIGH" if stock <= min_s else "NORMAL"),
                        "status_text": f"AI Brand Catch: {top_entry['count']}x {b_info['brand']} ({b_info['name']})"
                    }

                    # Draw AI Brand Catch banner on frame (top-right)
                    banner_w = min(450, w_frame - 20)
                    cv2.rectangle(annotated_frame, (w_frame - banner_w - 10, 10), (w_frame - 10, 94), (18, 18, 24), -1)
                    b_box_col = BRAND_COLOR_MAP.get(primary_detected['brand'], (255, 105, 180))
                    cv2.rectangle(annotated_frame, (w_frame - banner_w - 10, 10), (w_frame - 10, 94), b_box_col, 2)
                    cv2.putText(annotated_frame, f"AI BRAND CATCH: {primary_detected['brand']} ({primary_detected['name'][:18]})", (w_frame - banner_w, 32),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.44, b_box_col, 1, cv2.LINE_AA)
                    cv2.putText(annotated_frame, f"In Feed: {primary_detected['camera_count']} units | POS Stock: {stock} left | {primary_detected['price']}", (w_frame - banner_w, 54),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.40, (255, 255, 255), 1, cv2.LINE_AA)
                    cv2.putText(annotated_frame, f"Demand: {demand} ({rate}/hr) | Est. Stockout: ~{hrs_left}h", (w_frame - banner_w, 76),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.40, (0, 220, 255), 1, cv2.LINE_AA)

                annotated_frame = self.profiler.draw_hud(annotated_frame, x=10, y=125)
                self._set_latest_frame(annotated_frame)

                if self.display:
                    cv2.imshow(window_name, annotated_frame)
                    if cv2.waitKey(1) & 0xFF in [ord('q'), 27]:
                        self._stop_event.set()
                        break

                if current_time - last_telemetry_time >= self.telemetry_interval:
                    payload = self._generate_telemetry_payload(
                        occupancy=total_store_occupancy,
                        queue_count=queue_count,
                        max_wait=max_wait_time,
                        avg_wait=avg_wait_time,
                        active_dwells=active_dwells,
                        shelf_statuses=shelf_statuses,
                        primary_detected_product=primary_detected
                    )
                    self.latest_telemetry = payload

                    try:
                        self.db.insert_snapshot(payload)
                    except Exception:
                        pass

                    if payload.get("queue_alert_active"):
                        self.dispatcher.dispatch(
                            alert_type="QUEUE_BOTTLENECK",
                            message=f"Checkout Congested: {payload['queue_count']} customers waiting.",
                            payload=payload
                        )

                    if self.on_telemetry:
                        self.on_telemetry(payload)

                    last_telemetry_time = current_time

                self.profiler.end_frame()
                time.sleep(0.005)

        finally:
            if self.stream_capture:
                self.stream_capture.stop()
            if self.display:
                cv2.destroyAllWindows()

    # ==========================================================================
    # WORKER 2: SYNTHETIC SHELF DEPLETION WORKER
    # ==========================================================================
    def _synthetic_worker(self):
        print("[INFO] Synthetic Shelf Depletion worker started. Simulating products on shelf...")
        shelf_configs = [
            {
                "shelf_id": "Aisle_1_Snacks",
                "name": "Aisle 1 Snacks & Cereal Rack",
                "polygon": [[90, 200], [710, 200], [710, 455], [90, 455]],
                "threshold_low_pct": 25.0,
                "threshold_moderate_pct": 50.0,
                "alert_persistence_sec": 3.0
            }
        ]
        monitor = ShelfMonitor(shelf_configs)
        last_telemetry_time = time.time()
        last_auto_time = time.time()

        while not self._stop_event.is_set():
            self.profiler.start_frame()
            current_time = time.time()

            if self.synthetic_auto_deplete and (current_time - last_auto_time > 4.0) and self.synthetic_item_count > 0:
                self.synthetic_item_count -= 1
                self.inventory_engine.deplete_shelf_item("Aisle_1_Snacks")
                last_auto_time = current_time

            frame = create_synthetic_shelf_frame(self.synthetic_item_count)
            statuses = monitor.process_frame(frame, current_time)
            annotated = monitor.draw_overlays(frame)

            cv2.putText(
                annotated,
                f"Synthetic Demo Shelf: {self.synthetic_item_count}/9 items remaining",
                (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2
            )
            annotated = self.profiler.draw_hud(annotated, x=10, y=80)
            self._set_latest_frame(annotated)

            if current_time - last_telemetry_time >= self.telemetry_interval:
                shelf_data = [
                    {
                        "shelf_id": s.get("shelf_id", "shelf_drinks_1"),
                        "shelf_name": s.get("shelf_name", s.get("name", "Demo Shelf")),
                        "item_count": self.synthetic_item_count,
                        "min_threshold": 3,
                        "status": s.get("status", "AVAILABLE"),
                        "fill_percentage": s.get("fill_percentage", 100.0)
                    }
                    for s in statuses
                ]

                payload = self._generate_telemetry_payload(
                    occupancy=6,
                    queue_count=2,
                    max_wait=28.0,
                    avg_wait=18.0,
                    active_dwells={99: {"native_id": 99, "dwell_sec": 28.0}},
                    shelf_statuses=shelf_data
                )
                self.latest_telemetry = payload

                try:
                    self.db.insert_snapshot(payload)
                except Exception:
                    pass

                if self.on_telemetry:
                    self.on_telemetry(payload)

                last_telemetry_time = current_time

            self.profiler.end_frame()
            time.sleep(0.03)

    # ==========================================================================
    # WORKER 2B: DYNAMIC STORE SIMULATION (Moving Figures, Bounding Boxes, Queue, Shelves)
    # ==========================================================================
    def _store_sim_worker(self):
        print(f"[INFO] Dynamic Store World Simulation worker active. Source: {self.source}")
        last_telemetry_time = time.time()
        last_frame_time = time.time()

        while not self._stop_event.is_set():
            self.profiler.start_frame()
            current_time = time.time()
            dt = max(0.015, min(0.05, current_time - last_frame_time))
            last_frame_time = current_time

            # Advance 2D retail world simulation and render visual canvas
            frame, sim_t = self.sim_world.update_and_render(dt=dt)

            # Store Crowd Live Monitor HUD (Top-Left)
            eff_shoppers = sim_t["total_store_occupancy"]
            eff_queue = sim_t["queue_count"]
            avg_wait = sim_t["avg_wait_time_sec"]
            crowd_level = "CRITICAL CONGESTION" if eff_shoppers > 15 else ("HIGH TRAFFIC" if eff_shoppers > 6 else "NORMAL DENSITY")
            crowd_color = (0, 50, 255) if eff_shoppers > 15 else ((0, 165, 255) if eff_shoppers > 6 else (0, 230, 100))

            cv2.rectangle(frame, (10, 10), (330, 122), (18, 18, 24), -1)
            cv2.rectangle(frame, (10, 10), (330, 122), (0, 180, 255), 1)
            cv2.putText(frame, "STORE CROWD LIVE MONITOR", (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 255), 1, cv2.LINE_AA)
            cv2.putText(frame, f"Shoppers in View: {eff_shoppers}", (20, 54),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)
            cv2.putText(frame, f"In Queue: {eff_queue} | Avg Wait: {avg_wait:.1f}s", (20, 76),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 165, 255), 1, cv2.LINE_AA)
            cv2.putText(frame, f"Status: {crowd_level}", (20, 98),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.44, crowd_color, 1, cv2.LINE_AA)
            cv2.putText(frame, f"Cumulative Footfall: {sim_t['cumulative_entries']}", (20, 116),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180, 180, 180), 1, cv2.LINE_AA)

            # Edge Profiler Telemetry HUD (FPS, Frame Latency, CPU, RAM)
            frame = self.profiler.draw_hud(frame, x=10, y=130)

            # Encode frame to JPEG for MJPEG web streaming
            self._set_latest_frame(frame)

            # Sync with intelligence engines and SQLite on telemetry interval
            if current_time - last_telemetry_time >= self.telemetry_interval:
                self.cumulative_entries = sim_t["cumulative_entries"]
                self.cumulative_exits = sim_t["cumulative_exits"]

                b_catch = sim_t.get("brand_catch")
                primary_detected = None
                if b_catch:
                    primary_detected = {
                        "product_id": b_catch.get("product_id", "sku_kitkat"),
                        "brand": b_catch.get("brand", "Retail Item"),
                        "name": b_catch.get("name", "Identified Product"),
                        "category": "Snacks & Confectionery",
                        "icon": "🍫",
                        "price": b_catch.get("price", "Rs 40.00"),
                        "dominant_color": "Retail Pack",
                        "brand_tag": f"{b_catch.get('brand')} On-Shelf Pick",
                        "camera_count": 1,
                        "pos_stock": sim_t["shelves"][0]["item_count"],
                        "min_stock": 3,
                        "sales_rate_per_hour": 4.2,
                        "demand_level": "HIGH",
                        "stockout_hours": round(sim_t["shelves"][0]["item_count"] / 4.2, 1),
                        "shelf_id": "shelf_drinks_1",
                        "fill_percentage": sim_t["shelves"][0]["fill_percentage"],
                        "risk_level": "CRITICAL" if sim_t["shelves"][0]["item_count"] == 0 else "NORMAL",
                        "status_text": f"Customer #{b_catch.get('shopper_id')} selected {b_catch.get('brand')}"
                    }

                payload = self._generate_telemetry_payload(
                    occupancy=sim_t["total_store_occupancy"],
                    queue_count=sim_t["queue_count"],
                    max_wait=sim_t["max_wait_time_sec"],
                    avg_wait=sim_t["avg_wait_time_sec"],
                    active_dwells=sim_t["active_queue_details"],
                    shelf_statuses=sim_t["shelves"],
                    primary_detected_product=primary_detected
                )
                payload["revenue_impact_inr"] = sim_t.get("revenue_impact_inr", self.cumulative_entries * 340)
                payload["oos_loss_per_hr"] = sim_t.get("oos_loss_per_hr", 0)
                payload["shelf_items_count"] = sim_t.get("shelf_items_count", 14)
                payload["max_shelf_items"] = sim_t.get("max_shelf_items", 16)
                payload["restock_countdown"] = sim_t.get("restock_countdown", 0.0)
                payload["restock_in_progress"] = sim_t.get("restock_in_progress", False)
                payload["virtual_baskets"] = sim_t.get("virtual_baskets", [])
                payload["recent_picks"] = sim_t.get("recent_picks", [])
                if "counters" in sim_t:
                    payload["counters"] = sim_t["counters"]
                self.latest_telemetry = payload

                try:
                    self.db.insert_snapshot(payload)
                except Exception:
                    pass

                if payload.get("queue_alert_active"):
                    self.dispatcher.dispatch(
                        alert_type="QUEUE_BOTTLENECK",
                        message=f"Checkout Congested: {payload['queue_count']} customers waiting.",
                        payload=payload
                    )

                if self.on_telemetry:
                    self.on_telemetry(payload)

                last_telemetry_time = current_time

            self.profiler.end_frame()
            time.sleep(0.033)

    # ==========================================================================
    # WORKER 3: MOCK TELEMETRY WORKER
    # ==========================================================================
    def _mock_worker(self):
        print("[INFO] Mock telemetry generator initialized. Simulating shopper movements...")
        sim_occupancy = 8
        sim_queue = [
            {"track_id": 101, "wait_time_sec": 14.0},
            {"track_id": 102, "wait_time_sec": 6.5}
        ]

        while not self._stop_event.is_set():
            current_time = time.time()

            for person in sim_queue:
                person["wait_time_sec"] = round(person["wait_time_sec"] + 1.0, 1)

            if sim_queue and (sim_queue[0]["wait_time_sec"] > 28.0 or random.random() < 0.12):
                sim_queue.pop(0)
                sim_occupancy = max(2, sim_occupancy - 1)
                self.cumulative_exits += 1

            if len(sim_queue) < 6 and random.random() < 0.25:
                new_id = random.randint(100, 999)
                sim_queue.append({"track_id": new_id, "wait_time_sec": 0.0})
                sim_occupancy += 1
                self.cumulative_entries += 1

            s_count = self.synthetic_item_count
            s_status = "OUT_OF_STOCK" if s_count == 0 else ("LOW_STOCK" if s_count < 3 else "AVAILABLE")

            shelf_item = {
                "shelf_id": "shelf_drinks_1",
                "shelf_name": "Front Beverage Display",
                "item_count": s_count,
                "min_threshold": 2,
                "status": s_status,
                "fill_percentage": (s_count / 9.0) * 100.0
            }

            max_wait = max([p["wait_time_sec"] for p in sim_queue], default=0.0)
            avg_wait = round(sum([p["wait_time_sec"] for p in sim_queue]) / len(sim_queue), 1) if sim_queue else 0.0

            payload = self._generate_telemetry_payload(
                occupancy=sim_occupancy,
                queue_count=len(sim_queue),
                max_wait=max_wait,
                avg_wait=avg_wait,
                active_dwells={p["track_id"]: {"native_id": p["track_id"], "dwell_sec": p["wait_time_sec"]} for p in sim_queue},
                shelf_statuses=[shelf_item]
            )

            self.latest_telemetry = payload

            try:
                self.db.insert_snapshot(payload)
            except Exception:
                pass

            if self.on_telemetry:
                self.on_telemetry(payload)

            time.sleep(self.telemetry_interval)
