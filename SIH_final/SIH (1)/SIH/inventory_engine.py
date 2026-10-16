"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: Inventory & Demand Intelligence (inventory_engine.py)

Fuses:
1. CAMERA OBSERVATION: Real-time visual shelf fill %, visual empty signals (Canny edge density).
2. INVENTORY/POS DATA: Exact on-hand SKU units, hourly sales velocity, minimum reorder thresholds.

Computes:
- Hours-to-stockout estimation.
- Demand classification (HIGH, MEDIUM, LOW).
- Prioritized replenishment urgency (HIGH DEMAND + LOW STOCK).
"""

import time
from typing import Dict, List, Any, Optional
from edge_storage import LocalTelemetryDB


class InventoryEngine:
    """
    Edge Inventory & Demand Intelligence Engine fusing Camera Vision with POS Telemetry.
    """
    def __init__(self, db: LocalTelemetryDB):
        self.db = db

    def get_inventory_fused(self, shelf_statuses: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
        """
        Combines camera visual signals with SQLite database inventory records.
        """
        products = self.db.get_products()
        shelf_map = {}
        if shelf_statuses:
            for s in shelf_statuses:
                shelf_map[s.get("shelf_id")] = s

        fused = []
        for p in products:
            shelf_id = p["shelf_id"]
            cam_data = shelf_map.get(shelf_id, {})

            # Camera observation fields
            visual_fill = cam_data.get("fill_percentage", (p["current_stock"] / max(1, p["min_stock"] * 2)) * 100.0)
            visual_status = cam_data.get("status", p["status"])

            # Inventory POS calculations
            stock = p["current_stock"]
            rate = p["sales_rate_per_hour"]
            hrs_left = round(stock / rate, 1) if rate > 0 else 999.0

            # Combined risk scoring
            if stock == 0 or visual_status == "OUT_OF_STOCK":
                risk_level = "CRITICAL"
                insight = "OUT OF STOCK: Zero visible items on shelf."
            elif p["demand_level"] == "HIGH" and (stock <= p["min_stock"] or visual_fill <= 30.0):
                risk_level = "HIGH"
                insight = f"URGENT: High demand velocity ({rate}/hr); stock-out expected in ~{hrs_left} hrs."
            elif stock <= p["min_stock"]:
                risk_level = "MEDIUM"
                insight = f"Stock below minimum threshold ({p['min_stock']} units)."
            else:
                risk_level = "LOW"
                insight = "Stock levels healthy."

            fused.append({
                # Product Identity
                "product_id": p["product_id"],
                "name": p["name"],
                "category": p["category"],
                "shelf_id": shelf_id,
                # Camera Observation
                "camera_observation": {
                    "visual_fill_pct": round(visual_fill, 1),
                    "visual_status": visual_status
                },
                # POS / Inventory Data
                "pos_inventory": {
                    "current_stock": stock,
                    "min_stock": p["min_stock"],
                    "sales_rate_per_hour": rate,
                    "demand_level": p["demand_level"],
                    "last_restocked": p["last_restocked"]
                },
                # Fused AI Insights
                "estimated_stockout_hours": hrs_left,
                "risk_level": risk_level,
                "status": "OUT_OF_STOCK" if stock == 0 else ("LOW_STOCK" if stock <= p["min_stock"] else "AVAILABLE"),
                "insight": insight
            })

        return fused

    def get_inventory_risk(self, shelf_statuses: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Calculates global store inventory risk score and identifies critical SKUs."""
        items = self.get_inventory_fused(shelf_statuses)
        critical_count = sum(1 for i in items if i["risk_level"] == "CRITICAL")
        high_count = sum(1 for i in items if i["risk_level"] == "HIGH")
        medium_count = sum(1 for i in items if i["risk_level"] == "MEDIUM")

        if critical_count > 0:
            overall_risk = "CRITICAL"
        elif high_count > 0:
            overall_risk = "HIGH"
        elif medium_count > 0:
            overall_risk = "MEDIUM"
        else:
            overall_risk = "LOW"

        urgent_skus = [i for i in items if i["risk_level"] in ["CRITICAL", "HIGH"]]

        return {
            "overall_inventory_risk": overall_risk,
            "critical_skus_count": critical_count,
            "high_risk_skus_count": high_count,
            "urgent_replenishments": [
                {
                    "product_id": u["product_id"],
                    "name": u["name"],
                    "shelf_id": u["shelf_id"],
                    "current_stock": u["pos_inventory"]["current_stock"],
                    "stockout_hours": u["estimated_stockout_hours"],
                    "action": f"RESTOCK {u['name'].upper()}"
                }
                for u in urgent_skus
            ]
        }

    def get_inventory(self) -> List[Dict[str, Any]]:
        return self.db.get_products()

    def get_stockout_predictions(self) -> List[Dict[str, Any]]:
        fused = self.get_inventory_fused()
        preds = []
        for f in fused:
            preds.append({
                "product_id": f["product_id"],
                "name": f["name"],
                "shelf_id": f["shelf_id"],
                "current_stock": f["pos_inventory"]["current_stock"],
                "min_stock": f["pos_inventory"]["min_stock"],
                "sales_rate_per_hour": f["pos_inventory"]["sales_rate_per_hour"],
                "demand_level": f["pos_inventory"]["demand_level"],
                "hours_to_stockout": f["estimated_stockout_hours"],
                "is_urgent": f["risk_level"] in ["CRITICAL", "HIGH"],
                "status": f["status"],
                "recommendation": f"RESTOCK {f['name'].upper()}" if f["risk_level"] in ["CRITICAL", "HIGH"] else "Stock Normal"
            })
        preds.sort(key=lambda x: (0 if x["status"] == "OUT_OF_STOCK" else (1 if x["is_urgent"] else 2), x["hours_to_stockout"]))
        return preds

    def get_inventory_alerts(self) -> List[Dict[str, Any]]:
        fused = self.get_inventory_fused()
        alerts = []
        for item in fused:
            if item["status"] == "OUT_OF_STOCK":
                alerts.append({
                    "category": "INVENTORY",
                    "severity": "CRITICAL",
                    "product_id": item["product_id"],
                    "message": f"OUT OF STOCK: '{item['name']}' shelf is empty! Immediate replenishment required."
                })
            elif item["risk_level"] == "HIGH":
                alerts.append({
                    "category": "INVENTORY",
                    "severity": "WARNING",
                    "product_id": item["product_id"],
                    "message": f"HIGH DEMAND LOW STOCK: '{item['name']}' ({item['pos_inventory']['current_stock']} units left). Stock-out in {item['estimated_stockout_hours']} hrs."
                })
        return alerts

    def deplete_shelf_item(self, shelf_id: str) -> Optional[Dict[str, Any]]:
        products = self.db.get_products()
        matching = [p for p in products if p["shelf_id"] == shelf_id]
        if matching:
            target = matching[0]
            rem = self.db.deplete_product_stock(target["product_id"], delta=1)
            target["current_stock"] = rem
            return target
        return None

    def restock_shelf(self, shelf_id: str):
        products = self.db.get_products()
        for p in products:
            if p["shelf_id"] == shelf_id:
                self.db.update_product_stock(p["product_id"], p["min_stock"] * 2)

    def restock_product(self, product_id: str, amount: int = 10) -> int:
        """Restocks a specific product by an arbitrary amount."""
        products = self.db.get_products()
        for p in products:
            if p["product_id"] == product_id:
                new_stock = p["current_stock"] + amount
                self.db.update_product_stock(product_id, new_stock)
                return new_stock
        return 0

    def deplete_product(self, product_id: str, amount: int = 1) -> int:
        """Records a customer purchase / depletion of a specific product."""
        return self.db.deplete_product_stock(product_id, delta=amount)

    def get_product_by_id(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves a single product record from database."""
        products = self.db.get_products()
        for p in products:
            if p["product_id"] == product_id:
                return p
        return None

    def restock_all(self):
        self.db.restock_all_products()

    def simulate_demand_increase(self, product_id: str = "sku_milk_1l", multiplier: float = 2.0):
        """Simulates a sudden sales velocity spike for demo."""
        products = self.db.get_products()
        for p in products:
            if p["product_id"] == product_id:
                new_rate = round(p["sales_rate_per_hour"] * multiplier, 1)
                with self.db._get_connection() as conn:
                    conn.execute("UPDATE products SET sales_rate_per_hour = ?, demand_level = 'HIGH' WHERE product_id = ?;", (new_rate, product_id))
                    conn.commit()
                print(f"[DEMO SIMULATION] Demand increased for {p['name']}! Sales velocity: {new_rate} units/hr")
                break
