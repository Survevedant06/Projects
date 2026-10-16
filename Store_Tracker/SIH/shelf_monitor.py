"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Milestone 4: Shelf Out-of-Stock (OOS) & Inventory Depletion Monitor

Provides a lightweight, zero-extra-neural-net inventory monitoring system using:
1. Edge-Density & Textural Occupancy (Canny edge feature extraction on shelf ROI).
2. Optional YOLO object detection counting (bottles, cans, boxes, etc.).
3. Temporal debouncing (alerts only trigger after stock stays low for N consecutive seconds).
4. Real-time OpenCV visual indicators (Green / Yellow / Red with fill-level gauges).
"""

import cv2
import time
import numpy as np
from typing import List, Dict, Tuple, Optional, Any


class ShelfRegion:
    """
    Represents a single monitored shelf shelf compartment or aisle section.
    """
    def __init__(
        self,
        shelf_id: str,
        name: str,
        polygon: List[List[int]],
        threshold_low_pct: float = 25.0,
        threshold_moderate_pct: float = 50.0,
        alert_persistence_sec: float = 5.0,
        baseline_edge_density: Optional[float] = None,
        max_item_capacity: int = 10
    ):
        """
        Args:
            shelf_id: Unique identifier (e.g., 'Aisle_1_Snacks')
            name: Human-readable display label (e.g., 'Snack Rack Level 2')
            polygon: List of [x, y] vertex coordinates defining the shelf ROI
            threshold_low_pct: Fill percentage below which stock is considered critically low
            threshold_moderate_pct: Fill percentage below which stock is moderate
            alert_persistence_sec: Seconds the condition must persist before firing an alert
            baseline_edge_density: Edge density value representing 100% full (auto-calibrated if None)
            max_item_capacity: Expected full item capacity when using YOLO object counting
        """
        self.shelf_id = shelf_id
        self.name = name
        self.polygon_coords = polygon
        self.polygon_np = np.array(polygon, dtype=np.int32)
        
        # Bounding box of the polygon [x, y, w, h] for fast ROI image cropping
        self.bbox_x, self.bbox_y, self.bbox_w, self.bbox_h = cv2.boundingRect(self.polygon_np)

        self.threshold_low_pct = threshold_low_pct
        self.threshold_moderate_pct = threshold_moderate_pct
        self.alert_persistence_sec = alert_persistence_sec
        self.max_item_capacity = max_item_capacity

        # Reference edge density for empty vs. full shelf
        # A full shelf with packages/labels has high edge density (e.g., ~0.08 - 0.20)
        # An empty bare metal/plastic shelf has very low edge density (e.g., ~0.01)
        self.baseline_edge_density = baseline_edge_density or 0.12

        # Dynamic State Tracking
        self.current_fill_pct: float = 100.0
        self.current_item_count: int = max_item_capacity
        self.status: str = "NORMAL"  # "NORMAL" | "MODERATE" | "CRITICAL_LOW"
        self.low_stock_start_time: Optional[float] = None
        self.alert_active: bool = False

    def update_with_edge_density(self, frame: np.ndarray, current_time: float) -> Dict[str, Any]:
        """
        Stock Estimation Method A: Computer Vision Edge-Density Analysis.
        
        Why this works without a secondary neural network:
        - Retail products have barcode lines, brand graphics, package edges, and text.
        - Empty shelves are flat painted metal or smooth plastic with near-zero edge contrast.
        - By applying Canny Edge detection specifically inside the shelf polygon mask,
          the ratio of active edge pixels correlates directly to shelf occupancy!
        """
        h_frame, w_frame = frame.shape[:2]

        # Clamp bounding box inside image boundaries
        x1 = max(0, self.bbox_x)
        y1 = max(0, self.bbox_y)
        x2 = min(w_frame, self.bbox_x + self.bbox_w)
        y2 = min(h_frame, self.bbox_y + self.bbox_h)

        if (x2 - x1) <= 0 or (y2 - y1) <= 0:
            return self._build_status_dict()

        # Crop ROI
        roi_crop = frame[y1:y2, x1:x2]

        # Create localized polygon mask for arbitrary non-rectangular shelf angles
        mask = np.zeros((y2 - y1, x2 - x1), dtype=np.uint8)
        local_polygon = self.polygon_np - np.array([x1, y1])
        cv2.fillPoly(mask, [local_polygon], 255)

        # Preprocessing: Grayscale -> Gaussian Blur to suppress sensor noise
        gray = cv2.cvtColor(roi_crop, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # Canny edge detector
        edges = cv2.Canny(blurred, threshold1=50, threshold2=150)
        masked_edges = cv2.bitwise_and(edges, edges, mask=mask)

        # Calculate Edge Density = (number of edge pixels) / (total area inside polygon)
        total_poly_area = cv2.countNonZero(mask)
        edge_pixel_count = cv2.countNonZero(masked_edges)

        if total_poly_area == 0:
            edge_density = 0.0
        else:
            edge_density = edge_pixel_count / float(total_poly_area)

        # Map edge density (0.005 -> 0%, baseline -> 100%)
        min_empty_density = 0.005
        span = max(0.001, self.baseline_edge_density - min_empty_density)
        raw_pct = ((edge_density - min_empty_density) / span) * 100.0
        self.current_fill_pct = round(float(np.clip(raw_pct, 0.0, 100.0)), 1)

        self._evaluate_alerts(current_time)
        return self._build_status_dict()

    def update_with_detections(self, detected_items_in_shelf: int, current_time: float) -> Dict[str, Any]:
        """
        Stock Estimation Method B: YOLO Detected Items Counting.
        
        Calculates fill percentage based on how many item bounding-box centers
        fall inside this shelf polygon compared against `max_item_capacity`.
        """
        self.current_item_count = detected_items_in_shelf
        pct = (detected_items_in_shelf / float(max(1, self.max_item_capacity))) * 100.0
        self.current_fill_pct = round(float(np.clip(pct, 0.0, 100.0)), 1)

        self._evaluate_alerts(current_time)
        return self._build_status_dict()

    def _evaluate_alerts(self, current_time: float):
        """
        Temporal Debouncing:
        Prevents false alarms caused by a shopper temporarily reaching in front
        of a shelf or walking past it. The shelf must remain below threshold
        continuously for `alert_persistence_sec` (e.g., 5.0 seconds).
        """
        if self.current_fill_pct < self.threshold_low_pct:
            if self.low_stock_start_time is None:
                self.low_stock_start_time = current_time

            elapsed_low = current_time - self.low_stock_start_time
            if elapsed_low >= self.alert_persistence_sec:
                self.status = "CRITICAL_LOW"
                self.alert_active = True
            else:
                # In grace period
                self.status = "LOW_PENDING"
                self.alert_active = False

        elif self.current_fill_pct < self.threshold_moderate_pct:
            self.low_stock_start_time = None
            self.status = "MODERATE"
            self.alert_active = False
        else:
            self.low_stock_start_time = None
            self.status = "NORMAL"
            self.alert_active = False

    def _build_status_dict(self) -> Dict[str, Any]:
        return {
            "shelf_id": self.shelf_id,
            "shelf_name": self.name,
            "fill_percentage": self.current_fill_pct,
            "item_count": self.current_item_count,
            "min_threshold": self.threshold_low_pct,
            "status": self.status,
            "alert_active": self.alert_active
        }


class ShelfMonitor:
    """
    Orchestrates multiple shelf regions, executes stock checks, manages
    visual HUD overlays, and yields telemetry alert payloads.
    """
    def __init__(self, shelves_config: Optional[List[Dict[str, Any]]] = None):
        self.shelves: Dict[str, ShelfRegion] = {}

        if shelves_config:
            for cfg in shelves_config:
                self.add_shelf(
                    shelf_id=cfg["shelf_id"],
                    name=cfg.get("name", cfg["shelf_id"]),
                    polygon=cfg["polygon"],
                    threshold_low_pct=cfg.get("threshold_low_pct", 25.0),
                    threshold_moderate_pct=cfg.get("threshold_moderate_pct", 50.0),
                    alert_persistence_sec=cfg.get("alert_persistence_sec", 5.0),
                    max_item_capacity=cfg.get("max_item_capacity", 10)
                )

    def add_shelf(self, shelf_id: str, name: str, polygon: List[List[int]], **kwargs):
        """Register or update a monitored shelf region."""
        region = ShelfRegion(shelf_id=shelf_id, name=name, polygon=polygon, **kwargs)
        self.shelves[shelf_id] = region

    def process_frame(
        self,
        frame: np.ndarray,
        current_time: Optional[float] = None,
        detected_objects: Optional[List[Tuple[int, int, str]]] = None
    ) -> List[Dict[str, Any]]:
        """
        Evaluates all registered shelf regions.

        Args:
            frame: Current BGR image from OpenCV
            current_time: Current epoch timestamp (defaults to time.time())
            detected_objects: Optional list of (center_x, center_y, class_name) from YOLO
        """
        now = current_time or time.time()
        results = []

        for s_id, shelf in self.shelves.items():
            if detected_objects is not None:
                # If YOLO detections provided, count objects inside shelf polygon
                count = 0
                for cx, cy, _ in detected_objects:
                    if cv2.pointPolygonTest(shelf.polygon_np, (cx, cy), False) >= 0:
                        count += 1
                status = shelf.update_with_detections(count, now)
            else:
                # Lightweight Computer Vision Edge-Density analysis
                status = shelf.update_with_edge_density(frame, now)

            results.append(status)

        return results

    def get_telemetry_alerts(self) -> List[Dict[str, Any]]:
        """
        Extracts active alerts formatted specifically for WebSocket telemetry:
        [{"shelf_id": "...", "fill_percentage": 18.5, "status": "CRITICAL_LOW"}]
        """
        alerts = []
        for shelf in self.shelves.values():
            if shelf.alert_active:
                alerts.append({
                    "shelf_id": shelf.shelf_id,
                    "shelf_name": shelf.name,
                    "fill_percentage": shelf.current_fill_pct,
                    "status": "CRITICAL_LOW"
                })
        return alerts

    def draw_overlays(self, frame: np.ndarray) -> np.ndarray:
        """
        Draws shelf boundary polygons, fill percentages, and status gauges
        directly onto the frame:
        - Green: Stocked (> 50%)
        - Yellow / Amber: Moderate (25% - 50%)
        - Red: Critically Low (< 25%)
        """
        overlay = frame.copy()

        for shelf in self.shelves.values():
            # Pick color theme based on fill percentage
            if shelf.current_fill_pct < shelf.threshold_low_pct:
                color_bgr = (0, 0, 240)    # Red (Critical)
                status_text = f"OOS ALERT ({shelf.current_fill_pct:.0f}%)"
            elif shelf.current_fill_pct < shelf.threshold_moderate_pct:
                color_bgr = (0, 200, 255)  # Amber / Yellow (Moderate)
                status_text = f"MODERATE ({shelf.current_fill_pct:.0f}%)"
            else:
                color_bgr = (0, 220, 100)  # Green (Stocked)
                status_text = f"STOCKED ({shelf.current_fill_pct:.0f}%)"

            # Fill semi-transparent polygon
            cv2.fillPoly(overlay, [shelf.polygon_np], color_bgr)

            # Draw solid polygon contour line
            cv2.polylines(frame, [shelf.polygon_np], isClosed=True, color=color_bgr, thickness=2)

            # Anchor text banner at the top-left of the shelf bounding box
            x, y = shelf.bbox_x, max(24, shelf.bbox_y)
            label = f"{shelf.name}: {status_text}"

            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
            cv2.rectangle(frame, (x, y - 20), (x + tw + 8, y), (20, 20, 20), -1)
            cv2.rectangle(frame, (x, y - 20), (x + tw + 8, y), color_bgr, 1)
            cv2.putText(frame, label, (x + 4, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)

            # Mini Fill Progress Bar under the label
            bar_width = tw + 8
            bar_fill = int((shelf.current_fill_pct / 100.0) * bar_width)
            cv2.rectangle(frame, (x, y), (x + bar_width, y + 4), (50, 50, 50), -1)
            cv2.rectangle(frame, (x, y), (x + bar_fill, y + 4), color_bgr, -1)

        # Alpha blend the semi-transparent polygon regions (20% opacity)
        cv2.addWeighted(overlay, 0.2, frame, 0.8, 0, frame)
        return frame
