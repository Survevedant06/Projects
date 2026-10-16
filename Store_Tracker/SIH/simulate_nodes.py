"""
SIH 2026 — Edge Retail Intelligence Platform
Module: simulate_nodes.py — Multi-Node Edge Simulation Publisher

Spawns 3–5 simulated edge nodes that publish realistic randomised retail
telemetry JSON to a local MQTT broker. Demonstrates federated multi-store
architecture to hackathon judges.

Usage:
    python simulate_nodes.py [--nodes 4] [--host localhost] [--port 1883]

Requires: paho-mqtt>=1.6.0
"""

import json
import time
import random
import argparse
import threading
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="[SIM] %(asctime)s %(message)s")
logger = logging.getLogger(__name__)

try:
    import paho.mqtt.client as mqtt
    PAHO_AVAILABLE = True
except ImportError:
    PAHO_AVAILABLE = False
    logger.error("paho-mqtt not installed. Run: pip install paho-mqtt>=1.6.0")


# ── Node profiles — different store locations ──────────────────────────────────
NODE_PROFILES = [
    {"id": "store-north", "name": "North Branch", "base_occ": 35, "surge_prob": 0.12},
    {"id": "store-south", "name": "South Branch", "base_occ": 52, "surge_prob": 0.18},
    {"id": "store-east",  "name": "East Branch",  "base_occ": 28, "surge_prob": 0.08},
    {"id": "store-west",  "name": "West Branch",  "base_occ": 61, "surge_prob": 0.20},
    {"id": "store-main",  "name": "Main Outlet",  "base_occ": 80, "surge_prob": 0.25},
]

SHELF_TEMPLATES = [
    {"shelf_id": "snacks", "shelf_name": "Snacks & Confectionery", "min_threshold": 10},
    {"shelf_id": "dairy",  "shelf_name": "Dairy & Beverages",      "min_threshold": 8},
    {"shelf_id": "fmcg",   "shelf_name": "FMCG Essentials",        "min_threshold": 12},
]


def simulate_telemetry(profile: dict, tick: int) -> dict:
    """Generate a realistic telemetry frame for a given node profile."""
    surge = random.random() < profile["surge_prob"]
    occupancy_noise = random.randint(-8, 8)
    occ = max(0, profile["base_occ"] + occupancy_noise + (30 if surge else 0))

    queue_count = max(0, int(occ * random.uniform(0.05, 0.15)) + (random.randint(3, 8) if surge else 0))
    max_wait = round(queue_count * random.uniform(12.0, 22.0), 1)
    avg_wait = round(max_wait * random.uniform(0.5, 0.85), 1)

    # Shelf simulation: occasionally deplete
    shelves = []
    for shelf in SHELF_TEMPLATES:
        item_count = max(0, random.randint(0, 20))
        if item_count == 0:
            status = "OUT_OF_STOCK"
        elif item_count < shelf["min_threshold"]:
            status = "LOW_STOCK"
        else:
            status = "NORMAL"
        shelves.append({
            "shelf_id": shelf["shelf_id"],
            "shelf_name": shelf["shelf_name"],
            "item_count": item_count,
            "min_threshold": shelf["min_threshold"],
            "status": status,
        })

    queue_alert = queue_count > 6 or max_wait > 90
    oos_any = any(s["status"] == "OUT_OF_STOCK" for s in shelves)

    store_status = "NORMAL"
    if occ > 90 or queue_count > 10:
        store_status = "CRITICAL"
    elif occ > 65 or queue_count > 6:
        store_status = "BUSY"
    elif occ > 45:
        store_status = "WATCH"

    return {
        "event": "telemetry_update",
        "node_id": profile["id"],
        "node_name": profile["name"],
        "timestamp": time.time(),
        "iso_timestamp": datetime.now().isoformat(),
        "tick": tick,
        "total_store_occupancy": occ,
        "queue_count": queue_count,
        "max_wait_time_sec": max_wait,
        "avg_wait_time_sec": avg_wait,
        "active_queue_details": [
            {"track_id": 1000 + i, "wait_time_sec": round(random.uniform(5, max_wait), 1)}
            for i in range(queue_count)
        ],
        "shelves": shelves,
        "queue_alert_active": queue_alert,
        "store_status": store_status,
        "fps": round(random.uniform(22, 30), 1),
        "latency_ms": round(random.uniform(28, 95), 1),
        "cpu_percent": round(random.uniform(35, 78), 1),
        "ram_mb": round(random.uniform(280, 460), 0),
    }


def node_publisher(profile: dict, host: str, port: int, interval: float, stop_event: threading.Event):
    """Each node runs as a separate publisher thread."""
    if not PAHO_AVAILABLE:
        return

    topic = f"sih/retail/{profile['id']}"
    client = mqtt.Client(client_id=f"sim-{profile['id']}")

    try:
        client.connect(host, port, keepalive=60)
        client.loop_start()
        logger.info(f"Node '{profile['name']}' publishing to {topic}")

        tick = 0
        while not stop_event.is_set():
            payload = simulate_telemetry(profile, tick)
            client.publish(topic, json.dumps(payload), qos=1)
            logger.info(f"[{profile['id']}] occ={payload['total_store_occupancy']} "
                        f"q={payload['queue_count']} status={payload['store_status']}")
            tick += 1
            stop_event.wait(interval)

        client.loop_stop()
        client.disconnect()
    except Exception as e:
        logger.error(f"Node '{profile['id']}' error: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SIH Multi-Node Edge Simulator")
    parser.add_argument("--nodes", type=int, default=4, choices=[1, 2, 3, 4, 5],
                        help="Number of simulated edge nodes (1-5)")
    parser.add_argument("--host", default="localhost", help="MQTT broker host")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--interval", type=float, default=2.0,
                        help="Publish interval per node in seconds")
    args = parser.parse_args()

    if not PAHO_AVAILABLE:
        print("ERROR: Install paho-mqtt first:  pip install paho-mqtt>=1.6.0")
        exit(1)

    profiles = NODE_PROFILES[: args.nodes]
    stop_event = threading.Event()

    print(f"\n{'='*60}")
    print(f"  SIH 2026 — Multi-Node Edge Simulation")
    print(f"{'='*60}")
    print(f"  Nodes     : {len(profiles)}")
    print(f"  MQTT      : {args.host}:{args.port}")
    print(f"  Interval  : {args.interval}s per node")
    print(f"  Topic     : sih/retail/<node-id>")
    print(f"{'='*60}\n")

    threads = []
    for profile in profiles:
        t = threading.Thread(
            target=node_publisher,
            args=(profile, args.host, args.port, args.interval, stop_event),
            daemon=True,
        )
        t.start()
        threads.append(t)
        time.sleep(0.3)  # Stagger starts

    print("Press Ctrl+C to stop all nodes.\n")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping all nodes...")
        stop_event.set()
        for t in threads:
            t.join(timeout=3)
        print("Done.")
