"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: simulated_store.py

Provides a fully functional, dynamic 2D Retail Store World Simulation:
- Animated customer figures with realistic walking motions, leg stride, and shadows.
- Complete customer lifecycles:
  1. Entrance Door -> Customer enters store (Cumulative Footfall increments).
  2. Aisle 1 -> Customer browses shelves, picks up products (Shelf stock decrements).
  3. Checkout Queue -> Customer joins cashier line, wait timer increments.
  4. Cashier 01 -> Customer checks out and pays.
  5. Exit Door -> Customer leaves store (Exits increment, occupancy updates).
- Real-time Computer Vision Bounding Boxes:
  - Green box: "Shopper #X (95%)" when browsing/walking.
  - Vibrant Orange box: "In Queue #X (wait: 28.5s)" when in checkout queue.
  - Footpoint tracking centroid dot.
  - Transient "AI BRAND CATCH" banner when picking items.
- Full Telemetry output synchronized with Next.js Store Digital Twin.
"""

import cv2
import numpy as np
import math
import time
import random
import threading
from typing import List, Dict, Any, Tuple, Optional


CUSTOMER_COLORS = [
    (235, 130, 45),   # Royal Blue
    (50, 195, 75),    # Emerald Green
    (200, 70, 210),   # Purple
    (40, 190, 245),   # Bright Amber / Yellow
    (245, 190, 40),   # Cyan / Aqua
    (55, 75, 235),    # Crimson Red
    (220, 130, 160),  # Lavender
    (60, 220, 240),   # Golden Yellow
]

PRODUCTS_CATALOG = [
    {"brand": "KitKat", "name": "KitKat 4-Finger Milk Chocolate", "price": "Rs 40", "price_num": 40, "icon": "🍫", "color": (30, 30, 220)},
    {"brand": "Coca-Cola", "name": "Coca-Cola 500ml Pet Bottle", "price": "Rs 40", "price_num": 40, "icon": "🥤", "color": (0, 0, 230)},
    {"brand": "Lays", "name": "Lay's Classic Salted Crisps", "price": "Rs 30", "price_num": 30, "icon": "🥔", "color": (0, 215, 255)},
    {"brand": "Amul Taaza", "name": "Amul Taaza Homogenised Milk", "price": "Rs 32", "price_num": 32, "icon": "🥛", "color": (240, 240, 240)},
    {"brand": "Bisleri", "name": "Bisleri Natural Spring 1L", "price": "Rs 20", "price_num": 20, "icon": "💧", "color": (210, 200, 0)},
]


class ShopperAgent:
    def __init__(self, sid: int, path_type: int = 0, start_delay: float = 0.0):
        self.sid = sid
        self.path_type = path_type
        self.color = CUSTOMER_COLORS[(sid - 1) % len(CUSTOMER_COLORS)]
        self.has_cart = random.choice([True, False])
        self.speed = random.uniform(2.4, 3.4)
        self.leg_phase = random.uniform(0.0, math.pi * 2)

        # Entrance coordinates (Bottom-left door)
        self.x = 70.0
        self.y = 640.0
        self.state = "ENTERING"
        self.dwell_timer = 0.0
        self.queue_entry_time: Optional[float] = None
        self.picked_product: Optional[Dict[str, Any]] = None
        self.basket_items: List[Dict[str, Any]] = []
        self.has_item = False
        self.start_delay = start_delay

        # Build realistic waypoints based on path type
        self.waypoints = self._build_waypoints()
        self.wp_idx = 0

    def _build_waypoints(self) -> List[Tuple[float, float, str, float]]:
        """
        Returns list of (target_x, target_y, action_type, dwell_sec)
        Actions: 'WALK', 'BROWSE_SHELF', 'JOIN_QUEUE', 'CHECKOUT', 'EXIT'
        """
        if self.path_type == 0:
            # Full Journey: Entrance -> Aisle 1 Shelf (pick item) -> Checkout Queue -> Cashier -> Exit
            shelf_target_y = random.uniform(280.0, 440.0)
            queue_target_y = random.uniform(340.0, 520.0)
            return [
                (260.0, 640.0, "WALK", 0.0),
                (540.0, 580.0, "WALK", 0.0),
                (840.0, 460.0, "WALK", 0.0),
                (880.0, shelf_target_y, "BROWSE_SHELF", random.uniform(2.5, 4.0)),
                (640.0, 420.0, "WALK", 0.0),
                (360.0, queue_target_y, "JOIN_QUEUE", random.uniform(5.0, 10.0)),
                (360.0, 240.0, "CHECKOUT", 2.5),
                (140.0, 240.0, "WALK", 0.0),
                (50.0, 200.0, "EXIT", 0.0),
            ]
        elif self.path_type == 1:
            # Express Shopper: Entrance -> Direct to Checkout Queue -> Cashier -> Exit
            queue_target_y = random.uniform(340.0, 480.0)
            return [
                (240.0, 640.0, "WALK", 0.0),
                (360.0, queue_target_y, "JOIN_QUEUE", random.uniform(4.0, 8.0)),
                (360.0, 240.0, "CHECKOUT", 2.0),
                (140.0, 240.0, "WALK", 0.0),
                (50.0, 200.0, "EXIT", 0.0),
            ]
        else:
            # Window Shopper: Entrance -> Middle Aisle -> Browse -> Exit
            return [
                (320.0, 620.0, "WALK", 0.0),
                (620.0, 500.0, "WALK", 0.0),
                (860.0, 360.0, "BROWSE_SHELF", 3.0),
                (600.0, 280.0, "WALK", 0.0),
                (140.0, 240.0, "WALK", 0.0),
                (50.0, 200.0, "EXIT", 0.0),
            ]

    def update(self, dt: float, now: float, shelf_count: int = 14) -> Optional[str]:
        """
        Updates shopper position and state.
        When shelf is empty (shelf_count <= 0), shopper waits at shelf until restocked.
        Returns event string if special action occurred (e.g. 'PICKED_SHELF', 'EXITED').
        """
        if self.start_delay > 0:
            self.start_delay -= dt
            return None

        if self.wp_idx >= len(self.waypoints):
            self.state = "COMPLETED"
            return "EXITED"

        tx, ty, action, required_dwell = self.waypoints[self.wp_idx]
        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)

        # Movement phase
        if dist > self.speed:
            self.x += (dx / dist) * self.speed
            self.y += (dy / dist) * self.speed
            self.leg_phase += 0.25
            if action == "JOIN_QUEUE" and self.queue_entry_time is None and self.x < 580:
                self.state = "IN_QUEUE"
                self.queue_entry_time = now
            elif self.state not in ("IN_QUEUE", "WAITING_RESTOCK"):
                self.state = "BROWSING" if action == "BROWSE_SHELF" else "ENTERING" if self.wp_idx <= 1 else "EXITING" if action == "EXIT" else "WALK"
            return None

        # Arrived at waypoint
        self.x = tx
        self.y = ty

        if action == "JOIN_QUEUE":
            self.state = "IN_QUEUE"
            if self.queue_entry_time is None:
                self.queue_entry_time = now

        # Dwell phase at waypoint
        if self.dwell_timer < required_dwell:
            self.dwell_timer += dt
            if action == "BROWSE_SHELF" and not self.has_item:
                if shelf_count <= 0:
                    # Shelf is empty! Customer waits at shelf for restock
                    self.state = "WAITING_RESTOCK"
                    self.dwell_timer = min(self.dwell_timer, 1.2)
                    return None
                elif self.dwell_timer >= 1.5:
                    self.has_item = True
                    self.state = "BROWSING"
                    self.picked_product = random.choice(PRODUCTS_CATALOG)
                    return "PICKED_SHELF"
            return None

        # Waypoint completed, advance to next
        self.dwell_timer = 0.0
        self.wp_idx += 1

        if self.wp_idx >= len(self.waypoints):
            self.state = "COMPLETED"
            return "EXITED"

        return None

    def get_dwell_sec(self, now: float) -> float:
        if self.queue_entry_time is not None:
            return max(0.0, now - self.queue_entry_time)
        return 0.0


class SimulatedStoreWorld:
    """
    Simulates real-time retail store traffic with visual camera rendering
    and synchronous telemetry emission.
    """
    WIDTH = 1280
    HEIGHT = 720

    def __init__(self):
        # Checkout Queue Zone polygon (left area)
        self.queue_polygon = np.array([
            [int(0.18 * self.WIDTH), int(0.33 * self.HEIGHT)],
            [int(0.48 * self.WIDTH), int(0.33 * self.HEIGHT)],
            [int(0.48 * self.WIDTH), int(0.92 * self.HEIGHT)],
            [int(0.18 * self.WIDTH), int(0.92 * self.HEIGHT)]
        ], np.int32)

        # Monitored Shelf Zone (right area)
        self.shelf_polygon = np.array([
            [int(0.64 * self.WIDTH), int(0.18 * self.HEIGHT)],
            [int(0.94 * self.WIDTH), int(0.18 * self.HEIGHT)],
            [int(0.94 * self.WIDTH), int(0.70 * self.HEIGHT)],
            [int(0.64 * self.WIDTH), int(0.70 * self.HEIGHT)]
        ], np.int32)

        self.shelf_items_count = 14
        self.max_shelf_items = 16
        self.cumulative_entries = 14
        self.cumulative_exits = 9
        self.next_sid = 1
        self.active_shoppers: List[ShopperAgent] = []

        self.recent_brand_catch: Optional[Dict[str, Any]] = None
        self.brand_catch_timer = 0.0

        # Surge simulation overrides
        self.surge_occupancy_boost = 0
        self.surge_queue_boost = 0
        self.counter_3_open = False
        self.restock_countdown = 0.0
        self.recent_picks: List[Dict[str, Any]] = [
            {"shopper_id": 1, "brand": "Coca-Cola", "name": "Coca-Cola 500ml Pet Bottle", "price": "Rs 40", "price_num": 40, "icon": "🥤", "time": time.strftime("%H:%M:%S")},
            {"shopper_id": 1, "brand": "Nestle", "name": "KitKat 4-Finger Milk Chocolate", "price": "Rs 40", "price_num": 40, "icon": "🍫", "time": time.strftime("%H:%M:%S")},
        ]

        # Thread safety: _store_sim_worker and FastAPI endpoints both mutate state
        self._lock = threading.Lock()

        # Pre-seed initial active shoppers at staggered progress
        self._seed_initial_shoppers()

    def _seed_initial_shoppers(self):
        """Seeds initial shoppers so store is populated from the first second."""
        self.active_shoppers = []
        # Shopper 1: Already waiting in queue at Cashier 01 with items in basket
        s1 = ShopperAgent(sid=1, path_type=0)
        s1.x, s1.y = 360.0, 320.0
        s1.wp_idx = 5
        s1.state = "IN_QUEUE"
        s1.has_item = True
        s1.basket_items = [PRODUCTS_CATALOG[0], PRODUCTS_CATALOG[1]]
        s1.queue_entry_time = time.time() - 24.5
        self.active_shoppers.append(s1)

        # Shopper 2: In queue behind Shopper 1
        s2 = ShopperAgent(sid=2, path_type=1)
        s2.x, s2.y = 360.0, 440.0
        s2.wp_idx = 1
        s2.state = "IN_QUEUE"
        s2.queue_entry_time = time.time() - 12.0
        self.active_shoppers.append(s2)

        # Shopper 3: Browsing Aisle 1 shelf
        s3 = ShopperAgent(sid=3, path_type=0)
        s3.x, s3.y = 880.0, 360.0
        s3.wp_idx = 3
        s3.state = "BROWSING"
        self.active_shoppers.append(s3)

        # Shopper 4: Walking from entrance into aisle
        s4 = ShopperAgent(sid=4, path_type=0)
        s4.x, s4.y = 480.0, 600.0
        s4.wp_idx = 1
        s4.state = "ENTERING"
        self.active_shoppers.append(s4)

        # Shopper 5: Entering through entrance door
        s5 = ShopperAgent(sid=5, path_type=1)
        s5.x, s5.y = 100.0, 640.0
        s5.wp_idx = 0
        s5.state = "ENTERING"
        self.active_shoppers.append(s5)

        self.next_sid = 6

    def inject_surge(self, delta: int = 15):
        """Spawns an influx of new shoppers entering store."""
        with self._lock:
            for i in range(min(delta, 8)):
                pt = random.choice([0, 1, 2])
                s = ShopperAgent(sid=self.next_sid, path_type=pt, start_delay=i * 0.7)
                self.next_sid += 1
                self.cumulative_entries += 1
                self.active_shoppers.append(s)
            self.surge_occupancy_boost += delta

    def inject_queue_surge(self, delta: int = 5):
        """Sends shoppers directly into checkout queue."""
        with self._lock:
            for i in range(delta):
                s = ShopperAgent(sid=self.next_sid, path_type=1, start_delay=i * 0.4)
                self.next_sid += 1
                self.cumulative_entries += 1
                self.active_shoppers.append(s)
            self.surge_queue_boost += delta

    def open_counter_3(self):
        """Opens Counter 3 / Cashier 02 to relieve queue."""
        with self._lock:
            self.counter_3_open = True
            # Speed up queue checkout
            in_q = [s for s in self.active_shoppers if s.state == "IN_QUEUE"]
            for s in in_q[:2]:
                s.wp_idx = min(len(s.waypoints) - 1, s.wp_idx + 1)
                s.dwell_timer = 999.0

    def deplete_shelf(self):
        """Depletes shelf stock to 0."""
        with self._lock:
            self.shelf_items_count = 0
            self.restock_countdown = 0.0

    def start_restock_20s(self):
        """Triggers a 20-second automated staff shelf replenishment cycle."""
        with self._lock:
            self.restock_countdown = 20.0

    def reset(self):
        """Resets simulation to clean baseline."""
        with self._lock:
            self.surge_occupancy_boost = 0
            self.surge_queue_boost = 0
            self.shelf_items_count = 14
            self.counter_3_open = False
            self._seed_initial_shoppers()

    def update_and_render(self, dt: float = 0.033) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Advances the store simulation and returns:
        1. Fully annotated camera frame (np.ndarray) with bounding boxes, labels, and HUD.
        2. Synchronous telemetry dict for WebSockets & Digital Twin.
        Thread-safe: acquires _lock for all shared state mutation.
        """
        now = time.time()

        with self._lock:
            # Automated 20-second shelf restock progression
            if self.restock_countdown > 0:
                self.restock_countdown = max(0.0, self.restock_countdown - dt)
                if self.restock_countdown <= 0:
                    self.shelf_items_count = self.max_shelf_items
                else:
                    target_items = int((1.0 - (self.restock_countdown / 20.0)) * self.max_shelf_items)
                    self.shelf_items_count = max(self.shelf_items_count, target_items)

            # Update active shoppers
            still_active = []
            for shopper in self.active_shoppers:
                event = shopper.update(dt, now, shelf_count=self.shelf_items_count)
                if event == "PICKED_SHELF":
                    if self.shelf_items_count > 0:
                        self.shelf_items_count -= 1
                    prod = shopper.picked_product or random.choice(PRODUCTS_CATALOG)
                    shopper.basket_items.append(prod)

                    self.recent_picks.insert(0, {
                        "shopper_id": shopper.sid,
                        "brand": prod.get("brand", "Retail Item"),
                        "name": prod.get("name", "Product"),
                        "price": prod.get("price", "Rs 40"),
                        "price_num": prod.get("price_num", 40),
                        "icon": prod.get("icon", "🍫"),
                        "time": time.strftime("%H:%M:%S")
                    })
                    self.recent_picks = self.recent_picks[:10]

                    self.recent_brand_catch = {
                        "product_id": f"SKU_{shopper.sid}",
                        "brand": prod["brand"],
                        "name": prod["name"],
                        "price": prod["price"],
                        "dominant_color": "Retail Pack",
                        "shopper_id": shopper.sid
                    }
                    self.brand_catch_timer = 5.0
                elif event == "EXITED":
                    self.cumulative_exits += 1
                    continue

                if shopper.state != "COMPLETED":
                    still_active.append(shopper)

            self.active_shoppers = still_active

            # Auto-spawn new shopper if store population is low
            if len(self.active_shoppers) < 5:
                pt = random.choice([0, 0, 1, 2])
                new_s = ShopperAgent(sid=self.next_sid, path_type=pt, start_delay=random.uniform(0.5, 2.0))
                self.next_sid += 1
                self.cumulative_entries += 1
                self.active_shoppers.append(new_s)

            if self.brand_catch_timer > 0:
                self.brand_catch_timer -= dt
                if self.brand_catch_timer <= 0:
                    self.recent_brand_catch = None

            # Render visual canvas (still under lock so shoppers list is stable)
            frame = self._render_canvas(now)

            # Compute telemetry
            in_queue_shoppers = [s for s in self.active_shoppers if s.state == "IN_QUEUE"]
            dwell_times = [s.get_dwell_sec(now) for s in in_queue_shoppers]
            max_wait = max(dwell_times) if dwell_times else 0.0
            avg_wait = (sum(dwell_times) / len(dwell_times)) if dwell_times else 0.0

            effective_occupancy = len(self.active_shoppers) + self.surge_occupancy_boost
            effective_queue = len(in_queue_shoppers) + self.surge_queue_boost
            effective_max_wait = max_wait + (self.surge_queue_boost * 15.0)

            queue_alert_active = effective_queue >= 4 or effective_max_wait >= 60.0

            store_status = "CRITICAL" if queue_alert_active or self.shelf_items_count == 0 else (
                "BUSY" if effective_occupancy >= 8 else "NORMAL"
            )

            active_queue_details = [
                {
                    "native_id": s.sid,
                    "track_id": s.sid,
                    "wait_time_sec": round(s.get_dwell_sec(now), 1),
                    "foot_pos": [int(s.x), int(s.y + 36)],
                    "status": "WAITING"
                }
                for s in in_queue_shoppers
            ]

            shelf_status_str = "OUT_OF_STOCK" if self.shelf_items_count == 0 else (
                "LOW_STOCK" if self.shelf_items_count <= 3 else "NORMAL"
            )
            shelf_fill = round((self.shelf_items_count / float(self.max_shelf_items)) * 100.0, 1)

            # Revenue impact: ₹340 avg basket, ₹480/hr loss when shelf is OOS
            revenue_impact_inr = self.cumulative_entries * 340
            oos_loss_per_hr = 1800 if self.shelf_items_count == 0 else 0

            # Active virtual baskets for all shoppers who have picked items
            active_baskets = []
            for s in self.active_shoppers:
                if s.basket_items:
                    total_amt = sum(item.get("price_num", 0) for item in s.basket_items)
                    active_baskets.append({
                        "shopper_id": s.sid,
                        "state": s.state,
                        "item_count": len(s.basket_items),
                        "total_inr": total_amt,
                        "items": s.basket_items,
                        "last_pick_time": time.strftime("%H:%M:%S")
                    })

            telemetry = {
                "total_store_occupancy": effective_occupancy,
                "store_occupancy": effective_occupancy,
                "queue_count": effective_queue,
                "max_wait_time_sec": round(effective_max_wait, 1),
                "avg_wait_time_sec": round(avg_wait, 1),
                "queue_alert_active": queue_alert_active,
                "store_status": store_status,
                "cumulative_entries": self.cumulative_entries,
                "cumulative_exits": self.cumulative_exits,
                "revenue_impact_inr": revenue_impact_inr,
                "oos_loss_per_hr": oos_loss_per_hr,
                "shelf_items_count": self.shelf_items_count,
                "max_shelf_items": self.max_shelf_items,
                "restock_countdown": round(self.restock_countdown, 1),
                "restock_in_progress": self.restock_countdown > 0,
                "virtual_baskets": active_baskets,
                "recent_picks": self.recent_picks,
                "active_queue_details": active_queue_details,
                "shelves": [
                    {
                        "shelf_id": "shelf_drinks_1",
                        "shelf_name": "Front Beverage Display",
                        "item_count": self.shelf_items_count,
                        "min_threshold": 3,
                        "max_capacity": self.max_shelf_items,
                        "status": shelf_status_str,
                        "fill_percentage": shelf_fill
                    },
                    {
                        "shelf_id": "Aisle_1_Snacks",
                        "shelf_name": "Aisle 1 Snacks & Cereal Rack",
                        "item_count": max(0, self.shelf_items_count - 1),
                        "min_threshold": 3,
                        "max_capacity": self.max_shelf_items,
                        "status": shelf_status_str,
                        "fill_percentage": shelf_fill
                    }
                ],
                "counters": [
                    {
                        "counter_id": "counter_1",
                        "name": "Counter 1 (Main Cashier)",
                        "status": "CRITICAL" if effective_queue >= 5 else ("BUSY" if effective_queue >= 3 else "OPEN"),
                        "queue_count": effective_queue,
                        "wait_time_sec": round(effective_max_wait, 1),
                        "growth_rate": 0.2 if effective_queue > 2 else 0.0,
                        "predicted_queue_5m": max(0, effective_queue + int(effective_queue * 0.3))
                    },
                    {
                        "counter_id": "counter_2",
                        "name": "Counter 2 (Express Lane)",
                        "status": "OPEN" if self.counter_3_open else "CLOSED",
                        "queue_count": 1 if self.counter_3_open else 0,
                        "wait_time_sec": 15.0 if self.counter_3_open else 0.0,
                        "growth_rate": 0.0,
                        "predicted_queue_5m": 1 if self.counter_3_open else 0
                    },
                    {
                        "counter_id": "counter_3",
                        "name": "Counter 3 (Standby Lane)",
                        "status": "OPEN" if self.counter_3_open else "CLOSED",
                        "queue_count": 0,
                        "wait_time_sec": 0.0,
                        "growth_rate": 0.0,
                        "predicted_queue_5m": 0
                    }
                ],
                "brand_catch": self.recent_brand_catch,
                "fps": 30.0,
                "latency_ms": 26.4
            }

        return frame, telemetry

    def _render_canvas(self, now: float) -> np.ndarray:
        """Draws the store floor, cashier, queue, shelf, shoppers, bounding boxes, and HUD."""
        W, H = self.WIDTH, self.HEIGHT
        # Clean modern slate floor
        frame = np.full((H, W, 3), (240, 242, 245), dtype=np.uint8)

        # Floor grid lines
        for x in range(0, W, 80):
            cv2.line(frame, (x, 0), (x, H), (226, 229, 235), 1)
        for y in range(0, H, 80):
            cv2.line(frame, (0, y), (W, y), (226, 229, 235), 1)

        # Entrance Door (Bottom Left)
        cv2.rectangle(frame, (20, 580), (140, 700), (210, 230, 215), -1)
        cv2.rectangle(frame, (20, 580), (140, 700), (40, 160, 80), 2)
        cv2.putText(frame, "ENTRANCE", (32, 645), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (25, 120, 55), 2)

        # Exit Door (Top Left)
        cv2.rectangle(frame, (20, 150), (140, 250), (240, 215, 215), -1)
        cv2.rectangle(frame, (20, 150), (140, 250), (60, 60, 220), 2)
        cv2.putText(frame, "STORE EXIT", (30, 205), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (40, 40, 190), 2)

        # Cashier 01 Counter Desk
        cv2.rectangle(frame, (280, 180), (440, 235), (65, 75, 90), -1)
        cv2.rectangle(frame, (280, 180), (440, 235), (30, 40, 50), 2)
        cv2.putText(frame, "CASHIER 01", (300, 215), cv2.FONT_HERSHEY_SIMPLEX, 0.60, (255, 255, 255), 2)

        if self.counter_3_open:
            cv2.rectangle(frame, (470, 180), (610, 235), (45, 140, 90), -1)
            cv2.putText(frame, "CASHIER 02", (485, 215), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        # Checkout Queue Zone (Light blue fill + yellow/cyan border)
        overlay = frame.copy()
        cv2.fillPoly(overlay, [self.queue_polygon], (255, 235, 215))
        cv2.addWeighted(overlay, 0.35, frame, 0.65, 0, frame)
        cv2.polylines(frame, [self.queue_polygon], True, (0, 180, 255), 2, cv2.LINE_AA)
        cv2.putText(frame, "CHECKOUT QUEUE ZONE", (self.queue_polygon[0][0] + 15, self.queue_polygon[0][1] + 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 140, 240), 2, cv2.LINE_AA)

        # Aisle 1 Shelf Display (Right Zone)
        sx1, sy1 = self.shelf_polygon[0]
        sx2, sy2 = self.shelf_polygon[2]
        cv2.rectangle(frame, (sx1, sy1), (sx2, sy2), (218, 220, 226), -1)
        cv2.rectangle(frame, (sx1, sy1), (sx2, sy2), (160, 165, 175), 2)
        cv2.putText(frame, "AISLE 1: SNACKS & BEVERAGES", (sx1 + 15, sy1 + 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.58, (80, 85, 95), 2)

        # Shelf Stock Badge
        status_color = (0, 40, 220) if self.shelf_items_count <= 2 else (
            (0, 160, 240) if self.shelf_items_count <= 6 else (30, 160, 50)
        )
        status_text = "EMPTY (0%)" if self.shelf_items_count == 0 else (
            f"LOW ({int((self.shelf_items_count/self.max_shelf_items)*100)}%)" if self.shelf_items_count <= 3 else "STOCKED"
        )
        cv2.rectangle(frame, (sx1 + 15, sy1 + 45), (sx1 + 220, sy1 + 75), status_color, -1)
        cv2.putText(frame, f"Front Display: {status_text}", (sx1 + 22, sy1 + 67),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)

        # Draw Shelf Product Boxes
        cols, rows = 4, 4
        slot_w = (sx2 - sx1 - 40) // cols
        slot_h = (sy2 - sy1 - 90) // rows
        drawn_items = 0

        for r in range(rows):
            for c in range(cols):
                if drawn_items >= self.shelf_items_count:
                    break
                px = sx1 + 20 + c * slot_w
                py = sy1 + 85 + r * slot_h
                prod_color = (40, 100, 210) if (r + c) % 2 == 0 else (30, 160, 80)
                cv2.rectangle(frame, (px, py), (px + slot_w - 10, py + slot_h - 10), prod_color, -1)
                cv2.rectangle(frame, (px, py), (px + slot_w - 10, py + slot_h - 10), (255, 255, 255), 1)
                cv2.putText(frame, "SKU", (px + 6, py + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1)
                drawn_items += 1

        # Restock In Progress Visual Overlay
        if self.restock_countdown > 0:
            cv2.rectangle(frame, (sx1 + 10, sy1 + 80), (sx2 - 10, sy2 - 20), (10, 40, 20), -1)
            cv2.rectangle(frame, (sx1 + 10, sy1 + 80), (sx2 - 10, sy2 - 20), (0, 220, 100), 2)
            cv2.putText(frame, "AUTOMATED RESTOCK IN PROGRESS", (sx1 + 25, sy1 + 140),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 255, 120), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Replenishing shelf... {self.restock_countdown:.1f}s left", (sx1 + 25, sy1 + 180),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)
            bar_w = int((1.0 - (self.restock_countdown / 20.0)) * (sx2 - sx1 - 60))
            cv2.rectangle(frame, (sx1 + 25, sy1 + 200), (sx1 + 25 + bar_w, sy1 + 215), (0, 220, 100), -1)

        # Render Each Animated Shopper with Moving Silhouette & Bounding Box
        for shopper in self.active_shoppers:
            if shopper.start_delay > 0:
                continue
            self._render_shopper(frame, shopper, now)

        # Transient AI Brand Catch Banner (Top-Right)
        if self.recent_brand_catch and self.brand_catch_timer > 0:
            b_info = self.recent_brand_catch
            banner_w = 440
            cv2.rectangle(frame, (W - banner_w - 15, 15), (W - 15, 95), (20, 22, 28), -1)
            cv2.rectangle(frame, (W - banner_w - 15, 15), (W - 15, 95), (0, 215, 255), 2)
            cv2.putText(frame, f"AI BRAND CATCH: {b_info['brand']} ({b_info['name'][:18]})",
                        (W - banner_w, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (0, 220, 255), 1, cv2.LINE_AA)
            cv2.putText(frame, f"Customer #{b_info['shopper_id']} took item | {b_info['price']} | Shelf Stock -1",
                        (W - banner_w, 64), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
            cv2.putText(frame, "Demand: HIGH | Automated Restock Trigger Armed",
                        (W - banner_w, 84), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (100, 220, 100), 1, cv2.LINE_AA)

        # Bottom Surveillance Timestamp Bar
        t_str = time.strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, f"CAM-01 [CHECKOUT + AISLE 1] | {t_str} | 30.0 FPS",
                    (25, H - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.54, (50, 55, 65), 2, cv2.LINE_AA)

        return frame

    def _render_shopper(self, frame: np.ndarray, shopper: ShopperAgent, now: float):
        """Draws human figure, animated walking stride, bounding box, label, and centroid."""
        sx, sy = int(shopper.x), int(shopper.y)

        # 1. Drop Shadow
        cv2.ellipse(frame, (sx, sy + 28), (22, 9), 0, 0, 360, (190, 195, 205), -1)

        # 2. Animated Legs
        stride = int(math.sin(shopper.leg_phase) * 8) if shopper.state != "IN_QUEUE" else 0
        cv2.rectangle(frame, (sx - 13, sy + 16), (sx - 2, sy + 36 + stride), (40, 45, 55), -1)
        cv2.rectangle(frame, (sx + 2, sy + 16), (sx + 13, sy + 36 - stride), (40, 45, 55), -1)

        # 3. Torso
        cv2.rectangle(frame, (sx - 16, sy - 14), (sx + 16, sy + 16), shopper.color, -1)
        cv2.rectangle(frame, (sx - 16, sy - 14), (sx + 16, sy + 16), (30, 30, 30), 1)

        # 4. Head
        cv2.circle(frame, (sx, sy - 26), 12, (215, 190, 165), -1)
        cv2.circle(frame, (sx, sy - 26), 12, (100, 80, 65), 1)

        # 5. Shopping Cart or Basket
        if shopper.has_cart:
            cart_x = sx + 22
            cv2.rectangle(frame, (cart_x, sy - 4), (cart_x + 18, sy + 14), (160, 165, 175), -1)
            cv2.rectangle(frame, (cart_x, sy - 4), (cart_x + 18, sy + 14), (80, 85, 95), 1)
            cv2.circle(frame, (cart_x + 4, sy + 16), 3, (40, 40, 40), -1)
            cv2.circle(frame, (cart_x + 14, sy + 16), 3, (40, 40, 40), -1)

        # 6. Computer Vision Bounding Box & Label
        # Bounding box bounds
        bx1, by1 = sx - 22, sy - 42
        bx2, by2 = sx + 22, sy + 38

        if shopper.state == "IN_QUEUE":
            box_color = (0, 140, 255)  # Vibrant Orange
            dwell = shopper.get_dwell_sec(now)
            label = f"In Queue #{shopper.sid} | {dwell:.1f}s"
        elif shopper.state == "WAITING_RESTOCK":
            box_color = (0, 0, 245)    # Vibrant Red (Waiting for Restock)
            label = f"Waiting Restock #{shopper.sid} (OOS)"
        else:
            box_color = (0, 235, 100)  # Bright Green
            label = f"Shopper #{shopper.sid} (96%)"

        # Bounding Box
        cv2.rectangle(frame, (bx1, by1), (bx2, by2), box_color, 2)

        # Tracking Centroid Foot Point
        cv2.circle(frame, (sx, sy + 36), 5, (0, 220, 255), -1)

        # Label Header Pill
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.44, 1)
        tag_y = max(18, by1 - 6)
        cv2.rectangle(frame, (bx1, tag_y - th - 5), (bx1 + tw + 6, tag_y + 2), box_color, -1)
        cv2.putText(frame, label, (bx1 + 3, tag_y - 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.44, (0, 0, 0), 1, cv2.LINE_AA)

        # 7. Virtual Basket Floating Pill
        if shopper.basket_items:
            total_val = sum(item.get("price_num", 0) for item in shopper.basket_items)
            b_label = f"Basket: Rs {total_val} ({len(shopper.basket_items)} items)"
            (btw, bth), _ = cv2.getTextSize(b_label, cv2.FONT_HERSHEY_SIMPLEX, 0.38, 1)
            b_tag_y = tag_y - th - 8
            if b_tag_y - bth - 4 > 5:
                cv2.rectangle(frame, (bx1, b_tag_y - bth - 4), (bx1 + btw + 6, b_tag_y + 2), (230, 110, 0), -1)
                cv2.putText(frame, b_label, (bx1 + 3, b_tag_y - 1),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1, cv2.LINE_AA)
