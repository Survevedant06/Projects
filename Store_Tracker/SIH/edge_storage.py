"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: Local SQLite Persistence Layer (edge_storage.py)

Enhanced with structured tables for:
- Shopper Telemetry & Time-Series History
- Multi-Counter Queue Telemetry
- Crowd Forecasting / Prediction History
- Product Catalog, Inventory & Stock Tracking
- System & Retail Alerts (Active & Historical)
- Actionable AI Recommendations (Action, Reason, Priority)
"""

import sqlite3
import json
import time
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional


class LocalTelemetryDB:
    """
    High-durability edge SQLite database with Write-Ahead Logging (WAL) mode.
    Maintains time-series telemetry, inventory, counters, predictions, and recommendations.
    """
    def __init__(self, db_path: str = "retail_edge_telemetry.db"):
        self.db_path = db_path
        self._init_db()
        self._seed_default_data()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initializes all relational and time-series tables and indexes."""
        with self._get_connection() as conn:
            # 1. Telemetry Snapshots (Backwards compatibility)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS telemetry_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    epoch REAL NOT NULL,
                    store_occupancy INTEGER NOT NULL,
                    queue_count INTEGER NOT NULL,
                    max_wait_time_sec REAL NOT NULL,
                    avg_wait_time_sec REAL NOT NULL,
                    queue_alert_active INTEGER NOT NULL,
                    shelf_alerts_json TEXT NOT NULL
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_epoch ON telemetry_snapshots(epoch);")

            # 2. Shopper Telemetry (Entries, Exits, Net Occupancy, Dwell)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS shopper_telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    epoch REAL NOT NULL,
                    occupancy INTEGER NOT NULL,
                    entries INTEGER NOT NULL,
                    exits INTEGER NOT NULL,
                    avg_dwell_sec REAL NOT NULL,
                    crowd_level TEXT NOT NULL
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_shopper_epoch ON shopper_telemetry(epoch);")

            # 3. Crowd Predictions
            conn.execute("""
                CREATE TABLE IF NOT EXISTS crowd_predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    epoch REAL NOT NULL,
                    current_occupancy INTEGER NOT NULL,
                    p5 INTEGER NOT NULL,
                    p10 INTEGER NOT NULL,
                    p15 INTEGER NOT NULL,
                    p30 INTEGER NOT NULL,
                    trend TEXT NOT NULL,
                    confidence TEXT NOT NULL,
                    momentum REAL NOT NULL
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pred_epoch ON crowd_predictions(epoch);")

            # 4. Multi-Counter Queue State
            conn.execute("""
                CREATE TABLE IF NOT EXISTS counters (
                    counter_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    status TEXT NOT NULL, -- OPEN, CLOSED, CONGESTED
                    queue_count INTEGER NOT NULL DEFAULT 0,
                    wait_time_sec REAL NOT NULL DEFAULT 0.0,
                    growth_rate REAL NOT NULL DEFAULT 0.0,
                    last_updated REAL NOT NULL
                );
            """)

            # 5. Products & Inventory Catalog
            conn.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    product_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    shelf_id TEXT NOT NULL,
                    current_stock INTEGER NOT NULL,
                    min_stock INTEGER NOT NULL,
                    sales_rate_per_hour REAL NOT NULL,
                    demand_level TEXT NOT NULL, -- HIGH, MEDIUM, LOW
                    last_restocked TEXT NOT NULL
                );
            """)

            # 6. Centralized Alert Engine Records
            conn.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    epoch REAL NOT NULL,
                    category TEXT NOT NULL, -- QUEUE, CROWD, INVENTORY, SHELF, STAFFING, SYSTEM
                    severity TEXT NOT NULL, -- INFO, WARNING, CRITICAL
                    message TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_epoch ON alerts(epoch);")

            # 7. Actionable AI Recommendations (Unified Decision Engine)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    epoch REAL NOT NULL,
                    action TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    priority TEXT NOT NULL, -- CRITICAL, HIGH, MEDIUM, LOW
                    category TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'ACTIVE' -- ACTIVE, ACKNOWLEDGED, RESOLVED
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_recs_epoch ON recommendations(epoch);")

            conn.commit()

    def _seed_default_data(self):
        """Seeds initial counters and product catalog if empty."""
        with self._get_connection() as conn:
            # Seed Counters
            c_cnt = conn.execute("SELECT COUNT(*) as c FROM counters;").fetchone()["c"]
            if c_cnt == 0:
                now = time.time()
                conn.execute("""
                    INSERT INTO counters (counter_id, name, status, queue_count, wait_time_sec, growth_rate, last_updated)
                    VALUES
                        ('counter_1', 'Counter 1 (Main Cashier)', 'OPEN', 3, 45.0, 0.2, ?),
                        ('counter_2', 'Counter 2 (Express Lane)', 'OPEN', 1, 15.0, 0.0, ?),
                        ('counter_3', 'Counter 3 (Standby Lane)', 'CLOSED', 0, 0.0, 0.0, ?);
                """, (now, now, now))

            # Seed Products Catalog
            p_cnt = conn.execute("SELECT COUNT(*) as c FROM products;").fetchone()["c"]
            if p_cnt == 0:
                dt_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                conn.executemany("""
                    INSERT INTO products (product_id, name, category, shelf_id, current_stock, min_stock, sales_rate_per_hour, demand_level, last_restocked)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, [
                    ('sku_milk_1l', 'Farm Fresh Whole Milk 1L', 'Dairy', 'shelf_drinks_1', 18, 10, 4.5, 'HIGH', dt_str),
                    ('sku_bread_loaf', 'Artisan Multigrain Bread', 'Bakery', 'Aisle_1_Snacks', 6, 8, 2.0, 'HIGH', dt_str),
                    ('sku_cold_drinks', 'Sparkling Citrus Soda 500ml', 'Beverages', 'shelf_drinks_1', 24, 12, 3.2, 'MEDIUM', dt_str),
                    ('sku_chips_potato', 'Crispy Sea Salt Potato Chips', 'Snacks', 'Aisle_1_Snacks', 14, 15, 5.0, 'HIGH', dt_str),
                    ('sku_basmati_rice', 'Premium Aged Basmati Rice 5kg', 'Grains', 'Aisle_2_Grains', 3, 5, 1.2, 'LOW', dt_str)
                ])

            conn.commit()

    # =========================================================================
    # TELEMETRY SNAPSHOT METHODS
    # =========================================================================

    def insert_snapshot(self, data: Dict[str, Any]):
        """Persists 1-second unified telemetry payload to disk."""
        epoch = time.time()
        shelf_json = json.dumps(data.get("shelf_alerts", []))

        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO telemetry_snapshots (
                    timestamp, epoch, store_occupancy, queue_count,
                    max_wait_time_sec, avg_wait_time_sec,
                    queue_alert_active, shelf_alerts_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                data.get("timestamp", ""),
                epoch,
                int(data.get("store_occupancy", 0)),
                int(data.get("queue_count", 0)),
                float(data.get("max_wait_time_sec", 0.0)),
                float(data.get("avg_wait_time_sec", 0.0)),
                1 if data.get("queue_alert_active", False) else 0,
                shelf_json
            ))

            # Also write into shopper_telemetry time-series
            occ = int(data.get("store_occupancy", 0))
            crowd = "HIGH" if occ >= 20 else ("MODERATE" if occ >= 8 else "LOW")
            conn.execute("""
                INSERT INTO shopper_telemetry (
                    timestamp, epoch, occupancy, entries, exits, avg_dwell_sec, crowd_level
                ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (
                data.get("timestamp", ""),
                epoch,
                occ,
                int(data.get("cumulative_entries", occ + 4)),
                int(data.get("cumulative_exits", 4)),
                float(data.get("avg_wait_time_sec", 0.0)),
                crowd
            ))
            conn.commit()

    def get_recent_summary(self, minutes: int = 15) -> Dict[str, Any]:
        """Retrieves historical telemetry rollups for the past N minutes."""
        cutoff = time.time() - (minutes * 60.0)

        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT timestamp, store_occupancy, queue_count, max_wait_time_sec, avg_wait_time_sec, queue_alert_active
                FROM telemetry_snapshots
                WHERE epoch >= ?
                ORDER BY epoch ASC;
            """, (cutoff,))
            rows = cursor.fetchall()

            series = [
                {
                    "timestamp": r["timestamp"],
                    "store_occupancy": r["store_occupancy"],
                    "queue_count": r["queue_count"],
                    "max_wait_time_sec": r["max_wait_time_sec"],
                    "avg_wait_time_sec": r["avg_wait_time_sec"],
                    "queue_alert": bool(r["queue_alert_active"])
                }
                for r in rows
            ]

            if series:
                peak_occ = max(s["store_occupancy"] for s in series)
                peak_queue = max(s["queue_count"] for s in series)
                max_wait = max(s["max_wait_time_sec"] for s in series)
                avg_queue = round(sum(s["queue_count"] for s in series) / len(series), 1)
            else:
                peak_occ = peak_queue = max_wait = avg_queue = 0

            return {
                "period_minutes": minutes,
                "data_points": len(series),
                "peak_occupancy": peak_occ,
                "peak_queue_count": peak_queue,
                "average_queue_count": avg_queue,
                "max_wait_time_sec": max_wait,
                "history": series
            }

    # =========================================================================
    # PRODUCTS & INVENTORY METHODS
    # =========================================================================

    def get_products(self) -> List[Dict[str, Any]]:
        """Returns all products with current stock, velocity, and stock-out calculations."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM products ORDER BY demand_level DESC, current_stock ASC;")
            rows = cursor.fetchall()
            result = []
            for r in rows:
                stock = r["current_stock"]
                rate = r["sales_rate_per_hour"]
                hrs_left = round(stock / rate, 1) if rate > 0 else 999.0
                status = "OUT_OF_STOCK" if stock == 0 else ("LOW_STOCK" if stock <= r["min_stock"] else "AVAILABLE")
                result.append({
                    "product_id": r["product_id"],
                    "name": r["name"],
                    "category": r["category"],
                    "shelf_id": r["shelf_id"],
                    "current_stock": stock,
                    "min_stock": r["min_stock"],
                    "sales_rate_per_hour": rate,
                    "demand_level": r["demand_level"],
                    "status": status,
                    "estimated_stockout_hours": hrs_left,
                    "last_restocked": r["last_restocked"]
                })
            return result

    def update_product_stock(self, product_id: str, new_stock: int):
        """Updates stock count for a given product."""
        with self._get_connection() as conn:
            conn.execute("UPDATE products SET current_stock = ? WHERE product_id = ?;", (max(0, new_stock), product_id))
            conn.commit()

    def deplete_product_stock(self, product_id: str, delta: int = 1) -> int:
        """Decrements stock count and returns remaining stock."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT current_stock FROM products WHERE product_id = ?;", (product_id,)).fetchone()
            if row:
                rem = max(0, row["current_stock"] - delta)
                conn.execute("UPDATE products SET current_stock = ? WHERE product_id = ?;", (rem, product_id))
                conn.commit()
                return rem
            return 0

    def restock_all_products(self):
        """Restocks all catalog items back to full capacity."""
        with self._get_connection() as conn:
            conn.execute("UPDATE products SET current_stock = min_stock * 2 WHERE current_stock < min_stock;")
            conn.commit()

    # =========================================================================
    # MULTI-COUNTER QUEUE METHODS
    # =========================================================================

    def get_counters(self) -> List[Dict[str, Any]]:
        """Returns all checkout counter states."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM counters ORDER BY counter_id ASC;")
            return [dict(r) for r in cursor.fetchall()]

    def update_counter(self, counter_id: str, status: Optional[str] = None, queue_count: Optional[int] = None, wait_time: Optional[float] = None, growth: Optional[float] = None):
        """Updates counter metrics."""
        now = time.time()
        with self._get_connection() as conn:
            updates = ["last_updated = ?"]
            params = [now]
            if status is not None:
                updates.append("status = ?")
                params.append(status)
            if queue_count is not None:
                updates.append("queue_count = ?")
                params.append(queue_count)
            if wait_time is not None:
                updates.append("wait_time_sec = ?")
                params.append(wait_time)
            if growth is not None:
                updates.append("growth_rate = ?")
                params.append(growth)
            params.append(counter_id)
            conn.execute(f"UPDATE counters SET {', '.join(updates)} WHERE counter_id = ?;", params)
            conn.commit()

    # =========================================================================
    # PREDICTIONS PERSISTENCE
    # =========================================================================

    def insert_prediction(self, pred: Dict[str, Any]):
        """Saves a crowd prediction forecast."""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO crowd_predictions (
                    timestamp, epoch, current_occupancy, p5, p10, p15, p30, trend, confidence, momentum
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                pred.get("timestamp", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
                time.time(),
                pred.get("current_occupancy", 0),
                pred.get("p5", 0),
                pred.get("p10", 0),
                pred.get("p15", 0),
                pred.get("p30", 0),
                pred.get("trend", "STABLE"),
                pred.get("confidence", "HIGH"),
                pred.get("momentum", 0.0)
            ))
            conn.commit()

    def get_latest_prediction(self) -> Optional[Dict[str, Any]]:
        """Retrieves the most recent crowd prediction."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM crowd_predictions ORDER BY epoch DESC LIMIT 1;").fetchone()
            return dict(row) if row else None

    # =========================================================================
    # ALERTS & RECOMMENDATIONS
    # =========================================================================

    def insert_alert(self, category: str, severity: str, message: str) -> int:
        """Records an alert if not duplicate within last 30 seconds."""
        now = time.time()
        with self._get_connection() as conn:
            # Check recent duplicate
            recent = conn.execute("""
                SELECT COUNT(*) as c FROM alerts
                WHERE category = ? AND message = ? AND epoch >= ?;
            """, (category, message, now - 30.0)).fetchone()["c"]
            if recent == 0:
                iso_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                cursor = conn.execute("""
                    INSERT INTO alerts (timestamp, epoch, category, severity, message, active)
                    VALUES (?, ?, ?, ?, ?, 1);
                """, (iso_now, now, category, severity, message))
                conn.commit()
                return cursor.lastrowid
            return 0

    def get_active_alerts(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Returns active/recent alerts ordered by severity and recency."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM alerts
                ORDER BY CASE severity
                    WHEN 'CRITICAL' THEN 1
                    WHEN 'WARNING' THEN 2
                    ELSE 3
                END, epoch DESC LIMIT ?;
            """, (limit,))
            return [dict(r) for r in cursor.fetchall()]

    def insert_recommendation(self, action: str, reason: str, priority: str, category: str):
        """Inserts an AI recommendation."""
        now = time.time()
        iso_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._get_connection() as conn:
            # Check if active recommendation already exists
            existing = conn.execute("""
                SELECT COUNT(*) as c FROM recommendations
                WHERE action = ? AND status = 'ACTIVE' AND epoch >= ?;
            """, (action, now - 60.0)).fetchone()["c"]
            if existing == 0:
                conn.execute("""
                    INSERT INTO recommendations (timestamp, epoch, action, reason, priority, category, status)
                    VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE');
                """, (iso_now, now, action, reason, priority, category))
                conn.commit()

    def get_active_recommendations(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Returns highest priority active recommendations."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM recommendations
                WHERE status = 'ACTIVE'
                ORDER BY CASE priority
                    WHEN 'CRITICAL' THEN 1
                    WHEN 'HIGH' THEN 2
                    WHEN 'MEDIUM' THEN 3
                    ELSE 4
                END, epoch DESC LIMIT ?;
            """, (limit,))
            return [dict(r) for r in cursor.fetchall()]

    def acknowledge_recommendation(self, rec_id: Any) -> bool:
        """Marks an active recommendation as ACKNOWLEDGED."""
        with self._get_connection() as conn:
            if str(rec_id).isdigit():
                cursor = conn.execute("UPDATE recommendations SET status = 'ACKNOWLEDGED' WHERE id = ?;", (int(rec_id),))
            else:
                cursor = conn.execute("UPDATE recommendations SET status = 'ACKNOWLEDGED' WHERE id = ? OR action LIKE ?;", (str(rec_id), f"%{rec_id}%"))
            conn.commit()
            return cursor.rowcount > 0

    def purge_old_records(self, retention_days: int = 7):
        """Deletes telemetry older than retention_days."""
        cutoff = time.time() - (retention_days * 86400.0)
        with self._get_connection() as conn:
            conn.execute("DELETE FROM telemetry_snapshots WHERE epoch < ?;", (cutoff,))
            conn.execute("DELETE FROM shopper_telemetry WHERE epoch < ?;", (cutoff,))
            conn.execute("DELETE FROM crowd_predictions WHERE epoch < ?;", (cutoff,))
            conn.commit()
